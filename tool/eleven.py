"""ElevenLabs: người dùng dán API key của họ vào app. Key lưu riêng ở eleven.json (Windows: mã hoá theo tài khoản máy),
không nằm trong project.json."""
import base64, json, os, urllib.error, urllib.request
import engine as E

API = "https://api.elevenlabs.io"
KEY_PAGE = "https://elevenlabs.io/app/developers/api-keys"
FILE = os.path.join(E.DATA_DIR, "eleven.json")
# tên hiện trong app: (mã model, credit mỗi ký tự). Chỉ liệt kê model có tiếng Việt.
MODELS = {"Flash v2.5 (tiết kiệm, 0.5 credit/ký tự)": ("eleven_flash_v2_5", 0.5),
          "v3 (1 credit/ký tự)": ("eleven_v3", 1), "v4 (mới nhất, 1 credit/ký tự)": ("eleven_v4", 1)}
ERRORS = {
    "invalid_api_key": "API key không đúng hoặc đã bị xoá", "missing_api_key": "chưa nhập API key",
    "insufficient_credits": "đã hết credit của gói", "quota_exceeded": "đã hết credit của gói (hoặc hết hạn mức đặt cho key)",
    "insufficient_permissions": "key thiếu quyền: khi tạo key hãy bật Text to Speech, Voices (đọc) và User (đọc)",
    "missing_permissions": "key thiếu quyền: khi tạo key hãy bật Text to Speech, Voices (đọc) và User (đọc)",
    "subscription_required": "giọng hoặc model này cần gói trả phí, hãy chọn giọng khác",
    "paid_plan_required": "giọng hoặc model này cần gói trả phí, hãy chọn giọng khác",
    "feature_not_available": "giọng hoặc model này cần gói trả phí, hãy chọn giọng khác",
    "voice_not_found": "không thấy giọng này, hãy bấm kiểm tra key để tải lại danh sách",
    "detected_unusual_activity": "ElevenLabs tạm chặn gói Free vì thấy bất thường (hay gặp khi bật VPN)",
}


class ElevenError(Exception):
    """retry=True: lỗi tạm thời, thử lại được."""
    def __init__(self, msg, retry=False):
        super().__init__(msg)
        self.retry = retry


# ---------------------------------------------------------------- cất key
def _dpapi(data, protect):
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("n", wintypes.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    src, dst = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    c = ctypes.windll.crypt32
    fn = c.CryptProtectData if protect else c.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
        raise OSError("không mã hoá/giải mã được API key")
    try:
        return ctypes.string_at(dst.p, dst.n)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(dst.p, ctypes.c_void_p))


def load():
    """{"key": str, "voices": {tên: id}}"""
    try:
        with open(FILE, encoding="utf-8") as fh:
            d = json.load(fh)
        raw = base64.b64decode(d.get("key", ""))
        key = (_dpapi(raw, False) if E.IS_WIN and raw else raw).decode("ascii")
        return {"key": key, "voices": dict(d.get("voices") or {})}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"key": "", "voices": {}}


def save(key, voices):
    raw = key.encode("ascii")
    d = {"key": base64.b64encode(_dpapi(raw, True) if E.IS_WIN else raw).decode("ascii"), "voices": voices}
    tmp = FILE + ".tmp"
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False)
    os.replace(tmp, FILE)


def forget():
    if os.path.isfile(FILE):
        os.remove(FILE)


# ---------------------------------------------------------------- gọi API
def _call(key, path, body=None, timeout=90):
    if not key:
        raise ElevenError("chưa nhập API key ElevenLabs ở bước Kịch bản, phần Giọng đọc")
    if not key.isascii() or not key.isprintable() or " " in key:
        raise ElevenError("API key có ký tự lạ, hãy copy lại")
    req = urllib.request.Request(API + path, data=json.dumps(body).encode("utf-8") if body is not None else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "User-Agent": "PopupVideo"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read().decode("utf-8", "ignore")).get("detail")
        except (ValueError, AttributeError, OSError):
            d = None
        d = d if isinstance(d, dict) else {"message": str(d or "")}
        text = next((ERRORS[c] for c in (d.get("code"), d.get("status")) if c in ERRORS), None)
        text = text or (f"API key không đúng (mã {e.code})" if e.code == 401 else f"mã {e.code}: {str(d.get('message') or '')[:160]}")
        daily = "daily_generation_limit_reached" in (d.get("code"), d.get("status"))
        raise ElevenError("ElevenLabs: " + text, retry=e.code >= 500 or e.code == 429 and not daily)
    except OSError as e:                                    # mất mạng, quá giờ
        raise ElevenError(f"không kết nối được ElevenLabs, kiểm tra mạng ({type(e).__name__})", retry=True)


def usage(key):
    """(đã dùng, tổng credit, tên gói) hoặc None nếu key không có quyền xem."""
    try:
        d = json.loads(_call(key, "/v1/user/subscription", timeout=20))
        return int(d["character_count"]), int(d["character_limit"]), str(d.get("tier", ""))
    except (ElevenError, ValueError, KeyError, TypeError):
        return None


def voices(key):
    """{tên hiện: voice_id} các giọng có trong tài khoản."""
    out, token = {}, ""
    sex = {"female": "nữ", "male": "nam"}
    for _ in range(5):
        d = json.loads(_call(key, "/v2/voices?page_size=100" + (f"&next_page_token={token}" if token else ""), timeout=30))
        for v in d.get("voices", []):
            lb = v.get("labels") or {}
            info = [x for x in (sex.get(lb.get("gender")), "" if v.get("category") == "premade" else "giọng thêm") if x]
            name = str(v.get("name", "?")) + (f" ({', '.join(info)})" if info else "")
            out[name if name not in out else f"{name} {v['voice_id'][:4]}"] = v["voice_id"]
        token = d.get("next_page_token")
        if not d.get("has_more") or not token:
            break
    return out


def speak(key, voice_id, model, text, path):
    data = _call(key, f"/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                 {"text": text, "model_id": model, "language_code": "vi"}, timeout=90 + len(text) / 20)
    with open(path, "wb") as fh:
        fh.write(data)
