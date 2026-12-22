"""Engine: dựng popup (PNG do người dùng thiết kế + chữ), logo và ghép vào video bằng ffmpeg."""
import json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

IS_WIN, IS_MAC = os.name == "nt", sys.platform == "darwin"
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


DEFAULT_CFG = {
    "popup_pos": "Sát đáy", "popup_margin": 0, "popup_scale": 100, "popup_fx": 0.5, "popup_fy": 0.6,
    "seg_start_on": True, "seg_start_at": 0.0, "seg_start_dur": 3.0,
    "seg_mid_on": False, "seg_mid_dur": 3.0,
    "seg_end_on": False, "seg_end_dur": 3.0,
    "fade": 0.3,
    "logo_file": "", "logo_corner": "Trên phải", "logo_pct": 15, "logo_margin": 30, "logo_opacity": 100,
    "logo_fx": 0.8, "logo_fy": 0.03,
    "out": "", "workers": 2, "gpu": True, "skip": True,
}


# ------------------------------------------------------------------ chữ
def wrap(font, text, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if _measure.textlength(t, font=font) <= max_w or not cur:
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
        fits = lh * len(lines) <= h and all(_measure.textlength(l, font=font) <= w for l in lines)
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
    lo, hi = 1, 700
    base = (SAMPLE_TEXT * 12)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if layout(zone, base[:mid].strip(), fixed_size=size)[3]:
            lo = mid
        else:
            hi = mid - 1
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
    with Image.open(p) as im:
        lw, lh = im.size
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


def _probe_ffprobe(video):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json", video],
        stdin=subprocess.DEVNULL, creationflags=NOWIN)
    info = json.loads(out.decode("utf-8", "ignore"))
    st = info["streams"][0]
    rot = next((d["rotation"] for d in st.get("side_data_list", []) if "rotation" in d),
               st.get("tags", {}).get("rotate", 0))
    w, h = _rotated(int(st["width"]), int(st["height"]), rot)
    return w, h, float(info["format"]["duration"])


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


def frame_time(cfg, seg, dur):
    s, e = seg_window(cfg, seg, dur)
    return round((s + e) / 2, 2)


def render(video, out, layers, logo_png, dur, fade, gpu, stop=None):
    """layers: [(png, start, end)]  logo_png: ảnh phủ cả video hoặc None.  stop(): trả True thì ngắt ngay.
    Ghi ra file tạm, xong hẳn mới đổi tên -> không bao giờ để lại file .mp4 dở dang."""
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video]
    for png, _, _ in layers:
        cmd += ["-loop", "1", "-t", f"{dur:.3f}", "-i", png]
    if logo_png:
        cmd += ["-loop", "1", "-t", f"{dur:.3f}", "-i", logo_png]
    parts, cur = [], "0:v"
    for k, (png, s, e) in enumerate(layers):
        f = min(fade, (e - s) / 2)
        parts.append(f"[{k + 1}:v]format=rgba,fade=t=in:st={s}:d={f:.3f}:alpha=1,"
                     f"fade=t=out:st={e - f:.3f}:d={f:.3f}:alpha=1[l{k}]")
        parts.append(f"[{cur}][l{k}]overlay=0:0:enable='between(t,{s},{e})'[o{k}]")
        cur = f"o{k}"
    if logo_png:
        parts.append(f"[{cur}][{len(layers) + 1}:v]overlay=0:0[olg]")
        cur = "olg"
    parts.append(f"[{cur}]crop=trunc(iw/2)*2:trunc(ih/2)*2[vout]")          # H.264 cần kích thước chẵn
    cmd += ["-filter_complex", ";".join(parts)]
    cur_map = ["-map", "[vout]"]
    if gpu and IS_MAC:
        enc = ["-c:v", "h264_videotoolbox", "-b:v", "12M"]               # GPU của Mac
    elif gpu:
        enc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-b:v", "0"]   # NVIDIA
    else:
        enc = ["-c:v", "libx264", "-preset", "fast", "-crf", "20"]
    cmd += cur_map + ["-map", "0:a?", *enc, "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", "-f", "mp4"]
    part = out + ".dangxuat"
    try:
        _run_ffmpeg(cmd + [part], stop)
        os.replace(part, out)
    finally:
        if os.path.isfile(part):
            try:
                os.remove(part)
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
                          "-vcodec", "png", "-"], capture_output=True, creationflags=NOWIN, timeout=40).stdout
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
