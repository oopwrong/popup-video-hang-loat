"""Phóng to / thu nhỏ hình video, khung giữ nguyên kích thước. Số dương: phóng to, cắt đều mép; số âm: thu nhỏ, phần trống là nền."""
from PIL import Image, ImageFilter

NEN = ["Nền mờ từ video", "Nền đen"]
NHO, TO = -50, 100


def muc(cfg):
    """% phóng (+) hay thu (-) thật sự áp dụng; 0 là để nguyên."""
    return max(NHO, min(TO, float(cfg["zoom_pct"]))) if cfg["zoom_on"] else 0


def _o(vw, vh, p):
    """Phóng to: khung cần cắt (x, y, rộng, cao). Thu nhỏ: chỗ đặt hình trên khung. Toạ độ chẵn để màu không lệch."""
    z = 1 + p / 100
    k = 1 / z if z > 1 else z
    w, h = max(2, min(vw, round(vw * k / 2) * 2)), max(2, min(vh, round(vh * k / 2) * 2))
    return (vw - w) // 4 * 2, (vh - h) // 4 * 2, w, h


def loc(cfg, vw, vh, vao, ra):
    """Các đoạn bộ lọc ffmpeg đổi [vao] thành [ra], cùng cỡ vw x vh; rỗng nếu để nguyên."""
    p = muc(cfg)
    if not p:
        return []
    x, y, w, h = _o(vw, vh, p)
    if p > 0:                                                       # setsar: bù phần làm tròn để hình không bị ghi sai tỉ lệ
        return [f"[{vao}]crop={w}:{h}:{x}:{y}:exact=1,scale={vw}:{vh}:flags=lanczos,setsar=sar*{vw * h}/{vh * w}:max=10000[{ra}]"]
    nho = f"scale={w}:{h}:flags=lanczos,setsar=1"
    if cfg["zoom_nen"] == NEN[1]:
        return [f"[{vao}]{nho},pad={vw}:{vh}:{x}:{y}:black[{ra}]"]
    sw, sh = max(16, vw // 8 * 2), max(16, vh // 8 * 2)             # làm mờ ở cỡ nhỏ cho nhanh
    return [f"[{vao}]split[{ra}1][{ra}2]", f"[{ra}1]scale={sw}:{sh},format=yuv420p,boxblur=12:2:6:2,scale={vw}:{vh},setsar=1[{ra}n]",
            f"[{ra}2]{nho}[{ra}h]", f"[{ra}n][{ra}h]overlay={x}:{y}[{ra}]"]


def anh(im, cfg):
    """Làm y như vậy trên một khung hình, dùng cho xem trước."""
    p = muc(cfg)
    if not p or im is None:
        return im
    vw, vh = im.size
    x, y, w, h = _o(vw, vh, p)
    if p > 0:
        return im.crop((x, y, x + w, y + h)).resize((vw, vh), Image.LANCZOS)
    if cfg["zoom_nen"] == NEN[1]:
        nen = Image.new(im.mode, im.size, (0, 0, 0, 255)[:len(im.getbands())])
    else:
        nen = im.resize((max(16, vw // 8 * 2), max(16, vh // 8 * 2))).filter(ImageFilter.BoxBlur(12)).filter(ImageFilter.BoxBlur(12)).resize((vw, vh))
    nen.paste(im.resize((w, h), Image.LANCZOS), (x, y))
    return nen
