"""Câu hook: câu mở đầu của lời đọc, thứ quyết định người xem ở lại hay lướt đi. Soi câu đó đã ngắn và trúng chưa, tìm giây đọc xong,
vẽ thành chữ nổi trên hình trong lúc đọc. Đọc xong thì chữ tắt, popup đầu video mới lên."""
import functools, os, re, unicodedata, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import engine as E
import voice as V

BAN = 1                                                             # đổi cách vẽ, cách tính giờ thì tăng số này, video cũ sẽ báo cần xuất lại
IT, NHIEU, DAI = 4, 12, 60                                          # câu hook nên có từ mấy chữ tới mấy chữ, dài nhất mấy ký tự
HIEN_CHU, HIEN_DAI = 17, 68                                         # dài hơn chừng này thì không gọn trong 3 dòng, người xem không kịp đọc: chỉ hiện vế đầu
GIAY = 3.0                                                          # nên nói xong trong chừng này giây đầu
VAO, RA = 0.15, 0.25                                                # chữ hiện dần, tắt dần mấy giây

_HET = re.compile(r"[.!?…]+[\"”’»)*]*(?=\s|$)|\n")


def khoang(t):
    """(đầu, cuối) của câu hook trong t. Tiếng gọi ngắn ngủn như «Khoan đã!» thì tính luôn câu kế."""
    i = len(t) - len(t.lstrip())
    for m in _HET.finditer(t, i):
        j = m.start() if m.group() == "\n" else m.end()
        if len(t[i:j].split()) >= IT:
            return i, j
    return i, max(i, len(t.rstrip()))


def cau_dau(t):
    t = unicodedata.normalize("NFC", t or "").replace("*", "")
    i, j = khoang(t)
    return " ".join(t[i:j].split())


def chu_hien(t):
    """Chữ hiện trên hình. Câu hook dài quá thì lấy vế đầu, không có vế nào gọn thì thôi không hiện."""
    c = cau_dau(t)
    if len(c.split()) > HIEN_CHU or len(c) > HIEN_DAI:
        gom = ""
        for v in re.split(r"(?<=[,;:])\s+", c):
            thu = f"{gom} {v}".strip()
            if len(thu.split()) > HIEN_CHU or len(thu) > HIEN_DAI:
                break
            gom = thu
        c = gom if len(gom.split()) >= IT else ""
    return c.rstrip(" .,;:")


# ------------------------------------------------------------------ soi câu hook
_CHAO = re.compile(r"^\W*(?:(?:xin )?chào|hello|hế lô|hi (?:cả nhà|mọi người|các|mng)|a ?lô|hôm nay (?:mình|em|shop|chị|anh|tui|tôi|tụi|bên|chúng)|"
                   r"(?:mình|em|shop|bên em) (?:xin )?(?:giới thiệu|gửi (?:đến|tới)|mang (?:đến|tới))|giới thiệu|đây là|sản phẩm này|chiếc này)(?!\w)", re.I)


_MO = re.compile(r"(?<!\w)(?:(?:giấu|có|thêm|được|biết)(?: thêm)? một (?:thứ|điều)(?! (?:gì|là|như))|(?:nghe|nói|mách|hỏi) nhỏ (?:này|nè|nha)|dừng lại (?:chút|một|đã|xem)|xem (?:hết|tới cuối|đến cuối)(?: \w+)? (?:sẽ|là|mới) \w+|(?:rồi|là|sẽ) hiểu)(?!\w)", re.I)
_LUNG = re.compile(r"^khi (?!nào)[^,?]*[^,?\w]$", re.I)                                    # «Khi sắp ra đường mà chưa biết phối gì.» đứng một mình không thành câu
_NHIN = re.compile(r"^(?:soi|lại gần|nhìn|xem|ngó)(?: \w+)? (?:gần|sát|kỹ|xem|vào|vô)(?!\w).{0,40}$", re.I)       # chỉ bảo nhìn, không nói có gì hay
_LIET_KE = re.compile(r"(?<!\w)(?:điểm (?:một|hai|1|2)|thứ nhất|thứ hai(?= là|,|:)|(?:^|[.!?]\s*)(?:một|hai)(?= là|,))(?!\w)", re.I)
_SIZE = re.compile(r"(?<!\w)(?:size )?(?:x*s|m|l|x+l)(?:\s*,?\s*(?:x*s|m|l|\d?x+l)(?!\w)){2,}", re.I)


vi_du = set()                                                       # câu ví dụ trong lời dặn AI, tu_dong.py nạp vào


def kho(t):
    """Lời AI viết nghe úp mở rỗng hoặc như đọc bảng thông số, rỗng là đạt. Chỉ dùng cho bài AI viết."""
    if m := _MO.search(cau_dau(t)):
        return f"câu mở đầu úp mở «{m.group().strip()}» mà không nói món gì, lạ ở đâu. Thay bằng một hình ảnh cụ thể"
    c = cau_dau(t)
    if _LUNG.search(c):
        return f"câu mở đầu «{c}» bỏ lửng, đứng một mình không trọn nghĩa. Viết thành câu hỏi hoặc một câu đủ ý"
    if _NHIN.search(c) and not re.search(r"(?<!\w)(?:mới|là|thì|có) ", c.lower()):
        return f"câu mở đầu «{c}» chỉ bảo người ta nhìn. Nói luôn chi tiết đó hay ở chỗ nào"
    if goc(c) in vi_du:
        return f"câu mở đầu «{c}» chép lại ví dụ trong lời dặn. Viết câu khác từ chính món hàng này"
    if m := _LIET_KE.search(t) or _SIZE.search(t):
        return f"có «{m.group().strip(' .!?')}» nghe như đọc bảng thông số. Chọn hai điều đáng mua, nói thành câu chuyện, bỏ phần liệt kê"
    return ""


def goc(c):
    """Bỏ hoa thường, dấu câu để so hai câu có trùng nhau không."""
    return re.sub(r"\W+", " ", c.lower()).strip()


def xau(t, da_dung=()):
    """Câu hook chưa đạt ở chỗ nào, rỗng là đạt. da_dung: câu hook của các video khác trong bảng."""
    c = cau_dau(t)
    n = len(c.split())
    if not n:
        return ""
    if m := _CHAO.match(c):
        return f"mở đầu bằng «{m.group().strip()}» thì người xem lướt mất. Vào thẳng một câu hỏi, con số hoặc điểm lạ mắt của sản phẩm"
    if n > NHIEU or len(c) > DAI:
        return f"câu mở đầu dài {n} chữ. Rút còn {IT + 1} đến {NHIEU} chữ, một ý duy nhất, để nói xong trong {GIAY:g} giây đầu"
    if goc(c) in {goc(cau_dau(x)) for x in da_dung}:
        return "câu mở đầu trùng với video khác. Đổi sang kiểu mở đầu khác hẳn"
    return ""


# ------------------------------------------------------------------ giây đọc xong
def _nang(t):
    """Đọc t mất bao lâu, so với các đoạn khác của cùng một giọng: số đọc dài hơn khi viết, dấu câu là chỗ nghỉ."""
    return len(t) + 6 * sum(c.isdigit() for c in t) + 3 * len(re.findall(r"[,;:](?=\s|$)", t)) + 7 * len(re.findall(r"[.!?…]+(?=\s|$)", t))


@functools.lru_cache(maxsize=512)
def _lang(wav, sua):
    """Các khoảng lặng trong file giọng: ((bắt đầu, kết thúc), …) và số giây của file. sua: giờ sửa file."""
    with wave.open(wav, "rb") as w:
        sr, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    b = sr // 100
    e = np.sqrt((x[:len(x) // b * b].reshape(-1, b) ** 2).mean(1))
    im = e < np.percentile(e, 90) * 0.06
    doi = np.flatnonzero(np.diff(np.concatenate([[0], im.astype(np.int8), [0]])))
    return tuple((int(a) / 100, int(c) / 100) for a, c in zip(doi[::2], doi[1::2]) if c - a >= 8), len(x) / sr


def het(text, doan, cfg):
    """Giây đọc xong đoạn đầu doan của text, tính từ lúc bắt đầu đọc. Đã có file giọng thì dò đúng chỗ nghỉ sau câu, chưa có thì ước tính."""
    ti = min(1.0, _nang(doan) / max(1, _nang(text)))
    try:
        f = V._cache_file(text, cfg)[0]
        lang, dai = _lang(f, os.stat(f).st_mtime_ns)
    except (OSError, EOFError, wave.Error, ValueError):
        return V.estimate(text, cfg) * ti
    if ti > 0.97:
        return dai
    moc = dai * ti
    gan = [(abs(a - moc) - 1.2 * min(b - a, 0.6), a) for a, b in lang if a > 0.3 and abs(a - moc) < 0.35 * moc + 0.5]
    return min(gan)[1] if gan else moc


def lich(voice, cfg, dur):
    """(chữ hiện trên hình, giây hiện, giây tắt) của một video dài dur giây, None nếu video này không hiện câu hook. voice: câu đưa cho giọng đọc (voice.text_of)."""
    chu = chu_hien(voice) if cfg["hook_on"] and cfg["voice_on"] and voice else ""
    if not chu:
        return None
    vao = max(0.0, float(cfg["voice_at"]))
    a, b = 0.0 if vao < 0.5 else round(vao - 0.1, 2), min(vao + het(voice, chu, cfg) + 0.15, dur)
    return (chu, a, round(max(b, min(a + 1.2, dur)), 2)) if dur - a >= 1 else None


# ------------------------------------------------------------------ vẽ
# kiểu popup của video → (nền, độ đục của nền, màu chữ, màu số giá), để câu hook và popup trong một video cùng một tông
MAU = {"01": ((251, 244, 234), 245, (63, 50, 42), (180, 83, 47)), "02": ((30, 34, 40), 222, (255, 255, 255), (245, 217, 164)),
       "03": ((252, 252, 253), 242, (35, 39, 46), (190, 92, 62)), "04": ((232, 239, 226), 245, (47, 66, 48), (143, 76, 34)),
       "05": ((249, 236, 231), 245, (94, 52, 50), (176, 62, 46)), "06": ((38, 53, 72), 242, (250, 244, 230), (242, 210, 150)),
       "07": ((252, 249, 243), 247, (61, 56, 50), (158, 88, 18)), "08": ((240, 232, 241), 245, (62, 53, 86), (124, 90, 160)),
       "09": ((104, 45, 51), 242, (252, 243, 227), (245, 213, 150)), "10": ((253, 243, 238), 245, (107, 58, 58), (184, 66, 58)),
       "11": ((62, 47, 38), 218, (255, 255, 255), (255, 221, 163))}
FONT, TO, NHO = "seguibl.ttf", 66, 44                               # cỡ chữ trên khung rộng 1080
RONG = 700


@functools.lru_cache(maxsize=256)
def ve(chu, kieu, vw, vh):
    """Ảnh câu hook vừa khít chữ, mỗi dòng một dải nền bo góc."""
    k = min(vw, vh) / 1080
    nen, duc, mau, nhan = MAU.get(kieu, MAU["03"])
    lx, ly, ho = 0.42, 0.20, 0.13                                   # lề ngang, lề dọc, khe giữa hai dòng, tính theo cỡ chữ
    for co in range(TO, NHO - 1, -2):
        f, w = E.load_font(FONT, round(co * k)), (RONG - 2 * lx * co) * k
        n = len(E.wrap(f, chu, w))
        if n <= (2 if co > 56 else 3) and all(E.do_dai(f, d) <= w for d in E.wrap(f, chu, w)):
            break
    dong = (E.chia_dong(f, chu, w, n) if n > 1 else None) or E.wrap(f, chu, w)
    c = f.size
    (_, tren, _, duoi), bong = f.getbbox("ĂgỘ", anchor="ls"), round(26 * k)
    cao, rong = duoi - tren + 2 * ly * c, max(E.do_dai(f, d) for d in dong) + 2 * lx * c
    W, H = round(rong) + 2 * bong, round(len(dong) * cao + (len(dong) - 1) * ho * c) + 2 * bong
    m = Image.new("L", (W * 3, H * 3), 0)
    ve3, o = ImageDraw.Draw(m), []
    for i, d in enumerate(dong):
        r, y = E.do_dai(f, d) + 2 * lx * c, bong + i * (cao + ho * c)
        x = (W - r) / 2
        ve3.rounded_rectangle([x * 3, y * 3, (x + r) * 3, (y + cao) * 3], 0.30 * c * 3, fill=255)
        o.append((x + lx * c, y + ly * c - tren, d))
    m = m.resize((W, H), Image.LANCZOS)
    im = Image.new("RGBA", (W, H), (20, 16, 18, 0))
    mo = Image.new("L", (W, H), 0)
    mo.paste(m, (0, round(5 * k)))
    im.putalpha(mo.filter(ImageFilter.GaussianBlur(9 * k)).point(lambda v: int(v * 0.30)))
    lop = Image.new("RGBA", (W, H), nen + (0,))
    lop.putalpha(m.point(lambda v: int(v * duc / 255)))
    im.alpha_composite(lop)
    dr = ImageDraw.Draw(im)
    for x, y, d in o:
        moc = sorted({0, len(d), *(v for g in E.GIA.finditer(d) for v in g.span())})
        gia = {g.span() for g in E.GIA.finditer(d)}
        for a, b in zip(moc, moc[1:]):
            dr.text((x + E.do_dai(f, d[:a]), y), d[a:b], font=f, fill=(nhan if (a, b) in gia else mau) + (255,), anchor="ls")
    return im, bong
