"""Watermark: logo của mình, nghiêng chéo, rải vài cái khắp khung hình và hiện suốt video."""
import functools, math, os
from PIL import Image

XEP = ["So le khắp khung", "Thẳng đường chéo"]
TOI_DA = 12
EDGE = 0.03                                                        # chừa mép video


def file_cua(cfg):
    """Logo dùng làm watermark; để trống thì lấy logo ở bước Cài đặt."""
    return cfg["wm_file"] or cfg["logo_file"]


def vi_tri(n, xep, doc):
    """Tâm từng logo, tính theo phần của vùng đặt được (0..1). doc: video dọc."""
    if n == 1:
        return [(0.5, 0.5)]
    ra = []
    for i in range(n):
        t = i / (n - 1)
        ra.append((t, t) if xep == XEP[1] else ((i % 2, t) if doc else (t, i % 2)))
    return ra


def ve(cfg, vw, vh):
    """Ảnh trong suốt cỡ cả khung video có đủ các watermark; None nếu không bật hoặc chưa có logo."""
    p, n = file_cua(cfg), max(0, min(TOI_DA, int(cfg["wm_count"])))
    if not cfg["wm_on"] or not n or not p or not os.path.isfile(p):
        return None
    return _ve(p, os.stat(p).st_mtime_ns, n, vw, vh, cfg["wm_angle"], cfg["wm_pct"], cfg["wm_opacity"], cfg["wm_xep"]).copy()


@functools.lru_cache(maxsize=2)
def _ve(p, sua, n, vw, vh, goc, pct, dam, xep):
    """Phần dựng hình của ve(), nhớ lại để khung xem trước khỏi dựng mỗi lần vẽ. sua: giờ sửa file logo, đổi logo thì dựng lại."""
    with Image.open(p) as im:
        lg = im.convert("RGBA")
    lg = lg.crop(lg.getchannel("A").getbbox() or (0, 0, *lg.size))  # bỏ viền trong suốt để cỡ và vị trí đúng với phần nhìn thấy
    g, w = math.radians(goc), min(vw, vh) * max(1, min(100, pct)) / 100
    h = w * lg.height / lg.width
    rong, cao = vw * (1 - 2 * EDGE), vh * (1 - 2 * EDGE)            # nghiêng xong vẫn phải nằm gọn trong khung
    k = min(1, rong / (w * abs(math.cos(g)) + h * abs(math.sin(g))), cao / (w * abs(math.sin(g)) + h * abs(math.cos(g))))
    lg = lg.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    lg = lg.rotate(goc, Image.BICUBIC, expand=True)
    do = max(0, min(100, dam)) / 100
    lg.putalpha(lg.getchannel("A").point(lambda v: int(v * do)))
    khung = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    mx, my = round(vw * EDGE), round(vh * EDGE)
    for x, y in vi_tri(n, xep, vh >= vw):
        lop = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
        lop.paste(lg, (mx + round(x * max(0, vw - 2 * mx - lg.width)), my + round(y * max(0, vh - 2 * my - lg.height))))
        khung = Image.alpha_composite(khung, lop)
    return khung
