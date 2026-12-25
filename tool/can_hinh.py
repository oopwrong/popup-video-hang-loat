"""Tự căn popup, cỡ chữ, màu chữ theo hình của từng video: xem vài khung trong đúng đoạn có popup, tìm chỗ ít người, ít sản phẩm, ít chữ, ít chuyển động nhất
trong vùng an toàn TikTok rồi đặt popup vào đó. Chỉ dùng numpy, chạy CPU, cùng video và cùng cài đặt thì luôn ra cùng kết quả."""
import json, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import cau_hook as H
import engine as E
import phong as P
from tien_ich import file_id

BAN = 1                                                             # đổi khi sửa cách căn, để video đã xuất bằng cách cũ được xuất lại
RONG, SO, SO_DAI = 108, 4, 10                                       # xem khung hình thu nhỏ rộng chừng này, mỗi đoạn mấy khung; nhãn hiện suốt video thì xem nhiều khung hơn
DAM = 128                                                           # điểm ảnh của popup đậm từ mức này là nhìn thấy rõ


def _doc(video, a, dai, so, w, h, *bo):
    """so khung hình nhỏ w x h rải đều trong dai giây kể từ giây a của file gốc. bo: những thứ bộ giải mã được bỏ qua cho nhanh, hình thu nhỏ nên không thấy khác."""
    ra = subprocess.run(["ffmpeg", "-v", "error", *bo, "-ss", f"{max(0.0, a):.3f}", "-t", f"{dai:.3f}", "-i", video, "-an", "-vf", f"fps={so / dai:.4f}:round=up,scale={w}:{h}:flags=area,format=rgb24", "-frames:v", str(so), "-f", "rawvideo", "-"],
                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=E.NOWIN).stdout
    n = len(ra) // (w * h * 3)
    return np.frombuffer(ra[:n * w * h * 3], np.uint8).reshape(n, h, w, 3)


def khung(video, a, b, cfg, vw, vh, nhanh=1.0, so=SO):
    """Vài khung hình nhỏ của đoạn a → b (giây trong video xuất ra), đã phóng to hay thu nhỏ y như lúc xuất. -> mảng uint8 (số khung, cao, rộng, 3), None nếu không đọc được."""
    w, h = RONG, max(16, round(RONG * vh / vw / 2) * 2)
    dai, k = max(0.2, (b - a) * nhanh), ()
    if so > SO:                                                    # cả video: chỉ giải mã các khung chính, nhanh gấp 5 lần. Khung lặp lại cho đủ số thì bỏ
        k = _doc(video, a * nhanh, dai, so, w, h, "-skip_frame", "nokey")
        k = k[[i for i in range(len(k)) if not i or (k[i] != k[i - 1]).any()]]
    if len(k) < SO:
        k = _doc(video, a * nhanh, dai, so, w, h, "-skip_frame", "noref", "-skip_loop_filter", "all")
    if not len(k):
        return None
    if P.muc(cfg):
        k = np.stack([np.asarray(P.anh(Image.fromarray(x), cfg).convert("RGB")) for x in k])
    return k


def _thuc(k):
    """Khung hình uint8 (cất trong kho nhớ cho nhẹ) → số thực từ 0 tới 1."""
    return k.astype(np.float32) / 255 if k.dtype == np.uint8 else k


def _nhoe(m, r):
    """Làm nhoè bằng trung bình ô vuông cạnh 2r + 1."""
    p = np.pad(m, r + 1, "edge").cumsum(0).cumsum(1)
    d = 2 * r + 1
    return ((p[d:, d:] - p[:-d, d:] - p[d:, :-d] + p[:-d, :-d]) / d ** 2)[:m.shape[0], :m.shape[1]]


def _chuan(m):
    return np.clip(m / max(1e-3, float(np.percentile(m, 96))), 0, 1)


def ban_do(k):
    """Bản đồ chỗ đáng xem của video, 0 là chỗ trống, 1 là chỗ có người, sản phẩm, chữ. k: các khung hình, số từ 0 tới 1."""
    y = k @ np.array([.299, .587, .114], np.float32)
    gx, gy = np.abs(np.diff(y, axis=2, append=y[:, :, -1:])), np.abs(np.diff(y, axis=1, append=y[:, -1:]))
    net = _chuan(_nhoe(np.minimum(np.hypot(gx, gy), 0.35).mean(0), 3))                       # nhiều nét: hoa văn, chữ, mặt mũi
    dong = _chuan(_nhoe(np.abs(np.diff(y, axis=0)).mean(0), 4)) if len(y) > 1 else np.zeros_like(net)
    if len(y) > 1 and np.abs(np.diff(y, axis=0)).mean() < 0.012:                             # gần như đứng yên thì chuyển động không nói lên gì
        dong *= 0.3
    r, g, b = k[..., 0], k[..., 1], k[..., 2]
    cb, cr = 128 + 255 * (-.169 * r - .331 * g + .5 * b), 128 + 255 * (.5 * r - .419 * g - .081 * b)
    da = ((cb > 77) & (cb < 127) & (cr > 134) & (cr < 172) & (y > .22)).mean(0).astype(np.float32)
    da = _nhoe(da, 3) if da.mean() < 0.42 else np.zeros_like(net)                            # cả khung ngả màu da là do nền gỗ, ánh đèn vàng
    mau = k.mean(0)
    vien = np.concatenate([mau[:3].reshape(-1, 3), mau[:, :3].reshape(-1, 3), mau[:, -3:].reshape(-1, 3)])
    khac = _chuan(_nhoe(np.linalg.norm(mau - np.median(vien, 0), axis=2), 3))                # khác hẳn màu nền ở mép khung
    h, w = net.shape
    yy, xx = np.mgrid[0:h, 0:w]
    giua = np.exp(-(((xx / w - .5) / .42) ** 2 + ((yy / h - .45) / .40) ** 2))
    return np.clip((0.42 * net + 0.20 * dong + 0.26 * da + 0.22 * khac * giua + 0.10 * giua) / 1.05, 0, 1)


def mat(k, nguong=.22):
    """Khuôn mặt trong từng khung hình: [(khung thứ mấy, x0, y0, x1, y1, độ chắc)]. Mặt là mảng màu da sáng, có tóc hay vành nón tối ngay phía trên, hai bên không còn là da.
    Nhầm sang bàn tay cũng không sao: tay thường đang cầm sản phẩm, cũng là chỗ nên né."""
    n, h, w, _ = k.shape
    r, g, b = k[..., 0], k[..., 1], k[..., 2]
    lon, y_ = k.max(3), k @ np.array([.299, .587, .114], np.float32)
    d = lon - k.min(3)
    da = (r >= lon) & (g - b > -.13 * d) & (g - b < .47 * d) & (d > .12 * lon) & (d < .58 * lon) & (lon > .27) & (r - g > .047)
    I, J, Y = (np.pad(m.astype(np.float32), ((0, 0), (1, 0), (1, 0))).cumsum(1).cumsum(2) for m in (da, lon < .30, y_ * da))

    def o(T, y0, y1, x0, x1):
        """Trung bình của T trong mọi ô có mép trên y0, mép trái x0."""
        tren, duoi = T[:, y0], T[:, y1]
        return (duoi[:, :, x1] - tren[:, :, x1] - duoi[:, :, x0] + tren[:, :, x0]) / np.maximum(1, (y1 - y0)[:, None] * (x1 - x0))
    ung = []
    for t in (.07, .09, .12, .155, .20, .26, .34, .45):             # mặt rộng bằng mấy phần khung hình
        s = max(6, round(t * w))
        c, toc, le = round(1.2 * s), max(2, round(.4 * s)), max(2, round(.35 * s))
        y, x = np.arange(toc, h - c + 1, 2), np.arange(0, w - s + 1, 2)
        if not len(y) or not len(x):
            continue
        a = o(I, y, y + c, x, x + s)
        ben = np.maximum(o(I, y, y + c, np.maximum(0, x - le), x), o(I, y, y + c, x + s, np.minimum(w, x + s + le)))
        p = a * o(J, y - toc, y, x, x + s) * (1 - ben) * (1 - o(I, y - toc, y, x, x + s)) * np.clip((o(Y, y, y + c, x, x + s) / np.maximum(.02, a) - .49) / .06, 0, 1)
        ung += [(float(p[i, u, v]), int(i), int(x[v]), int(y[u]), s, c) for i, u, v in zip(*np.nonzero(p > nguong))]
    ra = []
    for p, i, x, y, s, c in sorted(ung, reverse=True):               # mỗi khung lấy nhiều nhất 3 mặt, bỏ các ô trùng nhau
        if sum(q[0] == i for q in ra) < 3 and all(q[0] != i or abs(q[1] + q[3] - 2 * x - s) > .8 * (s + q[3] - q[1]) or abs(q[2] + q[4] - 2 * y - c) > .8 * (c + q[4] - q[2]) for q in ra):
            ra.append((i, x, y, x + s, y + c, p))
    return ra


def nen(k):
    """Hai bản đồ để chọn chỗ đặt chữ. Lớp 0: chỗ đáng xem (ban_do), lấy trung bình dưới khung chữ. Lớp 1: cái giá khi che khuôn mặt và chi tiết nổi nhất, cộng dồn dưới khung chữ,
    vì khuôn mặt nhỏ nằm dưới dải chữ rộng thì trung bình vẫn thấp. Che kín một khuôn mặt suốt các khung hình thì mất khoảng 1."""
    ban = ban_do(k)
    n = np.clip(ban - np.percentile(ban, 92), 0, None)
    gia = 0.35 * n / max(1e-6, float(n.sum()))
    for _, x0, y0, x1, y1, p in mat(k):
        a, b = max(0, y0 - (y1 - y0) // 4), y1 + max(1, (y1 - y0) // 8)                      # cả phần tóc phía trên và hở dưới cằm một chút
        o = gia[a:b, x0:x1]
        o += min(1.0, p / .32) / len(k) / o.size
    return np.stack([ban, gia])


TRONG = np.zeros((2, 16, 9), np.float32)                            # chưa có hình thì coi như chỗ nào cũng trống


def _sang(c):
    """Độ sáng tương đối theo WCAG của màu 0..1."""
    c = np.asarray(c, np.float32)
    c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return c @ np.array([.2126, .7152, .0722], np.float32)


def tuong_phan(chu, nen):
    """Độ tương phản của màu chữ (0..255) với các điểm nền (n, 3) từ 0 tới 1, tính ở chỗ khó đọc nhất."""
    a, b = float(_sang(np.array(chu[:3]) / 255)), _sang(nen)
    kho = float(np.percentile(b, 88 if a > np.median(b) else 12))
    return (max(a, kho) + .05) / (min(a, kho) + .05)


TRANG, DEN = [255, 255, 255], [34, 38, 43]


def _mau(pcfg, texts, k, cfg, vw, vh):
    """Đổi màu chữ khi chữ khó đọc trên nền của chính video này. -> {ô: {color, nhan, stroke, vien}}, ô nào đọc tốt rồi thì không có."""
    n, h, w, _ = k.shape
    ho = w / vw
    x, y, nw, nh = E.popup_rect(pcfg, vw, vh, cfg)
    anh = np.asarray(E.anh_popup(pcfg).resize((max(1, round(nw * ho)), max(1, round(nh * ho))), Image.BILINEAR), np.float32) / 255
    lop = np.zeros((h, w, 4), np.float32)
    px, py = round(x * ho), round(y * ho)
    x0, y0, x1, y1 = max(0, px), max(0, py), min(w, px + anh.shape[1]), min(h, py + anh.shape[0])
    if x1 > x0 and y1 > y0:
        lop[y0:y1, x0:x1] = anh[y0 - py:y1 - py, x0 - px:x1 - px]
    ra = {}
    for kd, (cx, cy, cw, ch) in E.khung_chu(pcfg, texts, vw, vh, cfg):
        a, b, c, d = max(0, int(cx * ho)), max(0, int(cy * ho)), min(w, int((cx + cw) * ho) + 1), min(h, int((cy + ch) * ho) + 1)
        if c <= a or d <= b:
            continue
        m = lop[b:d, a:c, 3:]
        nen = (m * lop[b:d, a:c, :3] + (1 - m) * k[:, b:d, a:c]).reshape(-1, 3)
        z = pcfg["zones"][kd]
        cu = tuong_phan(z["color"], nen)
        doi, can = {}, 3.2 if kd == "title" else 4.0
        if cu < can:
            moi = max((TRANG, DEN), key=lambda q: tuong_phan(q, nen))
            tot = tuong_phan(moi, nen)
            if tot > cu * 1.15:
                doi["color"] = moi
            if max(tot, cu) < can:                                  # nền loang lổ, màu nào cũng khó đọc: thêm viền
                doi.update(stroke=max(3, z.get("stroke", 0)), vien=DEN if sum((doi.get("color") or z["color"])[:3]) > 380 else TRANG)
        nhan = z.get("nhan")
        if nhan and not z.get("o_gia") and tuong_phan(nhan, nen) < 2.6:
            doi["nhan"] = doi.get("color") or z["color"]
        if doi:
            ra[kd] = doi
    return ra


_thay_cache = {}


def nhin_thay(pcfg):
    """Khung phần nhìn thấy của popup (x0, y0, x1, y1) theo pixel popup, và popup có dính mép dưới ảnh không (vẽ để đặt sát đáy video)."""
    khoa = (*file_id(pcfg["file"]), *E.co_popup(pcfg))
    ra = _thay_cache.get(khoa)
    if ra is None:
        if len(_thay_cache) > 500:
            _thay_cache.clear()
        a = np.asarray(E.anh_popup(pcfg).getchannel("A"))
        hang, cot = np.flatnonzero((a > DAM // 2).any(1)), np.flatnonzero((a > DAM // 2).any(0))
        ra = _thay_cache[khoa] = ((int(cot[0]), int(hang[0]), int(cot[-1]) + 1, int(hang[-1]) + 1), bool((a[-1] > DAM // 2).mean() > .5)) if len(hang) else ((0, 0, a.shape[1], a.shape[0]), False)
    return ra


def _o_can(p0, texts):
    """Phần của popup phải nằm trong vùng an toàn, theo pixel popup: thẻ có sẵn thì cả thẻ, popup tự thiết kế (có thể rộng hơn vùng an toàn) thì chỉ phần chữ.
    -> (phần đó, phần nhìn thấy, có dính mép dưới ảnh không, các khung chữ đang dùng)"""
    thay, sat_day = nhin_thay(p0)
    chu = [z["box"] for kd, z in p0["zones"].items() if z["enabled"] and (texts.get(kd) or "").strip()]
    if p0.get("thuc") or not chu:
        return thay, thay, sat_day, chu
    return (min(b[0] for b in chu), min(b[1] for b in chu), max(b[0] + b[2] for b in chu), max(b[1] + b[3] for b in chu)), thay, sat_day, chu


def ngoai_vung(pcfg, texts, cfg, vw, vh):
    """Các ô chữ đang nằm ngoài vùng an toàn TikTok, đặt theo (pcfg, cfg) của engine.bo_cuc."""
    return [kd for kd, o in E.khung_chu(pcfg, texts, vw, vh, cfg) if not E.trong_vung(o, vw, vh)]


def vao_vung(pcfg, texts, cfg, vw, vh):
    """Dời (và thu nhỏ nếu to quá) popup đang đặt theo (pcfg, cfg) vừa đủ để chữ lọt vào vùng an toàn. -> pos = [giữa ngang, mép trên, cỡ %]"""
    (ax, ay, bx, by), _ = E.vung_an_toan(vw, vh)
    pw, ph = E.co_popup(pcfg)
    x, y, nw, nh = E.khung_popup(pcfg, (pw, ph), vw, vh, cfg)
    if not ngoai_vung(pcfg, texts, cfg, vw, vh):
        return [round((x + nw / 2) / vw, 4), round(y / vh, 4), cfg["popup_scale"]]
    o, q = _o_can(pcfg, texts)[0], nw / pw
    nho = min(1.0, (bx - ax) / ((o[2] - o[0]) * q), (by - ay) / ((o[3] - o[1]) * q))
    co = max(5, int(cfg["popup_scale"] * nho)) if nho < 1 else cfg["popup_scale"]
    q, cu = E.khung_popup(pcfg, (pw, ph), vw, vh, dict(cfg, popup_scale=co))[2] / pw, q
    x, y = x + (o[0] + o[2]) / 2 * (cu - q), y + (o[1] + o[3]) / 2 * (cu - q)                  # thu nhỏ quanh tâm
    x, y = min(max(x, ax - o[0] * q), bx - o[2] * q), min(max(y, ay - o[1] * q), by - o[3] * q)
    return [round((x + pw * q / 2) / vw, 4), round(y / vh, 4), co]


def _de(o, tranh):
    """Phần diện tích của khung o = (x0, y0, x1, y1) bị các khung trong tranh đè lên, từ 0 tới 1."""
    return sum(max(0.0, min(o[2], q[2]) - max(o[0], q[0])) * max(0.0, min(o[3], q[3]) - max(o[1], q[1])) for q in tranh) / max(1.0, (o[2] - o[0]) * (o[3] - o[1]))


def can(pcfg, texts, k, cfg, vw, vh, giu=None, tranh=()):
    """Bố cục cho một video. k: các khung hình của đoạn có popup (hàm khung), None thì đặt chỗ mặc định. giu: phần người dùng đã tự chỉnh cho video này, app không đụng vào.
    tranh: các khung (x0, y0, x1, y1) đã có thứ khác nằm đó: nhãn giá, logo.
    -> rg của engine.bo_cuc, cộng thêm diem (0 là chỗ trống, 1 là che đúng chỗ đáng xem)."""
    giu = {q: v for q, v in (giu or {}).items() if q in ("pos", "doi", *E.KHO_THE)}
    k = None if k is None else _thuc(k)
    if giu.get("pos"):
        return _them_mau(giu, pcfg, texts, k, cfg, vw, vh)
    (ax, ay, bx, by), dai = E.vung_an_toan(vw, vh)
    nhan = pcfg.get("vai") == "gia"
    nen_cfg = dict(cfg, popup_scale=100 if pcfg.get("thuc") else cfg["popup_scale"])
    p0, _ = E.bo_cuc(pcfg, texts, nen_cfg, giu)
    pw, ph = E.co_popup(p0)
    o, (vx0, vy0, vx1, vy1), sat_day, chu = _o_can(p0, texts)
    ho, tich, ban = 1.0, None, None
    if k is not None:
        ban = nen(k)
        ho = ban.shape[2] / vw
        tich = np.pad(ban, ((0, 0), (1, 0), (1, 0))).cumsum(1).cumsum(2)

    def che(x0, y0, x1, y1):
        """(trung bình chỗ đáng xem dưới khung này, giá phải trả vì che mặt người và chi tiết nổi nhất)"""
        if tich is None:
            return 0.0, 0.0
        _, h, w = ban.shape
        a, b, c, d = (int(np.clip(round(v * ho), 0, t)) for v, t in ((x0, w), (y0, h), (x1, w), (y1, h)))
        tb, n = tich[:, d, c] - tich[:, b, c] - tich[:, d, a] + tich[:, b, a]
        return float(tb) / max(1, (c - a) * (d - b)), float(n)
    tot = None
    for co in ((100, 90) if p0.get("thuc") else (nen_cfg["popup_scale"],)):
        _, _, nw, nh = E.khung_popup(p0, (pw, ph), vw, vh, dict(nen_cfg, popup_scale=co))
        q = nw / pw
        ow, oh = (o[2] - o[0]) * q, (o[3] - o[1]) * q
        if sat_day and not p0.get("thuc"):                          # popup vẽ sát đáy: kéo lên là lộ mép cắt, chỉ được hạ xuống cho đỡ che
            y = min(max(vh - nh, by - o[3] * q), vh - oh * 0.5)
            xs, ys = [(vw - nw) / 2], [y]
        else:
            t0, t1 = ay - o[1] * q, by - o[3] * q                   # mép trên popup được chạy trong khoảng này
            ys = [t1] if t1 <= t0 else list(np.linspace(t0, t1, 25))
            x0, x1 = ax - o[0] * q, bx - o[2] * q
            giua = (ax + bx) / 2 - (o[0] + o[2]) / 2 * q
            if vx1 - vx0 > 0.86 * pw and nw > 0.86 * vw:            # popup rộng hết khung thì giữ cân giữa video
                xs = [(vw - nw) / 2]
            else:
                xs = [giua] if x1 - x0 < 0.05 * vw else sorted({x0, giua, x1})
            if nhan:                                                # nhãn giá đứng yên suốt video: chỉ nằm sát mép trái, phải
                xs = sorted({x0, max(x0, x1)})
        for y in ys:
            t = (y - ys[0]) / (ys[-1] - ys[0]) if len(ys) > 1 else 1.0
            thich = 0.55 * t if nhan else 0.10 * (1 - t) + 0.16 * 4 * t * (1 - t)            # nhãn giá: càng cao càng tốt. Popup: đáy vùng an toàn là chỗ quen mắt nhất, rồi tới sát trên; giữa hình thường là sản phẩm
            for x in ([*xs, dai[2] - o[2] * q] if nhan and y + o[3] * q <= dai[3] + 1 else xs):                   # dải sát mép trên rộng hơn về bên phải
                lech = (0.04 if x > giua else 0.0) if nhan else 0.05 * abs(x - giua) / vw if len(xs) > 1 else 0.0
                diem, nong = che(x + vx0 * q, y + vy0 * q, x + vx1 * q, y + vy1 * q)
                de = _de((x + vx0 * q, y + vy0 * q, x + vx1 * q, y + vy1 * q), tranh) if tranh else 0.0
                if any(0 <= y + vy0 * q - t[3] < 0.04 * vh and abs(x + vx0 * q - t[0]) > 0.02 * vw and abs(x + vx1 * q - t[2]) > 0.02 * vw for t in tranh):
                    lech += 0.06                                    # nằm ngay dưới nhãn giá hay logo thì gióng thẳng mép với nó
                gia = diem + nong + thich + lech + (0.03 if co < 100 and p0.get("thuc") else 0) + (0.5 + 3 * de if de else 0)
                if tot is None or gia < tot[0] - 1e-6:
                    tot = gia, x, y, nw, co, diem
    _, x, y, nw, co, diem = tot
    rg = {**giu, "pos": [round(float(x + nw / 2) / vw, 4), round(float(y) / vh, 4), co], "diem": round(diem, 3)}
    if not p0.get("thuc") and chu:                                  # khung chữ thò ra ngoài vùng an toàn: thu hẹp cho cân hai bên
        q, sua, bien = nw / pw, {}, (ax - x, bx - x)
        for kd, z in p0["zones"].items():
            zx, zy, zw, zh = z["box"]
            if not z["enabled"] or "box" in giu.get("doi", {}).get(kd, ()) or zx * q >= bien[0] - 2 and (zx + zw) * q <= bien[1] + 2:
                continue
            giua = zx + zw / 2
            nua = min(zw / 2, giua - bien[0] / q, bien[1] / q - giua)
            moi = [round(giua - nua), zy, round(nua * 2), zh]
            if nua * 2 >= 0.35 * zw and (E.fits(dict(z, box=moi), texts.get(kd) or "") or not E.fits(z, texts.get(kd) or "")):      # hẹp lại mà chữ tràn khung thì thôi
                sua[kd] = {"box": moi}
        if sua:
            rg["sua"] = sua
    return _them_mau(rg, pcfg, texts, k, cfg, vw, vh)


def _them_mau(rg, pcfg, texts, k, cfg, vw, vh):
    """Thêm phần đổi màu chữ cho dễ đọc trên hình của video, trừ ô mà người dùng đã tự chọn màu."""
    if k is not None:
        p1, c1 = E.bo_cuc(pcfg, texts, cfg, rg)
        for kd, d in _mau(p1, texts, k, c1, vw, vh).items():
            tu_chon = rg.get("doi", {}).get(kd, {})
            if "color" not in tu_chon:
                rg.setdefault("sua", {}).setdefault(kd, {}).update({q: v for q, v in d.items() if q not in tu_chon})
    return rg


# ------------------------------------------------------------------ nhớ kết quả
_nho, _nho_khung, _cho = {}, {}, threading.Lock()                    # xuất nhiều video cùng lúc thì nhiều luồng cùng ghi vào đây


def khoa(video, a, b, nhanh, pcfg, texts, cfg, giu=None, tranh=()):
    """Dấu của một lần căn: đổi món nào trong này thì phải căn lại."""
    return json.dumps([file_id(video), round(a * nhanh, 2), round(b * nhanh, 2), P.muc(cfg), cfg["zoom_nen"] if P.muc(cfg) < 0 else "", {q: v for q, v in pcfg.items() if q not in ("on", "ten")},
                       [(texts.get(q) or "").strip() for q in E.KINDS], cfg["popup_scale"], giu, [[round(v) for v in o] for o in tranh]], sort_keys=True, ensure_ascii=False)


def da_can(kh):
    return _nho.get(kh)


def _ghi(kho, k, v, day):
    """Ghi vào kho nhớ, đầy thì bỏ cái cũ nhất."""
    with _cho:
        while len(kho) >= day:
            kho.pop(next(iter(kho)))
        kho[k] = v


def _lay(video, a, b, nhanh, cfg, vw, vh, so):
    """Như hàm khung, nhưng đoạn đã đọc rồi thì lấy trong kho nhớ."""
    kk = (*file_id(video), round(a * nhanh, 2), round(b * nhanh, 2), P.muc(cfg), cfg["zoom_nen"], so)
    k = _nho_khung.get(kk)
    if k is None:
        k = khung(video, a, b, cfg, vw, vh, nhanh, so)
        if k is not None:
            _ghi(_nho_khung, kk, k, 96)
    return k


def _may_khung(pcfg):
    return SO_DAI if pcfg.get("vai") == "gia" else SO


def doan_doc(ds, doan, cfg):
    """[(a, b, số khung)] các đoạn của video phải xem hình để tự căn. ds, doan: như hàm xep."""
    return [(*doan[s], _may_khung(ds[s][0])) for s in doan if s in ds and E.cfg_cua(cfg, s)["popup_pos"] == E.TU_CAN]


def doc_truoc(video, doc, nhanh, cfg, vw, vh, hook=None):
    """Đọc cùng lúc hình của mọi đoạn sắp căn vào kho nhớ, khỏi đọc lần lượt. doc: kết quả của doan_doc; hook: giây câu hook bắt đầu hiện, None nếu không có."""
    viec = [lambda a=a, b=b, so=so: _lay(video, a, b, nhanh, cfg, vw, vh, so) for a, b, so in doc]
    if hook is not None:
        viec.append(lambda: nen_hook(video, hook, nhanh, cfg, vw, vh))
    if len(viec) > 1:
        with ThreadPoolExecutor(len(viec)) as ex:
            list(ex.map(lambda f: f(), viec))


def can_video(video, a, b, nhanh, pcfg, texts, cfg, vw, vh, giu=None, tranh=()):
    """Căn popup cho đoạn a → b (giây trong video xuất ra) của một video. Khung xem trước và lúc xuất cùng gọi hàm này nên ra y như nhau."""
    kh = khoa(video, a, b, nhanh, pcfg, texts, cfg, giu, tranh)
    rg = _nho.get(kh)
    if rg is None:
        rg = can(pcfg, texts, _lay(video, a, b, nhanh, cfg, vw, vh, _may_khung(pcfg)), cfg, vw, vh, giu, tranh)
        _ghi(_nho, kh, rg, 3000)
    return rg


_nho_nen = {}


def nen_hook(video, a, nhanh, cfg, vw, vh, chi_nho=False):
    """Bản đồ chọn chỗ đặt chữ (hàm nen) của mấy giây đầu, lúc câu hook đang hiện. Không theo độ dài câu: sửa chữ thì khỏi đọc lại video. chi_nho: chưa có sẵn thì trả về None."""
    kk = (*file_id(video), round(a * nhanh, 2), round(nhanh, 3), P.muc(cfg), cfg["zoom_nen"])
    ban = _nho_nen.get(kk)
    if ban is None and not chi_nho:
        k = khung(video, a, a + H.GIAY, cfg, vw, vh, nhanh)
        ban = nen(_thuc(k)) if k is not None else TRONG
        _ghi(_nho_nen, kk, ban, 64)
    return ban


def cho_chu(ban, vw, vh, w, h, tranh=()):
    """Chỗ đặt một khối chữ rộng w, cao h ở giữa vùng an toàn sao cho ít che hình nhất, ưu tiên phía trên vì mắt nhìn từ trên xuống. -> (x, y) mép trên trái.
    tranh: các khung (x0, y0, x1, y1) đã có thứ khác nằm đó."""
    (ax, ay, bx, by), _ = E.vung_an_toan(vw, vh)
    x, ho, tot = (ax + bx - w) / 2, ban.shape[2] / vw, None
    for y in np.linspace(ay, max(ay, by - h), 25):
        o = ban[:, int(y * ho):max(int(y * ho) + 1, round((y + h) * ho)), max(0, int(x * ho)):max(1, round((x + w) * ho))]
        de = _de((x, y, x + w, y + h), tranh)
        gia = float(o[0].mean()) + float(o[1].sum()) + 0.30 * (y - ay) / max(1, by - ay) + (0.5 + 3 * de if de else 0)
        if tot is None or gia < tot[0] - 1e-6:
            tot = gia, y
    return round(x), round(float(tot[1]))


# ------------------------------------------------------------------ xếp mọi popup của một video
def khung_thay(q, cfg, vw, vh):
    """(x, y, rộng, cao) phần nhìn thấy của popup trên video, bỏ lề trong suốt quanh ảnh."""
    x, y, w, _ = E.popup_rect(q, vw, vh, cfg)
    (a, b, c, d), k = nhin_thay(q)[0], w / E.co_popup(q)[0]
    return x + a * k, y + b * k, (c - a) * k, (d - b) * k


def xep(ds, doan, cfg, vw, vh, can_):
    """Đặt mọi popup của một video. Nhãn hiện suốt video đặt trước, rồi các popup khác né nó và né logo (hàm ne).
    ds: {phần: (popup, chữ, phần người dùng chỉnh riêng)}, doan: lịch hiện (engine.cac_doan), can_(phần, a, b, popup, chữ, cài đặt, chỉnh riêng, tranh) → bố cục tự căn.
    -> {phần: (popup, cài đặt, a, b)}. Khung xem trước và lúc xuất cùng gọi hàm này."""
    tranh, ra = ne({}, cfg, vw, vh), {}
    for s in sorted((s for s in E.SEGS if s in doan and s in ds), key=lambda s: s != "all"):
        (p, chu, rg), (a, b), c = ds[s], doan[s], E.cfg_cua(cfg, s)
        q, c = E.bo_cuc(p, chu, c, can_(s, a, b, p, chu, c, rg, tuple(tranh)) if c["popup_pos"] == E.TU_CAN else rg)
        ra[s] = q, c, a, b
        if s == "all":
            tranh = ne(ra, cfg, vw, vh)
    return ra


def ne(xep_, cfg, vw, vh):
    """Các khung (x0, y0, x1, y1) có mặt suốt video mà thứ khác không được đè lên: logo và nhãn giá. xep_: kết quả của hàm xep."""
    lg, ra, le = E.logo_rect(cfg, vw, vh), [], 0.012 * vw
    if lg:
        ra.append((lg[0], lg[1], lg[0] + lg[2], lg[1] + lg[3]))
    if "all" in xep_:
        x, y, w, h = khung_thay(*xep_["all"][:2], vw, vh)
        ra.append((x - le, y - le, x + w + le, y + h + le))
    return ra


def dat_hook(ban, hk, kieu, xep_, cfg, vw, vh):
    """Câu hook trên hình. ban: kết quả của nen_hook; hk: kết quả của cau_hook.lich; kieu: kiểu thẻ popup của video, để cùng tông màu. -> (ảnh, x, y, khung phần nhìn thấy (x, y, rộng, cao))"""
    im, bong = H.ve(hk[0], kieu, vw, vh)
    w, h = im.width - 2 * bong, im.height - 2 * bong
    x, y = cho_chu(ban, vw, vh, w, h, ne(xep_, cfg, vw, vh))
    x0, y0 = x - bong, y - bong
    if x0 < 0 or y0 < 0:                                            # bóng thò ra mép khung
        im = im.crop((max(0, -x0), max(0, -y0), im.width, im.height))
    return im, max(0, x0), max(0, y0), (x, y, w, h)
