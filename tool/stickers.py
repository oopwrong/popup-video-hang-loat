"""Biểu tượng nhỏ: vài cái trôi chậm quanh viền video, thỉnh thoảng một cái hiện ở giữa. Mờ nhẹ, thưa, né popup, nhãn giá và logo để không rối mắt người xem."""
import functools, hashlib, os, random
from collections import namedtuple
from PIL import Image

EXT = (".png", ".webp")
KHO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bieu_tuong")
CUA_TOI = "Ảnh của tôi"
BO = {"Lấp lánh": "lap_lanh", "Hoa lá": "hoa_la", "Nơ và tim": "no_tim", "Thời trang": "thoi_trang", "Tết": "tet"}
DAY = {"Thưa": (3, 8.0), "Vừa": (4, 5.0), "Nhiều": (6, 3.6)}         # (mấy cái quanh viền cùng một lúc, cứ mấy giây có một cái ở giữa video)
SONG, SONG_GIUA, MO = 3.6, 2.8, 0.7                                 # mỗi cái hiện mấy giây, trong đó hiện dần và tắt dần mấy giây
TOI_DA = 48                                                         # số biểu tượng nhiều nhất trong 1 video: video dài thì mỗi cái ở lâu hơn
TO_NHAT = 14                                                        # % cạnh ngắn
BAN = 1                                                             # đổi cách xếp hoặc đổi hình trong bộ có sẵn thì tăng số này, video cũ sẽ báo cần xuất lại
Hinh = namedtuple("Hinh", "im a b x y vx vy")                       # ảnh, giây bắt đầu, giây tắt, chỗ lúc bắt đầu, tốc độ trôi (px mỗi giây)


def files(cfg):
    d = cfg["stk_dir"] if cfg["stk_bo"] == CUA_TOI else os.path.join(KHO, BO.get(cfg["stk_bo"], "lap_lanh"))
    try:
        return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(EXT)) if d else []
    except OSError:
        return []


def _hit(a, b):
    """Diện tích 2 khung (x, y, rộng, cao) đè lên nhau."""
    return max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))


@functools.lru_cache(maxsize=256)
def _doc(path, side, goc, dam, sua):
    """Ảnh đã co cỡ, xoay, làm mờ; nhớ lại để khung xem trước khỏi đọc file mỗi lần vẽ. sua: giờ sửa file, file đổi thì đọc lại."""
    with Image.open(path) as im:
        im = im.convert("RGBA")
    k = side / max(im.size)
    im = im.resize((max(1, round(im.width * k * 2)), max(1, round(im.height * k * 2))), Image.LANCZOS).rotate(goc, Image.BICUBIC, expand=True)
    im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda v: int(v * dam / 100)))
    return im


def _load(path, side, goc, dam):
    try:
        return _doc(path, side, goc, dam, os.stat(path).st_mtime_ns)
    except Exception as e:
        raise ValueError(f"không mở được biểu tượng {os.path.basename(path)}") from e


def do_mo(h, t):
    """Lúc giây t thì biểu tượng h hiện rõ bao nhiêu phần (0 → 1), giống hệt lúc xuất."""
    f = min(MO, (h.b - h.a) / 2)
    return max(0.0, min(1.0, (t - h.a) / f, (h.b - t) / f)) if h.b > h.a else 0.0


def plan(key, cfg, vw, vh, dur, busy=()):
    """Danh sách Hinh của một video. Cùng video, cùng cài đặt thì luôn ra cùng kết quả nên khung xem trước giống hệt video xuất.
    busy: [(khung, bắt đầu, kết thúc)] là chỗ popup, nhãn giá, logo cần né."""
    fs = files(cfg)
    if not cfg["stk_on"] or not fs or dur < 0.4:
        return []
    rnd, bo = random.Random(f"{key}|{int(cfg['stk_seed'])}"), []

    def rut():                                                      # dùng hết các hình rồi mới lặp lại
        if not bo:
            bo.extend(rnd.sample(fs, len(fs)))
        return bo.pop()
    n, cach = DAY.get(cfg["stk_day"], DAY["Vừa"])
    ngan = min(vw, vh)
    side, dam = max(8, ngan * max(1, min(TO_NHAT, cfg["stk_pct"])) / 100), max(0, min(100, cfg["stk_opacity"]))
    song, cach = max(SONG, n * dur / (TOI_DA * 0.8)), max(cach, dur / (TOI_DA * 0.2))
    ra = []

    def them(f, co, goc, d, a, b, x, y, vx, vy, thu):
        """Đặt một biểu tượng có tâm ở (x, y) lúc a. thu: các chỗ khác để thử khi vướng popup. Chỗ nào cũng vướng thì thôi, không đặt."""
        im, a, b = _load(f, round(co), round(goc / 3) * 3, round(d)), round(a, 2), round(min(dur, b), 2)
        if b - a < 0.8 and dur >= 0.8:                              # chớp một cái rồi tắt thì chỉ rối mắt
            return
        ban = [r for r, s, e in busy if s < b and a < e]
        for x, y, vx, vy in [(x, y, vx, vy), *thu]:
            x0, y0, dx, dy = x - im.width / 2, y - im.height / 2, vx * (b - a), vy * (b - a)
            x0, y0 = min(max(x0, -min(0, dx)), vw - im.width - max(0, dx)), min(max(y0, -min(0, dy)), vh - im.height - max(0, dy))
            quet = (x0 + min(0, dx), y0 + min(0, dy), im.width + abs(dx), im.height + abs(dy))
            if not any(_hit(quet, r) for r in ban):
                ra.append(Hinh(im, a, b, max(0, round(x0)), max(0, round(y0)), round(vx, 1), round(vy, 1)))
                return

    # quanh viền: đi vòng cùng một chiều, hai cái liền nhau cách nhau 0,618 vòng nên lúc nào cũng rải đều
    m = 0.02 * ngan + side * 0.6
    W, H, chieu, dau = vw - 2 * m, vh - 2 * m, rnd.choice((1, -1)), rnd.random()
    canh = ((W, lambda s: (m + s, m), (1, 0)), (H, lambda s: (vw - m, m + s), (0, 1)), (W, lambda s: (vw - m - s, vh - m), (-1, 0)), (H, lambda s: (m, vh - m - s), (0, -1)))

    def tren_vien(p, chay):
        """Điểm bắt đầu và tốc độ để trôi hết quãng chay mà không vượt góc khung hình. p: phần vòng, 0 → 1."""
        s = p % 1 * 2 * (W + H)
        for dai, cho, (hx, hy) in canh:
            if s <= dai:
                s = min(max(s, 0 if chieu > 0 else chay), dai - (chay if chieu > 0 else 0))
                return *cho(s), hx * chieu * chay / song, hy * chieu * chay / song
            s -= dai
        return *canh[0][1](0), chieu * chay / song, 0
    i, buoc = 0, song / n
    while i * buoc < dur - 0.8:
        a, co = i * buoc + (rnd.uniform(0, 0.35) * buoc if i else 0.15), side * rnd.uniform(0.78, 1.12)
        p, chay = dau + i * 0.618 + rnd.uniform(-0.03, 0.03), min(0.045 * ngan * song, 0.25 * W)
        them(rut(), co, rnd.uniform(-16, 16), dam * rnd.uniform(0.85, 1), a, a + song, *tren_vien(p, chay), [tren_vien(p + d * chieu, chay) for q in range(1, 7) for d in (0.05 * q, -0.05 * q)])
        i += 1
    # giữa video: mỗi lúc nhiều nhất một cái, nhỏ hơn và mờ hơn
    t = rnd.uniform(1.0, 2.2) if cfg["stk_giua"] else dur
    while t < dur - 1.2:
        cho = [(vw * rnd.uniform(0.17, 0.75), vh * rnd.uniform(0.22, 0.70), 0, -0.010 * vh) for _ in range(12)]
        them(rut(), side * rnd.uniform(0.72, 0.92), rnd.uniform(-12, 12), dam * 0.85, t, t + SONG_GIUA, *cho[0], cho[1:])
        t += max(SONG_GIUA + 0.4, cach * rnd.uniform(0.75, 1.25))
    return sorted(ra, key=lambda h: h.a)


# hình trong các bộ «Bieu_tuong_…» đi kèm bản cũ (vân tay nội dung file): nay đã có bộ vẽ lại đẹp hơn
BO_CU = frozenset((
    "0bf55ca4a4", "1312bb6977", "191cfc5308", "27af2c85d5", "2d90f85b7b", "37153fb067", "4c688d7544", "4d8e888e33", "50e32281e1", "563ff29fcf",
    "596d1680dd", "5d7434de6e", "733abb5f67", "79ad84ca46", "88701e6e96", "8871a347e5", "95e229709c", "a372d29c44", "a686d1ae3d", "b15772b80e",
    "b4d4861abe", "b81c63b4e1", "bb455e4951", "bfaa1f1229", "c2aea0b94f", "c667307012", "c8161ddd04", "ccdd1ea05d", "d31d3eb485", "d50c122315",
    "e0683e258d", "e66400bd57", "ea6735c1aa", "eae1adf028", "f1c757a1ce", "f2bcfbf60f", "f41e02e8a7", "f7a8d2d8fa", "fab880628c", "fd8544a186",
    "ff05e92157"))


def _la_bo_cu(d):
    fs = files({"stk_bo": CUA_TOI, "stk_dir": d})
    try:
        return bool(fs) and all(hashlib.sha1(open(f, "rb").read()).hexdigest()[:10] in BO_CU for f in fs)
    except OSError:
        return False


def nang_cap(cu):
    """Cài đặt biểu tượng của dự án làm từ bản cũ → kiểu mới: quanh viền, nhỏ, mờ. Ai dùng ảnh riêng thì vẫn giữ ảnh đó."""
    if "stk_bo" in cu or "stk_on" not in cu:
        return {}
    d = cu.get("stk_dir") or ""
    return {"stk_bo": CUA_TOI if d and not _la_bo_cu(d) else "Lấp lánh", "stk_pct": 9, "stk_opacity": 65}
