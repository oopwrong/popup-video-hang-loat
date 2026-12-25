"""Giọng đọc AI: Adam và Nữ bán hàng (chạy ngay trên máy), Edge TTS (miễn phí) hoặc ElevenLabs (API key của người dùng). Lưu lại file .wav để lần sau khỏi tạo lại."""
import asyncio, functools, gc, hashlib, os, re, subprocess, threading, time, unicodedata, uuid, wave
import engine as E
import eleven as EL
import adam as AD
import nhan_nha as NN
import may_doc as MD

VOICES = {"Nữ - Hoài My": "vi-VN-HoaiMyNeural", "Nam - Nam Minh": "vi-VN-NamMinhNeural"}
CACHE = os.path.join(E.DATA_DIR, "voice_cache")
KEEP_DAYS = 30
TRIES = 5
_net = threading.Semaphore(2)                              # không gửi dồn dập, dễ bị máy chủ chặn
_locks, _guard = {}, threading.Lock()


class VoiceError(Exception):
    pass


def co_nhan(cfg):
    """Đang đọc kiểu bán hàng (nhấn giá, ưu đãi) hay không."""
    return cfg["voice_engine"] in NN.GIONG and cfg.get("voice_style") != E.VOICE_STYLE[1] and bool(NN.folder())


@functools.lru_cache(maxsize=4096)
def clean(text, sao=False):
    """Bỏ emoji / ký hiệu để giọng đọc không đọc tên emoji; chữ IN HOA toàn bộ thì hạ xuống cho khỏi bị đánh vần.
    sao: giữ cặp dấu * quanh chữ người dùng muốn nhấn."""
    if sao:
        text = re.sub(r"\*(?=\S)([^*\n]{1,80}?)(?<=\S)\*", "\x01\\1\x01", text or "")
    s = "".join(" " if (unicodedata.category(c) in ("So", "Sk", "Cs", "Co", "Cn", "Cf") or c in "#*_|~\ufe0f\u20e3") and c != "°" else c
                for c in unicodedata.normalize("NFC", text or ""))
    s = re.sub(r"([^\s.!?…,;:–—-])[^\S\n]*\n\s*(?=\S)", r"\1. ", s)      # xuống dòng mà quên chấm câu: vẫn phải ngắt hơi, không đọc dính hai câu
    s = " ".join(s.split())
    letters = [c for c in s if c.isalpha()]
    if " " in s and sum(c.isupper() for c in letters) > 0.6 * len(letters):
        s = s.capitalize()
    return s.replace("\x01", "*") if any(c.isalnum() for c in s) else ""


def text_of(row, cfg):
    """Câu cần đọc của 1 video. Chỉ đọc nội dung đã nhập (kịch bản), không bao giờ đọc chữ trên popup."""
    return clean(row.get("voice"), co_nhan(cfg))


# Đo từ giọng Edge tiếng Việt: đọc liền ~22 ký tự/giây, mỗi dấu câu nghỉ ~0.7 giây; văn bản thường tính cả nghỉ ~17 ký tự/giây
CPS, PAUSE, CPS_AVG = 21.5, 0.7, 17
CPS_MAY = {"adam": 17, "nu": 20}                           # giọng chạy trên máy (đã gồm nghỉ): đo trên các đoạn văn thử


def _speed(cfg):
    return 1 + max(-50, min(100, int(cfg["voice_rate"]))) / 100


def estimate(text, cfg):
    """Ước tính số giây đọc khi chưa tạo giọng."""
    stops = len(re.findall(r"[,.;:!?…]+(?=\s)", text.strip()))
    cps, pause = (CPS_MAY[cfg["voice_engine"]], 0) if cfg["voice_engine"] in CPS_MAY else (CPS, PAUSE)
    n = len(text) + (6 * sum(c.isdigit() for c in text) if cfg["voice_engine"] in CPS_MAY else 0)     # số đọc ra dài hơn khi viết: 99k -> chín mươi chín nghìn
    return (0.1 + n / cps + pause * stops) / _speed(cfg) if text else 0.0


def chars_for(sec, cfg):
    """Số giây này thì nên viết khoảng bao nhiêu ký tự (làm tròn chục)."""
    return max(0, int(sec * CPS_MAY.get(cfg["voice_engine"], CPS_AVG) * _speed(cfg) / 10) * 10)


def measured(text, cfg):
    """Số giây thật nếu giọng này đã được tạo, chưa có thì None."""
    try:
        return duration(_cache_file(text, cfg)[0])
    except (OSError, EOFError, wave.Error):
        return None


def _fetch(text, voice, rate, path, stop=None):
    try:
        import edge_tts
    except ImportError:
        raise VoiceError("thiếu thư viện edge-tts (chạy: pip install edge-tts)")

    async def go():
        t = asyncio.ensure_future(edge_tts.Communicate(text, voice, rate=f"{rate:+d}%").save(path))
        end = time.time() + 60 + len(text) / 20
        while not t.done():
            await asyncio.wait({t}, timeout=0.3)
            if not t.done() and (time.time() > end or stop and stop()):
                t.cancel()
                await asyncio.wait({t}, timeout=2)
                raise E.Stopped() if stop and stop() else TimeoutError()
        t.result()
    asyncio.run(go())


def _to_wav(src, dst, rate=0, hz=24000):
    """Đổi sang wav và cắt khoảng lặng thừa ở 2 đầu. rate: đổi tốc độ ngay trên máy (%), giữ nguyên cao độ."""
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", f"{trim},areverse,{trim},areverse" + (f",atempo={1 + rate / 100:.2f}" if rate else ""),
                    "-ac", "1", "-ar", str(hz), "-c:a", "pcm_s16le", "-f", "wav", dst],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, creationflags=E.NOWIN, timeout=60)


def duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / w.getframerate()


def chua_doc(rows, cfg):
    """{file: chữ} những câu chưa có sẵn trong máy của các video này, câu trùng chỉ tính một lần. Tính ở tốc độ thường: đổi tốc độ đọc thì làm từ bản đó ra rất nhanh."""
    goc = dict(cfg, voice_rate=0)
    ds = {t: _cache_file(t, goc)[0] for r in rows if (t := text_of(r, cfg))}
    return {f: t for t, f in ds.items() if not os.path.isfile(f)}


def _cache_file(text, cfg):
    rate = max(-50, min(100, int(cfg["voice_rate"])))
    if cfg["voice_engine"] == "eleven":
        ident = f"eleven|{cfg['voice_el_voice']}|{EL.MODELS.get(cfg['voice_el_model'], ('?',))[0]}"
    elif cfg["voice_engine"] in AD.GIONG:
        ident = AD.GIONG[cfg["voice_engine"]]["ver"] + ("|" + NN.VER if co_nhan(cfg) else "")
    else:
        ident = "edge|" + VOICES.get(cfg["voice_name"], next(iter(VOICES.values())))
    return os.path.join(CACHE, hashlib.sha1(f"{ident}|{rate}|{text}".encode("utf-8")).hexdigest() + ".wav"), rate


def credits(texts, cfg):
    """Số credit ElevenLabs sẽ tốn cho các câu CHƯA tạo (đổi tốc độ không tốn thêm)."""
    per = EL.MODELS.get(cfg["voice_el_model"], ("", 1))[1]
    base = dict(cfg, voice_rate=0)
    return round(sum(len(t) for t in set(texts) if t and measured(t, base) is None) * per)


def synth(text, cfg, stop=None):
    """Trả về (file wav, số giây)."""
    out, rate = _cache_file(text, cfg)
    with _guard:
        lock = _locks.setdefault(out, threading.Lock())
    with lock:                                             # nhiều video cùng câu -> chỉ tạo 1 lần
        if os.path.isfile(out):
            try:
                d = duration(out)
                os.utime(out)
                return out, d
            except (OSError, EOFError, wave.Error):
                pass                                       # file hỏng -> tạo lại
        os.makedirs(CACHE, exist_ok=True)
        tmp = os.path.join(CACHE, uuid.uuid4().hex)
        mp3, wav = tmp + ".mp3", tmp + ".tmp"
        try:
            if cfg["voice_engine"] == "eleven":
                if rate:                                   # đổi tốc độ trên máy từ bản gốc, không gọi lại API
                    _to_wav(synth(text, dict(cfg, voice_rate=0), stop)[0], wav, rate, 44100)
                else:
                    if not cfg["voice_el_voice"]:
                        raise VoiceError("chưa chọn giọng ElevenLabs ở bước Kịch bản, phần Giọng đọc")
                    key, model = EL.load()["key"], EL.MODELS.get(cfg["voice_el_model"], next(iter(EL.MODELS.values())))[0]
                    _retry(lambda: EL.speak(key, cfg["voice_el_voice"], model, text, mp3), stop)
                    _to_wav(mp3, wav, 0, 44100)
            elif cfg["voice_engine"] in AD.GIONG:
                if rate:                                   # đổi tốc độ từ bản gốc đã tạo, khỏi đọc lại
                    _to_wav(synth(text, dict(cfg, voice_rate=0), stop)[0], wav, rate, 48000)
                else:
                    _dung_cuoi[0] = time.time() + 86400     # đang đọc thì không nhả
                    try:
                        (MD if MD.bat else AD).save(text, mp3, stop, E.Stopped, cfg["voice_engine"], "vua" if co_nhan(cfg) else None)
                    except AD.AdamError as e:
                        raise VoiceError(str(e))
                    finally:
                        _dung_cuoi[0] = time.time()
                    _to_wav(mp3, wav, 0, 48000)
            else:
                voice = VOICES.get(cfg["voice_name"], next(iter(VOICES.values())))
                _retry(lambda: _fetch(text, voice, rate, mp3, stop), stop)
                _to_wav(mp3, wav)
            d = duration(wav)
            if d < 0.1:
                raise VoiceError("giọng đọc tạo ra bị rỗng, hãy thử lại")
            E.doi_ten(wav, out)
            return out, d
        finally:
            for p in (mp3, wav):
                if os.path.isfile(p):
                    os.remove(p)


def _retry(job, stop):
    for n in range(TRIES):
        try:
            with _net:
                if stop and stop():
                    raise E.Stopped()
                return job()
        except (VoiceError, E.Stopped):
            raise
        except Exception as e:
            if isinstance(e, EL.ElevenError) and (not e.retry or n == TRIES - 1):
                raise VoiceError(str(e))
            if n == TRIES - 1:
                raise VoiceError(f"máy chủ giọng đọc không phản hồi sau {TRIES} lần thử — kiểm tra mạng, đợi vài phút rồi chạy lại ({type(e).__name__})")
            wait = time.time() + 2 ** (n + 1)              # máy chủ hay chập chờn: nghỉ 2, 4, 8… giây rồi thử lại
            while time.time() < wait and not (stop and stop()):
                time.sleep(0.2)


_dung_cuoi = [0.0]                                          # lần cuối cần tới giọng chạy trên máy


def nha_ram(sau=300):
    """Giọng chạy trên máy chiếm khoảng 2 GB RAM: để không quá 5 phút thì nhả, lần đọc sau tự nạp lại."""
    if not _dung_cuoi[0] or time.time() - _dung_cuoi[0] < sau or MD.bat and not MD.nghi() or not AD._lock.acquire(blocking=False):
        return False
    try:
        if AD._so_doc:                                      # còn câu đang đọc dở
            return False
        AD._eng = AD._voice = AD._dang = None
        with NN._khoa:
            NN._do = None
        _dung_cuoi[0] = 0.0
    finally:
        AD._lock.release()
    gc.collect()
    return True


def prune():
    """Xoá giọng đọc đã lâu không dùng để thư mục lưu không phình mãi."""
    try:
        old = time.time() - KEEP_DAYS * 86400
        for f in os.scandir(CACHE):
            if f.name.endswith((".wav", ".mp3", ".tmp")) and f.stat().st_mtime < old:
                os.remove(f.path)
    except OSError:
        pass


_loa = None                                                 # Mac: lệnh đang phát tiếng nghe thử


def stop_play():
    global _loa
    if E.IS_WIN:
        import winsound
        winsound.PlaySound(None, winsound.SND_PURGE)
    elif _loa:
        _loa.terminate()
        _loa = None


def play(path):
    global _loa
    if E.IS_WIN:
        import winsound
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    else:
        stop_play()                                        # Windows tự cắt tiếng cũ khi phát tiếng mới, Mac thì không
        _loa = subprocess.Popen(["afplay" if E.IS_MAC else "aplay", path])
