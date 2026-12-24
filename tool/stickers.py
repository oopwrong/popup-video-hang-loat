"""Biểu tượng nhỏ (sticker, mũi tên, trái tim…) hiện rồi biến mất ở chỗ và lúc ngẫu nhiên."""
import functools, os, random
from PIL import Image

EXT = (".png", ".webp")
TOI_DA = 60                              # số biểu tượng nhiều nhất trong 1 video
EDGE = 0.04                              # chừa mép video


def files(cfg):
    d = cfg["stk_dir"]
    try:
        return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(EXT)) if d else []
    except OSError:
        return []


def _hit(a, b):
    """Diện tích 2 khung (x, y, rộng, cao) đè lên nhau."""
    return max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))


def _spot(rnd, room, edge):
    """Vị trí ngẫu nhiên cách mép ít nhất edge; biểu tượng quá to thì đặt giữa."""
    return rnd.randint(edge, room - edge) if room > 2 * edge else room // 2


@functools.lru_cache(maxsize=32)
def _doc(path, side, sua):
    """Ảnh đã co cỡ, nhớ lại để khung xem trước khỏi đọc file mỗi lần vẽ. sua: giờ sửa file, file đổi thì đọc lại."""
    with Image.open(path) as im:
        im = im.convert("RGBA")
    k = side / max(im.size)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def _load(path, side):
    try:
        return _doc(path, side, os.stat(path).st_mtime_ns).copy()  # copy: độ đậm được chỉnh thẳng vào ảnh
    except Exception as e:
        raise ValueError(f"không mở được biểu tượng {os.path.basename(path)}") from e


def plan(key, cfg, vw, vh, dur, busy=()):
    """Danh sách (ảnh đã co cỡ, bắt đầu, kết thúc, x, y). Cùng video + cùng cài đặt thì luôn ra cùng kết quả,
    nên ảnh xem trước giống hệt video xuất. busy: [(khung, bắt đầu, kết thúc)] là chỗ popup / logo cần né."""
    fs, n = files(cfg), max(0, min(TOI_DA, int(cfg["stk_count"])))
    d = min(dur, max(0.2, float(cfg["stk_dur"])))
    if cfg["stk_lien"] and dur > 0:                                # nối đuôi nhau: đủ số cái để phủ kín từ đầu tới cuối
        n = max(1, min(TOI_DA, round(dur / d)))
        d = dur / n
    if not cfg["stk_on"] or not fs or not n or dur <= 0:
        return []
    rnd = random.Random(f"{key}|{int(cfg['stk_seed'])}")
    pick = []
    while len(pick) < n:                                           # dùng hết các ảnh rồi mới lặp lại
        pick += rnd.sample(fs, len(fs))
    side = max(8, min(vw, vh) * max(1, min(100, cfg["stk_pct"])) / 100)
    slot = (dur - d) / n                                           # chia đều video, mỗi khoảng 1 biểu tượng
    out, taken = [], list(busy)
    for i, f in enumerate(pick[:n]):
        im = _load(f, side)
        if cfg["stk_opacity"] < 100:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, cfg["stk_opacity"]) / 100)))
        a = round(d * i if cfg["stk_lien"] else slot * (i + rnd.random()), 3)
        b = round(min(dur, a + d), 3)
        block = [r for r, s, e in taken if s < b and a < e]
        mx, my = round(vw * EDGE), round(vh * EDGE)
        best = None
        for _ in range(80):
            x, y = _spot(rnd, vw - im.width, mx), _spot(rnd, vh - im.height, my)
            hit = sum(_hit((x, y, *im.size), r) for r in block)
            if best is None or hit < best[0]:
                best = (hit, x, y)
            if not hit:
                break
        _, x, y = best
        taken.append(((x, y, *im.size), a, b))
        out.append((im, a, b, x, y))
    return out


def phu(im, x, y, size):
    """Ảnh trong suốt cỡ cả khung video, có biểu tượng đặt ở x, y."""
    full = Image.new("RGBA", size, (0, 0, 0, 0))
    full.paste(im, (x, y))
    return full
