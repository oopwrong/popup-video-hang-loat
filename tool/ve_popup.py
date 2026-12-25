"""Vẽ bộ popup có sẵn vào tool/popup_san. Chỉ chạy khi muốn đổi thiết kế: python tool/ve_popup.py
Thẻ gọn, màu dịu, tính trên khung 1080x1920 và vừa vùng an toàn TikTok. Thẻ rộng RONG, quanh thẻ chừa LE cho bóng đổ.
App co kéo thẻ theo chữ cả hai chiều, chỉ các đoạn giữa đổi (gian: hai mốc trên dưới, ngang: các đoạn theo bề ngang), nên hoạ tiết phải nằm ngoài các đoạn đó."""
import json, math, os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "popup_san")
LE, K = 30, 4                                  # K: vẽ nét to gấp mấy lần rồi thu lại cho mịn


def kho(rong, cao, duoi=0, ep=(0, 0)):
    """Đặt khổ thẻ sắp vẽ. duoi: chừa thêm dưới thẻ, cho cái đuôi trỏ xuống giỏ hàng. ep: phần trên và phần dưới giữ nguyên khi thẻ thấp lại, đoạn ở giữa bị ép (gian của hàm them)."""
    global RONG, CAO, W, H, X0, Y0, X1, Y1, EP                      # X0…Y1: mép thẻ
    RONG, CAO, W, H, EP = rong, cao, rong + 2 * LE, cao + 2 * LE + duoi, ep
    X0, Y0, X1, Y1 = LE, LE, LE + rong, LE + cao


kho(700, 260)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mat_na(ve):
    """Mặt nạ đen trắng, ve(draw, k) vẽ phần trắng, k(...) đổi toạ độ thật sang cỡ to."""
    m = Image.new("L", (W * K, H * K), 0)
    ve(ImageDraw.Draw(m), lambda *v: [x * K for x in v])
    return m.resize((W, H), Image.LANCZOS)


def nhan(a, b):
    return ImageChops.multiply(a, b)


def mo(m, a):
    return m.point(lambda v: round(v * a))


def lop(m, c):
    """Lớp một màu qua mặt nạ."""
    im = Image.new("RGBA", (W, H), tuple(c) + (0,))
    im.putalpha(m)
    return im


def chuyen(m, c1, c2, a1, a2, goc=90):
    """Lớp chuyển màu từ c1 (đậm a1) sang c2 (đậm a2) theo hướng goc độ: 90 là từ trên xuống. Trong đoạn bị ép thì màu không đổi theo chiều dọc, để thẻ thấp lại không lộ vệt ngang."""
    doc = np.arange(H, dtype=float)
    if any(EP):
        doc = np.minimum(doc, EP[0]) + np.maximum(0, doc - (H - EP[1]))
    x, y = np.meshgrid(np.linspace(-1, 1, W), doc / doc[-1] * 2 - 1)
    g = math.radians(goc)
    t = x * math.cos(g) + y * math.sin(g)
    t = np.clip((t - t.min()) / (t.max() - t.min()), 0, 1)[..., None]
    mau = np.array(c1, float) * (1 - t) + np.array(c2, float) * t
    mo_ = (a1 * (1 - t[..., 0]) + a2 * t[..., 0]) * np.asarray(m, float) / 255
    # trộn chút nhiễu dưới một mức màu để dải chuyển không bị phân bậc
    nh = np.random.default_rng(7).random((H, W, 1)) - 0.5
    return Image.fromarray(np.dstack([np.clip(mau + nh, 0, 255), np.clip(mo_, 0, 255)]).round().astype("uint8"), "RGBA")


def chong(*ds):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for d in ds:
        im = Image.alpha_composite(im, d)
    return im


def bo(r, le=0):
    """Hình thẻ bo góc r, lùi vào le."""
    return mat_na(lambda d, k: d.rounded_rectangle(k(X0 + le, Y0 + le, X1 - le, Y1 - le), max(1, r - le) * K, fill=255))


def lom(r, le=0):
    """Hình nhãn khoét tròn bốn góc, lùi vào le."""
    def ve(d, k):
        d.rectangle(k(X0 + le, Y0 + le, X1 - le, Y1 - le), fill=255)
        q = r + le * 0.42
        for x in (X0 + le * 0.58, X1 - le * 0.58):
            for y in (Y0 + le * 0.58, Y1 - le * 0.58):
                d.ellipse(k(x - q, y - q, x + q, y + q), fill=0)
    return mat_na(ve)


def vien(hinh, r, le, day):
    """Đường viền dày day, cách mép le."""
    return ImageChops.subtract(hinh(r, le), hinh(r, le + day))


def bong(m, dam=0.30):
    """Bóng đổ hai lớp: lớp sát chân thẻ và lớp loang rộng. Khoét phần dưới thẻ để thẻ trong suốt không bị xỉn."""
    a = ImageChops.offset(m, 0, 3).filter(ImageFilter.GaussianBlur(3))
    b = ImageChops.offset(m, 0, 8).filter(ImageFilter.GaussianBlur(9))
    s = ImageChops.add(mo(a, dam * 0.55), mo(b, dam * 0.75))
    return lop(nhan(s, ImageChops.invert(m)), (28, 20, 16))


def giay(m, manh=5):
    """Vân giấy rất nhẹ."""
    r = np.random.default_rng(3)
    v = np.asarray(Image.fromarray((r.random((H, W)) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8)), float)
    v = (v - v.mean()) / v.std() * manh
    toi = Image.fromarray(np.clip(-v, 0, 255).astype("uint8"))
    sang = Image.fromarray(np.clip(v, 0, 255).astype("uint8"))
    return chong(lop(nhan(m, toi), (60, 44, 30)), lop(nhan(m, sang), (255, 255, 255)))


def thoi(d, k, x, y, r):
    d.polygon([v * K for v in (x, y - r, x + r, y, x, y + r, x - r, y)], fill=255)


def cong(p, n=40):
    """Đường cong Bezier qua 4 điểm điều khiển -> danh sách điểm."""
    a, b, c, d = map(np.array, p)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d


def la(d, goc, huong, dai, beo):
    """Một chiếc lá nhọn hai đầu, mọc từ goc theo hướng huong (độ)."""
    g = math.radians(huong)
    t = np.linspace(0, math.pi, 24)
    x, y = dai * (1 - np.cos(t)) / 2, beo * np.sin(t) ** 1.2 / 2
    x, y = np.r_[x, x[::-1]], np.r_[y, -y[::-1]]
    d.polygon([((goc[0] + a * math.cos(g) - b * math.sin(g)) * K, (goc[1] + a * math.sin(g) + b * math.cos(g)) * K) for a, b in zip(x, y)], fill=255)


def canh(d, p, so, dai, beo):
    """Một cành: cuống cong và các lá mọc so le, nhỏ dần về ngọn."""
    q = cong(p)
    d.line([tuple(v * K) for v in q], fill=255, width=round(1.8 * K), joint="curve")
    for i in range(so):
        j = round(3 + (len(q) - 6) * i / (so - 1))
        v = q[min(j + 1, len(q) - 1)] - q[j - 1]
        h = math.degrees(math.atan2(v[1], v[0]))
        co = 1 - 0.45 * i / (so - 1)
        la(d, q[j], h + (42 if i % 2 else -42), dai * co, beo * co)
    v = q[-1] - q[-3]
    la(d, q[-1], math.degrees(math.atan2(v[1], v[0])), dai * 0.6, beo * 0.55)


def sao(d, x, y, r):
    """Đốm sáng bốn cánh."""
    t = np.linspace(0, 2 * math.pi, 97)[:-1]
    q = r * (np.abs(np.cos(t)) ** 5 + np.abs(np.sin(t)) ** 5) ** 0.9
    q = np.maximum(q, r * 0.09)
    d.polygon([((x + b * math.cos(a)) * K, (y + b * math.sin(a)) * K) for a, b in zip(t, q)], fill=255)


PAL, SEG, SEM = ("palab.ttf", 62, 46), ("segoeuib.ttf", 57, 43), "seguisb.ttf"
TEN = {"01_kem_dat_nung": "Kem đất nung", "02_kinh_toi": "Kính tối", "03_suong_trang": "Sương trắng", "04_xanh_reu": "Xanh rêu", "05_hong_phan": "Hồng phấn", "06_xanh_dem": "Xanh đêm",
       "07_giay_dan": "Giấy dán", "08_tim_khoi": "Tím khói", "09_do_man": "Đỏ mận", "10_hoa_dao": "Hoa đào", "11_kinh_nau": "Kính nâu"}


def lam():
    """Tên -> (ảnh, cài đặt chữ)."""
    kho(700, 260, ep=(74, 74))
    ra = {}

    def them(ten, im, chu, title, desc, gia, o_gia=None, trai=38, phai=38, tren=26, duoi=28, can="giua", ke=None, cach=8, goc=74, giua=0):
        # goc: hoạ tiết ở góc rộng chừng này, giua: hoạ tiết ở chính giữa rộng mỗi bên chừng này
        phong, to, nho = chu
        rong, ht = RONG - trai - phai, 120
        chung = {"enabled": True, "variation": "", "uppercase": False, "stroke": 0, "can": can, "nhan": list(rgb(gia)), **({"o_gia": o_gia} if o_gia else {})}
        y = Y0 + tren
        ra[ten] = im, {
            "ten": TEN[ten], "kieu": ten[:2], "vai": "dau", "co": [W, H], "gian": [[EP[0], H - EP[1]]], "ngang": [[goc, W // 2 - giua], [W // 2 + giua, W - goc]] if giua else [[goc, W - goc]], "cach": 30 if ke else cach, **({"ke": ke} if ke else {}),
            "title": {**chung, "font": phong, "box": [X0 + trai, y, rong, ht], "max_size": to, "min_size": nho, "line_height": 1.2, "color": list(rgb(title))},
            "desc": {**{k: v for k, v in chung.items() if k != "o_gia"}, "nhan": o_gia["mau"] if o_gia and o_gia["kieu"] == "vien" else list(rgb(gia)), "font": SEM, "box": [X0 + trai, y + ht + 10, rong, CAO - tren - duoi - ht - 10], "max_size": 34, "min_size": 29,
                     "line_height": 1.27, "color": list(rgb(desc))}}

    # 1. kem, vạch đất nung bên trái, chữ dồn trái như trang tạp chí
    m = bo(24)
    vach = mat_na(lambda d, k: d.rounded_rectangle(k(X0 + 28, Y0 + 32, X0 + 34, Y1 - 32), 3 * K, fill=255))
    them("01_kem_dat_nung", chong(bong(m), chuyen(m, rgb("#FFFBF4"), rgb("#F5EADB"), 250, 246, 65), lop(mo(vien(bo, 24, 0, 1.6), 0.7), rgb("#E2CFB8")), lop(vach, rgb("#C4785A"))),
         SEG, "#3F322A", "#77655A", "#B4532F", trai=58, phai=34, can="trai")

    # 2. kính tối, ánh sáng nhẹ hắt từ mép trên. Kính nhìn rõ chuyển màu, mà đoạn giữa bị ép khi thẻ thấp lại, nên màu chuyển theo chiều ngang và ánh sáng tắt trước đoạn đó
    m = bo(30)
    sang = Image.fromarray(np.repeat((np.clip(1 - (np.arange(H) - Y0) / 42, 0, 1) ** 1.6 * 34)[:, None], W, 1).astype("uint8"))
    them("02_kinh_toi", chong(bong(m, 0.22), chuyen(m, rgb("#262C34"), rgb("#15181D"), 166, 182, 6), lop(nhan(m, sang), (255, 255, 255)),
                              chuyen(vien(bo, 30, 0, 1.8), (255, 255, 255), (255, 255, 255), 175, 40, 60)),
         SEG, "#FFFFFF", "#DDE1E6", "#F5D9A4")

    # 3. kính sương trắng, giá nằm trong viên màu đất
    m = bo(40)
    them("03_suong_trang", chong(bong(m, 0.26), chuyen(m, rgb("#FFFFFF"), rgb("#F3F4F6"), 236, 218), lop(vien(bo, 40, 0, 2.2), (255, 255, 255))),
         SEG, "#23272E", "#5A616A", "#FFFFFF", o_gia={"mau": list(rgb("#C26A4E")), "kieu": "vien"}, trai=46, phai=46)

    # 4. xanh rêu, cành lá ở hai góc
    kho(700, 260, ep=(122, 120))
    m = bo(22)
    nen = chong(bong(m), chuyen(m, rgb("#EEF3E8"), rgb("#DBE5D2"), 250, 247, 60))

    def la_goc(d, k):
        canh(d, [(X1 - 9, Y0 + 84), (X1 - 12, Y0 + 36), (X1 - 40, Y0 + 11), (X1 - 122, Y0 + 11)], 9, 24, 10)
        canh(d, [(X0 + 9, Y1 - 84), (X0 + 12, Y1 - 36), (X0 + 40, Y1 - 11), (X0 + 122, Y1 - 11)], 9, 24, 10)
    them("04_xanh_reu", chong(nen, lop(mo(vien(bo, 22, 0, 1.6), 0.8), rgb("#B9C8AD")), lop(mo(nhan(m, mat_na(la_goc)), 0.62), rgb("#8CA27F"))),
         PAL, "#2F4230", "#566650", "#8F4C22", trai=60, phai=60, tren=34, duoi=36, goc=162)

    # 5. hồng phấn, nhãn khoét góc, viền mảnh
    kho(700, 260, ep=(74, 74))
    m = lom(26)
    v = vien(lom, 26, 11, 1.7)
    cham = mat_na(lambda d, k: [thoi(d, k, W / 2, y, 6.5) for y in (Y0 + 12, Y1 - 12)])
    ho = mat_na(lambda d, k: [d.rectangle(k(W / 2 - 15, y - 4, W / 2 + 15, y + 4), fill=255) for y in (Y0 + 12, Y1 - 12)])
    them("05_hong_phan", chong(bong(m), chuyen(m, rgb("#FCF2EE"), rgb("#F0DAD3"), 250, 247), lop(mo(nhan(v, ImageChops.invert(ho)), 0.85), rgb("#BC8A7F")), lop(cham, rgb("#BC8A7F"))),
         PAL, "#5E3432", "#855F59", "#A8402F", trai=48, phai=48, tren=34, duoi=36, ke={"mau": [188, 138, 127, 200], "kieu": "thoi"}, giua=22)

    # 6. xanh đêm, khung vàng nhạt gấp góc
    m = bo(14)

    def gap(d, k):
        for x, sx in ((X0, 1), (X1, -1)):
            for y, sy in ((Y0, 1), (Y1, -1)):
                p = lambda a, b: (x + sx * a, y + sy * b)
                d.line([v * K for q in (p(12, 40), p(28, 40), p(28, 28), p(40, 28), p(40, 12)) for v in q], fill=255, width=round(1.8 * K), joint="curve")
                d.line([v * K for q in (p(12, 40), p(12, 22), p(22, 22), p(22, 12), p(40, 12)) for v in q], fill=255, width=round(1.8 * K), joint="curve")
        for y in (Y0 + 12, Y1 - 12):
            d.line(k(X0 + 40, y, X1 - 40, y), fill=255, width=round(1.8 * K))
        for x in (X0 + 12, X1 - 12):
            d.line(k(x, Y0 + 40, x, Y1 - 40), fill=255, width=round(1.8 * K))
    them("06_xanh_dem", chong(bong(m, 0.26), chuyen(m, rgb("#33445A"), rgb("#1E2938"), 240, 246, 70), lop(mo(mat_na(gap), 0.88), rgb("#D2BB8B"))),
         PAL, "#FAF4E6", "#CBD5DE", "#F2D296", trai=54, phai=54, tren=34, duoi=36, ke={"mau": [210, 187, 139, 210], "kieu": "thoi"})

    # 7. giấy dán băng keo, giá tô bút nhớ
    m = bo(7)
    chan = mat_na(lambda d, k: [d.polygon(k(x, Y1 - 26, x + s * 130, Y1 - 6, x + s * 130, Y1 - 2, x + s * 6, Y1 + 9), fill=255) for x, s in ((X0 + 8, 1), (X1 - 8, -1))]).filter(ImageFilter.GaussianBlur(5))
    a, cx, cy = math.radians(-2.2), W / 2, Y0 + 3
    xoay = lambda x, y: ((cx + x * math.cos(a) - y * math.sin(a)) * K, (cy + x * math.sin(a) + y * math.cos(a)) * K)
    rang = [(-86 + (3 if i % 2 else 0), -20 + i * 5) for i in range(9)] + [(86 - (3 if i % 2 else 0), 20 - i * 5) for i in range(9)]
    bang = mat_na(lambda d, k: d.polygon([xoay(*q) for q in rang], fill=255))
    soc = mat_na(lambda d, k: [d.line([xoay(x, 24), xoay(x + 22, -24)], fill=255, width=5 * K) for x in range(-120, 121, 17)])
    them("07_giay_dan", chong(lop(nhan(mo(chan, 0.42), ImageChops.invert(m)), (28, 20, 16)), bong(m, 0.24), chuyen(m, rgb("#FFFEFB"), rgb("#F7F2E7"), 253, 252), giay(m), lop(mo(bang, 0.86), rgb("#E5C9BB")), lop(mo(nhan(bang, soc), 0.34), (255, 255, 255))),
         SEG, "#3D3832", "#6C645A", "#7A3E1E", o_gia={"mau": list(rgb("#F4DE9C")), "kieu": "but"}, trai=42, phai=42, tren=38, duoi=30, goc=176, giua=94)

    # 8. tím khói, vài đốm sáng ở góc
    kho(700, 260, ep=(114, 78))
    m = bo(36)
    dom = mat_na(lambda d, k: [sao(d, X1 - 34, Y0 + 32, 16), sao(d, X1 - 61, Y0 + 18, 7), sao(d, X1 - 17, Y0 + 57, 6), sao(d, X0 + 28, Y1 - 28, 12), sao(d, X0 + 52, Y1 - 16, 6)])
    them("08_tim_khoi", chong(bong(m), chuyen(m, rgb("#F1ECF8"), rgb("#EBDDE4"), 248, 246, 25), lop(mo(vien(bo, 36, 0, 2), 0.95), (255, 255, 255)), lop(mo(dom, 0.8), rgb("#A996C4"))),
         SEG, "#3E3556", "#6B6180", "#FFFFFF", o_gia={"mau": list(rgb("#8C73A8")), "kieu": "vien"}, trai=66, phai=66, goc=132)

    # 9. đỏ mận, viền vàng nhạt, vân sóng ở chân thẻ: hợp hàng Tết, đồ lễ
    kho(700, 260, ep=(74, 110))
    m = bo(20)

    def song(d, k):
        r = 30
        for h in range(4):
            y = Y1 + 4 - h * r * 0.5
            for x in range(X0 - r + (r if h % 2 else 0), X1 + 2 * r, 2 * r):
                for q in (r, r * 0.68, r * 0.36):
                    d.arc(k(x - q, y - q, x + q, y + q), 180, 360, fill=255, width=round(1.5 * K))
    y = np.clip((np.arange(H) - (Y1 - 74)) / 74, 0, 1)
    mo_dan = Image.fromarray(np.repeat((y * 255)[:, None], W, 1).astype("uint8"))
    them("09_do_man", chong(bong(m, 0.28), chuyen(m, rgb("#7E3A40"), rgb("#58242B"), 244, 248, 70), lop(mo(nhan(nhan(m, mat_na(song)), mo_dan), 0.34), rgb("#E3B98A")), lop(mo(vien(bo, 20, 10, 1.7), 0.8), rgb("#DDBB86"))),
         PAL, "#FCF3E3", "#EBD5CA", "#F5D596", trai=48, phai=48, tren=32, duoi=38, ke={"mau": [221, 187, 134, 215], "kieu": "thoi"})

    # 10. hoa đào: cành hoa ở góc trên phải, vài cánh rơi ở góc dưới trái
    kho(700, 260, ep=(146, 106))
    m = bo(26)
    hoa = [(X1 - 14, Y0 + 9, 26, 12), (X1 - 66, Y0 + 1, 17, 40), (X1 - 3, Y0 + 57, 14, -8)]

    def bong_hoa(d, x, y, r, quay, phan):
        for i in range(5):
            g = math.radians(quay + 72 * i)
            u, v = math.cos(g), math.sin(g)
            if phan == "canh":
                t = np.linspace(0, 2 * math.pi, 48)
                q = r * 0.50 * (1 + 0.06 * np.cos(3 * t))
                px, py = 0.60 * r + q * np.cos(t) * 0.92, q * np.sin(t)
                px = np.where(np.abs(np.arctan2(py, px - 0.6 * r)) < 0.28, px - r * 0.07, px)              # khía nhỏ ở đầu cánh hoa
                d.polygon([((x + a * u - b * v) * K, (y + a * v + b * u) * K) for a, b in zip(px, py)], fill=255)
            elif phan == "long":
                d.line([x * K, y * K, (x + u * r * 0.52) * K, (y + v * r * 0.52) * K], fill=255, width=max(1, round(r * 0.045 * K)))
            else:
                a = (x + u * r * 0.56, y + v * r * 0.56)
                d.ellipse([(a[0] - r * 0.055) * K, (a[1] - r * 0.055) * K, (a[0] + r * 0.055) * K, (a[1] + r * 0.055) * K], fill=255)
    nhanh = mat_na(lambda d, k: [d.line([tuple(v * K) for v in cong(q)], fill=255, width=round(w * K), joint="curve") for q, w in (
        ([(X1 - 1, Y0 + 104), (X1 + 4, Y0 + 40), (X1 - 30, Y0 + 2), (X1 - 134, Y0 + 1)], 2.6), ([(X1 - 84, Y0 + 1), (X1 - 96, Y0 + 5), (X1 - 106, Y0 + 12), (X1 - 112, Y0 + 19)], 1.8))])
    nu = mat_na(lambda d, k: [d.ellipse(k(x - r, y - r * 0.86, x + r, y + r * 0.86), fill=255) for x, y, r in ((X1 - 138, Y0 + 1, 5.5), (X1 - 113, Y0 + 22, 4.5), (X1 - 1, Y0 + 107, 5))])
    canh_hoa = mat_na(lambda d, k: [bong_hoa(d, *h, "canh") for h in hoa] + [la(d, (x, y), g, 20, 11) for x, y, g in ((X0 + 20, Y1 - 40, 35), (X0 + 52, Y1 - 20, -20), (X0 + 30, Y1 - 70, 80), (X0 + 96, Y1 - 24, 15))])
    tam = mat_na(lambda d, k: [d.ellipse(k(x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42), fill=255) for x, y, r, _ in hoa]).filter(ImageFilter.GaussianBlur(3.5))
    long_, hat = (mat_na(lambda d, k, p=p: [bong_hoa(d, x, y, r, q + 36, p) for x, y, r, q in hoa]) for p in ("long", "hat"))
    them("10_hoa_dao", chong(bong(m), chuyen(m, rgb("#FFFAF6"), rgb("#FAE6E0"), 250, 247, 70), lop(mo(vien(bo, 26, 0, 1.6), 0.8), rgb("#EBC7BE")), lop(mo(nhanh, 0.85), rgb("#A07A6C")),
                             lop(nu, rgb("#D98A8D")), lop(mo(nhan(ImageChops.offset(canh_hoa, 1, 3).filter(ImageFilter.GaussianBlur(2.5)), ImageChops.invert(canh_hoa)), 0.30), (90, 40, 40)), chuyen(canh_hoa, rgb("#F4CBC9"), rgb("#EBAFB0"), 255, 255), lop(mo(nhan(tam, canh_hoa), 0.55), rgb("#CF6B72")),
                             lop(mo(long_, 0.8), rgb("#FFF3E4")), lop(hat, rgb("#F0CB83"))),
         PAL, "#6B3A3A", "#8A625E", "#B4473F", trai=50, phai=50, tren=32, duoi=32, goc=176)

    # 11. kính nâu ấm, hai đầu bo tròn, thấy hình phía sau
    kho(700, 260, ep=(90, 90))
    m = bo(56)
    them("11_kinh_nau", chong(bong(m, 0.22), chuyen(m, rgb("#54402F"), rgb("#3A2B23"), 188, 200, 6), lop(nhan(m, sang), (255, 240, 222)), chuyen(vien(bo, 56, 0, 1.8), (255, 234, 210), (255, 234, 210), 170, 45, 60)),
         SEG, "#FFFFFF", "#F1E7DE", "#FFDDA3", trai=52, phai=52, tren=28, duoi=30, goc=94)
    return ra


# ------------------------------------------------------------------ thẻ nhỏ cùng kiểu cho giữa video, cuối video và nhãn giá suốt video
# r: góc bo, nen: màu thẻ (từ, tới, độ đậm từ, tới, hướng), vien: (màu, đậm, cách mép, dày), nhan: màu tròn của biểu tượng, net: màu nét vẽ trên đó
KIEU = {
    "01_kem_dat_nung": dict(r=24, nen=("#FFFBF4", "#F5EADB", 250, 246, 65), vien=("#E2CFB8", .7, 0, 1.6), nhan="#C4785A", net="#FFFFFF", chu=SEG, title="#3F322A", desc="#77655A", gia="#B4532F"),
    "02_kinh_toi": dict(r=28, nen=("#2A3038", "#14171B", 172, 196, 90), vien=("#FFFFFF", .42, 0, 1.8), nhan="#F0D29A", net="#23282F", chu=SEG, title="#FFFFFF", desc="#DDE1E6", gia="#F5D9A4"),
    "03_suong_trang": dict(r=36, nen=("#FFFFFF", "#F3F4F6", 240, 226, 90), vien=("#FFFFFF", 1, 0, 2.2), nhan="#C26A4E", net="#FFFFFF", chu=SEG, title="#23272E", desc="#5A616A", gia="#B85C40", vien_gia="#C26A4E"),
    "04_xanh_reu": dict(r=20, nen=("#EEF3E8", "#DBE5D2", 250, 247, 60), vien=("#B9C8AD", .8, 0, 1.6), nhan="#6F8A62", net="#FFFFFF", chu=PAL, title="#2F4230", desc="#566650", gia="#8F4C22"),
    "05_hong_phan": dict(r=17, hinh=lom, nen=("#FCF2EE", "#F0DAD3", 250, 247, 90), vien=("#BC8A7F", .85, 8, 1.6), nhan="#B97F73", net="#FFFFFF", chu=PAL, title="#5E3432", desc="#855F59", gia="#A8402F"),
    "06_xanh_dem": dict(r=12, nen=("#33445A", "#1E2938", 240, 246, 70), vien=("#D2BB8B", .85, 8, 1.6), nhan="#D9C08D", net="#26334A", chu=PAL, title="#FAF4E6", desc="#CBD5DE", gia="#F2D296"),
    "07_giay_dan": dict(r=6, nen=("#FFFEFB", "#F7F2E7", 253, 252, 90), vien=None, nhan="#E0A08A", net="#FFFFFF", chu=SEG, title="#3D3832", desc="#6C645A", gia="#7A3E1E", but="#F4DE9C"),
    "08_tim_khoi": dict(r=32, nen=("#F1ECF8", "#EBDDE4", 248, 246, 25), vien=("#FFFFFF", .95, 0, 2), nhan="#9079AE", net="#FFFFFF", chu=SEG, title="#3E3556", desc="#6B6180", gia="#7A5C9C", vien_gia="#8C73A8"),
    "09_do_man": dict(r=16, nen=("#7E3A40", "#58242B", 246, 249, 70), vien=("#DDBB86", .8, 8, 1.6), nhan="#E2C08B", net="#5F2A30", chu=PAL, title="#FCF3E3", desc="#EBD5CA", gia="#F5D596"),
    "10_hoa_dao": dict(r=24, nen=("#FFFAF6", "#FAE6E0", 250, 247, 70), vien=("#EBC7BE", .8, 0, 1.6), nhan="#D98A8D", net="#FFFFFF", chu=PAL, title="#6B3A3A", desc="#8A625E", gia="#B4473F"),
    "11_kinh_nau": dict(r=46, nen=("#5C463A", "#34271F", 190, 210, 75), vien=("#FFEAD2", .42, 0, 1.8), nhan="#F2CF96", net="#3B2B21", chu=SEG, title="#FFFFFF", desc="#F1E7DE", gia="#FFDDA3"),
}


def bo_tron(m, r):
    """Bo tròn các góc nhọn của một mặt nạ vẽ ở cỡ to (K lần)."""
    return m.filter(ImageFilter.GaussianBlur(r * K / 1.8)).point(lambda v: min(255, max(0, (v - 122) * 26)))


def dau_tich(d, k, x, y, r):
    d.line(k(x - .42 * r, y + .02 * r, x - .10 * r, y + .33 * r, x + .45 * r, y - .33 * r), fill=255, width=round(.17 * r * K), joint="curve")
    for a, b in ((-.42, .02), (.45, -.33)):
        d.ellipse(k(x + a * r - .085 * r, y + b * r - .085 * r, x + a * r + .085 * r, y + b * r + .085 * r), fill=255)


def gio_hang(d, k, x, y, r):
    """Xe đẩy hàng, vẽ nét."""
    n = round(.095 * r * K)
    for ds in ([(-.60, -.44), (-.40, -.44), (-.20, .22), (.42, .22)], [(-.35, -.24), (.56, -.24), (.45, .06), (-.25, .06)]):
        q = [v for a, b in ds for v in (x + a * r, y + b * r)]
        d.line(k(*q), fill=255, width=n, joint="curve")
        for a, b in ds:
            d.ellipse(k(x + a * r - .0475 * r, y + b * r - .0475 * r, x + a * r + .0475 * r, y + b * r + .0475 * r), fill=255)
    for a in (-.08, .34):
        d.ellipse(k(x + a * r - .085 * r, y + .44 * r - .085 * r, x + a * r + .085 * r, y + .44 * r + .085 * r), fill=255)


def dom_tron(q, x, y, r, ve):
    """Biểu tượng: hình tròn màu nhấn, trong có nét vẽ."""
    tron = mat_na(lambda d, k: d.ellipse(k(x - r, y - r, x + r, y + r), fill=255))
    net = mat_na(lambda d, k: ve(d, k, x, y, r))
    return [lop(mo(nhan(ImageChops.offset(tron, 0, 2).filter(ImageFilter.GaussianBlur(2.5)), ImageChops.invert(tron)), .22), (40, 24, 18)), lop(tron, rgb(q["nhan"])), lop(net, rgb(q["net"]))]


CO_NHO = {"giua": (620, 100, 0), "cuoi": (660, 150, 22), "gia": (330, 84, 0)}     # khổ thẻ (rộng, cao, chừa cho đuôi)
IC = {"giua": 27, "cuoi": 42}                                       # bán kính biểu tượng
LE_IC = 6                                                           # lề quanh ảnh biểu tượng, chừa cho bóng
R_LO = 14                                                           # bán kính miếng có lỗ xỏ dây của nhãn giá


def bieu_tuong(ten, vai):
    """Ảnh riêng của biểu tượng: dấu tích cho thẻ giữa, xe hàng cho thẻ cuối. App đặt nó vào giữa thẻ sau khi đã co kéo, nên nó không bị méo."""
    q, r = KIEU[ten], IC[vai]
    kho(2 * r + 2 * LE_IC - 2 * LE, 2 * r + 2 * LE_IC - 2 * LE)
    return chong(*dom_tron(q, W / 2, H / 2, r, dau_tich if vai == "giua" else gio_hang))


def the_nho(ten, vai, co_lo=False):
    """Thẻ nhỏ của một kiểu. vai: giua (điểm đáng mua, có dấu tích), cuoi (giá và lời nhắc giỏ hàng, có đuôi trỏ xuống góc trái), gia (nhãn giá hiện suốt video).
    co_lo: vẽ luôn lỗ xỏ dây của nhãn giá. Ảnh thẻ thì để kín, app dán lỗ vào sau khi đã co kéo cho lỗ khỏi méo."""
    q = KIEU[ten]
    kho(*CO_NHO[vai])
    hinh, r, y = q.get("hinh", bo), min(q["r"], CAO // 2 - 4), (Y0 + Y1) / 2
    if vai == "gia":                                                # nhãn treo: mép trái vát, có lỗ xỏ dây
        v = 26
        nhan_ = lambda le: bo_tron(mat_na_to(lambda d, k: d.polygon(k(X0 + v + le * .4, Y0 + le, X1 - le, Y0 + le, X1 - le, Y1 - le, X0 + v + le * .4, Y1 - le, X0 + le, Y1 - v - le * .4, X0 + le, Y0 + v + le * .4), fill=255)), max(3, min(r, 18) - le)).resize((W, H), Image.LANCZOS)
        lo = mat_na(lambda d, k: d.ellipse(k(X0 + 23, y - 8, X0 + 39, y + 8), fill=255))
        vong = mat_na(lambda d, k: d.ellipse(k(X0 + 18.5, y - 12.5, X0 + 43.5, y + 12.5), fill=255))
        m = nhan(nhan_(0), ImageChops.invert(lo)) if co_lo else nhan_(0)
        duong = lambda le, day: ImageChops.subtract(nhan_(le), nhan_(le + day))
    else:
        m, duong = hinh(r), lambda le, day: vien(hinh, r, le, day)
        if vai == "cuoi":
            duoi = bo_tron(mat_na_to(lambda d, k: d.polygon(k(X0 + 50, Y1 - 30, X0 + 104, Y1 - 30, X0 + 58, Y1 + 23), fill=255)), 4).resize((W, H), Image.LANCZOS)
            m = ImageChops.lighter(m, duoi)
            if q["vien"] and not q["vien"][2]:                      # viền ngoài thì chạy theo cả cái đuôi
                duong = lambda le, day: ImageChops.subtract(m, thu(m, day))
    c1, c2, a1, a2, goc = q["nen"]
    ds = [bong(m, .26), chuyen(m, rgb(c1), rgb(c2), a1, a2, goc)]
    if ten.startswith("07"):
        ds.append(giay(m, 4))
    if ten.startswith(("02", "11")):                                # kính: ánh sáng nhẹ hắt từ mép trên
        ds.append(lop(nhan(m, Image.fromarray(np.repeat((np.clip(1 - (np.arange(H) - Y0) / 34, 0, 1) ** 2 * 40)[:, None], W, 1).astype("uint8"))), (255, 255, 255)))
    if q["vien"]:
        mau, dam, le, day = q["vien"]
        ds.append(lop(mo(duong(le if vai != "gia" else le * .7, day), dam), rgb(mau)))
    ds += trang_tri(ten, vai) if vai != "gia" else [lop(mo(ImageChops.subtract(vong, lo), .9), rgb(q["nhan"]))] if co_lo else []
    phong, ic, co_hoa = q["chu"][0], IC.get(vai, 0), ten[:2] in ("04", "08", "10")
    to, nho_ = {"giua": (46, 36), "cuoi": (54, 40), "gia": (48, 38)}[vai]
    to, nho_ = (to + 3, nho_ + 2) if phong == "palab.ttf" else (to, nho_)                    # Palatino nhìn nhỏ hơn Segoe ở cùng cỡ
    trai, phai = {"giua": (20 + 2 * ic + 18, 52 if co_hoa else 34), "cuoi": (26 + 2 * ic + 22, 54 if co_hoa else 38), "gia": (58, 28)}[vai]
    rong, ht = RONG - trai - phai, {"giua": 60, "cuoi": 64, "gia": 60}[vai]
    o_gia = {"mau": list(rgb(q["but"])), "kieu": "but"} if q.get("but") else {"mau": list(rgb(q["vien_gia"])), "kieu": "vien"} if q.get("vien_gia") and vai == "cuoi" else None
    gia_ = [255, 255, 255] if o_gia and o_gia["kieu"] == "vien" else list(rgb(q["gia"]))
    chung = {"enabled": True, "variation": "", "uppercase": False, "stroke": 0, "can": "trai" if vai != "gia" else "giua", "nhan": gia_}
    tren, hai, tam = {"giua": 20, "cuoi": 24, "gia": 12}[vai], vai == "cuoi", round(y)
    y0 = Y0 + tren + (3 if phong == "palab.ttf" else 0)             # con số của Palatino nằm cao hơn giữa dòng
    ngang = [[X0 + trai + 30, W - (LE + max(r + 6, 110 if vai == "giua" and co_hoa or ten.startswith("07") else 0, 90 if co_hoa else 0, 34))]]
    if co_lo:
        return chong(*ds).crop((X0 + 31 - R_LO, tam - R_LO, X0 + 31 + R_LO, tam + R_LO))
    return min_giua(chong(*ds), tam, 14 if q["vien"] else 3), {
        "ten": TEN[ten], "kieu": ten[:2], "vai": vai, "co": [W, H], "gian": [[tam - 2, tam + 2]], "ngang": ngang, "cach": 2, "hep": {"giua": 280, "cuoi": 380, "gia": 170}[vai],
        **({"ic": [f"{ten}_{vai}_ic.png", X0 + (20 if vai == "giua" else 26) - LE_IC, tam - ic - LE_IC]} if ic else {"lo": [f"{ten}_gia_lo.png", X0 + 31 - R_LO, tam - R_LO]}),
        "title": {**chung, **({"o_gia": o_gia} if o_gia else {}), "font": phong, "box": [X0 + trai, y0, rong, ht], "max_size": to, "min_size": nho_, "line_height": 1.18, "color": list(rgb(q["title"]))},
        "desc": {**chung, "enabled": hai, "nhan": o_gia["mau"] if o_gia and o_gia["kieu"] == "vien" else gia_, "font": SEM, "box": [X0 + trai, y0 + ht + 2, rong, CAO - 2 * tren - ht - 2 if hai else 34], "max_size": 32, "min_size": 28, "line_height": 1.24, "color": list(rgb(q["desc"]))}}


def min_giua(im, tam, tu):
    """Làm mịn theo chiều ngang mấy hàng ở giữa thẻ, chừa viền rộng tu ở hai mép. Thẻ cao lên bằng cách kéo dài các hàng này, còn vân giấy hay hạt nhiễu thì sẽ thành sọc dọc."""
    a, x = np.asarray(im).copy(), np.arange(X0 + tu, X1 - tu)
    for c in range(4):
        a[tam - 3:tam + 3, x, c] = np.clip(np.polyval(np.polyfit(x, a[tam - 6:tam + 6, x, c].mean(0), 2), x), 0, 255).round()
    return Image.fromarray(a, "RGBA")


def mat_na_to(ve):
    """Như mat_na mà chưa thu nhỏ."""
    m = Image.new("L", (W * K, H * K), 0)
    ve(ImageDraw.Draw(m), lambda *v: [x * K for x in v])
    return m


def thu(m, day):
    """Mặt nạ lùi vào day điểm ảnh ở mọi phía."""
    to = m.resize((W * K, H * K), Image.BILINEAR).filter(ImageFilter.GaussianBlur(day * K * .8))
    return to.point(lambda v: min(255, max(0, (v - 196) * 12))).resize((W, H), Image.LANCZOS)


def trang_tri(ten, vai):
    """Hoạ tiết nhỏ ở góc phải, cho thẻ nhỏ nhận ra là cùng bộ với thẻ to."""
    so = ten[:2]
    if so == "04":
        c = 44 if vai == "giua" else 62                             # cành lá phải nằm trên đoạn co kéo ở giữa thẻ
        ve = lambda d, k: canh(d, [(X1 - 8, Y0 + c), (X1 - 10, Y0 + c * .45), (X1 - 28, Y0 + 9), (X1 - 26 - c, Y0 + 9)], 6 if c < 50 else 7, 16 if c < 50 else 18, 7 if c < 50 else 8)
        return [lop(mo(mat_na(ve), .55), rgb("#8CA27F"))]
    if so == "08":
        return [lop(mo(mat_na(lambda d, k: [sao(d, X1 - 26, Y0 + 24, 14), sao(d, X1 - 50, Y0 + 14, 6), sao(d, X1 - 12, Y0 + 39, 5)]), .8), rgb("#A996C4"))]
    if so == "07":                                                  # miếng băng keo dán chéo ở góc phải trên
        a, cx, cy = math.radians(-9), X1 - 66, Y0 + 1
        xoay = lambda x, y: ((cx + x * math.cos(a) - y * math.sin(a)) * K, (cy + x * math.sin(a) + y * math.cos(a)) * K)
        rang = [(-46 + (3 if i % 2 else 0), -13 + i * 3.7) for i in range(8)] + [(46 - (3 if i % 2 else 0), 13 - i * 3.7) for i in range(8)]
        bang = mat_na(lambda d, k: d.polygon([xoay(*v) for v in rang], fill=255))
        soc = mat_na(lambda d, k: [d.line([xoay(x, 18), xoay(x + 16, -18)], fill=255, width=4 * K) for x in range(-70, 71, 14)])
        return [lop(mo(bang, .86), rgb("#E5C9BB")), lop(mo(nhan(bang, soc), .34), (255, 255, 255))]
    if so == "10":
        hoa = [(X1 - 12, Y0 + 8, 19, 12), (X1 - 48, Y0 + 1, 12, 40)]
        canh_hoa, tam, nhuy = (mat_na(lambda d, k, f=f: [f(d, *h) for h in hoa]) for f in (canh_dao, lambda d, x, y, r, g: d.ellipse([v * K for v in (x - r * .4, y - r * .4, x + r * .4, y + r * .4)], fill=255), nhuy_dao))
        return [lop(mo(nhan(ImageChops.offset(canh_hoa, 1, 2).filter(ImageFilter.GaussianBlur(2)), ImageChops.invert(canh_hoa)), .28), (90, 40, 40)), chuyen(canh_hoa, rgb("#F4CBC9"), rgb("#EBAFB0"), 255, 255),
                lop(mo(nhan(tam.filter(ImageFilter.GaussianBlur(2.6)), canh_hoa), .55), rgb("#CF6B72")), lop(nhuy, rgb("#FFF0D2"))]
    return []


def canh_dao(d, x, y, r, quay):
    """Năm cánh của một bông đào."""
    for i in range(5):
        g = math.radians(quay + 72 * i)
        u, v, t = math.cos(g), math.sin(g), np.linspace(0, 2 * math.pi, 40)
        px, py = .60 * r + r * .50 * np.cos(t) * .92, r * .50 * np.sin(t)
        d.polygon([((x + a * u - b * v) * K, (y + a * v + b * u) * K) for a, b in zip(px, py)], fill=255)


def nhuy_dao(d, x, y, r, quay):
    for i in range(5):
        g = math.radians(quay + 36 + 72 * i)
        d.line([x * K, y * K, (x + math.cos(g) * r * .46) * K, (y + math.sin(g) * r * .46) * K], fill=255, width=max(2, round(r * .06 * K)))


if __name__ == "__main__":
    os.makedirs(RA, exist_ok=True)
    for f in os.listdir(RA):
        os.remove(os.path.join(RA, f))
    bo_popup = {}
    for v in IC:
        for t in KIEU:
            bieu_tuong(t, v).save(os.path.join(RA, f"{t}_{v}_ic.png"), optimize=True)
    for t in KIEU:
        the_nho(t, "gia", True).save(os.path.join(RA, f"{t}_gia_lo.png"), optimize=True)
    for ten, (im, q) in (*lam().items(), *((f"{t}_{v}", the_nho(t, v)) for v in CO_NHO for t in KIEU)):
        im.save(os.path.join(RA, ten + ".png"), optimize=True)
        bo_popup[ten + ".png"] = q
    with open(os.path.join(RA, "khung.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(bo_popup, fh, ensure_ascii=False, indent=1)
    print(len(bo_popup), "popup:", sum(os.path.getsize(os.path.join(RA, f)) for f in os.listdir(RA)) // 1024, "KB")
