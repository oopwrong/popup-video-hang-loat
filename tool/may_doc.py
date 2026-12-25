"""Đọc giọng chạy trên máy ở một tiến trình riêng. Nạp bộ giọng mất vài giây, trong lúc đó Python giữ khoá chung nên cả cửa sổ app đứng hình; để tiến trình khác nạp thì app vẫn bấm mượt.
App mở lại chính nó với tham số --doc rồi nói chuyện qua stdin, stdout, mỗi tin một dòng JSON. Tắt app thì stdin đóng, tiến trình này tự tắt theo. Nhả RAM cũng chỉ là đóng nó đi."""
import json, os, subprocess, sys, threading
import adam as AD
import nhan_nha as NN

THAM_SO = "--doc"
bat = False                                                         # app.py bật khi mở app. Không bật thì đọc ngay trong tiến trình đang gọi
_khoa, _p, _cho, _so = threading.RLock(), None, {}, 0                      # _p: tiến trình đang chạy; _cho: {số thứ tự: việc đang chờ kết quả}


class _Viec:
    def __init__(self, p):
        self.p, self.xong, self.tin = p, threading.Event(), None


class _Huy(Exception):
    pass


# ---- phía app
def _lenh():
    return [sys.executable, THAM_SO] if getattr(sys, "frozen", False) else [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py"), THAM_SO]


def _mo():
    """Tiến trình đọc giọng, chưa có hoặc đã chết thì mở. Gọi khi đang giữ _khoa."""
    global _p
    if _p is None or _p.poll() is not None:
        AD._chay_het_suc()
        _p = subprocess.Popen(_lenh(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000 if sys.platform == "win32" else 0)
        _p.chao = False                                             # nó đã báo là chạy được chưa
        threading.Thread(target=_nghe, args=(_p,), daemon=True).start()
    return _p


def _nghe(p):
    """Nhận tin của tiến trình p tới khi nó tắt."""
    for dong in p.stdout:
        try:
            tin = json.loads(dong)
        except ValueError:
            continue
        if "chao" in tin:
            p.chao = True
        v = _cho.get(tin.get("viec"))
        if v:
            v.tin = tin
            v.xong.set()
    p.wait()
    with _khoa:
        for v in _cho.values():
            if v.p is p:
                v.xong.set()                                        # chưa có tin mà xong: tiến trình tắt giữa chừng


def _gui(p, **tin):
    try:
        p.stdin.write(json.dumps(tin).encode() + b"\n")
        p.stdin.flush()
    except (OSError, ValueError):                                   # nó vừa tắt: _nghe sẽ báo cho các việc đang chờ
        pass


def save(text, path, stop=None, stopped=RuntimeError, giong=None, kieu=None):
    """Như adam.save nhưng đọc ở tiến trình riêng. Tiến trình đó chết giữa chừng thì mở lại làm thêm một lần; không mở nổi thì từ đó về sau đọc ngay trong app."""
    global bat, _so
    for _ in range(2):
        with _khoa:
            if not bat:
                break
            try:
                p = _mo()
            except OSError:
                bat = False
                break
            _so += 1
            so, v = _so, _Viec(p)
            _cho[so] = v
            _gui(p, viec=so, chu=text, file=os.path.abspath(path), giong=giong, kieu=kieu)
        try:
            while not v.xong.wait(0.1):
                if stop and stop():
                    with _khoa:
                        _gui(p, huy=so)
                    raise stopped()
        finally:
            with _khoa:
                _cho.pop(so, None)
        if v.tin:
            if v.tin.get("loi"):
                raise AD.AdamError(v.tin["loi"])
            NN.so_cum = v.tin.get("cum", 0)
            return
        if not p.chao:
            bat = False
            break
    else:
        raise AD.AdamError("bộ đọc giọng bị tắt giữa chừng, hãy thử lại (máy có thể đang thiếu RAM)")
    AD.save(text, path, stop, stopped, giong, kieu)


def nghi():
    """Không còn câu nào chờ đọc thì đóng tiến trình để trả RAM. Trả về False nếu còn đang đọc."""
    global _p
    with _khoa:
        if _cho:
            return False
        p, _p = _p, None
        if p:
            try:
                p.stdin.close()
            except OSError:
                pass
    return True


# ---- phía tiến trình riêng
def _doi_chuan():
    """Nối stdin, stdout, stderr vào chỗ trống. Stdin: Windows cho mỗi lúc một luồng đụng tới, luồng chính đang chờ tin ở đó thì thư viện nào ngó tới lúc nạp sẽ kẹt mãi. Stdout: thư viện có in gì cũng không lẫn vào tin gửi cho app."""
    im = os.open(os.devnull, os.O_RDWR)
    for f in (0, 1, 2):
        os.dup2(im, f)
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if sys.platform == "win32":                                     # app không có cửa sổ lệnh thì dup2 không tự đổi phần này
        import ctypes, msvcrt
        k = ctypes.WinDLL("kernel32")
        k.SetStdHandle.argtypes = [ctypes.c_ulong, ctypes.c_void_p]
        for f in (0, 1, 2):
            k.SetStdHandle(0xFFFFFFF6 - f, msvcrt.get_osfhandle(f))  # -10, -11, -12


def chay():
    """Đọc từng câu app gửi sang, tới khi app đóng stdin."""
    try:
        vao, ra, dang, huy, khoa = os.fdopen(os.dup(0), "rb"), os.fdopen(os.dup(1), "wb", 0), set(), set(), threading.Lock()
        _doi_chuan()

        def gui(**tin):
            with khoa:
                ra.write(json.dumps(tin).encode() + b"\n")

        def lam(t):
            so, tam, kq = t["viec"], t["file"] + ".tmp", {"viec": t["viec"]}
            try:
                AD.save(t["chu"], tam, lambda: so in huy, _Huy, t["giong"], t["kieu"])
                if so not in huy:
                    os.replace(tam, t["file"])
                kq["cum"] = NN.so_cum
            except _Huy:
                pass
            except AD.AdamError as e:
                kq["loi"] = str(e)
            except BaseException as e:
                kq["loi"] = f"không đọc được ({type(e).__name__}: {str(e)[:120]})"
            finally:
                if os.path.isfile(tam):
                    try:
                        os.remove(tam)
                    except OSError:
                        pass
            dang.discard(so)
            huy.discard(so)
            gui(**kq)
        gui(chao=1)
        for dong in vao:
            t = json.loads(dong)
            if "huy" in t:
                if t["huy"] in dang:
                    huy.add(t["huy"])
            else:
                dang.add(t["viec"])
                threading.Thread(target=lam, args=(t,), daemon=True).start()
    except BaseException:
        pass
    finally:
        os._exit(0)                                                 # đang đọc dở cũng tắt ngay
