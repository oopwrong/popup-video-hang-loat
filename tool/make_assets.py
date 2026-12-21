"""Tạo file logo / hoa văn MẪU (placeholder) đúng kích thước chuẩn + 3 template JSON + danh sách mẫu.
Chạy 1 lần. Sau đó bạn GHI ĐÈ các file trong tool\\assets bằng logo thật (giữ nguyên tên + tỉ lệ).
"""
import json, os, random
from PIL import Image, ImageDraw, ImageFont

T = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(T, "assets")
os.makedirs(A, exist_ok=True)
os.makedirs(os.path.join(T, "templates"), exist_ok=True)
os.makedirs(os.path.join(T, "fonts"), exist_ok=True)
BF = r"C:\Windows\Fonts\bahnschrift.ttf"
BLACK = r"C:\Windows\Fonts\ariblk.ttf"


def font(path, size, var=None):
    f = ImageFont.truetype(path, size)
    if var:
        f.set_variation_by_name(var)
    return f


# ---- logo: hiển thị 420px rộng -> file chuẩn 840px (gấp đôi, nét trên màn retina)
im = Image.new("RGBA", (840, 420), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.text((0, -45), "#28", font=font(BLACK, 300), fill="white")
d.text((4, 305), "TRENDING", font=font(BF, 110, "Bold Condensed"), fill="white")
im.save(os.path.join(A, "trending_logo.png"))

# ---- logo beatvn: hiển thị 330px -> file 660px
im = Image.new("RGBA", (660, 110), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle([0, 14, 80, 90], radius=18, fill="white")
d.text((105, 0), "beatvn", font=font(BF, 100, "Bold Condensed"), fill="white")
im.save(os.path.join(A, "beatvn_logo.png"))

# ---- badge Viral Clip: hiển thị 260px -> 520px
im = Image.new("RGBA", (520, 150), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.text((0, 0), "Beatvn", font=font(BF, 70, "Bold Condensed"), fill="white")
d.text((0, 72), "Viral Clip", font=font(BF, 70, "Bold Condensed"), fill="white")
im.save(os.path.join(A, "beatvn_badge.png"))

# ---- badge 28 ENTERTAINMENT: hiển thị 520px -> 1040px
im = Image.new("RGBA", (1040, 140), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle([0, 0, 1039, 139], radius=70, fill=(40, 185, 120, 255), outline=(255, 255, 255, 110), width=6)
d.ellipse([20, 16, 124, 120], fill="white")
d.text((34, 36), "28", font=font(BLACK, 56), fill=(40, 185, 120, 255))
d.text((150, 26), "ENTERTAINMENT", font=font(BF, 86, "Bold Condensed"), fill="white")
im.save(os.path.join(A, "entertainment_badge.png"))

# ---- hoa văn: PNG TRONG SUỐT ĐÚNG 1080x1920 (full khung). Chỉ phần nằm trên panel mới hiện.
im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for x in range(0, 1080, 42):
    d.line([(x, 1150), (x, 1920)], fill=(255, 255, 255, 22), width=2)
for y in range(1150, 1920, 42):
    d.line([(0, y), (1080, y)], fill=(255, 255, 255, 22), width=2)
im.save(os.path.join(A, "trending_pattern.png"))
random.seed(7)
im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for _ in range(900):
    x, y = random.randint(0, 1080), random.randint(1250, 1920)
    d.ellipse([x, y, x + 8, y + 8], fill=(255, 255, 255, 38))
im.save(os.path.join(A, "entertainment_pattern.png"))

# ---- template JSON (toạ độ pixel trên khung 1080x1920, góc trái-trên = 0,0)
F = {"file": "bahnschrift.ttf", "variation": "Bold Condensed"}
FL = {"file": "bahnschrift.ttf", "variation": "SemiLight Condensed"}


def block(x, y, w, h, mx, mn, **kw):
    return {"font": F, "x": x, "y": y, "w": w, "h": h, "max_size": mx, "min_size": mn,
            "color": [255, 255, 255], "line_height": 1.12, "uppercase": True, **kw}


trending = {
    "panel": {"type": "gradient_bottom", "start_y": 864, "color_top": [10, 130, 90],
              "color_bottom": [6, 110, 80], "alpha_max": 235},
    "pattern": {"file": "assets/trending_pattern.png", "opacity": 1.0},
    "logos": [{"file": "assets/trending_logo.png", "x": 76, "y": 960, "width": 420}],
    "date_tag": {"enabled": True, "prefix": "NGÀY ĐĂNG: ", "x": 86, "y": 1228, "size": 38, "font": F},
    "source": {"enabled": True, "prefix": "NGUỒN: ", "x": 108, "y": 300, "size": 39, "font": F},
    "title": block(113, 1322, 860, 280, 112, 50),
    "description": {**block(113, 0, 860, 170, 52, 32, uppercase=False), "font": FL,
                    "gap": 26, "follow_title": True, "color": [235, 255, 245]},
}
beatvn = {
    "panel": {"type": "folder_card", "x0": 103, "x1": 977, "y_tab": 1046, "y_card": 1123, "y_end": 1526,
              "stops": [[150, 20, 140], [225, 20, 60], [235, 85, 40]], "radius": 33,
              "tab_ratio": 0.46, "tab_color": [200, 40, 90], "bottom_strip": True},
    "logos": [{"file": "assets/beatvn_logo.png", "x": 150, "y": 1050, "width": 330},
              {"file": "assets/beatvn_badge.png", "x": 690, "y": 1062, "width": 260}],
    "date_tag": {"enabled": False},
    "source": {"enabled": False},
    "title": block(184, 1175, 712, 240, 66, 34),
    "description": {**block(184, 0, 712, 120, 34, 24, uppercase=False), "font": FL,
                    "gap": 14, "follow_title": True},
}
entertainment = {
    "panel": {"type": "gradient_bottom", "start_y": 998, "color_top": [50, 170, 100],
              "color_bottom": [45, 165, 95], "alpha_max": 245},
    "pattern": {"file": "assets/entertainment_pattern.png", "opacity": 1.0},
    "logos": [{"file": "assets/entertainment_badge.png", "x": -2, "y": 1046, "width": 520}],
    "date_tag": {"enabled": True, "prefix": "NGÀY ĐĂNG: ", "x": 86, "y": 1200, "size": 38, "font": F},
    "source": {"enabled": True, "prefix": "VIDEO: ", "x": 108, "y": 300, "size": 39, "font": F},
    "title": block(86, 1296, 907, 280, 92, 44),
    "description": {**block(86, 0, 907, 170, 46, 30, uppercase=True), "font": FL,
                    "gap": 24, "follow_title": True},
}
for n, t in (("trending", trending), ("beatvn", beatvn), ("entertainment", entertainment)):
    with open(os.path.join(T, "templates", n + ".json"), "w", encoding="utf-8") as fh:
        json.dump(t, fh, ensure_ascii=False, indent=2)

# ---- danh sách mẫu (Excel)
import openpyxl
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "danh_sach"
ws.append(["video", "template", "tieu_de", "mo_ta", "ngay_dang", "nguon"])
V = "kavycloset_7704568061646425365.mp4"
ws.append([V, "trending",
           "Y sì Đức: Cô giáo mầm non đu trend Sato Hideo và có lẽ đây là bản sao giống bản chính nhất từ trước đến nay, cơ mà không chung huyết thống, thế mới tài",
           "Màn hoá thân khiến cả lớp bật cười", "16/12/2026", "bichtram240899"])
ws.append([V, "beatvn", "Đại chiến meo meo: 3 con đánh nhau, 1 nhỏ cố can ngăn nhưng bất thành", "", "", ""])
ws.append([V, "entertainment",
           "Khoảnh khắc 2 cuộc đời lướt qua nhau: 4 giờ sáng, nhóm bạn trẻ đi du lịch Hà Giang vô tình gặp những em nhỏ vùng cao đã lục đục dắt nhau đến trường",
           "Khoảnh khắc vô tình lướt qua khiến nhiều người phải suy ngẫm", "21/12/2026", "khanhkh09817"])
for col, w in zip("ABCDEF", (36, 16, 70, 50, 14, 20)):
    ws.column_dimensions[col].width = w
wb.save(os.path.join(os.path.dirname(T), "danh_sach_mau.xlsx"))
print("Đã tạo assets, templates, danh_sach_mau.xlsx")

