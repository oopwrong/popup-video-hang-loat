"""Test: chèn popup 3s đầu cho 1 video, 3 mẫu theo 3 ảnh mẫu.
Chạy: python popup_test.py <video.mp4> <thư_mục_output>
Logo hiện đang VẼ TẠM bằng chữ - sẽ thay bằng file PNG logo thật.
"""
import subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont

FONT = r"C:\Windows\Fonts\bahnschrift.ttf"   # Bahnschrift Bold Condensed (đủ dấu tiếng Việt)
FONT_BLACK = r"C:\Windows\Fonts\ariblk.ttf"
DURATION = 3.0
FADE = 0.3


def f(size, path=FONT):
    font = ImageFont.truetype(path, int(size))
    if path == FONT:
        font.set_variation_by_name("Bold Condensed")
    return font


def vgrad(w, h, c_top, c_bot, a_top, a_bot):
    """Gradient dọc có alpha."""
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        col = tuple(int(c_top[i] + (c_bot[i] - c_top[i]) * t) for i in range(3))
        a = int(a_top + (a_bot - a_top) * min(1, t * 1.6) ** 1.2)
        for x in range(w):
            px[x, y] = col + (a,)
    return img


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def fit_text(draw, text, box_w, box_h, start=64, min_size=28):
    size = start
    while size >= min_size:
        font = f(size)
        lines = wrap(draw, text, font, box_w)
        lh = int(size * 1.12)
        if lh * len(lines) <= box_h:
            return font, lines, lh
        size -= 2
    font = f(min_size)
    return font, wrap(draw, text, font, box_w), int(min_size * 1.12)


def draw_lines(d, lines, font, lh, x, y, fill=(255, 255, 255, 255)):
    for i, ln in enumerate(lines):
        d.text((x, y + i * lh), ln, font=font, fill=fill)


def date_tag(d, x, y, text, size=26):
    font = f(size)
    w = int(d.textlength(text, font=font)) + 36
    h = int(size * 1.5)
    skew = 12
    d.polygon([(x + skew, y), (x + w + skew, y), (x + w, y + h), (x, y + h)],
              fill=(255, 255, 255, 70))
    d.text((x + 18 + skew // 2, y + h * 0.14), text, font=font, fill=(255, 255, 255, 235))


def credit(d, W, H, text):
    d.text((int(W * 0.10), int(H * 0.16)), text, font=f(26), fill=(255, 255, 255, 235),
           stroke_width=2, stroke_fill=(0, 0, 0, 90))


# ---------- Mẫu 1: #28 TRENDING ----------
def tpl_trending(W, H, headline, date, source):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y0 = int(H * 0.45)
    img.alpha_composite(vgrad(W, H - y0, (10, 130, 90), (6, 110, 80), 0, 235), (0, y0))
    d = ImageDraw.Draw(img)
    # lưới mờ trang trí
    for gx in range(0, W, 28):
        d.line([(gx, int(H * 0.6)), (gx, H)], fill=(255, 255, 255, 14))
    for gy in range(int(H * 0.6), H, 28):
        d.line([(0, gy), (W, gy)], fill=(255, 255, 255, 14))
    # logo tạm
    d.text((int(W * 0.07), int(H * 0.50)), "#28", font=f(96, FONT_BLACK), fill=(255, 255, 255, 255))
    d.text((int(W * 0.07), int(H * 0.50) + 108), "TRENDING", font=f(34), fill=(255, 255, 255, 255))
    date_tag(d, int(W * 0.08), int(H * 0.64), "NGÀY ĐĂNG: " + date)
    bx, bw = int(W * 0.105), int(W * 0.80)
    font, lines, lh = fit_text(d, headline.upper(), bw, int(H * 0.17), start=74)
    draw_lines(d, lines, font, lh, bx, int(H * 0.69))
    credit(d, W, H, "NGUỒN: " + source.upper())
    return img


# ---------- Mẫu 2: Beatvn ----------
def tpl_beatvn(W, H, headline, date, source):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, x1 = int(W * 0.095), int(W * 0.905)
    y_tab, y_card, y_end = int(H * 0.545 - 0.0), int(H * 0.585), int(H * 0.795)
    stops = [(150, 20, 140), (225, 20, 60), (235, 85, 40)]

    def hcol(t):
        if t < .5:
            a, b, u = stops[0], stops[1], t / .5
        else:
            a, b, u = stops[1], stops[2], (t - .5) / .5
        return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))

    # card = gradient ngang -> mask hình thư mục
    card = Image.new("RGBA", (x1 - x0, y_end - y_tab))
    cd = ImageDraw.Draw(card)
    for x in range(card.width):
        cd.line([(x, 0), (x, card.height)], fill=hcol(x / card.width) + (255,))
    mask = Image.new("L", card.size, 0)
    md = ImageDraw.Draw(mask)
    tab_w = int(card.width * 0.46)
    top = y_card - y_tab
    md.rounded_rectangle([0, 0, tab_w, top + 40], radius=22, fill=255)
    md.polygon([(tab_w - 30, 0), (tab_w + 40, top), (tab_w, top)], fill=255)
    md.rounded_rectangle([0, top, card.width, card.height], radius=22, fill=255)
    img.paste(card, (x0, y_tab), mask)
    # tab trái màu cam-tím
    d.rounded_rectangle([x0, y_tab, x0 + tab_w, y_card + 10], radius=22, fill=(200, 40, 90, 255))
    d.text((x0 + 62, y_tab + 6), "beatvn", font=f(52), fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0 + 14, y_tab + 12, x0 + 52, y_tab + 46], radius=9, fill=(255, 255, 255, 255))
    d.text((x0 + card.width - 235, y_tab + 22), "Beatvn", font=f(34), fill=(255, 255, 255, 255))
    d.text((x0 + card.width - 235, y_tab + 52), "Viral Clip", font=f(34), fill=(255, 255, 255, 255))
    # dải trắng đáy
    d.rounded_rectangle([x0, y_end - 22, x1, y_end], radius=12, fill=(255, 255, 255, 255))
    # chữ
    bx, bw = x0 + int(W * 0.075), (x1 - x0) - int(W * 0.15)
    font, lines, lh = fit_text(d, headline.upper(), bw, (y_end - 30) - (y_card + 30), start=50)
    total = lh * len(lines)
    ty = y_card + ((y_end - 22) - y_card - total) // 2
    draw_lines(d, lines, font, lh, bx, ty)
    return img


# ---------- Mẫu 3: 28 ENTERTAINMENT ----------
def tpl_entertainment(W, H, headline, date, source):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y0 = int(H * 0.52)
    img.alpha_composite(vgrad(W, H - y0, (50, 170, 100), (45, 165, 95), 0, 245), (0, y0))
    d = ImageDraw.Draw(img)
    # pill badge
    py, ph = int(H * 0.545), 66
    d.rounded_rectangle([-40, py, int(W * 0.46), py + ph], radius=33, fill=(40, 185, 120, 255),
                        outline=(255, 255, 255, 90), width=3)
    d.ellipse([int(W * 0.09), py + 8, int(W * 0.09) + 50, py + 58], fill=(255, 255, 255, 255))
    d.text((int(W * 0.09) + 10, py + 16), "28", font=f(30, FONT_BLACK), fill=(40, 185, 120, 255))
    d.text((int(W * 0.09) + 62, py + 14), "ENTERTAINMENT", font=f(32), fill=(255, 255, 255, 255))
    date_tag(d, int(W * 0.08), int(H * 0.625), "NGÀY ĐĂNG: " + date)
    bx, bw = int(W * 0.08), int(W * 0.84)
    font, lines, lh = fit_text(d, headline.upper(), bw, int(H * 0.19), start=62)
    draw_lines(d, lines, font, lh, bx, int(H * 0.675))
    credit(d, W, H, "VIDEO: " + source.upper())
    return img


TEMPLATES = [
    ("trending", tpl_trending, "Y SÌ ĐỨC: CÔ GIÁO MẦM NON ĐU TREND SATO HIDEO VÀ CÓ LẼ ĐÂY LÀ BẢN SAO GIỐNG BẢN CHÍNH NHẤT TỪ TRƯỚC ĐẾN NAY, CƠ MÀ KHÔNG CHUNG HUYẾT THỐNG, THẾ MỚI TÀI",
     "16/12/2026", "BICHTRAM240899"),
    ("beatvn", tpl_beatvn, "ĐẠI CHIẾN MEO MEO: 3 CON ĐÁNH NHAU, 1 NHỎ CỐ CAN NGĂN NHƯNG BẤT THÀNH",
     "", ""),
    ("entertainment", tpl_entertainment, "KHOẢNH KHẮC 2 CUỘC ĐỜI LƯỚT QUA NHAU: 4 GIỜ SÁNG, NHÓM BẠN TRẺ ĐI DU LỊCH HÀ GIANG VÔ TÌNH GẶP NHỮNG EM NHỎ VÙNG CAO ĐÃ LỤC ĐỤC DẮT NHAU ĐẾN TRƯỜNG",
     "21/12/2026", "KHANHKH09817"),
]


def probe(video):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0", video], text=True).strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def main():
    video, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    W, H = probe(video)
    for name, fn, headline, date, source in TEMPLATES:
        png = os.path.join(outdir, f"popup_{name}.png")
        fn(W, H, headline, date, source).save(png)
        out = os.path.join(outdir, f"{name}.mp4")
        flt = (f"[1:v]format=rgba,fade=t=in:st=0:d={FADE}:alpha=1,"
               f"fade=t=out:st={DURATION - FADE}:d={FADE}:alpha=1[p];"
               f"[0:v][p]overlay=0:0:shortest=0:eof_action=pass[v]")
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", video, "-loop", "1", "-t", str(DURATION),
               "-i", png, "-filter_complex", flt, "-map", "[v]", "-map", "0:a?",
               "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-c:a", "copy", out]
        subprocess.run(cmd, check=True)
        print("OK", out)


if __name__ == "__main__":
    main()

