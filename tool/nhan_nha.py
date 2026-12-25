"""Kiểu đọc bán hàng: nhấn câu hook, giá, ưu đãi và câu kêu gọi mua trên giọng đã đọc xong. Chạy CPU, không cần mạng.
Cách làm: bộ dò chữ (Zipformer tiếng Việt, Apache 2.0) cho biết mỗi chữ nằm ở giây nào, rồi chỉ chỉnh cao độ, độ dài, độ to
ở đúng cụm cần nhấn (TD-PSOLA). Chỗ không nhấn giữ nguyên từng mẫu âm thanh nên chất giọng không đổi."""
import difflib, os, re, sys, threading, time, unicodedata

SR = 48000
GIONG = ("adam", "nu")                                    # giọng dùng được kiểu này
VER = "nhan-2"                                             # đổi khi chỉnh cách nhấn -> file giọng lưu sẵn tự bỏ
so_cum = 0                                                 # số cụm đã nhấn ở lần đọc gần nhất (để tự kiểm tra)
_SO = "không một hai ba bốn năm sáu bảy tám chín mười mươi mốt lăm tư trăm nghìn ngàn triệu tỷ rưỡi nửa lẻ linh phẩy".split()
_N = r"(?:(?:" + "|".join(_SO) + r")\s+)"
_DV = r"(?:nghìn|ngàn|triệu|đồng|ca|k|phần trăm|rưỡi)"
_GIA = _N + r"+?" + _DV + r"(?:(?<=triệu)\s+(?:" + "|".join(_SO) + r")(?=\s|$))*(?:\s+(?:đồng|rưỡi)(?=\s|$))?"
# (mẫu, mức nhấn): 3 = giá bán và ưu đãi chính, 2 = kêu gọi mua và khan hàng, 1 = từ khen, 0 = giá cũ (cố ý không nhấn)
_LUAT = [(re.compile(p), m) for p, m in (
    (r"(?:giá (?:gốc|niêm yết|cũ|thị trường|ngoài \S+)|bình thường|trước đây|ngày thường|từ)(?: (?:là|bán|tới|đến|giá|tận|hơn))* (?:" + _GIA + r"|nửa triệu)", 0),
    (r"giảm (?:ngay |sốc |sâu |thêm |đến |tới |còn )*" + _N + r"+phần trăm", 3),
    (r"(?:chỉ còn|chỉ có|chỉ|còn đúng|còn)?\s*(?:" + _GIA + r"|nửa triệu)", 3),
    (r"mua (?:\S+ ){1,3}?tặng \S+", 3),
    (r"miễn phí|free ?ship", 3),
    (r"rẻ nhất|giá sốc|sale sốc|giảm sốc|xả kho|giá hời|đồng giá|tặng kèm|hoàn tiền", 2),
    (r"(?:đặt|chốt đơn|mua|lấy|bấm|nhấn|đặt hàng|chốt) (?:ngay|liền|nhanh|luôn)(?: tay)?|nhanh tay|chốt đơn", 2),
    (r"có hạn|kẻo (?:hết|lỡ)|cuối cùng|duy nhất", 2),
    (r"(?:cực kỳ|vô cùng) \S+(?: \S+)?|(?:siêu|cực) \S+|chính hãng|mê luôn", 1))]
TOI_DA = .45                                               # nhấn quá nhiều thì không còn chỗ nào nổi: bỏ bớt từ mức thấp
# Mỗi mức: nâng cao độ (nửa cung), nới biên độ thanh điệu, kéo dài, to thêm (dB), nghỉ trước cụm (giây)
KIEU = {"vua": {3: (3.0, .25, 1.20, 4.0, .09), 2: (2.2, .18, 1.10, 3.0, .03), 1: (1.4, .12, 1.12, 1.8, .0), "nen": .95},
        "manh": {3: (4.2, .35, 1.26, 5.0, .12), 2: (3.0, .25, 1.12, 4.0, .05), 1: (2.0, .18, 1.15, 2.5, .0), "nen": .93}}
# "nen": phần không nhấn đọc nhanh hơn một chút cho có nhịp
HOOK = {"vua": (.9, .16, 1.0, 1.6, .13), "manh": (1.3, .22, 1.0, 2.2, .16)}     # câu mở đầu: đọc cao và to hơn phần sau, không rút ngắn, đọc xong ngừng một nhịp


def _chu(t):
    return re.sub(r"[^\w\s]", " ", unicodedata.normalize("NFC", t.lower())).split()


def _am(w):
    """Âm đọc giọng Bắc để so chữ dò được với chữ cần đọc."""
    for a, b in (("tr", "ch"), ("ngh", "ng"), ("gh", "g"), ("gi", "d"), ("r", "d"), ("s", "x"), ("k", "c"), ("q", "c")):
        if w.startswith(a):
            w = b + w[len(a):]
            break
    return w.replace("y", "i")


def tim_cum(chunks, danh_dau=()):
    """Trả về (danh sách chữ sẽ đọc, [(chữ đầu, chữ cuối + 1, mức)]). danh_dau: cụm người dùng tự đánh dấu *…*."""
    W, C = [], []
    for c in chunks:
        for cau in re.split(r"[.!?;:,…]+", c):             # không nhấn vắt qua dấu câu
            w = _chu(cau)
            if not w:
                continue
            s, vt = " ".join(w), len(W)
            W += w
            muc = [0] * len(w)
            luat = [(re.compile(r"(?<!\S)" + re.escape(" ".join(_chu(d))) + r"(?!\S)"), 3) for d in danh_dau if _chu(d)] + _LUAT
            for r, m in luat:
                for k in r.finditer(s):
                    t = k.group().strip()
                    if not t or (k.end() < len(s) and s[k.end()] != " ") or (k.start() and s[k.start() - 1] != " " and s[k.start()] != " "):
                        continue
                    a = len(s[:k.start()].split())
                    b = a + len(t.split())
                    if not any(muc[a:b]):
                        muc[a:b] = [m or -1] * (b - a)
                        if m:
                            C.append((vt + a, vt + b, m))
    C.sort()
    for m in (1, 2):
        for c in [c for c in reversed(C) if c[2] == m]:
            if sum(b - a for a, b, _ in C) > TOI_DA * len(W):
                C.remove(c)
    return W, C


def khop(W, moc, dai):
    """Ghép chữ cần đọc với chữ dò được -> giây bắt đầu của từng chữ (None nếu không chắc)."""
    a, b = [_am(w) for w in W], [_am(m[0]) for m in moc]
    t = [None] * (len(W) + 1)
    for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(n):
            t[i + k] = max(0.0, moc[j + k][1])
    t[-1] = dai
    return t


def _f0(x):
    """Cao độ mỗi 10 ms. Lượt 1 tìm tầm giọng (nam hay nữ), lượt 2 dò trong tầm đó để khỏi nhảy quãng tám."""
    import numpy as np
    F = _do_f0(x, 70, 450)
    if not (F > 0).any():
        return F
    m = float(np.median(F[F > 0]))
    return _do_f0(x, max(60, m / 2.1), min(500, m * 2.3))


def _do_f0(x, thap, cao):
    """Tự tương quan, 0 = không có thanh."""
    import numpy as np
    d = 6
    y = np.convolve(x, np.hanning(2 * d + 1) / np.hanning(2 * d + 1).sum(), "same")[::d]
    sr, h, n = SR // d, SR // d // 100, 2 * int(SR / d * .02)
    m = max(1, (len(y) - 2 * n) // h + 1)
    lo, hi = int(sr / cao), int(sr / thap)
    F = np.zeros(len(x) // (SR // 100) + 2)
    nen = np.sqrt((x ** 2).mean()) * .05
    w = np.hanning(2 * n)
    r0 = np.fft.irfft(np.abs(np.fft.rfft(w, 4 * n)) ** 2)[:hi + 2]
    for i in range(m):
        s = y[i * h:i * h + 2 * n]
        if len(s) < 2 * n or np.sqrt((s ** 2).mean()) < nen:
            continue
        s = (s - s.mean()) * w
        r = np.fft.irfft(np.abs(np.fft.rfft(s, 4 * n)) ** 2)[:hi + 2]
        r = r / (r[0] + 1e-12) / (r0 / r0[0])
        k = lo + int(np.argmax(r[lo:hi] - .0006 * np.arange(hi - lo)))
        if r[k] > .45:
            q = r[k - 1] - 2 * r[k] + r[k + 1]
            k += float(np.clip(.5 * (r[k - 1] - r[k + 1]) / q, -.5, .5)) if q else 0     # đỉnh thật nằm giữa hai điểm đo liền nhau, xa hơn là do nhiễu
            j = i + n // h
            if j < len(F):
                F[j] = sr / k
    G = F.copy()                                           # bỏ điểm nhảy quãng tám
    for i in np.flatnonzero(F):
        v = F[max(0, i - 4):i + 5]
        v = v[v > 0]
        if len(v) < 3 or abs(np.log2(F[i] / np.median(v))) > .35:
            G[i] = 0
    return G


def _moc_song(x, F):
    """Mốc từng chu kỳ rung thanh; đoạn vô thanh đặt mốc đều 5 ms."""
    import numpy as np
    y = np.convolve(x, np.hanning(49) / np.hanning(49).sum(), "same")
    M, V, p, truoc = [0], [False], 0, False
    dau = 1 if (np.maximum(y, 0) ** 3).sum() >= (np.maximum(-y, 0) ** 3).sum() else -1
    y = y * dau
    while True:
        f = F[min(len(F) - 1, p // (SR // 100))]
        if f > 0:
            T = SR / f
            a, b = (int(p + .8 * T), int(p + 1.2 * T)) if truoc else (int(p + .3 * T), int(p + 1.3 * T))
            if b >= len(x) - 1:
                break
            s = y[a:b] * (1 - .3 * np.abs(np.linspace(-1, 1, b - a)))
            p, truoc = a + int(np.argmax(s)), True
        else:
            p, truoc = p + SR // 200, False
            if p >= len(x) - 1:
                break
        M.append(p)
        V.append(truoc)
    return np.array(M + [len(x) - 1]), np.array(V + [False])


def psola(x, cao, dai):
    """cao: nửa cung cần nâng theo từng mẫu; dai: hệ số kéo dài theo từng mẫu."""
    import numpy as np
    x = np.asarray(x, np.float64)
    F = _f0(x)
    M, V = _moc_song(x, F)
    W = np.r_[0, np.cumsum(dai)]                           # thời gian ra ứng với từng mẫu vào
    n = int(W[-1]) + 1
    out, tong = np.zeros(n + 4096), np.zeros(n + 4096)
    D = np.diff(M)
    ra = 0.0
    while ra < n:
        vao = np.searchsorted(W, ra) - 1
        i = int(np.clip(np.searchsorted(M, vao), 1, len(M) - 1))
        if vao - M[i - 1] < M[i] - vao:
            i -= 1
        l = D[i - 1] if i > 0 else D[0]
        r = D[i] if i < len(D) else D[-1]
        l, r = int(np.clip(l, 60, 900)), int(np.clip(r, 60, 900))
        a, b, c = M[i] - l, M[i] + r, int(round(ra))
        w = np.r_[.5 - .5 * np.cos(np.pi * np.arange(l) / l), .5 + .5 * np.cos(np.pi * np.arange(r) / r)]
        s0, s1 = max(0, -a, l - c), min(l + r, len(x) - a, n + 4096 - (c - l))
        if s1 > s0:
            out[c - l + s0:c - l + s1] += x[a + s0:a + s1] * w[s0:s1]
            tong[c - l + s0:c - l + s1] += w[s0:s1]
        T = r if V[i] else r
        ra += max(40, T / (2 ** (cao[min(len(cao) - 1, max(0, vao))] / 12) if V[i] else 1))
    return (out[:n] / np.maximum(tong[:n], .35)).astype(np.float32)


def chan_dinh(y, tran=.89):
    """Ghìm riêng các đỉnh vượt trần trong khoảng 6 ms quanh nó, không hạ cả câu."""
    import numpy as np
    n = SR // 333
    e = np.abs(y)
    k = len(e) // n + 1
    g = np.pad(e, (0, k * n - len(e))).reshape(k, n).max(1)
    g = np.maximum(np.maximum(np.r_[0, g[:-1]], g), np.r_[g[1:], 0])     # nhìn trước, nhìn sau một ô
    g = np.minimum(1, tran / np.maximum(g, 1e-6))
    return (np.clip(y * np.interp(np.arange(len(y)), np.arange(k) * n + n / 2, g), -tran, tran)).astype(np.float32)


def nhan(x, W, C, t, kieu="vua", hook=0):
    """Chỉnh các cụm C (chỉ số chữ, mức) trong âm thanh x theo mốc t. Không chắc vị trí thì bỏ qua cụm đó. hook: câu mở đầu gồm mấy chữ, 0 là không nhấn câu mở đầu."""
    import numpy as np
    muc = KIEU[kieu]
    x = np.asarray(x, np.float32)
    h = SR // 200
    e = np.sqrt(np.convolve(x ** 2, np.ones(h) / h, "same"))

    def ranh(s):                                           # kéo ranh giới về chỗ nhỏ tiếng nhất quanh mốc dò được
        a, b = max(0, int((s - .09) * SR)), min(len(x), int((s + .05) * SR))
        return a + int(np.argmin(e[a:b])) if b > a + 10 else int(s * SR)
    F = _f0(x)
    st = np.where(F > 0, 12 * np.log2(np.maximum(F, 1) / (np.median(F[F > 0]) if (F > 0).any() else 1)), 0)
    cao, dai, to = np.zeros(len(x)), np.full(len(x), muc["nen"]), np.zeros(len(x))
    nghi, day = [], np.interp(np.arange(len(x)), np.arange(len(st)) * (SR // 100), np.convolve(st, np.ones(5) / 5, "same"))         # day: chỗ này đang cao hay thấp hơn tầm giọng
    if hook and t[hook] is not None and t[hook] > .5:
        up, noi, keo, db, ng = HOOK[kieu]
        j = ranh(t[hook])
        hinh = np.minimum(1, np.arange(j, 0, -1) / (.22 * SR))      # hạ về bình thường ở chữ cuối câu, để câu sau vào không bị hẫng
        cao[:j], dai[:j], to[:j] = hinh * (up + noi * np.clip(day[:j], -4, 4)), keo, hinh * db
        nghi.append((j, ng))
    for a, b, m in C:
        if t[a] is None or t[b] is None or t[b] - t[a] < .12:
            continue
        i, j = ranh(t[a]) if a else 0, ranh(t[b]) if b < len(W) else len(x)
        if j - i < SR // 10:
            continue
        up, noi, keo, db, ng = muc[m]
        k = np.linspace(0, 1, j - i)
        hinh = np.minimum(1, np.minimum(k / .12, (1 - k) / .18)) * (1 - .25 * k)     # lên nhanh, giữ, hạ dần về cuối cụm
        cao[i:j] = np.maximum(cao[i:j], hinh * (up + noi * np.clip(day[i:j], -6, 6)))
        dai[i:j] = keo
        to[i:j] = np.maximum(to[i:j], np.minimum(1, np.minimum(k / .08, (1 - k) / .12)) * db)
        if ng and a and t[a] - .02 > 0 and all(abs(i - v) > SR // 5 for v, _ in nghi):
            nghi.append((i, ng))
    q = np.hanning(2 * SR // 100 + 1)
    dai = np.convolve(np.pad(dai, SR // 100, "edge"), q / q.sum(), "valid")
    # khoảng lặng giữ nguyên độ dài, không kéo cũng không rút
    lang = np.convolve((e < np.percentile(e, 95) * .02).astype(float), np.ones(SR // 25) / (SR // 25), "same") > .95
    dai[lang] = 1
    y = psola(x * 10 ** (to / 20), cao, dai)
    if nghi:
        W2, last, P = np.cumsum(dai), 0, []
        for i, ng in sorted(nghi):
            c, n = int(W2[i]), int(ng * SR)
            f = min(240, c - last)
            truoc = y[last:c].copy()
            truoc[len(truoc) - f:] *= np.linspace(1, 0, f)
            P += [truoc, np.zeros(n, np.float32)]
            y[c:c + 240] *= np.linspace(0, 1, len(y[c:c + 240]))
            last = c
        y = np.concatenate(P + [y[last:]])
    return chan_dinh(y)


_FILES = ("encoder.int8.onnx", "decoder.onnx", "joiner.int8.onnx", "tokens.txt")
_do, _khoa = None, threading.Lock()
_BASE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
_nho = (None, 0.0, None)                                            # (hỏi ở đâu, lúc nào, câu trả lời)


def folder():
    """Thư mục bộ dò chữ, không có thì None (khi đó vẫn đọc được, chỉ là không nhấn). Bảng 300 video hỏi câu này cả nghìn lần mỗi lần vẽ, nên nhớ câu trả lời 2 giây rồi mới dò lại ổ đĩa."""
    global _nho
    hoi, nay = (os.environ.get("DO_CHU_DIR"), _BASE), time.monotonic()
    if _nho[0] != hoi or nay - _nho[1] > 2:
        co = (d for d in (hoi[0], *(os.path.join(_BASE, *n, "do_chu") for n in ((), ("..", "Resources"), ("..", "..")))) if d and all(os.path.isfile(os.path.join(d, f)) for f in _FILES))
        _nho = hoi, nay, next((os.path.abspath(d) for d in co), None)
    return _nho[2]


def moc_chu(x, dem=.3):
    """[[chữ, giây bắt đầu]] nghe được trong âm thanh 48 kHz."""
    global _do
    import numpy as np
    import sherpa_onnx
    with _khoa:
        if _do is None:
            d = folder()
            f = [os.path.join(d, n) for n in _FILES]
            _do = sherpa_onnx.OfflineRecognizer.from_transducer(*f, num_threads=min(6, os.cpu_count() or 2), decoding_method="greedy_search")
        w = np.sinc(np.arange(-48, 49) / 3 * .95) * np.hanning(97)
        y = np.convolve(np.asarray(x, np.float32), w / w.sum(), "same")[::3].astype(np.float32)
        s = _do.create_stream()
        s.accept_waveform(16000, np.concatenate([np.zeros(int(16000 * dem), np.float32), y, np.zeros(12800, np.float32)]))
        _do.decode_stream(s)
        W = []
        for t, k in zip(s.result.timestamps, s.result.tokens):
            if k.startswith(("▁", " ")) or not W:
                W.append([k.strip("▁ ").lower(), t - dem])
            else:
                W[-1][0] += k.lower()
        return [w for w in W if w[0]]


def bo_dau(text):
    """Tách dấu * người dùng đặt quanh chữ muốn nhấn: 'chỉ *hôm nay* thôi' -> ('chỉ hôm nay thôi', ['hôm nay'])."""
    return re.sub(r"\*([^*\n]+)\*", r"\1", text).replace("*", ""), [d.strip() for d in re.findall(r"\*([^*\n]+)\*", text) if d.strip()]


def ap(x, text, danh_dau=(), kieu="vua"):
    """Nhấn kiểu bán hàng lên âm thanh x đã đọc từ text. Có trục trặc gì thì trả lại x nguyên vẹn: thà không nhấn còn hơn hỏng giọng."""
    global so_cum
    import adam, cau_hook
    from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps
    so_cum = 0
    if kieu not in KIEU or not folder():
        return x
    try:
        tach = lambda t: normalize_to_chunks_v3_with_gaps(adam.sua_chu(t), max_chars=256)[0]
        W, C = tim_cum(tach(text), [" ".join(tach(d)) for d in danh_dau])
        dau = tim_cum(tach(cau_hook.cau_dau(text)))[0]
        hook = len(dau) if 3 <= len(dau) <= 22 and len(dau) < .6 * len(W) and W[:len(dau)] == dau else 0            # cả bài chỉ có một câu thì không có gì để nổi hơn
        if not C and not hook:
            return x
        t = khop(W, moc_chu(x), len(x) / SR)
        if sum(v is None for v in t) > .4 * len(t):        # nghe ra khác quá nhiều: mốc không đáng tin
            return x
        y = nhan(x, W, C, t, kieu, hook)
        so_cum = len(C)
        return y
    except Exception as e:
        print("nhan_nha: bo qua,", type(e).__name__, e, file=sys.stderr)
        return x


def doc(text, kieu="vua", stop=None, stopped=RuntimeError, giong=None):
    """Đọc chữ rồi nhấn, trả về float32 48 kHz."""
    import adam
    sach, d = bo_dau(text)
    return ap(adam.synth(sach, stop, stopped, giong), sach, d, kieu)
