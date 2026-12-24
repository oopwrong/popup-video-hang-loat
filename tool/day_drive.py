"""Chép video đã xuất vào thư mục Google Drive trên máy (app Google Drive cho máy tính sẽ tự tải lên mây). Không cần đăng nhập trong app."""
import glob, json, os, shutil, string, threading, time
import engine as E

SO = "_popup_da_day.json"                                           # sổ ghi video nào đã chép đi đâu, nằm trong thư mục xuất
CUA_TOI = ("My Drive", "Drive của tôi")
_khoa = threading.Lock()
DA_LEN = "đã chép vào Drive"


class DriveError(Exception):
    pass


def tim():
    """Thư mục «Drive của tôi» trên máy này, "" nếu chưa cài Google Drive cho máy tính."""
    if E.IS_WIN:
        goc = [f"{c}:\\" for c in string.ascii_uppercase if c not in "AB"]
    else:
        goc = sorted(glob.glob(os.path.expanduser("~/Library/CloudStorage/GoogleDrive-*")))
    return next((p for g in goc for p in (os.path.join(g, t) for t in CUA_TOI) if os.path.isdir(p)), "")


def mac_dinh():
    g = tim()
    return os.path.join(g, "Popup Video") if g else ""


def _doc(so):
    try:
        with open(so, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _dau(p):
    st = os.stat(p)
    return [st.st_size, int(st.st_mtime)]


def kiem_tra(thu_muc):
    """Báo lỗi ngay từ đầu nếu thư mục Drive không dùng được."""
    if not thu_muc.strip():
        raise DriveError("Chưa chọn thư mục Google Drive.")
    try:
        os.makedirs(thu_muc, exist_ok=True)
    except OSError:
        raise DriveError(f"Không mở được thư mục Drive:\n{thu_muc}\n\nHãy mở app Google Drive trên máy, đợi nó đăng nhập xong rồi chạy lại.")


def da_day(out_dir, thu_muc):
    """Tên các video trong out_dir đã nằm trên Drive, còn đủ file và chưa đổi gì từ lúc chép."""
    ra = set()
    for ten, cu in _doc(os.path.join(out_dir, SO)).items():
        try:
            if cu["goc"] == thu_muc and cu["dau"] == _dau(os.path.join(out_dir, ten)) and os.path.getsize(cu["dich"]) == cu["dau"][0]:
                ra.add(ten)
        except (OSError, KeyError, TypeError, IndexError):
            pass
    return ra


def day(file, thu_muc, stop=None):
    """Chép file vào thu_muc/<ngày hôm nay>. File chưa đổi mà đã chép rồi thì thôi; đổi rồi thì chép đè đúng bản cũ của chính nó.
    Không bao giờ đè file khác trên Drive. Trả về đường dẫn trên Drive."""
    kiem_tra(thu_muc)
    so, ten, dau = os.path.join(os.path.dirname(file), SO), os.path.basename(file), _dau(file)
    with _khoa:
        cu = _doc(so).get(ten) or {}
        if cu.get("goc") == thu_muc and cu.get("dau") == dau and os.path.isfile(cu.get("dich", "")) and os.path.getsize(cu["dich"]) == dau[0]:
            return cu["dich"]
        if cu.get("goc") == thu_muc and os.path.isfile(cu.get("dich", "")):
            dich = cu["dich"]
        else:
            ngay = os.path.join(thu_muc, time.strftime("%Y-%m-%d"))
            os.makedirs(ngay, exist_ok=True)
            goc, n = os.path.splitext(ten)[0], 1
            while True:
                dich = os.path.join(ngay, goc + (f"_{n}" if n > 1 else "") + ".mp4")
                if not os.path.exists(dich) and dich not in _dang:
                    break
                n += 1
        _dang.add(dich)
    tam = dich + ".tam"
    try:
        if shutil.disk_usage(thu_muc).free < dau[0]:
            raise DriveError("Google Drive (hoặc ổ đĩa) đã hết chỗ")
        with open(file, "rb") as a, open(tam, "wb") as b:
            while True:
                if stop and stop():
                    raise E.Stopped()
                x = a.read(1 << 20)
                if not x:
                    break
                b.write(x)
        if os.path.getsize(tam) != dau[0]:
            raise DriveError("chép lên Drive chưa đủ file, hãy chạy lại")
        E.doi_ten(tam, dich)
        with _khoa:
            d = _doc(so)
            d[ten] = {"goc": thu_muc, "dich": dich, "dau": dau}
            with open(so + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(d, fh, ensure_ascii=False, indent=0)
            E.doi_ten(so + ".tmp", so)
        return dich
    except OSError as e:
        raise DriveError(f"không chép được vào Google Drive ({e.strerror or type(e).__name__})")
    finally:
        _dang.discard(dich)
        if os.path.isfile(tam):
            os.remove(tam)


_dang = set()                                                       # tên đang được chép dở ở luồng khác
