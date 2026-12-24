"""Engine: dựng popup (PNG do người dùng thiết kế + chữ), logo và ghép vào video bằng ffmpeg."""
import json, os, re, ssl, subprocess, sys, tempfile, threading, time
from PIL import Image, ImageDraw, ImageFont
import phong as P

IS_WIN, IS_MAC = os.name == "nt", sys.platform == "darwin"
if IS_MAC and not ssl.get_default_verify_paths().cafile:            # app đóng gói trên Mac không có sẵn chứng chỉ web: dùng bộ đi kèm edge-tts
    try:
        import certifi
        os.environ["SSL_CERT_FILE"] = certifi.where()
    except ImportError:
        pass
if getattr(sys, "frozen", False):
    BASE = os.path.dirname(os.path.abspath(sys.executable))
    _bundle = getattr(sys, "_MEIPASS", BASE)                 # nơi PyInstaller để ffmpeg đi kèm
    os.environ["PATH"] = os.pathsep.join([BASE, _bundle, os.environ.get("PATH", "")])
    # Mac: không ghi dữ liệu vào trong .app -> dùng thư mục người dùng. Windows: cạnh file exe.
    DATA_DIR = (os.path.join(os.path.expanduser("~"), "Library", "Application Support", "PopupVideo")
                if IS_MAC else BASE)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = BASE
os.makedirs(DATA_DIR, exist_ok=True)
FONT_DIR = os.path.join(DATA_DIR, "fonts")
SYS_FONT_DIRS = ([r"C:\Windows\Fonts"] if IS_WIN else
                 ["/System/Library/Fonts/Supplemental", "/System/Library/Fonts", "/Library/Fonts",
                  os.path.expanduser("~/Library/Fonts")] if IS_MAC else
                 ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts", os.path.expanduser("~/.fonts")])
NOWIN = 0x08000000 if IS_WIN else 0
DEFAULT_FONT = "bahnschrift.ttf" if IS_WIN else "Arial Bold.ttf"      # Mac không có Bahnschrift
BOLD_FALLBACKS = ["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "Helvetica.ttc"]

STD_POPUP_W = 1080                       # chuẩn: popup rộng 1080px
KINDS = ["title", "desc", "date", "source"]
KIND_NAMES = {"title": "Tiêu đề", "desc": "Mô tả", "date": "Ngày đăng", "source": "Nguồn"}
SEGS = ["start", "mid", "end"]
SEG_NAMES = {"start": "Đầu video", "mid": "Giữa video", "end": "Cuối video"}
SAMPLE_TEXT = "Khoảnh khắc vô tình lướt qua khiến nhiều người phải suy ngẫm về cuộc sống hôm nay "

_font_cache = {}
_measure = ImageDraw.Draw(Image.new("L", (4, 4)))


# ------------------------------------------------------------------ font
def font_path(name):
    if not name:
        return None
    if os.path.isabs(name) and os.path.isfile(name):
        return name
    for base in [FONT_DIR] + SYS_FONT_DIRS:
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return None


def fallback_bold():
    for n in BOLD_FALLBACKS:
        p = font_path(n)
        if p:
            return p
    return None


def load_font(name, size, variation=""):
    key = (name, int(size), variation)
    if key not in _font_cache:
        p = font_path(name) or fallback_bold()
        f = ImageFont.truetype(p, int(size)) if p else ImageFont.load_default(int(size))
        if variation:
            try:
                f.set_variation_by_name(variation)
            except Exception:
                pass
        _font_cache[key] = f
    return _font_cache[key]


# ------------------------------------------------------------------ cấu hình mặc định
def default_zone(kind, pw, ph):
    boxes = {"title": (0.08, 0.18, 0.84, 0.40), "desc": (0.08, 0.60, 0.84, 0.22),
             "date": (0.08, 0.04, 0.40, 0.10), "source": (0.52, 0.04, 0.40, 0.10)}
    sizes = {"title": (72, 36), "desc": (44, 26), "date": (34, 22), "source": (34, 22)}
    bx, by, bw, bh = boxes[kind]
    return {"enabled": kind in ("title", "desc"),
            "box": [int(pw * bx), int(ph * by), int(pw * bw), int(ph * bh)],
            "font": DEFAULT_FONT,
            "variation": ("Bold Condensed" if kind == "title" else "SemiBold Condensed") if IS_WIN else "",
            "max_size": sizes[kind][0], "min_size": sizes[kind][1], "color": [255, 255, 255],
            "uppercase": kind == "title", "line_height": 1.15, "stroke": 0}


def new_popup_cfg(path):
    with Image.open(path) as im:
        pw, ph = im.size
    return {"file": path, "on": True, "logos": [], "zones": {k: default_zone(k, pw, ph) for k in KINDS}}


VOICE_STYLE = ["Bán hàng (nhấn giá, ưu đãi)", "Kể chuyện (đọc đều)"]
TIENG_GOC = ["Tắt ở video có giọng đọc", "Tắt ở mọi video", "Giữ, tự nhỏ lại khi đọc"]
NHAC_EXT = (".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".wma")

DEFAULT_CFG = {
    "popup_pos": "Sát đáy", "popup_margin": 0, "popup_scale": 100, "popup_fx": 0.5, "popup_fy": 0.6,
    "seg_start_on": True, "seg_start_at": 0.0, "seg_start_dur": 3.0,
    "seg_mid_on": False, "seg_mid_dur": 3.0,
    "seg_end_on": False, "seg_end_dur": 3.0,
    "fade": 0.3,
    "logo_file": "", "logo_corner": "Trên phải", "logo_pct": 15, "logo_margin": 30, "logo_opacity": 100,
    "logo_fx": 0.8, "logo_fy": 0.03,
    "stk_on": False, "stk_dir": "", "stk_lien": False, "stk_count": 5, "stk_dur": 1.5, "stk_pct": 14, "stk_opacity": 100, "stk_seed": 1,
    "tocdo_on": False, "tocdo": 1.1,
    "zoom_on": False, "zoom_pct": 8, "zoom_nen": "Nền mờ từ video",
    "wm_on": False, "wm_file": "", "wm_count": 5, "wm_angle": 30, "wm_pct": 30, "wm_opacity": 20, "wm_xep": "So le khắp khung",
    "voice_on": False, "voice_engine": "adam", "voice_el_voice": "", "voice_el_model": "Flash v2.5 (tiết kiệm, 0.5 credit/ký tự)", "voice_name": "Nữ - Hoài My", "voice_style": VOICE_STYLE[0], "voice_rate": 0,
    "voice_volume": 100, "voice_bg": 20, "voice_goc": TIENG_GOC[0], "voice_at": 0.0,
    "nhac_on": False, "nhac_path": "", "nhac_doc": 20, "nhac_vang": 60,
    "mix_from": "folder", "mix_dir": "", "mix_out": "", "mix_count": 10, "mix_len": 30.0, "mix_min": 3.0, "mix_max": 3.0,
    "mix_head": 0.0, "mix_tail": 0.0, "mix_size": "Dọc 1080x1920", "mix_fit": "Cắt bớt cho đầy khung", "mix_audio": False, "mix_yen": True,
    "kb_text": "", "kb_ghep": False, "kb_du": 3.0,
    "kb_min": 10.0, "kb_max": 60.0, "kb_lan": 1, "kb_xuat": False,
    "td_links": "", "td_sp": "", "td_tu": "", "td_mau": "", "td_dir": "", "td_model": "Gemini 3.1 Pro (trả phí)", "td_cach": "", "td_luon": False, "td_cu": False,
    "drive_on": False, "drive_dir": "",
    "out": "", "workers": 2, "gpu": True, "skip": True,
}
YEN = 12                                                            # điểm ảnh lệch tới chừng này (thang 0-255) vẫn coi là đứng yên: nhiễu do nén
VOICE_DUOI = 0.5                                                    # đọc xong còn chừa bấy nhiêu giây hình (dòng làm từ kịch bản)


# ------------------------------------------------------------------ chữ
_dai_cache, _max_cache = {}, {}


def do_dai(font, t):
    """Độ rộng của t. Cùng một đoạn chữ bị đo đi đo lại cả nghìn lần khi dò cỡ chữ, nên nhớ lại kết quả."""
    k = (font, t)
    d = _dai_cache.get(k)
    if d is None:
        if len(_dai_cache) > 30000:
            _dai_cache.clear()
        d = _dai_cache[k] = _measure.textlength(t, font=font)
    return d


def wrap(font, text, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if do_dai(font, t) <= max_w or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def layout(zone, text, fixed_size=None):
    """Trả về (font, lines, line_h, vừa_khung)."""
    if zone.get("uppercase"):
        text = text.upper()
    _, _, w, h = zone["box"]
    lr = zone.get("line_height", 1.15)
    size = fixed_size or zone["max_size"]
    lo = fixed_size or zone["min_size"]
    while True:
        font = load_font(zone["font"], size, zone.get("variation", ""))
        lines = wrap(font, text, w)
        lh = int(size * lr)
        fits = lh * len(lines) <= h and all(do_dai(font, l) <= w for l in lines)
        if fits or size <= lo:
            return font, lines, lh, fits
        size -= 2


_fits_cache = {}


def fits(zone, text):
    """Chữ có vừa khung không (có nhớ kết quả để bảng hàng trăm video không bị khựng)."""
    if not text.strip():
        return True
    key = (text, zone["box"][2], zone["box"][3], zone["font"], zone.get("variation", ""), zone["max_size"],
           zone["min_size"], zone.get("line_height", 1.15), bool(zone.get("uppercase")))
    if key not in _fits_cache:
        if len(_fits_cache) > 20000:
            _fits_cache.clear()
        # vừa ở cỡ nhỏ nhất là đủ; không cần dò từng cỡ từ lớn xuống
        _fits_cache[key] = layout(zone, text, fixed_size=zone["min_size"])[3] or layout(zone, text)[3]
    return _fits_cache[key]


def max_chars(zone, size):
    """Ước lượng số ký tự tối đa vừa khung ở 1 cỡ chữ cố định (dùng chữ mẫu tiếng Việt)."""
    key = (*zone["box"][2:], zone["font"], zone.get("variation", ""), zone.get("line_height", 1.15), bool(zone.get("uppercase")), size)
    if key in _max_cache:
        return _max_cache[key]
    lo, hi = 1, 700
    base = (SAMPLE_TEXT * 12)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if layout(zone, base[:mid].strip(), fixed_size=size)[3]:
            lo = mid
        else:
            hi = mid - 1
    if len(_max_cache) > 2000:
        _max_cache.clear()
    _max_cache[key] = lo
    return lo


def draw_zone(draw, zone, text):
    x, y, w, h = zone["box"]
    font, lines, lh, _ = layout(zone, text)
    top = y + (h - lh * len(lines)) / 2
    col = tuple(zone.get("color", [255, 255, 255])) + (255,)
    sw = int(zone.get("stroke", 0))
    for i, ln in enumerate(lines):
        kw = {"stroke_width": sw, "stroke_fill": (0, 0, 0, 255)} if sw else {}
        draw.text((x + w / 2, top + (i + 0.5) * lh), ln, font=font, fill=col, anchor="mm", **kw)


# ------------------------------------------------------------------ ghép lớp
def compose_popup(pcfg, texts, vw, vh, cfg):
    """Ảnh RGBA đúng kích thước video. Logo và khung chữ được phép nằm NGOÀI ảnh popup (không bị cắt)."""
    with Image.open(pcfg["file"]) as im:
        img = im.convert("RGBA")
    pw, ph = img.size
    x, y, nw, nh = _popup_rect_from_size(img.size, vw, vh, cfg)
    k = nw / pw                                           # 1 px popup gốc = k px video
    logos = []
    for lg in pcfg.get("logos", []):
        if os.path.isfile(lg["file"]):
            with Image.open(lg["file"]) as li:
                li = li.convert("RGBA")
            w = max(1, int(lg["w"]))
            li = li.resize((w, max(1, round(li.height * w / li.width))), Image.LANCZOS)
            if lg.get("opacity", 100) < 100:
                li.putalpha(li.getchannel("A").point(lambda v, o=lg["opacity"]: int(v * o / 100)))
            logos.append((li, int(lg["x"]), int(lg["y"])))
    zones = [(pcfg["zones"][kd], (texts.get(kd) or "").strip()) for kd in KINDS]
    zones = [(z, t) for z, t in zones if z["enabled"] and t]
    # vùng vẽ = popup + mọi logo/khung chữ, giới hạn trong phần nhìn thấy của video
    boxes = [(0, 0, pw, ph)] + [(lx, ly, lx + li.width, ly + li.height) for li, lx, ly in logos]
    for z, _ in zones:
        zx, zy, zw, zh = z["box"]
        boxes.append((zx - 20, zy - 20, zx + zw + 20, zy + zh + 20))     # chừa chỗ cho viền chữ
    x0 = min(0, max(min(q[0] for q in boxes), int(-x / k) - 1))
    y0 = min(0, max(min(q[1] for q in boxes), int(-y / k) - 1))
    x1 = max(pw, min(max(q[2] for q in boxes), int((vw - x) / k) + 1))
    y1 = max(ph, min(max(q[3] for q in boxes), int((vh - y) / k) + 1))
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    size = (x1 - x0, y1 - y0)
    big = Image.new("RGBA", size, (0, 0, 0, 0))
    big.paste(img, (-x0, -y0))
    for li, lx, ly in logos:                              # logo nằm trên popup, dưới chữ
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        layer.paste(li, (lx - x0, ly - y0))
        big = Image.alpha_composite(big, layer)
    d = ImageDraw.Draw(big)
    for z, t in zones:
        zx, zy, zw, zh = z["box"]
        draw_zone(d, dict(z, box=[zx - x0, zy - y0, zw, zh]), t)
    out = (max(1, round(size[0] * k)), max(1, round(size[1] * k)))
    if out != size:
        big = big.resize(out, Image.LANCZOS)
    canvas = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    canvas.paste(big, (x + round(x0 * k), y + round(y0 * k)))
    return canvas


def _popup_rect_from_size(size, vw, vh, cfg):
    pw, ph = size
    nw = max(1, round(vw * cfg["popup_scale"] / 100))
    nh = max(1, round(ph * nw / pw))
    m = round(cfg["popup_margin"] * vw / STD_POPUP_W)
    pos = cfg["popup_pos"]
    if pos == "Tự do":                                    # kéo thả trên ảnh xem trước
        return round(vw * cfg["popup_fx"] - nw / 2), round(vh * cfg["popup_fy"]), nw, nh
    y = vh - nh - m if pos == "Sát đáy" else ((vh - nh) // 2 if pos == "Giữa khung" else m)
    return (vw - nw) // 2, y, nw, nh


def popup_rect(pcfg, vw, vh, cfg):
    """(x, y, w, h) của popup trên video, theo pixel video."""
    with Image.open(pcfg["file"]) as im:
        return _popup_rect_from_size(im.size, vw, vh, cfg)


def logo_rect(cfg, vw, vh):
    """(x, y, w, h) của logo trên video, hoặc None nếu chưa chọn logo."""
    p = cfg.get("logo_file")
    if not p or not os.path.isfile(p):
        return None
    try:
        with Image.open(p) as im:
            lw, lh = im.size
    except OSError:                                                          # file hỏng
        return None
    w = max(1, round(vw * cfg["logo_pct"] / 100))
    h = max(1, round(lh * w / lw))
    c = cfg["logo_corner"]
    if c == "Tự do":
        return round(vw * cfg["logo_fx"]), round(vh * cfg["logo_fy"]), w, h
    m = round(cfg["logo_margin"] * vw / STD_POPUP_W)
    x = m if "trái" in c else vw - w - m
    y = m if c.startswith("Trên") else vh - h - m
    return x, y, w, h


def compose_logo(cfg, vw, vh):
    r = logo_rect(cfg, vw, vh)
    if not r:
        return None
    x, y, w, h = r
    with Image.open(cfg["logo_file"]) as im:
        lg = im.convert("RGBA").resize((w, h), Image.LANCZOS)
    if cfg["logo_opacity"] < 100:
        a = lg.getchannel("A").point(lambda v: int(v * cfg["logo_opacity"] / 100))
        lg.putalpha(a)
    canvas = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    canvas.paste(lg, (x, y))
    return canvas


# ------------------------------------------------------------------ ffmpeg
class Stopped(Exception):
    """Người dùng bấm Dừng khi đang xuất."""


def _probe_with_ffmpeg(video):
    """Dự phòng khi không có ffprobe (vd bản Mac chỉ đi kèm ffmpeg): đọc thông tin từ 'ffmpeg -i'."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", video], capture_output=True, stdin=subprocess.DEVNULL,
                         creationflags=NOWIN).stderr.decode("utf-8", "ignore")
    dur = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    size = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", err)
    if not dur or not size:
        raise RuntimeError("Không đọc được thông tin video")
    rot = re.search(r"rotation of\s*(-?[\d.]+)", err) or re.search(r"rotate\s*:\s*(-?[\d.]+)", err)
    w, h = _rotated(int(size.group(1)), int(size.group(2)), rot.group(1) if rot else 0)
    return w, h, int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))


def _rotated(w, h, deg):
    """Video điện thoại thường lưu ngang + cờ xoay 90 độ; ffmpeg tự xoay khi xuất nên phải đổi rộng/cao."""
    return (h, w) if round(abs(float(deg or 0))) % 180 == 90 else (w, h)


def probe(video):
    """(rộng, cao, giây) của khung hình ĐÃ XOAY đúng chiều."""
    try:
        return _probe_ffprobe(video)
    except FileNotFoundError:
        return _probe_with_ffmpeg(video)
    except (subprocess.CalledProcessError, LookupError, ValueError, TypeError):
        raise RuntimeError("không đọc được video này (file hỏng hoặc chưa chép xong)") from None


def _probe_ffprobe(video):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json", video],
        stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
    info = json.loads(out.decode("utf-8", "ignore"))
    st = info["streams"][0]
    rot = next((d["rotation"] for d in st.get("side_data_list", []) if "rotation" in d),
               st.get("tags", {}).get("rotate", 0))
    w, h = _rotated(int(st["width"]), int(st["height"]), rot)
    d, hinh = float(info["format"]["duration"]), float(st.get("duration") or 0)
    return w, h, min(d, hinh) if hinh > 0.1 else d            # tiếng dài hơn hình thì chỉ tính tới lúc hết hình


_yen = {}


def _khung_nho(vao, loc):
    """Chạy ffmpeg ra các khung xám 48x48, trả về điểm ảnh lệch nhiều nhất so với khung đầu (None nếu có chưa tới 2 khung)."""
    a = subprocess.run(["ffmpeg", "-v", "error", *vao, *loc, "-f", "rawvideo", "-"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NOWIN).stdout
    n = 48 * 48
    return max(abs(a[i] - a[i % n]) for i in range(n, len(a) // n * n)) if len(a) >= 2 * n else None


def dung_yen(video, dai):
    """True nếu video chỉ là một tấm hình đứng yên (kèm nhạc). Xem khung khoá trước cho nhanh; thấy giống nhau mới xem kỹ 5 khung rải đều."""
    st = os.stat(video)
    khoa = (video, st.st_mtime_ns, st.st_size)
    if khoa not in _yen:
        nho = "scale=48:48:flags=area,format=gray"
        lech = _khung_nho(["-skip_frame", "nokey", "-t", "60", "-i", video], ["-an", "-vf", nho, "-fps_mode", "passthrough"])
        if lech is None or lech <= YEN:
            vao = [x for i in range(5) for x in ("-ss", f"{dai * (0.05 + 0.2 * i):.2f}", "-t", "0.2", "-i", video)]
            lech = _khung_nho(vao, ["-filter_complex", "".join(f"[{i}:v:0]{nho}[k{i}];" for i in range(5)) + "[k0][k1][k2][k3][k4]vstack=5", "-frames:v", "1"])
        _yen[khoa] = lech is not None and lech <= YEN
    return _yen[khoa]


TOC_NHO, TOC_TO = 0.5, 2.0


def toc(cfg):
    """Tốc độ video: 1 là để nguyên, 1.2 là nhanh gấp 1.2 lần. Video dài d giây xuất ra còn d / toc giây."""
    return round(max(TOC_NHO, min(TOC_TO, float(cfg["tocdo"]))), 3) if cfg["tocdo_on"] else 1.0


def toc_vua(cfg, dur, d):
    """Tốc độ cho video dài dur giây có voice d giây: nhanh quá không đủ chỗ đọc thì giảm vừa đủ, thấp nhất là 1 (để nguyên)."""
    k, at = toc(cfg), max(0.0, float(cfg["voice_at"]))
    if k <= 1 or at + d <= dur / k + 0.05:
        return k
    return max(1.0, int(dur / (at + d + VOICE_DUOI) * 1000) / 1000)


def _fps(video):
    """Số khung hình mỗi giây của video, dạng ffmpeg hiểu; không rõ thì 30."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", video], capture_output=True, stdin=subprocess.DEVNULL,
                         creationflags=NOWIN).stderr.decode("utf-8", "ignore")
    m = re.search(r"Video:.*?([\d.]+) fps", err)
    f = float(m.group(1)) if m else 30.0
    return {23.98: "24000/1001", 29.97: "30000/1001", 59.94: "60000/1001"}.get(f) or f"{f if 1 <= f <= 120 else 30:g}"


def seg_window(cfg, seg, dur):
    d = float(cfg[f"seg_{seg}_dur"])
    if seg == "start":
        s = float(cfg["seg_start_at"])
    elif seg == "mid":
        s = dur / 2 - d / 2
    else:
        s = dur - d
    s = max(0.0, s)
    e = min(dur, s + d)
    return round(s, 3), round(e, 3)


def voice_check(cfg, dur, d):
    """Giây bắt đầu đọc; voice d giây không vừa video thì báo lỗi để người dùng rút chữ."""
    at = max(0.0, float(cfg["voice_at"]))
    if at + d > dur + 0.05:
        raise ValueError(f"voice dài {d:.1f} giây (đọc từ giây {at:g}), không vừa video {dur:.1f} giây — rút ngắn chữ hoặc tăng tốc độ đọc")
    return at


def _tieng(video):
    """Mô tả luồng tiếng theo ffmpeg («aac (LC), 44100 Hz, stereo…»), None nếu không có tiếng."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", video], capture_output=True, stdin=subprocess.DEVNULL,
                         creationflags=NOWIN).stderr.decode("utf-8", "ignore")
    m = re.search(r"Stream #0:\d+.*?: Audio:(.*)", err)
    return m.group(1).strip() if m else None


def audio_kind(video):
    """None nếu video không có tiếng, "mono" hoặc "stereo" (từ 2 kênh trở lên)."""
    t = _tieng(video)
    return None if t is None else "mono" if re.search(r"\bmono\b", t) else "stereo"


_gpu, _gpu_lock = [None, 0.0], threading.Lock()


def gpu_ok():
    """Card đồ hoạ có mã hoá được video không: thử thật một đoạn rất ngắn. Máy không có card NVIDIA thì app tự xuất bằng CPU."""
    if IS_MAC:
        return True
    with _gpu_lock:
        if _gpu[0] is None or not _gpu[0] and time.time() - _gpu[1] > 300:      # hỏng có thể chỉ là tạm thời, 5 phút sau thử lại
            try:
                _gpu[0] = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:r=30:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
                                         stdin=subprocess.DEVNULL, capture_output=True, creationflags=NOWIN, timeout=30).returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                _gpu[0] = False
            _gpu[1] = time.time()
        return _gpu[0]


def doi_ten(tam, dich, cho=4.0):
    """Đổi tên file tạm thành file thật. Windows hay khoá file trong chốc lát (OneDrive, trình diệt virus), nên bị khoá thì đợi rồi thử lại."""
    het = time.time() + cho
    while True:
        try:
            return os.replace(tam, dich)
        except PermissionError:
            if time.time() > het:
                raise
            time.sleep(0.1)


def dang_mo(p):
    """File này đang mở ở chương trình khác (thường là trình xem video), nên không ghi đè lên được."""
    try:
        os.rename(p, p)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def loi_chu(e):
    """Lời báo của một lỗi. Vài loại lỗi không kèm chữ nào, khi đó phải nói thay để người dùng không thấy «LỖI: » trống."""
    if isinstance(e, MemoryError):
        return "máy hết RAM trống, hãy tắt bớt app hoặc giảm số video chạy cùng lúc"
    if isinstance(e, PermissionError) and e.filename:
        return f"không ghi được file «{os.path.basename(str(e.filename2 or e.filename))}», có thể nó đang mở ở chương trình khác. Đóng lại rồi chạy tiếp"
    return str(e).strip() or {"EOFError": "file đang được ghi dở hoặc bị hỏng, hãy chạy lại", "TimeoutError": "chờ quá lâu không xong, hãy chạy lại"}.get(
        type(e).__name__, f"lỗi {type(e).__name__}, hãy chạy lại")


def loi_ffmpeg(err, gpu=False):
    """Câu báo lỗi gọn từ những gì ffmpeg in ra: dòng đầu tiên là lý do thật, các dòng cuối chỉ là câu chung chung."""
    t = (err or b"").decode("utf-8", "ignore")
    if "No space left" in t:
        return "LỖI: ổ lưu video đã đầy"
    dong = [re.sub(r"^(\[[^\]]*\]\s*)+", "", d).strip() for d in t.splitlines()]
    return "LỖI ffmpeg: " + (next((d for d in dong if d), "") or "không rõ lý do")[:200] + \
        (" (thử bỏ tích «Dùng card đồ hoạ» ở bước Xuất)" if gpu and "nvenc" in t.lower() else "")


def giu_goc(cfg, co_voice):
    """Có giữ tiếng gốc của video này không."""
    return cfg["voice_goc"] == TIENG_GOC[2] or (cfg["voice_goc"] == TIENG_GOC[0] and not co_voice)


# ---- nhạc nền: mọi bài được đưa về cùng độ to (ngang giọng đọc) rồi mới nhân với mức người dùng chọn
NHAC_LUFS = -16.0
_do_to, _do_to_lock = {}, threading.Lock()


def nhac_files(path):
    """Các bài nhạc ở đường dẫn đã chọn (1 file hoặc cả thư mục)."""
    path = (path or "").strip()
    if os.path.isfile(path):
        return [path]
    if not os.path.isdir(path):
        return []
    return [os.path.join(path, f) for f in sorted(os.listdir(path)) if f.lower().endswith(NHAC_EXT)]


def nhac_gain(path):
    """Số dB cần chỉnh để bài nhạc to ngang NHAC_LUFS. Đo 1 lần mỗi file; file hỏng thì báo lỗi."""
    st = os.stat(path)
    key = (path, st.st_size, st.st_mtime)
    with _do_to_lock:
        if key not in _do_to:
            err = subprocess.run(["ffmpeg", "-hide_banner", "-vn", "-t", "120", "-i", path, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                                 capture_output=True, stdin=subprocess.DEVNULL, creationflags=NOWIN).stderr.decode("utf-8", "ignore")
            m = re.findall(r"^\s+I:\s+(-?[\d.]+|-inf|nan) LUFS", err, re.M)
            if not m:
                raise ValueError(f"không đọc được file nhạc {os.path.basename(path)}")
            i = float(m[-1])
            _do_to[key] = max(-30.0, min(20.0, NHAC_LUFS - i)) if i > -69 else 0.0      # -70 là file im lặng
        return _do_to[key]


def audio_filter(voices, first, dur, cfg, base, nhac=None, nhanh=1.0):
    """Bộ lọc trộn tiếng gốc, voice và nhạc nền thành [aout]. voices: [(wav, bắt đầu, số giây)], first: số thứ tự input của voice đầu tiên.
    base: loại tiếng gốc (audio_kind), None thì bỏ tiếng gốc. nhac: (số thứ tự input, loại tiếng, số dB).
    nhanh: tốc độ của tiếng gốc (giữ nguyên độ cao giọng); voice và nhạc không đổi tốc độ."""
    # mono phải chép thẳng ra 2 kênh bằng pan, để ffmpeg tự đổi thì tiếng nhỏ mất 3 dB
    mono = "pan=stereo|c0=c0|c1=c0,aformat=sample_fmts=fltp:channel_layouts=stereo"
    fmt = "aresample=48000," + mono
    kieu = {"mono": mono, "stereo": "aformat=sample_fmts=fltp:channel_layouts=stereo"}
    parts, tags = [], []

    def dang_doc(doan):
        """Biểu thức theo thời gian: 1 lúc đang đọc, 0 lúc không, chuyển êm ở hai đầu."""
        ex = ""
        for a, b in doan:
            r = f"clip(min((t-{a - 0.25:.3f})/0.25,({b + 0.35:.3f}-t)/0.35),0,1)"
            ex = f"max({ex},{r})" if ex else r
        return ex or "0"
    if base:
        cut = 1 - max(0, min(100, cfg["voice_bg"])) / 100   # tiếng gốc nhỏ dần trước khi đọc, to dần khi đọc xong
        vol = f",volume='1-{cut:.3f}*{dang_doc([(a, a + d) for _, a, d in voices])}':eval=frame" if voices else ""
        parts.append(f"[0:a:0]aresample=48000:async=1:first_pts=0,{kieu[base]}{_atempo(nhanh)}{vol}[abase]")
        tags.append("[abase]")
    for k, (_, a, _d) in enumerate(voices):
        parts.append(f"[{first + k}:a]{fmt},volume={max(0, min(300, cfg['voice_volume'])) / 100:.2f},"
                     f"adelay={round(a * 1000)}:all=1[av{k}]")
        tags.append(f"[av{k}]")
    if nhac:
        n, loai, db = nhac
        lo, hi = (max(0, min(200, cfg[k])) / 100 for k in ("nhac_doc", "nhac_vang"))
        # hở dưới 1,5 giây ở đầu, cuối video thì coi như vẫn đang đọc: khỏi vọt nhạc to lên một nhịp rồi hết
        doan = [(-1 if a < 1.5 else a, dur + 1 if dur - a - d < 1.5 else a + d) for _, a, d in voices]
        ra = min(1.5, dur / 4)
        parts.append(f"[{n}:a:0]aresample=48000,{kieu[loai]},volume={db:.2f}dB,volume='{hi:.3f}+({lo - hi:.3f})*{dang_doc(doan)}':eval=frame,"
                     f"afade=t=in:d=0.3,afade=t=out:st={dur - ra:.3f}:d={ra:.3f}[anhac]")
        tags.append("[anhac]")
    parts.append(f"{''.join(tags)}amix=inputs={len(tags)}:duration=longest:normalize=0,"
                 f"alimiter=limit=0.95:level=disabled,apad,atrim=0:{dur:.3f}[aout]")
    return parts


def _atempo(nhanh):
    return f",atempo={nhanh:g}" if nhanh != 1 else ""


def nhac_input(path, dur):
    """Phần lệnh ffmpeg mở bài nhạc: bỏ ảnh bìa, ngắn hơn video thì lặp lại."""
    return ["-vn", "-stream_loop", "-1", "-t", f"{dur + 1:.3f}", "-i", path]


def nghe_thu(wav, d, nhac, out, cfg):
    """Trộn thử voice với nhạc nền ra file wav để nghe mức to nhỏ."""
    dur = d + VOICE_DUOI
    parts = audio_filter([(wav, 0.0, d)], 0, dur, cfg, None, (1, audio_kind(nhac) or "stereo", nhac_gain(nhac)))
    _run_ffmpeg(["ffmpeg", "-y", "-v", "error", "-i", wav, *nhac_input(nhac, dur), "-filter_complex", ";".join(parts), "-map", "[aout]", "-c:a", "pcm_s16le", out], None)
    return dur


def frame_time(cfg, seg, dur):
    s, e = seg_window(cfg, seg, dur)
    return round((s + e) / 2, 2)


def _trim_png(png, made):
    """Cắt bỏ phần trong suốt quanh ảnh phủ để ffmpeg khỏi ghép cả khung hình. Trả về (file, x, y), hoặc None nếu ảnh trống."""
    with Image.open(png) as im:
        im = im.convert("RGBA")
        box = im.getchannel("A").getbbox()
        if not box:
            return None
        x, y = box[0] // 2 * 2, box[1] // 2 * 2               # toạ độ chẵn: màu 4:2:0 không bị lệch nửa điểm ảnh
        w, h = min(im.width - x, (box[2] - x + 1) // 2 * 2), min(im.height - y, (box[3] - y + 1) // 2 * 2)
        if (w, h) == im.size:
            return png, 0, 0
        cut = png + ".cat.png"
        im.crop((x, y, x + w, y + h)).save(cut, compress_level=1)
    made.append(cut)
    return cut, x, y


def render(video, out, layers, logo_png, dur, fade, gpu, stop=None, voices=(), cfg=None, cat=False, nhac=None, khung=None, nhanh=1.0):
    """layers: [(png, start, end)]  logo_png: ảnh phủ cả video hoặc None.  stop(): trả True thì ngắt ngay.
    voices: [(wav, bắt đầu, số giây)], nhac: file nhạc nền; tiếng gốc giữ hay tắt theo cfg (giu_goc). Không có cả hai thì chép nguyên tiếng gốc.
    cat: cắt video còn đúng dur giây.  khung: (rộng, cao) của video, có thì phóng to / thu nhỏ hình theo cfg.
    nhanh: tốc độ video; dur và mọi mốc giây đều tính theo video SAU khi đổi tốc độ.
    Ghi ra file tạm, xong hẳn mới đổi tên -> không bao giờ để lại file .mp4 dở dang."""
    made, cmd = [], ["ffmpeg", "-y", "-v", "error", "-i", video]
    tua = [f"[0:v:0]setpts=PTS/{nhanh:g},fps={_fps(video)}:start_time=0[tv]"] if nhanh != 1 else []      # fps: giữ số khung mỗi giây như video gốc
    zoom = P.loc(cfg, *khung, "tv" if tua else "0:v:0", "zv") if khung else []
    parts, cur, n = [*tua, *zoom], "zv" if zoom else "tv" if tua else "0:v", 0                                            # n: số ảnh đã đưa vào sau video
    for png, s, e in layers:                                                # ảnh chỉ đọc 1 lần rồi lặp trong bộ nhớ
        cut = _trim_png(png, made)
        if not cut or e <= s:
            continue
        n += 1
        f, d = min(fade, (e - s) / 2), e - s
        mo = f"fade=t=in:st=0:d={f:.3f}:alpha=1,fade=t=out:st={d - f:.3f}:d={f:.3f}:alpha=1," if f > 0.001 else ""     # d=0 ffmpeg hiểu là 25 khung hình
        cmd += ["-framerate", "30", "-i", cut[0]]
        parts.append(f"[{n}:v]format=rgba,loop=loop=-1:size=1:start=0,trim=duration={d:.3f},"
                     f"{mo}setpts=PTS+{s}/TB[l{n}]")
        parts.append(f"[{cur}][l{n}]overlay={cut[1]}:{cut[2]}:eof_action=pass:enable='between(t,{s},{e})'[o{n}]")
        cur = f"o{n}"
    cut = _trim_png(logo_png, made) if logo_png else None
    if cut:
        n += 1
        cmd += ["-i", cut[0]]
        parts.append(f"[{cur}][{n}:v]overlay={cut[1]}:{cut[2]}:eof_action=repeat[olg]")
        cur = "olg"
    for wav, _, _ in voices:
        cmd += ["-i", wav]
    parts.append(f"[{cur}]crop=trunc(iw/2)*2:trunc(ih/2)*2[vout]")          # H.264 cần kích thước chẵn
    amap, acodec = "0:a?", ["-c:a", "copy"]
    goc = cfg is None or giu_goc(cfg, bool(voices))
    if voices or nhac:
        nh = None
        if nhac:
            cmd += nhac_input(nhac, dur)
            nh = (1 + n + len(voices), audio_kind(nhac) or "stereo", nhac_gain(nhac))
        parts += audio_filter(voices, 1 + n, dur, cfg, audio_kind(video) if goc else None, nh, nhanh)
        amap, acodec = "[aout]", ["-c:a", "aac", "-b:a", "192k"]
    elif not goc:
        amap = None
    elif nhanh != 1:                                                         # tiếng phải nhanh chậm theo hình nên không chép thẳng được
        amap = "[aout]" if audio_kind(video) else None
        if amap:
            parts.append(f"[0:a:0]aresample=48000:async=1:first_pts=0{_atempo(nhanh)}[aout]")
            acodec = ["-c:a", "aac", "-b:a", "192k"]
    elif not video.lower().endswith((".mp4", ".m4v")) and not (_tieng(video) or "aac").startswith(("aac", "mp3")):
        acodec = ["-c:a", "aac", "-b:a", "192k"]                             # tiếng PCM, WMA… không chép thẳng vào mp4 được
    cmd += ["-filter_complex", ";".join(parts)]
    cur_map = ["-map", "[vout]"]
    gpu = gpu and gpu_ok()
    if gpu and IS_MAC:
        enc = ["-c:v", "h264_videotoolbox", "-b:v", "12M"]               # GPU của Mac
    elif gpu:
        enc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-b:v", "0"]   # NVIDIA
    else:
        enc = ["-c:v", "libx264", "-preset", "fast", "-crf", "20"]
    cmd += cur_map + [*(["-map", amap] if amap else ["-an"]), *enc, "-pix_fmt", "yuv420p", *(acodec if amap else []), *(["-t", f"{dur:.3f}"] if cat else []), "-movflags", "+faststart", "-f", "mp4"]
    part = out + ".dangxuat"
    try:
        _run_ffmpeg(cmd + [part], stop)
        doi_ten(part, out)
    finally:
        for p in made + [part]:
            if os.path.isfile(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


def _run_ffmpeg(cmd, stop):
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err, creationflags=NOWIN)
        try:
            while True:
                try:
                    p.wait(0.2)
                    break
                except subprocess.TimeoutExpired:
                    if stop and stop():
                        raise Stopped()
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
        if p.returncode:
            err.seek(0)
            raise subprocess.CalledProcessError(p.returncode, cmd, stderr=err.read())


def frame_at(video, t):
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "bmp", "-"], stdin=subprocess.DEVNULL, capture_output=True, creationflags=NOWIN, timeout=40).stdout
    import io
    return Image.open(io.BytesIO(out)).convert("RGBA") if out else None


def make_guide_png(path, w=STD_POPUP_W, h=800):
    """PNG hướng dẫn cho người thiết kế: khung chuẩn + vùng chữ gợi ý."""
    im = Image.new("RGBA", (w, h), (30, 120, 90, 200))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(fallback_bold(), 26)
    d.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255, 255), width=4)
    cols = {"title": (255, 220, 0), "desc": (0, 220, 255), "date": (255, 120, 200), "source": (160, 255, 120)}
    for k in KINDS:
        x, y, bw, bh = default_zone(k, w, h)["box"]
        d.rectangle([x, y, x + bw, y + bh], outline=cols[k] + (255,), width=3)
        d.text((x + 8, y + 6), f"{KIND_NAMES[k]} ({bw}x{bh}px)", font=f, fill=cols[k] + (255,))
    d.text((20, h - 40), f"POPUP CHUAN: RONG {w}px x CAO {h}px - PNG nen trong - xoa nen/khung nay va ve popup cua ban",
           font=ImageFont.truetype(fallback_bold(), 20), fill=(255, 255, 255, 255))
    im.save(path)
