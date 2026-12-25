"""Engine: dựng popup (PNG do người dùng thiết kế + chữ), logo và ghép vào video bằng ffmpeg."""
import copy, functools, json, os, re, ssl, subprocess, sys, tempfile, threading, time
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
    BASE = _bundle = os.path.dirname(os.path.abspath(__file__))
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
SEGS = ["start", "mid", "end", "all"]                               # all: nhãn nhỏ (thường là giá) hiện từ đầu tới cuối
SEG_NAMES = {"start": "Đầu video", "mid": "Giữa video", "end": "Cuối video", "all": "Suốt video"}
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


POPUP_SAN = os.path.join(_bundle, "popup_san")                      # bộ popup đi kèm app, vẽ bằng ve_popup.py


VAI = {"start": "dau", "mid": "giua", "end": "cuoi", "all": "gia"}  # phần nào của video thì dùng loại thẻ nào trong bộ
_san = {}


def bo_san(seg="start"):
    """Bộ popup có sẵn cho một phần của video. thuc: vẽ đúng cỡ trên khung 1080, không kéo rộng hết video. gian, ngang: các đoạn được co kéo để thẻ vừa chữ, phần còn lại (góc bo, hoạ tiết) giữ nguyên.
    kieu: thẻ cùng kiểu thì cùng số, để một video dùng chung một kiểu từ đầu tới cuối."""
    if not _san:
        try:
            with open(os.path.join(POPUP_SAN, "khung.json"), encoding="utf-8") as fh:
                bo = json.load(fh)
        except (OSError, ValueError):
            return []
        for ten, q in sorted(bo.items()):
            f = os.path.join(POPUP_SAN, ten)
            if os.path.isfile(f):
                z = {k: q[k] for k in ("title", "desc")}
                x, y, w, h = z["desc"]["box"]
                nua = (w - 20) // 2
                for i, k in enumerate(("date", "source")):          # tắt sẵn, bật lên thì nằm thành một hàng nhỏ dưới mô tả
                    z[k] = dict(z["desc"], enabled=False, box=[x + i * (nua + 20), y + h + 6, nua, 34], max_size=28, min_size=22)
                _san.setdefault(q["vai"], []).append({"file": f, "san": ten, "on": True, "logos": [], "thuc": True, "zones": z,
                                                      **{k: q[k] for k in ("ten", "kieu", "vai", "co", "gian", "ngang", "cach", "ke", "hep", "ic", "lo") if k in q}})
    return copy.deepcopy(_san.get(VAI[seg], []))


# ------------------------------------------------------------------ vùng an toàn TikTok
# Phần màn hình 9:16 không bị tên, chú thích, nút tim, giỏ hàng của TikTok đè lên: (trái, trên, phải, dưới). Dải sát mép trên rộng hơn về bên phải.
AN_TOAN, AN_TOAN_DAI = (60 / 540, 126 / 960, 420 / 540, 640 / 960), (480 / 540, 180 / 960)


def vung_an_toan(vw, vh):
    """(vùng chính, dải trên), mỗi cái là (x0, y0, x1, y1) theo pixel video. Video không đúng 9:16 thì TikTok đặt giữa màn hình, hai bên hoặc trên dưới để đen.
    Video ngang, video vuông không chạm tới dải trên thì dải đó lấy luôn vùng chính."""
    mw, mh = (vw, vw * 16 / 9) if vw * 16 >= vh * 9 else (vh * 9 / 16, vh)
    lx, ly, le = (mw - vw) / 2, (mh - vh) / 2, 0.03 * min(vw, vh)

    def o(x0, y0, x1, y1):
        return round(max(le, x0 * mw - lx)), round(max(le, y0 * mh - ly)), round(min(vw - le, x1 * mw - lx)), round(min(vh - le, y1 * mh - ly))
    chinh, dai = o(*AN_TOAN), o(*AN_TOAN[:2], *AN_TOAN_DAI)
    return chinh, dai if dai[3] > dai[1] else chinh


def trong_vung(rect, vw, vh, tha=0.008):
    """Khung (x, y, rộng, cao) có nằm trọn trong vùng an toàn không, cho lệch một chút xíu."""
    x, y, w, h = rect
    e = tha * vw
    return any(x >= x0 - e and y >= y0 - e and x + w <= x1 + e and y + h <= y1 + e for x0, y0, x1, y1 in vung_an_toan(vw, vh))


VOICE_STYLE = ["Bán hàng (nhấn giá, ưu đãi)", "Kể chuyện (đọc đều)"]
TIENG_GOC = ["Tắt ở video có giọng đọc", "Tắt ở mọi video", "Giữ, tự nhỏ lại khi đọc"]
NHAC_EXT = (".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".wma")

TU_CAN = "Tự căn theo video"                                        # popup, chữ, màu tự chọn theo hình của từng video (can_hinh.py)

DEFAULT_CFG = {
    "popup_pos": TU_CAN, "popup_margin": 0, "popup_scale": 100, "popup_fx": 0.5, "popup_fy": 0.6, "xem_vung": True,
    "seg_start_on": True, "seg_start_at": 0.0, "seg_start_dur": 3.0,
    "seg_mid_on": True, "seg_mid_dur": 3.0,
    "seg_end_on": True, "seg_end_dur": 3.0,
    "hook_on": True, "seg_all_on": True, "all_pos": TU_CAN, "all_margin": 0, "all_scale": 100, "all_fx": 0.25, "all_fy": 0.13,
    "fade": 0.3,
    "logo_file": "", "logo_corner": "Trên phải", "logo_pct": 15, "logo_margin": 30, "logo_opacity": 100,
    "logo_fx": 0.8, "logo_fy": 0.03,
    "stk_on": False, "stk_bo": "Lấp lánh", "stk_dir": "", "stk_day": "Vừa", "stk_giua": True, "stk_pct": 9, "stk_opacity": 65, "stk_seed": 1,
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
    "td_links": "", "td_sp": "", "td_tu": "", "td_mau": "", "td_dir": "", "td_model": "Gemini 3.1 Pro (trả phí)", "td_cach": "", "td_luon": False, "td_cu": False, "td_hen": None, "soi_bo": [],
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
    ra = _fits_cache.get(key)
    if ra is None:
        if len(_fits_cache) > 20000:
            _fits_cache.clear()
        # vừa ở cỡ nhỏ nhất là đủ; không cần dò từng cỡ từ lớn xuống
        ra = _fits_cache[key] = layout(zone, text, fixed_size=zone["min_size"])[3] or layout(zone, text)[3]
    return ra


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


_DINH = re.compile(r"^(?:chỉ|còn|từ|có|và|với|cho|là|của|mà|để|ở|size|set|combo|giá|giảm|tặng|mua|không|chưa|rất|dưới|trên|hơn|\d[\d.,]*)$", re.I)      # chữ phải đi liền với chữ sau
_DINH_TRUOC = {"nhau", "hơn", "lắm", "quá", "nữa", "rồi", "luôn", "nhé", "nha", "ạ", "đâu", "hết", "được", "thôi", "món", "màu", "size", "cái", "bộ", "ngày", "tuổi", "người"}      # và với chữ trước


def chia_dong(font, text, w, n):
    """Chia text thành n dòng cho đều nhau: không rớt lại một chữ lẻ, không cắt giữa «chỉ | 79k», «2 | món». Không chia được thì trả về None."""
    tu = text.split()
    m = len(tu)
    if not 1 < n <= m or m > 60 or "\n" in text:
        return None
    rong = [[do_dai(font, " ".join(tu[i:j])) if j > i else 0 for j in range(m + 1)] for i in range(m)]
    vua = sum(rong[0][m:]) / n
    tot = {(0, 0): (0.0, None)}                                     # (số dòng, đã dùng mấy chữ) -> (điểm phạt, chữ bắt đầu dòng cuối)
    for k in range(1, n + 1):
        for j in range(k, m + 1):
            for i in range(k - 1, j):
                if (k - 1, i) not in tot or rong[i][j] > w:
                    continue
                phat = tot[k - 1, i][0] + ((rong[i][j] - vua) / w) ** 2
                if j < m:
                    phat += 0.12 * bool(_DINH.match(tu[j - 1])) + 0.10 * (tu[j].lower().strip(",.!?") in _DINH_TRUOC) - 0.06 * (tu[j - 1][-1] in ",.!?:;")
                elif j - i == 1 and m > 2:
                    phat += 0.15
                if (k, j) not in tot or phat < tot[k, j][0]:
                    tot[k, j] = phat, i
    if (n, m) not in tot:
        return None
    dong, j = [], m
    for k in range(n, 0, -1):
        i = tot[k, j][1]
        dong.append(" ".join(tu[i:j]))
        j = i
    return dong[::-1]


GIA = re.compile(r"(?<![\w.,])\d[\d.,]*\s?(?:k|đ|%|nghìn|ngàn|triệu|tr|đồng)(?:\d+)?(?!\w)", re.I)


def draw_zone(draw, zone, text):
    x, y, w, h = zone["box"]
    font, lines, lh, _ = layout(zone, text)
    if len(lines) > 1:
        lines = chia_dong(font, text.upper() if zone.get("uppercase") else text, w, len(lines)) or lines
    top = y + (h - lh * len(lines)) / 2
    col = tuple(zone.get("color", [255, 255, 255])) + (255,)
    sw = int(zone.get("stroke", 0))
    kw = {"stroke_width": sw, "stroke_fill": tuple(zone.get("vien") or (0, 0, 0)) + (255,)} if sw else {}
    nhan, o = tuple(zone.get("nhan") or col[:3]) + (255,), zone.get("o_gia")         # màu riêng của số giá, và ô màu phía sau số giá
    co = font.size
    for i, ln in enumerate(lines):
        giua = top + (i + 0.5) * lh
        gia = [m.span() for m in GIA.finditer(ln)] if nhan != col or o else []
        moc = sorted({0, len(ln), *(v for g in gia for v in g)})
        ho = _ho_gia(ln, gia, co) if o else 0                       # ô màu cần hở với chữ bên cạnh
        trai = x if zone.get("can") == "trai" else x + w / 2 - (do_dai(font, ln) + sum(ho.values()) if o else do_dai(font, ln)) / 2
        for a, b in zip(moc, moc[1:]):
            trai += ho.get(a, 0) if o else 0
            la_gia, cho = (a, b) in gia, trai + do_dai(font, ln[:a])
            if la_gia and o:
                rong, (_, tren, _, duoi) = do_dai(font, ln[a:b]), font.getbbox("0k", anchor="lm")
                if o["kieu"] == "but":                              # vệt bút nhớ, chỉ tô nửa dưới con số
                    _o_mo(draw, (cho - 0.14 * co, giua + tren + (duoi - tren) * 0.42, cho + rong + 0.14 * co, giua + duoi + 0.10 * co), 0.10 * co, o["mau"])
                else:
                    _o_mo(draw, (cho - 0.21 * co, giua + tren - 0.20 * co, cho + rong + 0.21 * co, giua + duoi + 0.20 * co), 0.26 * co, o["mau"])
            draw.text((cho, giua), ln[a:b], font=font, fill=nhan if la_gia else col, anchor="lm", **kw)


def _ho_gia(ln, gia, co):
    """{vị trí chữ: khoảng hở thêm} ở hai bên các số giá có ô màu."""
    ra = {}
    for a, b in gia:
        for v, sat in ((a, a), (b, len(ln) - b)):
            if sat:
                ra[v] = 0.16 * co
    return ra


def rong_dong(zone, font, ln):
    """Bề rộng một dòng khi vẽ ra, tính cả khoảng hở quanh ô giá."""
    return do_dai(font, ln) + (sum(_ho_gia(ln, [m.span() for m in GIA.finditer(ln)], font.size).values()) if zone.get("o_gia") else 0)


def _o_mo(draw, o, r, mau):
    """Ô bo góc, mép mịn (vẽ to gấp 4 rồi thu lại)."""
    x0, y0, x1, y1 = o
    a, b = int(x0) - 1, int(y0) - 1
    w, h = int(x1 - a) + 2, int(y1 - b) + 2
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([(x0 - a) * 4, (y0 - b) * 4, (x1 - a) * 4, (y1 - b) * 4], r * 4, fill=255)
    draw.bitmap((a, b), m.resize((w, h), Image.LANCZOS), fill=tuple(mau) + (255,))


def ve_ke(draw, ke, x, w, y):
    """Đường kẻ mảnh có hạt ở giữa, ngăn tiêu đề với mô tả."""
    c, dai = tuple(ke["mau"]), min(w, 230) / 2
    giua = x + w / 2
    for a, b in ((giua - dai, giua - 16), (giua + 16, giua + dai)):
        draw.line([a, y, b, y], fill=c, width=2)
    n = 6
    m = Image.new("L", ((2 * n + 2) * 4,) * 2, 0)
    ImageDraw.Draw(m).polygon([v * 4 for v in (n + 1, 1, 2 * n + 1, n + 1, n + 1, 2 * n + 1, 1, n + 1)], fill=255)
    draw.bitmap((round(giua) - n - 1, round(y) - n - 1), m.resize((2 * n + 2,) * 2, Image.LANCZOS), fill=c)


# ------------------------------------------------------------------ bố cục của từng video
CAO_THE = 600                                                       # popup có sẵn kéo cao nhất chừng này (tính cả bóng, trên khung 1080x1920)


def _co_chu(z, text, dong, nho):
    """Cỡ to nhất, không dưới nho, mà chữ gọn trong chừng này dòng -> (cỡ, số dòng, cao mỗi dòng), không có thì None."""
    for co in range(z["max_size"], nho - 1, -2):
        _, ds, lh, vua = layout(dict(z, box=[0, 0, z["box"][2], 9999]), text, co)
        if vua and len(ds) <= dong:
            return co, len(ds), lh
    return None


RONG_NHO = 400                                                      # và hẹp nhất chừng này
_vua_cache = {}


def vua_chu(pcfg, texts):
    """Popup có sẵn: tính cỡ chữ, chỗ đặt tiêu đề, mô tả, bề rộng và chiều cao thẻ cho vừa đúng chữ của video này. Popup khác, hoặc khổ thẻ đã chốt (cao), thì trả về y nguyên."""
    if not pcfg.get("gian") or pcfg.get("cao"):
        return pcfg
    goc = pcfg["zones"]
    co = {k: (texts.get(k) or "").strip() if goc[k]["enabled"] else "" for k in KINDS}
    khoa = json.dumps([pcfg["file"], goc, co], sort_keys=True)      # bảng hàng trăm video hỏi đi hỏi lại
    q = _vua_cache.get(khoa)
    if q is None:
        if len(_vua_cache) > 3000:
            _vua_cache.clear()
        q = _vua_cache[khoa] = _tinh_vua(pcfg, goc, co)
    return {**pcfg, **q, "zones": {k: dict(z, box=list(z["box"])) for k, z in q["zones"].items()}}


def _tinh_vua(pcfg, goc, co):
    ra = {k: dict(z, box=list(z["box"])) for k, z in goc.items()}   # chép cả khung: bên dưới dời khung, không được đụng vào popup trong kho
    duoi = goc["desc" if goc["desc"]["enabled"] or not pcfg.get("kieu") else "title"]["box"]                          # ô nằm dưới cùng của thẻ
    dau, day = goc["title"]["box"][1], pcfg["co"][1] - duoi[1] - duoi[3]
    y, tran, ke, dai = dau, CAO_THE - day, 0, 0
    for k in ("title", "desc"):
        if not co[k]:
            continue
        z, to = goc[k], goc[k]["max_size"]
        cach = ((1, round(to * 0.8)), (2, z["min_size"]), (3, z["min_size"]), (99, z["min_size"])) if k == "title" else ((2, z["min_size"]), (99, z["min_size"]))
        size, n, lh = next(filter(None, (_co_chu(z, co[k], *c) for c in cach)), None) or (z["min_size"], 1, int(z["min_size"] * z["line_height"]))
        if y > dau:
            ke, y = y + pcfg["cach"] / 2, y + pcfg["cach"]
        cao = max(lh, min(n * lh, tran - y))                        # dài quá thì khung bị chặn lại, bảng sẽ báo chữ quá dài
        ra[k].update(box=[z["box"][0], y, z["box"][2], cao], max_size=size, min_size=size)
        y += cao
        t = co[k].upper() if z.get("uppercase") else co[k]
        font, ds, _, _ = layout(dict(ra[k], box=[0, 0, z["box"][2], 9999]), co[k], size)
        dai = max(dai, *(rong_dong(z, font, d) for d in chia_dong(font, t, z["box"][2], len(ds)) or ds))
    nho = [k for k in ("date", "source") if co[k]]
    if nho:
        y += 6
        for k in nho:
            ra[k]["box"] = [goc[k]["box"][0], y, goc[k]["box"][2], 34] if len(nho) == 2 else [goc["desc"]["box"][0], y, goc["desc"]["box"][2], 34]
        y += 34
    x, le = goc["title"]["box"][0], pcfg["co"][0] - goc["title"]["box"][2]                # le: phần thẻ nằm ngoài khung chữ
    rong = pcfg["co"][0] if nho or not dai else round(min(pcfg["co"][0], max(pcfg.get("hep", RONG_NHO) + 60, dai + 6 + le)))
    for k in ("title", "desc"):
        ra[k]["box"] = [x, ra[k]["box"][1], rong - le, ra[k]["box"][3]]
    can, thap = y + day, pcfg["co"][1] - sum(b - a - 1 for a, b in pcfg["gian"])
    if can < thap:                                                  # chữ quá ít: thẻ không thấp hơn được nữa, dồn chữ vào giữa
        for k in KINDS:
            ra[k]["box"][1] += (thap - can) // 2
        ke += (thap - can) // 2 if ke else 0
    return dict(cao=max(can, thap), rong=rong, zones=ra, ke_y=round(ke))


KHO_THE = ("cao", "rong", "ke_y")                                   # khổ thẻ của popup có sẵn sau khi đã chốt


def bo_cuc(pcfg, texts, cfg, rg=None):
    """(popup, cài đặt) dùng thật cho một video. rg: phần riêng của video đó:
    pos = [giữa ngang, mép trên, cỡ %]; doi = {ô: những thứ người dùng tự đổi ở khung chữ}, kèm cao, rong, ke_y khi đã chốt khổ thẻ;
    sua = {ô: những thứ can_hinh đổi thêm sau khi đã co thẻ theo chữ (màu, viền, khung hẹp lại)}."""
    rg = rg or {}
    if rg.get("doi") or rg.get("cao"):
        pcfg = dict(pcfg, zones={k: dict(z, **rg.get("doi", {}).get(k, {})) for k, z in pcfg["zones"].items()}, **{k: rg[k] for k in KHO_THE if k in rg})
    pcfg = vua_chu(pcfg, texts)
    if rg.get("sua"):
        pcfg = dict(pcfg, zones={k: dict(z, **rg["sua"].get(k, {})) for k, z in pcfg["zones"].items()})
    if rg.get("pos"):
        fx, fy, co = rg["pos"]
        cfg = dict(cfg, popup_pos="Tự do", popup_fx=fx, popup_fy=fy, popup_scale=co)
    return pcfg, cfg


def khong_vua(pcfg, texts):
    """Các ô có chữ dài quá, không vừa khung popup."""
    z = vua_chu(pcfg, texts)["zones"]
    return [k for k in KINDS if z[k]["enabled"] and not fits(z[k], texts.get(k) or "")]


def anh_popup(pcfg):
    """Ảnh popup (RGBA), đã co kéo theo chữ nếu là popup co kéo được, có cả biểu tượng nằm giữa thẻ."""
    with Image.open(pcfg["file"]) as im:
        im = co_keo(im.convert("RGBA"), pcfg)
    for o in ("ic", "lo"):                                          # [file, x, y khi thẻ chưa co kéo]. ic: đặt lên thẻ; lo: lỗ xỏ dây của nhãn giá, thay hẳn chỗ đó để nhìn xuyên xuống video
        if pcfg.get(o):
            f, x, y = pcfg[o]
            with Image.open(os.path.join(os.path.dirname(pcfg["file"]), f)) as q:
                q, cho = q.convert("RGBA"), (round(x), round(y + (im.height - pcfg["co"][1]) / 2))
            if o == "ic":
                im.alpha_composite(q, cho)
            else:
                im.paste(q, cho, _hinh_tron(q.width))
    return im


@functools.lru_cache(4)
def _hinh_tron(n):
    m = Image.new("L", (n * 8, n * 8))
    ImageDraw.Draw(m).ellipse((0, 0, n * 8 - 1, n * 8 - 1), fill=255)
    return m.resize((n, n), Image.LANCZOS)


def _keo_doc(im, doan, cao):
    """Kéo ảnh cho cao đúng cao, chỉ các đoạn [(từ hàng, tới hàng)] đổi, chia đều phần thêm bớt."""
    if cao == im.height:
        return im
    cu, moi = sum(b - a for a, b in doan), cao - im.height + sum(b - a for a, b in doan)
    ra, y, truoc = Image.new("RGBA", (im.width, cao)), 0, 0
    for n, (a, b) in enumerate(doan):
        giu = im.crop((0, truoc, im.width, a))
        ra.paste(giu, (0, y))
        y += giu.height
        h = max(1, moi - sum(round(moi * (q - p) / cu) for p, q in doan[:n]) if n == len(doan) - 1 else round(moi * (b - a) / cu))
        ra.paste(im.crop((0, a, im.width, b)).resize((im.width, h), Image.BILINEAR), (0, y))
        y, truoc = y + h, b
    ra.paste(im.crop((0, truoc, im.width, im.height)), (0, y))
    return ra


def co_keo(im, pcfg):
    if pcfg.get("ngang") and pcfg.get("rong"):
        im = _keo_doc(im.transpose(Image.TRANSPOSE), pcfg["ngang"], pcfg["rong"]).transpose(Image.TRANSPOSE)
    if pcfg.get("gian") and pcfg.get("cao"):
        im = _keo_doc(im, pcfg["gian"], pcfg["cao"])
    return im


def co_popup(pcfg):
    """(rộng, cao) của ảnh popup sau khi co kéo."""
    with Image.open(pcfg["file"]) as im:
        return (pcfg.get("ngang") and pcfg.get("rong")) or im.width, (pcfg.get("gian") and pcfg.get("cao")) or im.height


def khung_chu(pcfg, texts, vw, vh, cfg):
    """[(loại, (x, y, rộng, cao))]: chỗ chữ thật sự chiếm trên video, không phải cả khung."""
    x, y, nw, _ = popup_rect(pcfg, vw, vh, cfg)
    k, ra = nw / co_popup(pcfg)[0], []
    for kd in KINDS:
        z, t = pcfg["zones"][kd], (texts.get(kd) or "").strip()
        if z["enabled"] and t:
            font, ds, lh, _ = layout(z, t)
            ds = chia_dong(font, t.upper() if z.get("uppercase") else t, z["box"][2], len(ds)) or ds
            rong, cao = max(rong_dong(z, font, d) for d in ds), lh * len(ds)
            bx, by, bw, bh = z["box"]
            ra.append((kd, (x + (bx + (0 if z.get("can") == "trai" else bw - rong) / 2) * k, y + (by + (bh - cao) / 2) * k, rong * k, cao * k)))
    return ra


# ------------------------------------------------------------------ ghép lớp
def compose_popup(pcfg, texts, vw, vh, cfg):
    """Ảnh RGBA đúng kích thước video. Logo và khung chữ được phép nằm NGOÀI ảnh popup (không bị cắt)."""
    img = anh_popup(pcfg)
    pw, ph = img.size
    x, y, nw, nh = khung_popup(pcfg, img.size, vw, vh, cfg)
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
    if pcfg.get("ke") and pcfg.get("ke_y"):
        zx, _, zw, _ = pcfg["zones"]["title"]["box"]
        ve_ke(d, pcfg["ke"], zx - x0, zw, pcfg["ke_y"] - y0)
    for z, t in zones:
        zx, zy, zw, zh = z["box"]
        draw_zone(d, dict(z, box=[zx - x0, zy - y0, zw, zh]), t)
    out = (max(1, round(size[0] * k)), max(1, round(size[1] * k)))
    if out != size:
        big = big.resize(out, Image.LANCZOS)
    canvas = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    canvas.paste(big, (x + round(x0 * k), y + round(y0 * k)))
    return canvas


def rong_the(vw, vh):
    """Bề rộng khung hình mà thẻ có sẵn dựa vào để lấy cỡ. Video dọc, vuông: cả bề ngang. Video nằm ngang: ít hơn, vì khung thấp thì thẻ to sẽ che mất nhiều hình."""
    return min(vw, 1.25 * vh)


def khung_popup(pcfg, size, vw, vh, cfg):
    """(x, y, rộng, cao) của popup có ảnh cỡ size trên video, theo pixel video."""
    pw, ph = size
    nw = vw * cfg["popup_scale"] / 100
    if pcfg.get("thuc"):                                  # popup có sẵn: đúng cỡ thiết kế, kéo to mấy cũng không cho cao quá
        nw = min(rong_the(vw, vh) * cfg["popup_scale"] / 100 * pw / STD_POPUP_W, 0.45 * vh * pw / ph)
    nw = max(1, round(nw))
    nh = max(1, round(ph * nw / pw))
    m = round(cfg["popup_margin"] * vw / STD_POPUP_W)
    pos = cfg["popup_pos"]
    if pos == "Tự do":                                    # kéo thả trên ảnh xem trước
        return round(vw * cfg["popup_fx"] - nw / 2), round(vh * cfg["popup_fy"]), nw, nh
    if pos == TU_CAN:                                     # chưa xem hình của video: đặt ở đáy vùng an toàn, popup rộng hết khung thì sát đáy
        x0, _, x1, y1 = vung_an_toan(vw, vh)[0]
        return (round((x0 + x1 - nw) / 2), y1 - nh, nw, nh) if nw <= (x1 - x0) * 1.12 else ((vw - nw) // 2, vh - nh, nw, nh)
    y = vh - nh - m if pos == "Sát đáy" else ((vh - nh) // 2 if pos == "Giữa khung" else m)
    return (vw - nw) // 2, y, nw, nh


def co_tu_rong(pcfg, rong, vw, vh):
    """Cỡ % (popup_scale) để popup rộng đúng rong pixel trên video, ngược lại với khung_popup."""
    return max(5, round(rong / rong_the(vw, vh) * 100 * STD_POPUP_W / co_popup(pcfg)[0] if pcfg.get("thuc") else rong / vw * 100))


def popup_rect(pcfg, vw, vh, cfg):
    """(x, y, w, h) của popup trên video, theo pixel video."""
    return khung_popup(pcfg, co_popup(pcfg), vw, vh, cfg)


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


def cfg_cua(cfg, s):
    """Cài đặt dùng cho phần s: nhãn hiện suốt video có chỗ đặt riêng, không chung chỗ với các popup kia."""
    return dict(cfg, **{f"popup_{k}": cfg[f"all_{k}"] for k in ("pos", "margin", "scale", "fx", "fy")}) if s == "all" else cfg


def seg_window(cfg, seg, dur):
    """(bắt đầu, kết thúc) của một phần theo đúng số giây trong Cài đặt, chưa tính chuyện đụng phần khác."""
    if seg == "all":
        return 0.0, round(dur, 3)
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


NGAN, NGHI = 1.2, 0.25                                              # popup hiện ít nhất chừng này giây mới kịp đọc; hai popup cách nhau chừng này


def cac_doan(cfg, segs, dur, hook=0.0):
    """{phần: (bắt đầu, kết thúc)} của một video dài dur giây, sao cho không hai popup nào hiện chồng lên nhau. hook: giây mà câu mở đầu trên hình tắt đi.
    Video ngắn quá thì rút bớt thời gian, vẫn không đủ chỗ thì bỏ phần giữa, rồi tới phần cuối."""
    ra = {s: seg_window(cfg, s, dur) for s in SEGS if s in segs}
    if hook and "start" in ra:                                      # câu mở đầu tắt rồi popup đầu mới lên
        a, b = ra["start"]
        if a < hook:
            ra["start"] = round(hook, 3), round(min(dur, hook + b - a), 3)
            if dur - hook < min(NGAN, b - a):                       # câu mở đầu chiếm gần hết video: popup chỉ kịp loé lên thì thôi
                del ra["start"]
    if "start" in ra and "end" in ra and ra["start"][1] > ra["end"][0] - NGHI:
        (a, b), (c, d) = ra["start"], ra["end"]
        con = d - a - NGHI
        if con < 2 * NGAN:
            del ra["end"]
        else:
            k = con / (b - a + d - c)
            m = a + max(NGAN, min(con - NGAN, (b - a) * k))
            ra["start"], ra["end"] = (a, round(m, 3)), (round(m + NGHI, 3), d)
    elif hook and "end" in ra and "start" not in ra and hook > ra["end"][0] - NGHI:
        c, d = hook + NGHI, ra["end"][1]
        ra["end"] = (round(c, 3), d)
        if d - c < NGAN:
            del ra["end"]
    if "mid" in ra:
        a, b = ra["mid"]
        truoc = max([hook + NGHI if hook else 0.0] + [v[1] + NGHI for s, v in ra.items() if s == "start" and v[0] < b])
        sau = min([dur] + [ra[s][0] - NGHI for s in ("start", "end") if s in ra and ra[s][0] >= truoc - 0.01])               # các mốc đã làm tròn nên có thể lệch 0,001 giây
        if a < truoc or b > sau:
            dai = min(b - a, sau - truoc)
            if dai < min(NGAN, b - a):
                del ra["mid"]
            else:
                a = min(max(a, truoc), sau - dai)
                ra["mid"] = round(a, 3), round(a + dai, 3)
    return ra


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
    """Card đồ hoạ có mã hoá được video không: thử thật một đoạn rất ngắn. Máy không có (hoặc Mac không mở được bộ mã hoá) thì app tự xuất bằng CPU."""
    with _gpu_lock:
        if _gpu[0] is None or not _gpu[0] and time.time() - _gpu[1] > 300:      # hỏng có thể chỉ là tạm thời, 5 phút sau thử lại
            try:
                _gpu[0] = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=720x1280:r=30:d=0.1", "-c:v", "h264_videotoolbox" if IS_MAC else "h264_nvenc",
                                          "-pix_fmt", "yuv420p", "-f", "null", "-"],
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


def frame_time(cfg, seg, dur, doan=None):
    """Giây dùng làm hình xem trước của một phần. doan: lịch của video đó (cac_doan). Nhãn suốt video thì xem ở lúc không có popup nào khác."""
    doan = doan or {}
    if seg == "all":
        ban = sorted(v for k, v in doan.items() if k != "all")
        t = 0.0
        for a, b in ban:
            if a - t > 0.6:
                break
            t = max(t, b)
        a = next((v[0] for v in ban if v[0] >= t), dur)
        return round(min(dur * 0.98, (t + a) / 2), 2)
    s, e = doan.get(seg) or seg_window(cfg, seg, dur)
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
    """layers: [(png, start, end)], ảnh to bằng khung hình; hoặc [(png, start, end, x, y, vx, vy, (giây hiện dần, giây tắt dần))] cho ảnh nhỏ trôi vx, vy px mỗi giây.
    logo_png: ảnh phủ cả video hoặc None.  stop(): trả True thì ngắt ngay.
    voices: [(wav, bắt đầu, số giây)], nhac: file nhạc nền; tiếng gốc giữ hay tắt theo cfg (giu_goc). Không có cả hai thì chép nguyên tiếng gốc.
    cat: cắt video còn đúng dur giây.  khung: (rộng, cao) của video, có thì phóng to / thu nhỏ hình theo cfg.
    nhanh: tốc độ video; dur và mọi mốc giây đều tính theo video SAU khi đổi tốc độ.
    Ghi ra file tạm, xong hẳn mới đổi tên -> không bao giờ để lại file .mp4 dở dang."""
    made, cmd = [], ["ffmpeg", "-y", "-v", "error", "-i", video]
    tua = [f"[0:v:0]setpts=PTS/{nhanh:g},fps={_fps(video)}:start_time=0[tv]"] if nhanh != 1 else []      # fps: giữ số khung mỗi giây như video gốc
    zoom = P.loc(cfg, *khung, "tv" if tua else "0:v:0", "zv") if khung else []
    parts, cur, n = [*tua, *zoom], "zv" if zoom else "tv" if tua else "0:v", 0                                            # n: số ảnh đã đưa vào sau video
    for png, s, e, *nho in layers:                                          # ảnh chỉ đọc 1 lần rồi lặp trong bộ nhớ
        cut = (png, *nho[:2]) if nho else _trim_png(png, made)
        if not cut or e <= s:
            continue
        n += 1
        d = e - s
        vao, ra = (min(f, d / 2) for f in (nho[4] if nho else (fade, fade)))
        x, y = (f"'{c}{v:+g}*(t-{s})'" if v else c for c, v in zip(cut[1:], nho[2:4] or (0, 0)))
        mo = (f"fade=t=in:st=0:d={vao:.3f}:alpha=1," if vao > 0.001 else "") + (f"fade=t=out:st={d - ra:.3f}:d={ra:.3f}:alpha=1," if ra > 0.001 else "")     # d=0 ffmpeg hiểu là 25 khung hình
        cmd += ["-framerate", "30", "-i", cut[0]]
        parts.append(f"[{n}:v]format=yuva420p,loop=loop=-1:size=1:start=0,trim=duration={d:.3f},"
                     f"{mo}setpts=PTS+{s}/TB[l{n}]")
        parts.append(f"[{cur}][l{n}]overlay={x}:{y}:eof_action=pass:enable='between(t,{s},{e})'[o{n}]")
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
