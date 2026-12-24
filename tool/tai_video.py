"""Tải video TikTok không watermark từ danh sách link. Dùng dịch vụ tikwm.com: link video được gửi lên đó, không cần đăng nhập.
(Trang web TikTok không trả hình của video có gắn giỏ hàng, nên không tải thẳng từ TikTok được.)"""
import json, os, re, threading, time, urllib.error, urllib.parse, urllib.request
import engine as E

API = "https://www.tikwm.com"
NGHI = 1.3                                                          # dịch vụ chỉ cho 1 lần hỏi mỗi giây
LAN = 4
TO_NHAT = 500 * 1024 * 1024
_AGENT = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
_khoa, _luc = threading.Lock(), [0.0]
_DAI = re.compile(r"(?:https?://)?(?:www\.|m\.)?tiktok\.com/@[^/\s]*/(?:video|photo)/(\d{10,25})[^\s,;\"'<>]*", re.I)
_NGAN = re.compile(r"(?:https?://)?(?:(?:vt|vm)\.tiktok\.com/|(?:www\.)?tiktok\.com/t/)([\w-]+)/?[^\s,;\"'<>]*", re.I)
_MA = re.compile(r"(?<![\w/])\d{17,20}(?![\w/])")


class TaiError(Exception):
    """thu_lai=True: lỗi tạm thời, thử lại được."""
    def __init__(self, msg, thu_lai=False):
        super().__init__(msg)
        self.thu_lai = thu_lai


def tach_link(text):
    """Chữ dán vào -> (danh sách mã video hoặc link rút gọn, không trùng, đúng thứ tự; số dòng có chữ mà không thấy link nào)."""
    ra, la = {}, 0
    for dong in (text or "").splitlines():
        co = [(m.start(), m.group(1), m.group(1)) for m in _DAI.finditer(dong)]
        co += [(m.start(), m.group(1), m.group(0) if "://" in m.group(0) else "https://" + m.group(0)) for m in _NGAN.finditer(dong)]
        if not co:                                                  # chỉ có mã số video, giống tiện ích tải cũ
            co = [(m.start(), m.group(), m.group()) for m in _MA.finditer(dong)]
        for _, ma, link in sorted(co):
            ra.setdefault(ma, link)
        la += bool(dong.strip()) and not co
    return list(ra.values()), la


def _cho(giay, stop):
    het = time.time() + giay
    while time.time() < het:
        if stop and stop():
            raise E.Stopped()
        time.sleep(min(0.1, max(0.01, het - time.time())))


def _mo(url, timeout):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=_AGENT), timeout=timeout)
    except urllib.error.HTTPError as e:
        raise TaiError(f"máy chủ tải video báo lỗi {e.code}", e.code in (403, 408, 429) or e.code >= 500)
    except OSError as e:
        raise TaiError(f"không kết nối được máy chủ tải video, kiểm tra mạng ({type(e).__name__})", True)


def _hoi(link, stop):
    """Hỏi thông tin video. Mọi luồng xếp hàng qua đây để không vượt mức 1 lần mỗi giây."""
    with _khoa:
        _cho(max(0.0, _luc[0] + NGHI - time.time()), stop)
        try:
            with _mo(f"{API}/api/?hd=1&url={urllib.parse.quote(link, safe='')}", 30) as r:
                d = json.loads(r.read(4_000_000))
        except (ValueError, OSError) as e:
            raise TaiError(f"máy chủ tải video trả về dữ liệu lạ ({type(e).__name__})", True)
        finally:
            _luc[0] = time.time()
    if d.get("code") == 0 and isinstance(d.get("data"), dict):
        return d["data"]
    msg = str(d.get("msg") or "")
    if "limit" in msg.lower():
        raise TaiError("máy chủ tải video đang giới hạn số lần, đợi một lúc rồi chạy lại", True)
    raise TaiError("không tìm thấy video: link sai, video đã xoá hoặc để riêng tư")


def _tai_file(url, dich, stop):
    url = urllib.parse.urljoin(API, url)
    if not url.startswith(("https://", API + "/")):
        raise TaiError("link tải không an toàn, bỏ qua")
    tam = f"{dich}.{threading.get_ident()}.tam"
    try:
        with _mo(url, 60) as r, open(tam, "wb") as f:
            dai, co = int(r.headers.get("Content-Length") or 0), 0
            while True:
                if stop and stop():
                    raise E.Stopped()
                try:
                    b = r.read(262144)
                except OSError as e:
                    raise TaiError(f"đang tải thì đứt mạng ({type(e).__name__})", True)
                if not b:
                    break
                co += len(b)
                if co > TO_NHAT:
                    raise TaiError("video nặng quá 500 MB, bỏ qua")
                f.write(b)
        if dai and co != dai:
            raise TaiError("tải chưa đủ file", True)
        try:
            E.probe(tam)
        except Exception:
            raise TaiError("file tải về không phải video", True)
        E.doi_ten(tam, dich)
    finally:
        if os.path.isfile(tam):
            os.remove(tam)


def _ten(s):
    return re.sub(r"[^\w.-]", "_", str(s or "tiktok"))[:60].strip(".") or "tiktok"


def tai(link, thu_muc, stop=None, nhan=None):
    """Tải 1 video vào thu_muc. nhan(mã video): gọi khi đã biết mã, trả về False thì bỏ qua (trùng video khác).
    Trả về {"file", "ma", "chu_thich"}, hoặc None nếu trùng. Có sẵn file thì không tải lại."""
    os.makedirs(thu_muc, exist_ok=True)
    for lan in range(LAN):
        try:
            d = _hoi(link, stop)
            ma = str(d.get("id") or "")
            if not ma.isdigit():
                raise TaiError("máy chủ tải video không cho biết mã video")
            if d.get("images"):
                raise TaiError("bài này là ảnh, không phải video")
            if nhan and not nhan(ma):
                return None
            ra = {"file": os.path.join(thu_muc, f"{_ten((d.get('author') or {}).get('unique_id'))}_{ma}.mp4"), "ma": ma, "chu_thich": str(d.get("title") or "").strip()}
            if os.path.isfile(ra["file"]) and os.path.getsize(ra["file"]):
                return ra
            url = [u for u in (d.get("hdplay"), d.get("play")) if u]    # bản HD trước, hỏng thì lấy bản thường; cả hai đều không có watermark
            if not url:
                raise TaiError("video này không cho tải")
            for k, u in enumerate(url):
                try:
                    _tai_file(u, ra["file"], stop)
                    return ra
                except TaiError:
                    if k == len(url) - 1:
                        raise
        except TaiError as e:
            if not e.thu_lai or lan == LAN - 1:
                raise
            _cho(2 ** (lan + 1), stop)
