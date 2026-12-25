"""Vẽ các bộ biểu tượng nhỏ có sẵn vào tool/bieu_tuong/<bộ>/: nét trắng mảnh, lòng trong mờ như kính, bóng rất nhẹ để cảnh sáng vẫn thấy.
Chạy lại khi đổi nét vẽ: python ve_bieu_tuong.py"""
import math, os, re, shutil
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bieu_tuong")
CO, LAN = 220, 4                                                    # cỡ ảnh xuất ra và số lần vẽ to hơn rồi thu lại cho mịn
LE = 14                                                             # lề (theo thước 100) chừa cho bóng
TRANG, KEM, HONG, VANG = (255, 255, 255), (255, 250, 238), (255, 228, 233), (255, 236, 190)


def duong(d):
    """Đường kiểu SVG, toạ độ tuyệt đối, chỉ có M L C Q Z -> [[điểm…], …]."""
    ra, nay = [], []
    for lenh, so in re.findall(r"([MLCQZ])([^MLCQZ]*)", d):
        v = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", so)]
        if lenh == "M":
            nay = [(v[0], v[1])]
            ra.append(nay)
            v = v[2:]
            lenh = "L"
        if lenh == "Z":
            nay.append(nay[0])
        elif lenh == "L":
            for i in range(0, len(v), 2):
                (x0, y0), (x1, y1) = nay[-1], (v[i], v[i + 1])
                n = max(1, int(math.hypot(x1 - x0, y1 - y0)))
                nay += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(1, n + 1)]
        else:
            b = 6 if lenh == "C" else 4
            for i in range(0, len(v), b):
                p = [nay[-1], *[(v[i + j], v[i + j + 1]) for j in range(0, b, 2)]]
                for k in range(1, 41):
                    t, q = k / 40, p
                    while len(q) > 1:
                        q = [(a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t) for a, c in zip(q, q[1:])]
                    nay.append(q[0])
    return ra


def tron(x, y, rx, ry=None, goc=0, tu=0, den=360):
    """Hình bầu dục hoặc cung tròn, xoay goc độ."""
    ry, g = ry or rx, math.radians(goc)
    ra = []
    for i in range(61):
        a = math.radians(tu + (den - tu) * i / 60)
        u, v = rx * math.cos(a), ry * math.sin(a)
        ra.append((x + u * math.cos(g) - v * math.sin(g), y + u * math.sin(g) + v * math.cos(g)))
    return [ra]


def xoay(ds, goc, x=50, y=50, k=1.0, dx=0, dy=0):
    """Xoay quanh (x, y), phóng k lần rồi dời đi."""
    g = math.radians(goc)
    return [[(x + ((a - x) * math.cos(g) - (b - y) * math.sin(g)) * k + dx, y + ((a - x) * math.sin(g) + (b - y) * math.cos(g)) * k + dy) for a, b in d] for d in ds]


class Ve:
    """Một biểu tượng trên thước 100 x 100."""

    def __init__(self, mau=TRANG, net=4.4):
        self.n = CO * LAN
        self.vach, self.long_, self.mau, self.net = Image.new("L", (self.n, self.n), 0), Image.new("L", (self.n, self.n), 0), mau, net

    def _p(self, ds):
        k = self.n / (100 + 2 * LE)
        return [[((x + LE) * k, (y + LE) * k) for x, y in d] for d in ds], k

    def ke(self, d, w=None, dam=255):
        """Kẻ nét tròn đầu."""
        ds, k = self._p(duong(d) if isinstance(d, str) else d)
        lop = Image.new("L", self.vach.size, 0)
        ve, r = ImageDraw.Draw(lop), (w or self.net) * k / 2
        for p in ds:
            ve.line(p, fill=dam, width=round(2 * r), joint="curve")
            for x, y in p:
                ve.ellipse([x - r, y - r, x + r, y + r], fill=dam)
        self.vach = ImageChops.lighter(self.vach, lop)
        return self

    def to(self, d, dam=60):
        """Tô lòng mờ như kính. dam 255 là tô đặc."""
        ds, _ = self._p(duong(d) if isinstance(d, str) else d)
        lop = Image.new("L", self.vach.size, 0)
        for p in ds:
            ImageDraw.Draw(lop).polygon(p, fill=dam)
        self.long_ = ImageChops.lighter(self.long_, lop)
        return self

    def hinh(self, d, dam=60, w=None):
        return self.to(d, dam).ke(d, w)

    def khoet(self, d, w=0):
        """Xoá một mảng, để hình nằm trước không bị nét phía sau cắt ngang."""
        ds, k = self._p(duong(d) if isinstance(d, str) else d)
        lop = Image.new("L", self.vach.size, 255)
        ve = ImageDraw.Draw(lop)
        for p in ds:
            ve.polygon(p, fill=0)
            if w:
                ve.line(p, fill=0, width=round(w * k), joint="curve")
        self.vach, self.long_ = ImageChops.multiply(self.vach, lop), ImageChops.multiply(self.long_, lop)
        return self

    def anh(self):
        a = ImageChops.lighter(self.vach, self.long_).resize((CO, CO), Image.LANCZOS)
        bong = ImageChops.lighter(self.vach, self.long_.point(lambda v: v // 2)).resize((CO, CO), Image.LANCZOS)
        rong = bong.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 0.62)))
        sat = bong.filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.30))
        ra = Image.new("RGBA", (CO, CO), (38, 30, 34, 0))
        ra.putalpha(ImageChops.lighter(rong, sat))
        lop = Image.new("RGBA", (CO, CO), self.mau + (0,))
        lop.putalpha(a)
        ra.alpha_composite(lop)
        return ra


LAP = "M50 4 Q55 45 96 50 Q55 55 50 96 Q45 55 4 50 Q45 45 50 4 Z"         # sao bốn cánh
TIM = "M50 88 C20 66 6 48 8 30 C10 14 22 8 32 9 C41 10 47 16 50 24 C53 16 59 10 68 9 C78 8 90 14 92 30 C94 48 80 66 50 88 Z"


def sao5(r=46, trong=0.5, x=50, y=52):
    p = [(x + (r if i % 2 == 0 else r * trong) * math.sin(math.pi * i / 5), y - (r if i % 2 == 0 else r * trong) * math.cos(math.pi * i / 5)) for i in range(10)]
    ra = []                                                         # bo tròn đầu cánh
    for i, (a, b) in enumerate(p):
        (px, py), (nx, ny) = p[i - 1], p[(i + 1) % 10]
        t = 0.24 if i % 2 == 0 else 0.10
        s0, s1 = (a + (px - a) * t, b + (py - b) * t), (a + (nx - a) * t, b + (ny - b) * t)
        ra += [((1 - u) ** 2 * s0[0] + 2 * u * (1 - u) * a + u * u * s1[0], (1 - u) ** 2 * s0[1] + 2 * u * (1 - u) * b + u * u * s1[1]) for u in [j / 8 for j in range(9)]]
    return [ra + [ra[0]]]


def canh_hoa(n, r, rong, x=50, y=50, lech=0, khoet=0.0):
    """n cánh hoa bầu, mỗi cánh một đường riêng. khoet: lõm đầu cánh như hoa đào."""
    c = f"M50 50 C{50 - rong} {50 - r * 0.45:.1f} {50 - rong * 0.86:.1f} {50 - r:.1f} {50 - rong * 0.18:.1f} {50 - r:.1f} Q50 {50 - r * (1 - khoet):.1f} {50 + rong * 0.18:.1f} {50 - r:.1f} C{50 + rong * 0.86:.1f} {50 - r:.1f} {50 + rong} {50 - r * 0.45:.1f} 50 50 Z"
    return [p for i in range(n) for p in xoay(duong(c), lech + 360 * i / n, dx=x - 50, dy=y - 50)]


def hoa(v, n, r, rong, x=50, y=50, lech=0, khoet=0.0, nhuy=4.5, w=None, tua=False):
    for c in canh_hoa(n, r, rong, x, y, lech, khoet):
        v.hinh([c], 70, w)
    v.khoet(tron(x, y, nhuy + 2.2)).to(tron(x, y, nhuy), 255)
    if tua:
        for i in range(n):
            g = math.radians(lech + 360 * (i + 0.5) / n)
            v.ke([[(x + math.sin(g) * (nhuy + 4), y - math.cos(g) * (nhuy + 4)), (x + math.sin(g) * r * 0.52, y - math.cos(g) * r * 0.52)]], 2.2).to(tron(x + math.sin(g) * r * 0.56, y - math.cos(g) * r * 0.56, 2.3), 255)
    return v


def la(v, x, y, goc, dai=26, rong=10, dam=70, gan=False):
    """Một chiếc lá mọc từ (x, y) về hướng goc (0 là lên trên)."""
    d = xoay(duong(f"M50 50 C{50 - rong} {50 - dai * 0.3:.1f} {50 - rong * 0.8:.1f} {50 - dai * 0.8:.1f} 50 {50 - dai} C{50 + rong * 0.8:.1f} {50 - dai * 0.8:.1f} {50 + rong} {50 - dai * 0.3:.1f} 50 50 Z"), goc, dx=x - 50, dy=y - 50)
    v.hinh(d, dam)
    if gan:
        v.ke(xoay([[(50, 50), (50, 50 - dai * 0.7)]], goc, dx=x - 50, dy=y - 50), 2.2)
    return v


def bo_lap_lanh():
    yield "sao_bon_canh", Ve().to(LAP, 255)
    v = Ve().to(xoay(duong(LAP), 0, k=0.66, dx=-12, dy=8), 255)
    yield "ba_dom", v.to(xoay(duong(LAP), 0, k=0.30, dx=30, dy=-28), 255).to(xoay(duong(LAP), 0, k=0.20, dx=33, dy=22), 255)
    yield "ngoi_sao", Ve().hinh(sao5(), 70)
    v = Ve()
    for i in range(8):
        g, (a, b) = math.pi * i / 4, (16, 44) if i % 2 == 0 else (19, 32)
        v.ke([[(50 + math.sin(g) * a, 50 - math.cos(g) * a), (50 + math.sin(g) * b, 50 - math.cos(g) * b)]], 4.4)
    yield "tia_sang", v.to(tron(50, 50, 4.6), 255)
    yield "trang_non", Ve().hinh("M60 10 C36 12 18 30 18 53 C18 76 37 92 59 91 C70 90 79 85 84 77 C62 79 45 66 44 46 C43 31 49 19 60 10 Z", 70).to(xoay(duong(LAP), 0, k=0.24, dx=24, dy=-14), 255)
    v = Ve().hinh(xoay(sao5(27, 0.5, 50, 50), -14, k=1, dx=17, dy=-15), 90)
    yield "sao_bang", v.ke("M44 52 Q28 62 10 84", 3.6).ke("M54 62 Q44 70 34 86", 3.6).ke("M34 46 Q22 52 10 64", 3.6)
    v = Ve()
    for x, y, r, dam in ((38, 56, 27, 48), (70, 32, 17, 62), (76, 72, 9, 90)):
        v.hinh(tron(x, y, r), dam, 3.4)
    yield "vong_sang", v


def bo_hoa_la():
    yield "hoa_cuc", hoa(Ve(net=3.8), 9, 44, 9.5, nhuy=7.5)
    yield "hoa_nam_canh", hoa(Ve(), 5, 44, 24, nhuy=6)
    v = Ve(net=3.8).ke("M20 94 C34 74 52 52 80 14", 3.8)
    for x, y, g, d in ((31, 78, -62, 25), (31, 78, 88, 25), (45, 60, -50, 26), (45, 60, 100, 26), (59, 42, -38, 24), (59, 42, 110, 24), (78, 17, 36, 22)):
        la(v, x, y, g, d, 8.5)
    yield "canh_la", v
    v = Ve()
    yield "chiec_la", la(v, 24, 84, 42, 92, 27, 60, True).ke("M24 84 L12 96")
    v = Ve().hinh("M50 56 C30 56 24 38 28 12 C36 15 42 21 44 25 C45 17 48 11 50 8 C52 11 55 17 56 25 C58 21 64 15 72 12 C76 38 70 56 50 56 Z", 70).ke("M50 56 L50 96")
    yield "tulip", la(la(v, 50, 92, -38, 34, 9), 50, 86, 40, 32, 9)
    v = Ve()
    for x, y, g, d in ((30, 46, -34, 34), (74, 40, 40, 28), (56, 92, 12, 34)):
        la(v, x, y, g, d, 13, 90)
    yield "canh_roi", v
    v = Ve(net=3.8).ke("M50 96 C48 70 50 44 56 10", 3.8)
    for x, y, r in ((36, 80, 10), (66, 72, 10.5), (35, 56, 10.5), (68, 48, 10), (41, 32, 9.5), (70, 25, 8.5), (55, 11, 7.5)):
        v.khoet(tron(x, y, r), 2).hinh(tron(x, y, r), 80)
    yield "bach_dan", v


def bo_no_tim():
    yield "trai_tim", Ve(HONG).hinh(TIM, 70)
    yield "tim_dac", Ve(HONG).to(xoay(duong(TIM), -10, k=0.86), 255)
    v = Ve(HONG).hinh(xoay(duong(TIM), 14, k=0.62, dx=17, dy=-16), 70)
    nho = xoay(duong(TIM), -14, k=0.56, dx=-19, dy=19)
    yield "hai_tim", v.khoet(nho, 7).to(nho, 255)
    v = Ve(HONG).hinh("M44 44 C32 22 12 16 8 24 C3 36 5 54 10 62 C15 68 34 60 44 50 Z", 70).hinh("M56 44 C68 22 88 16 92 24 C97 36 95 54 90 62 C85 68 66 60 56 50 Z", 70)
    v.ke("M44 45 C34 40 26 38 20 40", 2.6).ke("M56 45 C66 40 74 38 80 40", 2.6).ke("M46 56 C42 70 34 82 24 90 L36 88 L40 96", 4).ke("M54 56 C58 70 66 82 76 90 L64 88 L60 96", 4)
    nut = "M43 41 Q50 37 57 41 Q60 48 57 55 Q50 59 43 55 Q40 48 43 41 Z"
    yield "no", v.khoet(nut, 4).hinh(nut, 150)
    v = Ve(HONG).hinh("M12 28 Q12 22 18 22 L82 22 Q88 22 88 28 L88 74 Q88 80 82 80 L18 80 Q12 80 12 74 Z", 60).ke("M14 26 L50 54 L86 26")
    t = xoay(duong(TIM), 0, k=0.30, dy=6)
    yield "thu_tim", v.khoet(t, 9).to(t, 255)
    v = Ve(HONG).hinh(xoay(duong(TIM), 0, k=0.72, dy=-14), 70).ke("M50 63 C44 72 58 78 50 87 C47 91 49 95 52 97", 3.2).ke("M32 24 C29 28 28 33 29 38", 3)
    yield "bong_tim", v


def bo_thoi_trang():
    yield "moc_ao", Ve(KEM).ke("M50 38 L50 32 C50 27 60 27 60 19 C60 12 54 9 49 9 C43 9 39 13 39 18").hinh("M50 38 L92 68 Q97 74 89 76 L11 76 Q3 74 8 68 Z", 55)
    yield "vay", Ve(KEM).hinh("M36 8 L40 24 Q50 30 60 24 L64 8 L70 10 L68 30 Q64 38 64 44 L84 86 Q50 98 16 86 L36 44 Q36 38 32 30 L30 10 Z", 60).ke("M36 45 Q50 50 64 45", 3).ke("M42 56 L35 86", 2.4).ke("M58 56 L65 86", 2.4)
    yield "ao", Ve(KEM).hinh("M36 14 Q50 27 64 14 L78 19 L95 38 L80 50 L74 44 L74 88 Q50 92 26 88 L26 44 L20 50 L5 38 L22 19 Z", 60)
    yield "tui", Ve(KEM).ke("M33 38 C33 6 67 6 67 38").khoet("M16 36 L84 36 L90 90 L10 90 Z").hinh("M20 36 L80 36 Q84 36 84.500 40 L90 84 Q90 91 83 91 L17 91 Q10 91 10 84 L15.500 40 Q16 36 20 36 Z", 60).to(tron(33, 47, 2.9), 255).to(tron(67, 47, 2.9), 255).ke("M33 50 C34 66 66 66 67 50", 3)
    yield "guoc", Ve(KEM).hinh("M10 22 C15 42 24 52 42 60 C58 67 78 68 91 76 Q95 82 90 84 L58 84 C42 84 32 74 24 62 L21 86 L14 86 L13 48 C10 40 8 30 10 22 Z", 65)
    v = Ve(KEM).hinh("M8 40 L42 40 Q45 64 26 66 Q9 66 8 40 Z", 110).hinh("M58 40 L92 40 Q91 66 74 66 Q55 64 58 40 Z", 110)
    yield "kinh", v.ke("M42 44 Q50 36 58 44").ke("M16 47 L24 47", 2.8).ke("M66 47 L74 47", 2.8)
    yield "non", Ve(KEM).hinh("M28 58 C28 26 40 20 50 24 C60 20 72 26 72 58", 60).hinh("M4 62 C14 52 24 58 28 60 Q50 68 72 60 C76 58 86 52 96 62 C84 78 16 78 4 62 Z", 60).ke("M29 50 Q50 58 71 50", 3.2)
    v = Ve(KEM).hinh(tron(50, 50, 40), 60).ke(tron(50, 50, 28), 2.6)
    for x, y in ((42, 42), (58, 42), (42, 58), (58, 58)):
        v.to(tron(x, y, 4.2), 255)
    yield "cuc_ao", v


def bo_tet():
    yield "hoa_mai", hoa(Ve(VANG), 5, 45, 23, nhuy=4.5, tua=True)
    yield "hoa_dao", hoa(Ve(HONG), 5, 45, 23, khoet=0.20, nhuy=4.5, tua=True)
    v = Ve(VANG).ke("M50 4 L50 16").hinh("M37 16 L63 16 L63 23 L37 23 Z", 120, 3.6).hinh("M37 23 C8 27 8 65 37 69 L63 69 C92 65 92 27 63 23 Z", 60).hinh("M37 69 L63 69 L63 76 L37 76 Z", 120, 3.6)
    yield "long_den", v.ke("M44 23 C31 34 31 58 44 69", 2.8).ke("M56 23 C69 34 69 58 56 69", 2.8).ke("M43 78 L43 92", 2.8).ke("M50 78 L50 97", 2.8).ke("M57 78 L57 92", 2.8)
    v = Ve(VANG).hinh("M22 12 Q22 6 28 6 L72 6 Q78 6 78 12 L78 88 Q78 94 72 94 L28 94 Q22 94 22 88 Z", 60).ke("M23 24 Q50 48 77 24", 3.6)
    yield "li_xi", v.khoet(tron(50, 55, 14), 3).hinh(tron(50, 55, 13), 90, 3.6).hinh("M45.500 50.500 L54.500 50.500 L54.500 59.500 L45.500 59.500 Z", 0, 2.8)
    v = Ve(VANG).hinh("M20 12 L80 12 Q88 12 88 20 L88 80 Q88 88 80 88 L20 88 Q12 88 12 80 L12 20 Q12 12 20 12 Z", 60)
    for t in (34, 41, 59, 66):
        v.ke(f"M{t} 13 L{t} 87", 2.6).ke(f"M13 {t} L87 {t}", 2.6)
    yield "banh_chung", v
    yield "dong_xu", Ve(VANG).hinh(tron(50, 50, 42), 55).ke(tron(50, 50, 33), 2.4).khoet("M39 39 L61 39 L61 61 L39 61 Z").ke("M39 39 L61 39 L61 61 L39 61 Z", 3.8)
    may = "M14 72 C2 70 2 52 16 51 C14 34 36 28 43 41 C48 28 70 30 70 47 C82 42 94 52 90 63 C88 71 80 73 74 72 Z"
    yield "may", Ve(VANG).hinh(may, 60).ke("M30 58 C30 50 42 50 42 58 C42 63 35 63 35 58", 3).ke("M58 60 C58 51 71 51 71 60 C71 65 64 65 64 60", 3)
    v = Ve(HONG).ke("M8 90 C26 74 40 70 58 52 C68 42 78 30 92 22", 4).ke("M42 68 C40 54 44 44 38 32", 3.4)
    for x, y, r in ((66, 44, 19), (30, 26, 16)):
        v.khoet(canh_hoa(5, r + 1, r * 0.55, x, y, 12, 0.16), 3)
        hoa(v, 5, r, r * 0.52, x, y, 12, 0.16, 2.6, 3)
    yield "canh_dao", v.to(tron(90, 20, 5), 255).to(tron(40, 88, 4.5), 255).to(tron(20, 70, 4), 255).ke("M26 76 L20 70", 3).ke("M44 74 L40 88", 3)


BO = {"lap_lanh": bo_lap_lanh, "hoa_la": bo_hoa_la, "no_tim": bo_no_tim, "thoi_trang": bo_thoi_trang, "tet": bo_tet}


def main():
    for ten, bo in BO.items():
        d = os.path.join(RA, ten)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        for i, (t, v) in enumerate(bo(), 1):
            v.anh().save(os.path.join(d, f"{i:02d}_{t}.png"), optimize=True)
        print(ten, len(os.listdir(d)))


if __name__ == "__main__":
    main()
