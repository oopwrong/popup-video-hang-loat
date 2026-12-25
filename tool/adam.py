"""Giọng đọc ngay trên máy (CPU): Adam và Nữ bán hàng. Miễn phí, không cần mạng, không gửi chữ đi đâu.
Mỗi giọng là một thư mục cạnh app (giong_adam, giong_nu); mỗi lúc chỉ nạp một giọng vào RAM. Engine: VieNeu-TTS v3 Turbo (Apache 2.0) đã luyện theo giọng mẫu."""
import contextlib, copy, gc, os, re, sys, threading, wave

# ver: đổi số này khi thay bộ giọng -> cache cũ tự bỏ. nghi: kéo dài khoảng lặng giữa câu cho bằng giọng mẫu
# soat: đọc xong tự nghe lại bằng bộ dò chữ, sai chữ thì đọc lại, tối đa bấy nhiêu lần, giữ lần đúng nhất
GIONG = {"adam": dict(ten="Adam", mo_ta="Giọng nam Adam, đọc tiếng Việt", thu_muc="giong_adam", env="ADAM_DIR", ver="adam-2", nghi=1.15),
         "nu": dict(ten="Nữ bán hàng", mo_ta="Giọng nữ nhấn nhá kiểu bán hàng, đọc tiếng Việt, nhịp nhanh hơn Adam", thu_muc="giong_nu", env="NU_DIR", ver="nu-2", nghi=1.0, soat=3)}
MAC_DINH = "adam"
_BASE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
_NOI = ((), ("..", "Resources"), ("..", ".."))                             # bộ giọng nằm cạnh app; trong gói .app của Mac (app ở Contents/MacOS, giọng ở Contents/Resources); hoặc ở thư mục dự án
_FILES = ("config.json", "tokenizer.json", "vieneu_v3_heads.npz", "vieneu_backbone_shared.data", "vieneu_prefill.onnx",
          "vieneu_decode_step.onnx", "vieneu_acoustic_cached.onnx", "moss_audio_tokenizer_decode_full.onnx",
          "moss_audio_tokenizer_decode_step.onnx", "moss_audio_tokenizer_decode_shared.data", "codec_browser_onnx_meta.json", "voice.npz")
_lock, _eng, _voice, _dang = threading.Lock(), None, None, None              # _lock: giữ khi nạp, đổi, nhả bộ giọng
_ranh, _so_doc = threading.Condition(_lock), 0                             # số câu đang đọc trên bộ giọng đã nạp
_nhan = os.cpu_count() or 4
CUNG_LUC = max(1, min(3, _nhan // 4))                                      # đọc mấy câu cùng lúc. Một câu có thêm nhân CPU cũng không nhanh hơn, đọc 3 câu cùng lúc thì nhanh gấp đôi


class AdamError(Exception):
    pass


_TU = {"AI": "ây ai", "KOL": "kây ô eo", "KOC": "kây ô xi", "USB": "u ét bê"}


def sua_chu(t):
    """Viết lại vài kiểu chữ hay gặp khi bán hàng mà bộ đọc hiểu sai: 99k, 24/12, 1/2, 199k/cái, 9h-21h, link, #."""
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[#@](?=\w)", "", t)
    t = re.sub(r"(?<![\w.,])(?![248]K)(\d+(?:[.,]\d+)?)\s?[kK](?![^\W_])", r"\1 nghìn", t)      # 2K 4K 8K là độ nét, giữ nguyên
    t = re.sub(r"(\d+h\d*)\s*[-–]\s*(?=\d+h)", r"\1 đến ", t)
    t = re.sub(r"(?i)\b(sale|deal)\s+(\d{1,2})[./]\2(?![\d./])", r"\1 ngày \2/\2", t)
    t = re.sub(r"(?i)\b(đến|tới|từ|hôm|sáng|trưa|chiều|tối|đêm|trước|sau|hết|vào|sale|deal)\s+(?=(0?[1-9]|[12]\d|3[01])/(0?[1-9]|1[0-2])(?![\d/]))", r"\1 ngày ", t)
    t = re.sub(r"(?<![\d/.,])(?<!ngày )(?<!Ngày )([1-9])/([2-9]|10)(?![\d/])", lambda m: f"{m[1]} phần {m[2]}" if int(m[1]) < int(m[2]) else m[0], t)
    t = re.sub(r"(?<=[\dkKđĐgGlLn])/(?=(?:cái|chiếc|bộ|hộp|gói|chai|đôi|người|tháng|ngày|lần|suất|set|combo|sản phẩm|túi|lọ|tuýp|cuộn|kg)\b)", " một ", t)
    t = re.sub(r"(?i)\bfreeship", "free ship", t)
    t = re.sub(r"\bAI(?=\s+[A-ZÀ-ỸĐ]{2})", "ai", t)                                # câu viết HOA: "AI CŨNG MÊ" là "ai", không phải trí tuệ nhân tạo
    if any(c.islower() for c in t):
        t = re.sub(r"\b(" + "|".join(_TU) + r")\b(?!\s+[A-ZÀ-ỸĐ]{2})", lambda m: _TU[m[0]], t)
    return re.sub(r"[ \t]+", " ", t).strip()


# Chữ mà engine gốc đọc sai cố định ("sút" thành "suốt", "xù" thành "sủ"): thay bằng phiên âm đã thử nghe đúng hơn
_AM = [(re.compile(r"(?<!\S)sˈuɜt̪(?=[\s.,;:?!]|$)"), "s ˈuɜt̪"), (re.compile(r"(?<!\S)sˈu2(?=[\s.,;:?!]|$)"), "sˌu2")]


def phien_am(chunk):
    from vieneu_utils.phonemize_text import phonemize_text_with_emotions
    p = phonemize_text_with_emotions(chunk)
    for r, thay in _AM:
        p = r.sub(thay, p)
    return p


def folder(giong=None):
    """Thư mục bộ giọng, không có thì None."""
    g = GIONG[giong or MAC_DINH]
    for d in (os.environ.get(g["env"]), *(os.path.join(_BASE, *n, g["thu_muc"]) for n in _NOI)):
        if d and all(os.path.isfile(os.path.join(d, f)) for f in _FILES):
            return os.path.abspath(d)
    return None


def _chay_het_suc():
    """Windows 11 hay dồn việc của app đang thu nhỏ vào vài nhân tiết kiệm điện, đọc chậm đi cả chục lần: xin chạy đủ nhân."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
        k.SetProcessInformation(k.GetCurrentProcess(), 4, (ctypes.c_ulong * 3)(1, 1, 0), 12)     # 4 = ProcessPowerThrottling, tắt giới hạn tốc độ
    except Exception:
        pass


def _load(giong=None):
    global _eng, _voice, _dang
    giong = giong or MAC_DINH
    ten = GIONG[giong]["ten"]
    if _eng is None or _dang != giong:
        d = folder(giong)
        if not d:
            raise AdamError(f"thiếu bộ giọng {ten} (thư mục {GIONG[giong]['thu_muc']}), hãy cài lại app")
        _eng = _voice = _dang = None                       # bỏ giọng đang nạp trước, để RAM không phải chứa 2 giọng
        gc.collect()
        os.environ.setdefault("HF_HUB_OFFLINE", "1")       # không bao giờ ra mạng
        _chay_het_suc()
        try:
            import numpy as np
            from vieneu._v3_turbo_engine.onnx_runtime_lite import OnnxV3LiteEngine
            e = OnnxV3LiteEngine(checkpoint_path=d, onnx_dir=d, codec_dir=d, threads=max(1, min(4, _nhan // 2)))
        except MemoryError:
            raise AdamError(f"máy không đủ RAM trống để chạy giọng {ten} (cần khoảng 2 GB)")
        except Exception as ex:
            raise AdamError(f"không mở được giọng {ten} ({type(ex).__name__}: {str(ex)[:120]})")
        v = np.load(os.path.join(d, "voice.npz"))
        _voice = (v["speaker_emb"].astype(np.float32), v["codes"].astype(np.int64) if "codes" in v.files and v["codes"].size else None,
                  float(v["temperature"]) if "temperature" in v.files else 0.8)
        _eng, _dang = e, giong
    return _eng


@contextlib.contextmanager
def _muon(giong, stop, stopped):
    """Mượn bộ giọng để đọc một câu -> (engine, giọng). Các câu đọc cùng lúc dùng chung một bộ giọng trong RAM; câu cần giọng khác thì chờ các câu kia đọc xong mới đổi."""
    global _so_doc
    giong = giong or MAC_DINH
    with _ranh:
        while _so_doc >= CUNG_LUC or _so_doc and (_eng is None or _dang != giong):
            if stop and stop():
                raise stopped()
            _ranh.wait(0.3)
        e, v = copy.copy(_load(giong)), _voice
        _so_doc += 1
    e._lock = threading.RLock()                            # khoá riêng cho từng câu, còn mô hình thì dùng chung
    try:
        yield e, v
    finally:
        with _ranh:
            _so_doc -= 1
            _ranh.notify_all()


_chu = threading.Lock()                                    # bộ tách câu, phiên âm: làm lần lượt, rất nhanh


def keo_nghi(x, k, sr=48000):
    """Kéo dài các khoảng lặng giữa câu thêm k lần, chép tiếp nền lặng sẵn có nên không nghe ra chỗ nối."""
    import numpy as np
    h = sr // 100
    n = len(x) // h
    if n < 30 or k <= 1:
        return x
    e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))
    q = e < np.percentile(e, 95) * 10 ** (-35 / 20)
    i = np.flatnonzero(np.diff(np.r_[0, q.astype(int), 0]))
    out, last = [], 0
    for a, b in zip(i[::2], i[1::2]):
        if a > 3 and b < n - 3 and b - a >= 10:
            c, half = (a + b) * h // 2, int((b - a) * h * (k - 1) / 2)
            out += [x[last:c], x[c - half:c][::-1], x[c - half:c]]   # soi gương quanh giữa khoảng lặng: sóng vẫn liền
            last = c
    return np.concatenate(out + [x[last:]])


_TIENG = re.compile(r"(?:b|ch|c|d|đ|gh|gi|g|h|kh|k|l|m|ngh|ng|nh|n|ph|p|qu|r|s|th|tr|t|v|x)?[aăâeêioôơuưy]{1,3}(?:ch|c|m|ng|nh|n|p|t)?")


def chu_sai(x, chunk):
    """Vị trí những tiếng Việt trong chunk mà bộ dò chữ không nghe ra đúng. Không có bộ dò thì coi như đúng hết."""
    import difflib, unicodedata
    import nhan_nha as NN
    if not NN.folder():
        return set()
    try:
        W, H = NN._chu(chunk), [NN._am(w) for w, _ in NN.moc_chu(x)]
        dung = set()
        for i, _, n in difflib.SequenceMatcher(None, [NN._am(w) for w in W], H, autojunk=False).get_matching_blocks():
            dung.update(range(i, i + n))

        def viet(w):                                       # chữ nước ngoài (sale, shop) bộ dò không viết đúng được: bỏ qua
            d = unicodedata.normalize("NFD", w)
            tran = unicodedata.normalize("NFC", re.sub("[\u0300\u0301\u0303\u0309\u0323]", "", d))
            return bool(_TIENG.fullmatch(tran)) and not (re.search("(?:c|ch|p|t)$", tran) and not re.search("[\u0301\u0323]", d))
        return {i for i, w in enumerate(W) if i not in dung and viet(w)}
    except Exception as ex:
        print("adam: khong soat duoc,", type(ex).__name__, ex, file=sys.stderr)
        return set()


def synth(text, stop=None, stopped=RuntimeError, giong=None):
    """Trả về mảng float32 48 kHz. Gọi được từ nhiều luồng, tối đa CUNG_LUC câu cùng lúc."""
    g = GIONG[giong or MAC_DINH]
    with _muon(giong, stop, stopped) as (e, (emb, codes, temp)):
        import numpy as np
        from vieneu_utils.core_utils import gaps_to_silence, join_audio_chunks
        from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps
        with _chu:
            chunks, gaps = normalize_to_chunks_v3_with_gaps(sua_chu(text), max_chars=256)
            am = [phien_am(c) for c in chunks]
        if not chunks:
            raise AdamError("không có chữ nào để đọc")
        wavs = []
        for c, p in zip(chunks, am):
            if stop and stop():
                raise stopped()
            tot, truoc, lan = None, None, g.get("soat", 1)
            for _ in range(lan):
                w = np.asarray(e.infer(phonemes=p, speaker_emb=emb, ref_codes=codes, temperature=temp), np.float32).reshape(-1)
                sai = chu_sai(w, c) if lan > 1 else set()
                if tot is None or len(sai) < len(tot[0]):
                    tot = sai, w
                if not sai or sai == truoc or stop and stop():     # hai lần cùng sai một chỗ là chữ giọng này không đọc nổi
                    break
                truoc = sai
            wavs.append(tot[1])
        x = join_audio_chunks(wavs, 48000, silence_ps=gaps_to_silence(gaps))
        x = keo_nghi(x, g["nghi"])
        if len(x):                                         # giọng mẫu không có gì trên 12 kHz: cắt bỏ phần đó cho sạch
            X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / 48000)
            x = np.fft.irfft(X * np.clip((12500 - f) / 1000, 0, 1), len(x)).astype(np.float32)
        peak = float(np.abs(x).max()) if len(x) else 0.0
        if peak < 1e-4:
            raise AdamError("giọng tạo ra bị rỗng, hãy thử lại")
        return x * (0.89 / peak)


def save(text, path, stop=None, stopped=RuntimeError, giong=None, kieu=None):
    """kieu: mức nhấn bán hàng của nhan_nha ("vua", "manh"), None là đọc đều."""
    import numpy as np
    if kieu:
        import nhan_nha
        x = nhan_nha.doc(text, kieu, stop, stopped, giong)
    else:
        x = synth(text, stop, stopped, giong)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
