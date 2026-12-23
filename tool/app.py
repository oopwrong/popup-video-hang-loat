"""Popup Video Hàng Loạt - app giao diện (bản 2).
Mở bằng: Mo_App.bat  (hoặc: python tool\\app.py)
"""
import copy, filecmp, hashlib, json, math, os, queue, random, re, shutil, subprocess, sys, tempfile, threading, time, traceback, uuid, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageTk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import voice as V
import eleven as EL
import mixer as M
import adam as AD
import nhan_nha as NN
import kich_ban as KB
import giao_dien as GD
from phien_ban import VER
from giao_dien import px

STATE = os.path.join(E.DATA_DIR, "project.json")
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v")
DEFAULT_OUT = (os.path.join(os.path.expanduser("~"), "Documents", "PopupVideo", "output")
               if getattr(sys, "frozen", False) else os.path.join(os.path.dirname(E.BASE), "output"))
COLS = [("video", "Video", 200), ("voice", "Voice", 50), ("status", "Trạng thái", 115), ("popup", "Popup", 150), ("title", "Tiêu đề (đầu)", 240),
        ("desc", "Mô tả (đầu)", 160), ("mid", "Giữa", 55), ("end", "Cuối", 55)]
SIDE_W = 300                                                     # cột điều khiển bên phải khung chỉnh popup
POS_OPTS = ["Sát đáy", "Giữa khung", "Sát đỉnh", "Tự do"]
CORNER_OPTS = ["Trên phải", "Trên trái", "Dưới phải", "Dưới trái", "Tự do"]


def hexcol(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c[:3])


class Deck:
    """Bốc ngẫu nhiên kiểu xáo bài: dùng hết cả danh sách rồi mới lặp lại."""
    def __init__(self, items):
        self.items, self.q = items, []

    def next(self):
        if not self.items:
            return ""
        if not self.q:
            self.q = self.items[:]
            random.shuffle(self.q)
        return self.q.pop()


def write_json(path, text):
    """Ghi file tạm rồi đổi tên, để mất điện giữa chừng cũng không hỏng file cũ."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def mo_mot_lan():
    """Hai cửa sổ cùng mở sẽ ghi đè dữ liệu của nhau. Đang mở sẵn rồi thì đưa cửa sổ đó lên và trả về False."""
    if not E.IS_WIN:
        return True
    import ctypes, msvcrt
    try:
        fh = open(STATE + ".lock", "a+b", buffering=0)               # không đệm: đọc lố sang chỗ đang khoá là lỗi
    except OSError:
        return True
    try:
        fh.seek(64)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)             # Windows tự mở khoá khi app tắt, kể cả tắt ngang
    except OSError:
        thay = False
        try:
            fh.seek(0)
            hwnd = int(fh.read(20) or 0)
            u = ctypes.windll.user32
            if hwnd and u.IsWindow(hwnd):
                if u.IsIconic(hwnd):
                    u.ShowWindow(hwnd, 9)
                thay = bool(u.SetForegroundWindow(hwnd))
        except (OSError, ValueError):
            pass
        fh.close()
        if not thay:
            ctypes.windll.user32.MessageBoxW(None, "App đang mở sẵn rồi, xem ở thanh tác vụ nhé.", "Popup Video", 0x40)
        return False
    mo_mot_lan.fh = fh
    return True


def ghi_cua_so(app):
    """Ghi lại cửa sổ đang mở để lần mở sau tìm thấy."""
    fh = getattr(mo_mot_lan, "fh", None)
    if fh:
        fh.seek(0)
        fh.truncate()
        fh.write(b"%-20d" % int(app.frame(), 16))
        fh.flush()


def so(t):
    """Chữ trong ô -> số. Nhận cả 2,5 lẫn 2.5."""
    v = float(str(t).strip().replace(",", "."))
    if not math.isfinite(v):
        raise ValueError(t)
    return v


def doc_duoc_anh(path):
    try:
        with Image.open(path):
            return True
    except (OSError, ValueError):
        return False


DUONG_DAN = ("logo_file", "nhac_path", "mix_dir", "mix_out")
VIDEO_GHEP = {k: re.compile(rf"^({t})_\d{{8}}_\d{{6}}_\d+\.mp4$", re.I) for k, t in (("mix", "tron|kichban"), ("kb", "kichban"))}   # tên video do app ghép ra


class Exported:
    """Sổ ghi video đã xuất (nằm trong thư mục xuất): file nào, từ video nào, với cài đặt nào."""
    FILE = "_popup_da_xuat.json"

    def __init__(self, out_dir):
        self.dir, self.path = out_dir, os.path.join(out_dir, self.FILE)
        self.lock = threading.Lock()
        try:
            with open(self.path, encoding="utf-8") as fh:
                d = json.load(fh)
            self.d = {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}
        except (OSError, ValueError):
            self.d = {}

    def plan(self, rows, idx, sig):
        """Chọn tên file xuất cho từng dòng. Không bao giờ đè lên file của video khác, của dòng khác, hay file không do app xuất.
        Mỗi dòng có mã riêng («ma») ghi kèm trong sổ, nên xoá hay thêm dòng khác không làm nhầm file. sig(i): dấu vân tay của dòng i."""
        duong = [os.path.normcase(os.path.abspath(r["video"])) for r in rows]
        con = {r["ma"] for r in rows if r.get("ma")}               # các dòng đang có trong bảng
        nguon = {n: re.sub(r"#\d+$", "", str(v.get("src", ""))) for n, v in self.d.items()}
        theo_ma = {v["ma"]: n for n, v in self.d.items() if v.get("ma")}
        lan, thu = {}, []
        for d in duong:
            lan[d] = lan.get(d, 0) + 1
            thu.append(lan[d])
        names = {i: theo_ma[rows[i]["ma"]] for i in idx if rows[i].get("ma") in theo_ma and nguon[theo_ma[rows[i]["ma"]]] == duong[i]}
        used = {n.lower() for n in names.values()} | {n.lower() for n, v in self.d.items() if v.get("ma") in con}
        for i in idx:
            if i in names:
                continue
            khoa = duong[i] if thu[i] == 1 else f"{duong[i]}#{thu[i]}"     # cách ghi của bản cũ: dòng trùng video thì thêm số thứ tự
            chon = []
            for n, v in self.d.items():                            # file cũ của chính video này mà dòng làm ra nó không còn
                if nguon[n] != duong[i] or n.lower() in used:
                    continue
                giong = v.get("sig") == sig(i)
                if giong or not rows[i].get("khop") and not v.get("khop") and (v.get("src") == khoa or v.get("ma")):
                    chon.append((not giong, v.get("src") != khoa, n))
            if chon:
                name = min(chon)[2]
            else:
                stem, n = os.path.splitext(os.path.basename(rows[i]["video"]))[0], 1
                stem = stem[:max(20, 235 - len(os.path.abspath(self.dir)))].rstrip(" .")       # Windows chỉ cho đường dẫn dài 260 ký tự
                while True:
                    name = stem + (f"_{n}" if n > 1 else "") + ".mp4"
                    if name.lower() not in used and not os.path.exists(os.path.join(self.dir, name)):
                        break
                    n += 1
            names[i] = name
            used.add(name.lower())
        return names

    def is_done(self, name, sig):
        return self.d.get(name, {}).get("sig") == sig and os.path.isfile(os.path.join(self.dir, name))

    def add(self, name, row, sig):
        with self.lock:
            self.d[name] = {"src": os.path.normcase(os.path.abspath(row["video"])), "ma": row["ma"], "sig": sig, **({"khop": 1} if row.get("khop") else {})}
            write_json(self.path, json.dumps(self.d, ensure_ascii=False, indent=0))


def file_id(path):
    try:
        st = os.stat(path)
        return [path, st.st_size, int(st.st_mtime)]
    except OSError:
        return [path]


def job_sig(row, segs, pmap, cfg):
    """Dấu vân tay của 1 lần xuất: đổi chữ, popup, logo, cài đặt hay file nguồn thì dấu này đổi theo."""
    doc = V.text_of(row, cfg) if cfg["voice_on"] else ""
    d = {"video": file_id(row["video"]), "logo": file_id(cfg["logo_file"]) if cfg["logo_file"] else "",
         "cfg": {k: v for k, v in cfg.items() if k not in ("out", "workers", "gpu", "skip") and not k.startswith(("mix_", "kb_", "nhac_"))
                 and (doc or not k.startswith("voice_"))}, "segs": {}}   # không đọc gì: đổi giọng, tốc độ không phải xuất lại
    if doc:
        d["voice"] = doc
        if row.get("khop"):
            d["khop"] = 1
    elif cfg["voice_goc"] == E.TIENG_GOC[1]:
        d["goc"] = 0
    if cfg["nhac_on"]:
        d["nhac"] = [file_id(row.get("nhac") or ""), cfg["nhac_doc"], cfg["nhac_vang"]]
    for s in segs:
        p = pmap[s].get(row["segs"][s]["popup"])
        d["segs"][s] = [row["segs"][s], {k: v for k, v in p.items() if k != "on"} if p else None,
                        [file_id(p["file"])] + [file_id(l["file"]) for l in p.get("logos", [])] if p else None]
    return hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


class VScroll(ttk.Frame):
    def __init__(self, parent, width=None):
        super().__init__(parent)
        self.cv = tk.Canvas(self, highlightthickness=0, **({"width": width} if width else {}))
        sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.inner = ttk.Frame(self.cv)
        self.inner.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        # phải có sẵn bề rộng: để tự co theo chữ thì dòng chú thích và khung co giãn qua lại mãi không dừng
        self.win = self.cv.create_window((0, 0), window=self.inner, anchor="nw", width=width or px(560))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self.win, width=e.width))
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)

    @staticmethod
    def on_wheel(e):
        """Lăn chuột ở bất kỳ đâu trong vùng cuộn đều cuộn được (gắn 1 lần cho cả app)."""
        w = e.widget
        if not isinstance(w, tk.Misc):
            return
        if isinstance(w, (tk.Text, tk.Listbox, ttk.Treeview)) and w.yview() != (0.0, 1.0):
            return                                                 # ô này tự cuộn nội dung của nó
        while w is not None and not isinstance(w, VScroll):
            w = w.master
        if w is not None and w.cv.yview() != (0.0, 1.0):
            w.cv.yview_scroll(int(-e.delta if E.IS_MAC else -e.delta / 120), "units")


class PrimaryMac(tk.Label):
    """Nút chính có màu trên Mac (nút thường của Mac không cho đổi màu)."""
    BG, HOVER, OFF = "#0a8f4f", "#0b7a45", "#a9b8b0"

    def __init__(self, parent, text, command):
        super().__init__(parent, text=text, bg=self.BG, fg="white", font=("Segoe UI", 10, "bold"), padx=14, pady=5,
                         cursor="hand2", takefocus=1, highlightthickness=1)
        self.command, self.off = command, False
        self.bind("<ButtonRelease-1>", lambda e: self.invoke() if 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height() else None)
        self.bind("<Return>", lambda e: self.invoke())
        self.bind("<space>", lambda e: self.invoke())
        self.bind("<Enter>", lambda e: self.off or self.configure(bg=self.HOVER))
        self.bind("<Leave>", lambda e: self.off or self.configure(bg=self.BG))

    def invoke(self):
        if not self.off:
            self.command()

    def state(self, spec):
        self.off = "disabled" in spec
        self.configure(bg=self.OFF if self.off else self.BG, cursor="arrow" if self.off else "hand2")


class PrimaryWin(ttk.Button):
    """Nút chính màu xanh, bo góc như các nút khác."""
    def __init__(self, parent, text, command):
        super().__init__(parent, text=text, command=command, style="Chinh.TButton", cursor="hand2")


Primary = PrimaryWin if GD.WIN else PrimaryMac


def note(parent, text="", color=GD.MO, **kw):
    """Dòng chữ tự xuống hàng theo độ rộng thật, không bị cắt. Nhớ pack(fill="x") hoặc grid(sticky="we")."""
    lb = ttk.Label(parent, text=text, foreground=color, **kw)
    lb.bind("<Configure>", lambda e: lb.configure(wraplength=max(60, e.width - 4)))
    return lb


def group(parent, text):
    """Khối có viền và tiêu đề, gom những thứ liên quan vào một chỗ."""
    return ttk.LabelFrame(parent, text=text, padding=(px(12), px(6), px(12), px(8)))


class UI:
    """Mấy món giao diện dùng chung cho cửa sổ ở file khác."""
    note, group, Primary = staticmethod(note), staticmethod(group), Primary


def image_size(path):
    """(rộng, cao) hoặc None + báo lỗi nếu file không phải ảnh dùng được."""
    try:
        with Image.open(path) as im:
            im.load()
            return im.size
    except Exception:
        messagebox.showerror("Không mở được ảnh", f"{os.path.basename(path)} không phải file ảnh hợp lệ hoặc đã hỏng.\nHãy chọn file PNG khác.")
        return None


def fmt_time(s):
    s = int(s)
    return f"{s // 3600} giờ {s % 3600 // 60} phút" if s >= 3600 else f"{s // 60} phút {s % 60} giây" if s >= 60 else f"{s} giây"


def don_tam(tuoi, *dau):
    """Xoá file tạm của app trong thư mục Temp, cũ hơn tuoi giây (còn sót lại khi app bị tắt ngang)."""
    goc = tempfile.gettempdir()
    try:
        ten = [n for n in os.listdir(goc) if n.startswith(dau)]
    except OSError:
        return
    for n in ten:
        p = os.path.join(goc, n)
        try:
            if time.time() - os.path.getmtime(p) >= tuoi:
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
        except OSError:
            pass


def nap_chu(t, s):
    """Thay chữ trong ô bằng code. Xoá luôn lịch sử hoàn tác, nếu không Ctrl+Z sẽ lôi chữ của video khác về."""
    t.delete("1.0", "end")
    t.insert("1.0", s)
    t.edit_reset()
    t.edit_modified(False)


class App(tk.Tk):
    def __init__(self):
        GD.net()
        super().__init__()
        GD.ap(self)
        self.title(f"Popup Video Hàng Loạt {VER}")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(px(1500), int(sw * 0.96)), min(px(900), int(sh * 0.88))
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{20 if E.IS_MAC else 10}")
        self.minsize(min(px(1180), sw), min(px(620), int(sh * 0.88)))
        self.running = False
        self._saved = None
        self._flag_job = None
        if E.IS_MAC:
            try:                                                   # chữ của app thiết kế cho nền sáng
                self.tk.call("::tk::unsupported::MacWindowStyle", "appearance", self._w, "aqua")
            except tk.TclError:
                pass
            self.createcommand("::tk::mac::Quit", self._on_close)  # Cmd+Q cũng phải lưu
        self.rows = []
        self.popups = {s: [] for s in E.SEGS}                      # kho popup riêng cho Đầu / Giữa / Cuối
        self.lists = {s: {k: "" for k in E.KINDS} for s in E.SEGS}  # danh sách chữ riêng từng phần
        self.cur_seg = tk.StringVar(value="start")
        self._shown_seg = "start"
        self.cfg = copy.deepcopy(E.DEFAULT_CFG)
        self.cfg["out"] = DEFAULT_OUT
        self.q = queue.Queue()
        self.meta, self.frames, self.imgcache, self._dau_v = {}, {}, {}, {}
        self._jobs, self._want, self._pending = queue.LifoQueue(), {}, set()
        threading.Thread(target=self._loader, daemon=True).start()
        self._ed_dirty = False
        self.preview_job = None
        self.stop_flag = False
        self.mix_win = self.kb_win = self._mv = self.rb_bang = None
        self._ap_undo, self._ap_msg, self.ap_chu = None, "", tk.BooleanVar(value=False)
        self.cur_pop = None
        self._loading = False
        os.makedirs(E.FONT_DIR, exist_ok=True)
        self._load_state()
        self._build_ui()
        self.refresh_table(False)
        self.refresh_popup_list()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll)
        self.after(120, self._init_sashes)
        self.after(300, self.schedule_preview)
        self.after(15000, self._autosave)

    # ------------------------------------------------------------ lưu / nạp
    def _load_state(self):
        if not os.path.isfile(STATE):
            return
        try:
            with open(STATE, encoding="utf-8") as fh:
                st = json.load(fh)
            self.rows = [self._fix_row(r) for r in st.get("rows", []) if isinstance(r, dict) and r.get("video")]
            pp, ls = st.get("popups", {}), st.get("lists", {})
            if isinstance(pp, list):                                # file lưu cũ (1 kho chung)
                pp = {"start": pp}
            if ls and not isinstance(next(iter(ls.values())), dict):
                ls = {"start": ls}
            for s in E.SEGS:
                self.popups[s] = pp.get(s, [])
                self.lists[s].update(ls.get(s, {}))
            self.cfg.update(st.get("cfg", {}))
            for k in ("voice_read", "voice_mute"):                 # cài đặt của bản cũ, giờ không dùng nữa
                self.cfg.pop(k, None)
        except Exception as e:
            bak = STATE + ".loi"                                   # giữ lại bản hỏng, không để bị ghi đè mất
            try:
                shutil.copyfile(STATE, bak)
            except OSError:
                pass
            messagebox.showwarning("Không đọc được dữ liệu cũ", f"File lưu bị lỗi ({e}).\nĐã giữ một bản ở:\n{bak}")

    @staticmethod
    def _fix_row(r):
        """Chuyển dòng của bản cũ (không có 'segs') sang định dạng mới, bổ sung phần thiếu."""
        empty = {"popup": "", "title": "", "desc": "", "date": "", "source": ""}
        segs = r.get("segs") if isinstance(r.get("segs"), dict) else {}
        if not segs:                                   # bản cũ: chữ nằm thẳng trên dòng
            segs = {"start": {k: str(r.get(k, "")) for k in ("title", "desc", "date", "source")}}
        fixed = {}
        for s in E.SEGS:
            sg = dict(empty)
            sg.update({k: v for k, v in (segs.get(s) or {}).items() if k in empty and isinstance(v, str)})
            fixed[s] = sg
        voice = r.get("voice") or next((v["voice"] for v in segs.values() if isinstance(v, dict) and v.get("voice")), "")
        return {"video": r["video"], "ma": str(r.get("ma") or uuid.uuid4().hex[:12]), "status": str(r.get("status", "")), "voice": str(voice), "segs": fixed, **({"khop": True} if r.get("khop") else {}),
                **({"nhac": str(r["nhac"])} if r.get("nhac") else {})}

    def _save_state(self):
        """Chỉ ghi khi có thay đổi. Trả về lỗi (nếu có) thay vì làm văng app."""
        self._store_lists()
        text = json.dumps({"rows": self.rows, "popups": self.popups, "lists": self.lists, "cfg": self.cfg}, ensure_ascii=False)
        if text == self._saved:
            return None
        try:
            write_json(STATE, text)
        except OSError as e:
            return e
        self._saved = text
        return None

    def _autosave(self):
        self._save_state()
        if not self.running:
            threading.Thread(target=V.nha_ram, daemon=True).start()
        self.after(15000, self._autosave)

    def _on_close(self):
        if self.running and not messagebox.askyesno("Đang xuất video", "Đang xuất dở. Thoát sẽ dừng các video đang chạy "
                                                    "(video đã xong vẫn giữ nguyên).\nVẫn thoát?"):
            return
        self.stop_flag = True                                      # ngắt ffmpeg và dọn file tạm trước khi thoát
        th = getattr(self, "_runner", None)
        if th:
            th.join(5)
        err = self._save_state()
        if err and not messagebox.askyesno("Không lưu được", f"Không lưu được dữ liệu: {err}\nVẫn thoát?"):
            return
        V.stop_play()
        don_tam(0, f"popupvid_nghe_{os.getpid()}")
        self.destroy()

    # ------------------------------------------------------------ biến cài đặt gắn vào cfg
    def cvar(self, key):
        d = E.DEFAULT_CFG[key]
        if isinstance(d, bool):
            v = tk.BooleanVar(value=self.cfg[key])
        else:
            v = tk.StringVar(value=str(self.cfg[key]))

        def cb(*_):
            try:
                val = v.get()
                if isinstance(d, bool):
                    pass
                elif isinstance(d, int):
                    val = int(so(val))
                elif isinstance(d, float):
                    val = so(val)
                elif key in DUONG_DAN:
                    val = val.strip().strip('"')
            except (ValueError, tk.TclError):
                return
            self.cfg[key] = val
            self.schedule_preview()
        v.trace_add("write", cb)
        return v

    # ------------------------------------------------------------ UI
    def _menu_chu(self, e):
        """Bấm chuột phải ở ô chữ: Cắt, Chép, Dán, Chọn hết."""
        x = e.widget
        if "disabled" in str(x.cget("state")) and x is not getattr(self, "log", None):
            return
        x.focus_set()
        sua = str(x.cget("state")) not in ("disabled", "readonly")

        def lam(su_kien):
            x.event_generate(su_kien)
            x.event_generate("<KeyRelease>")                       # để các ô đếm số dòng, số ký tự cập nhật theo
        if getattr(self, "_m_chu", None):
            self._m_chu.destroy()
        m = self._m_chu = tk.Menu(self, tearoff=0, font=("Segoe UI", 10))
        for t, s, can in (("Cắt", "<<Cut>>", sua), ("Chép", "<<Copy>>", True), ("Dán", "<<Paste>>", sua), ("Chọn hết", "<<SelectAll>>", True)):
            m.add_command(label=t, state="normal" if can else "disabled", command=lambda s=s: lam(s))
        m.tk_popup(e.x_root, e.y_root)

    def _build_ui(self):
        # 3 cột: kéo thanh xám giữa các cột để đổi độ rộng (tk.PanedWindow có tay nắm to, dễ kéo trên Mac)
        self.bind_all("<MouseWheel>", VScroll.on_wheel)
        for c in ("Text", "TEntry", "Entry"):
            self.bind_class(c, "<Button-3>", self._menu_chu)
        self.unbind_class("TCombobox", "<MouseWheel>")             # lăn chuột qua ô chọn không được tự đổi giá trị
        main = tk.PanedWindow(self, orient="horizontal", sashwidth=px(8), sashrelief="flat", sashcursor="sb_h_double_arrow",
                              opaqueresize=True, bd=0, bg="#d3dae1")
        main.pack(fill="both", expand=True)
        self.main_pw = main
        # trái: bảng video
        left = ttk.Frame(main)
        main.add(left, minsize=px(300), stretch="always", width=420)
        self.lbl_count = ttk.Label(left, text="", font=("Segoe UI", 11, "bold"))
        self.lbl_count.pack(anchor="w", padx=10, pady=(10, 6))
        bar, bar1, bar2 = ttk.Frame(left), ttk.Frame(left), ttk.Frame(left)
        bar.pack(fill="x", padx=8, pady=(0, 4))
        bar1.pack(fill="x", padx=8, pady=(0, 8))
        self.lbl_bad = note(left, "", GD.MO)
        self.lbl_bad.pack(side="bottom", fill="x", padx=10, pady=(0, 8))
        bar2.pack(side="bottom", fill="x", padx=8, pady=8)
        for fr, text, cmd in ((bar, "+ Thêm video", self.add_files), (bar, "+ Thêm thư mục", self.add_folder),
                              (bar1, "🔀 Trộn video…", self.open_mix), (bar1, "📝 Nhiều kịch bản…", self.open_kb),
                              (bar2, "Sửa chữ…", self.open_row), (bar2, "Xoá dòng chọn", self.delete_rows), (bar2, "Xoá hết", self.delete_all)):
            ttk.Button(fr, text=text, command=cmd).pack(side="left", padx=2)
        box = ttk.Frame(left)
        box.pack(fill="both", expand=True, padx=(6, 2))
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(box, columns=[c[0] for c in COLS], show="headings", selectmode="extended")
        for k, t, w in COLS:
            self.tree.heading(k, text=t, anchor="w")
            self.tree.column(k, width=px(w), minwidth=px(40), anchor="w", stretch=False)
        self.tree.tag_configure("done", foreground=GD.XANH_CHU)
        self.tree.tag_configure("err", background="#fde8e8")
        self.tree.tag_configure("bad", foreground=GD.DO)
        self.lbl_empty = ttk.Label(self.tree, text="Chưa có video nào\n\nBấm «+ Thêm video» để chọn file,\n«Trộn video» để ghép video mới,\nhoặc «Nhiều kịch bản» để app tự đọc\nvà chọn video cho từng kịch bản.",
                                   justify="center", foreground=GD.MO, background=GD.TRANG if GD.WIN else "")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(box, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="we")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.open_row)
        self.tree.bind("<Return>", self.open_row)
        self.tree.bind("<Control-a>", lambda e: (self.tree.selection_set(self.tree.get_children()), "break")[1])

        # giữa: tab
        mid = ttk.Frame(main)
        main.add(mid, minsize=px(580), stretch="always", width=640)
        self.segbar = segbar = ttk.Frame(mid)
        ttk.Label(segbar, text="Phần nào của video:", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 8))
        for s in E.SEGS:
            ttk.Radiobutton(segbar, text=E.SEG_NAMES[s], value=s, variable=self.cur_seg, style="Phan.TRadiobutton",
                            command=self.on_seg_change).pack(side="left", padx=(0, 4))
        self.nb = nb = ttk.Notebook(mid)
        nb.pack(fill="both", expand=True, padx=4, pady=6)
        self.tabs = {}
        for key, text in (("content", " 1. Nội dung "), ("popup", " 2. Popup "), ("set", " 3. Cài đặt "),
                          ("voice", " 4. Voice "), ("run", " 5. Xuất ")):
            f = ttk.Frame(nb)
            nb.add(f, text=text)
            self.tabs[key] = f
        self._tab_content()
        self._row_window()
        self._tab_popup()
        self._tab_settings()
        self._tab_voice()
        self._tab_run()
        nb.bind("<<NotebookTabChanged>>", lambda e: self._tab_changed())
        self._place_segbar()

        # phải: xem trước
        right = ttk.Frame(main)
        main.add(right, minsize=px(260), stretch="always", width=380)
        self.lbl_pv = ttk.Label(right, text="Xem trước", font=("Segoe UI", 11, "bold"))
        self.lbl_pv.pack(pady=(10, 0))
        note(right, "Kéo popup, logo để dời; kéo góc để đổi cỡ", anchor="center", justify="center").pack(fill="x", padx=6)
        self.canvas = tk.Label(right, bg="#1f252b")
        self.canvas.pack(fill="both", expand=True, padx=6, pady=6)
        self.canvas.bind("<Configure>", lambda e: self.schedule_preview(150))
        self.canvas.bind("<Motion>", self._pv_motion)
        self.canvas.bind("<ButtonPress-1>", self._pv_press)
        self.canvas.bind("<B1-Motion>", self._pv_drag)
        self.canvas.bind("<ButtonRelease-1>", self._pv_release)
        self.photo = None
        self.pv = None
        self._pv_state = None

    def _place_segbar(self):
        """Đầu / Giữa / Cuối chỉ thuộc tab Nội dung và Popup; Cài đặt, Voice, Xuất là của cả video."""
        cur = self.nb.select()
        page = next((self.tabs[k] for k in ("content", "popup") if str(self.tabs[k]) == cur), None)
        self.segbar.pack_forget()
        if page:
            self.segbar.pack(in_=page, side="top", fill="x", padx=10, pady=(10, 2), before=page.pack_slaves()[0])
            self.segbar.lift()

    def _tab_changed(self):
        self._place_segbar()
        self._summary()
        if self._ed_dirty:
            self._ed_refresh()
        self.schedule_preview(100)
        self.update_voice_info()

    def _init_sashes(self):
        """Chia 3 cột theo tỉ lệ ~ 27% / 47% / 26% (cột giữa đủ rộng cho khung chỉnh video + cột điều khiển)."""
        try:
            self.update_idletasks()
            W = self.main_pw.winfo_width()
            if W < 900 and W < self.winfo_width():
                return self.after(150, self._init_sashes)
            x1 = max(px(300), int(W * 0.27))
            x2 = max(x1 + px(600), int(W * 0.74))
            x2 = min(x2, W - px(270))
            self.main_pw.sash_place(0, x1, 0)
            self.main_pw.sash_place(1, x2, 0)
        except tk.TclError:
            pass

    # ---- tab 1: danh sách chữ
    def _tab_content(self):
        f = self.tabs["content"]
        b = ttk.Frame(f)
        b.pack(side="bottom", fill="x", padx=12, pady=12)
        Primary(b, "🎲 Bốc ngẫu nhiên cho TẤT CẢ video", lambda: self.assign(False)).pack(side="left")
        ttk.Button(b, text="🎲 Chỉ dòng đã chọn", command=lambda: self.assign(True)).pack(side="left", padx=8)
        note(f, "Mỗi dòng là một nội dung. App bốc ngẫu nhiên cho từng video, dùng hết danh sách mới lặp lại.").pack(fill="x", padx=12, pady=(8, 0))
        self.list_texts, self.list_lbls = {}, {}
        g = ttk.Frame(f)                                           # các ô tự giãn theo chiều cao cửa sổ, không phải cuộn
        g.pack(fill="both", expand=True, padx=12)
        g.columnconfigure((0, 1), weight=1, uniform="c")
        for k, r, c, span, h in (("title", 0, 0, 2, 7), ("desc", 2, 0, 2, 7), ("date", 4, 0, 1, 3), ("source", 4, 1, 1, 3)):
            lbl = ttk.Label(g, text=E.KIND_NAMES[k], font=("Segoe UI", 10, "bold"))
            lbl.grid(row=r, column=c, columnspan=span, sticky="w", pady=(10, 3), padx=(6 if c else 0, 0))
            t = tk.Text(g, height=h, width=20, wrap="word", font=("Segoe UI", 11), undo=True)
            nap_chu(t, self.lists[self._shown_seg].get(k, ""))
            t.grid(row=r + 1, column=c, columnspan=span, sticky="nswe", padx=(6 if c else 0, 6 if span == 1 and not c else 0))
            g.rowconfigure(r + 1, weight=h)
            t.bind("<KeyRelease>", lambda e, k=k: self._count_list(k))
            self.list_texts[k], self.list_lbls[k] = t, lbl
            self._count_list(k)

    def _store_lists(self):
        for k, t in self.list_texts.items():
            self.lists[self._shown_seg][k] = t.get("1.0", "end").strip("\n")

    def _show_lists(self):
        for k, t in self.list_texts.items():
            nap_chu(t, self.lists[self._shown_seg].get(k, ""))
            self._count_list(k)

    def _count_list(self, k):
        n = len([l for l in self.list_texts[k].get("1.0", "end").splitlines() if l.strip()])
        self.list_lbls[k].configure(text=f"{E.KIND_NAMES[k]}  ({n} dòng)" if n or k in ("title", "desc") else f"{E.KIND_NAMES[k]}  (để trống thì không hiện)")

    def lines(self, seg, k):
        if seg == self._shown_seg:
            self._store_lists()
        return [l.strip() for l in self.lists[seg].get(k, "").splitlines() if l.strip()]

    def seg_on(self, s):
        return s == "start" and self.cfg["seg_start_on"] or s != "start" and self.cfg[f"seg_{s}_on"]

    def assign(self, only_sel):
        idx = self.sel_idx() if only_sel else list(range(len(self.rows)))
        if not idx:
            return messagebox.showinfo("Chưa có video", "Thêm video (hoặc chọn dòng) trước.")
        segs = [s for s in E.SEGS if self.seg_on(s)]
        for s in segs:
            if not [p for p in self.popups[s] if p.get("on", True)]:
                return messagebox.showwarning("Chưa có popup", f"Phần «{E.SEG_NAMES[s]}» chưa có popup nào.\n"
                                              "Chọn phần đó ở trên rồi sang tab 2 để thêm popup (PNG).")
        if any(self.rows[i]["segs"][s]["title"] for i in idx for s in segs) and \
                not messagebox.askyesno("Bốc lại", "Một số dòng đã có chữ. Bốc ngẫu nhiên sẽ GHI ĐÈ. Tiếp tục?"):
            return
        decks = {s: {k: Deck(self.lines(s, k)) for k in E.KINDS} for s in segs}
        pdecks = {s: Deck([p["file"] for p in self.popups[s] if p.get("on", True)]) for s in segs}
        for i in idx:
            for s in segs:
                self.rows[i]["segs"][s].update(popup=pdecks[s].next(), **{k: decks[s][k].next() for k in E.KINDS})
        self.refresh_table()
        self.on_select()

    # ---- cửa sổ sửa chữ riêng cho 1 video (bấm đúp ở bảng)
    def _row_window(self):
        f = self.row_win = tk.Toplevel(self)
        f.withdraw()
        f.title("Sửa chữ của video")
        f.geometry(f"{px(560)}x{px(560)}")
        f.transient(self)
        f.protocol("WM_DELETE_WINDOW", f.withdraw)
        f.bind("<Escape>", lambda e: f.withdraw())
        self.lbl_row = note(f, "", GD.XANH_CHU, font=("Segoe UI", 11, "bold"))
        self.lbl_row.pack(fill="x", padx=10, pady=(10, 4))
        sb = ttk.Frame(f)
        sb.pack(fill="x", padx=10, pady=(0, 8))
        for s in E.SEGS:
            ttk.Radiobutton(sb, text=E.SEG_NAMES[s], value=s, variable=self.cur_seg, style="Phan.TRadiobutton",
                            command=self.on_seg_change).pack(side="left", padx=(0, 4))
        self.rv = {"popup": tk.StringVar(), "date": tk.StringVar(), "source": tk.StringVar()}
        form = ttk.Frame(f)
        form.pack(fill="x", padx=10)
        ttk.Label(form, text="Popup").grid(row=0, column=0, sticky="w", pady=3)
        self.cb_rpopup = ttk.Combobox(form, textvariable=self.rv["popup"], state="readonly", width=40)
        self.cb_rpopup.grid(row=0, column=1, sticky="w", pady=2, padx=(8, 0))
        ttk.Label(form, text="Ngày đăng").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(form, textvariable=self.rv["date"], width=24).grid(row=1, column=1, sticky="w", pady=2, padx=(8, 0))
        ttk.Label(form, text="Nguồn").grid(row=2, column=0, sticky="w", pady=3)
        ttk.Entry(form, textvariable=self.rv["source"], width=40).grid(row=2, column=1, sticky="w", pady=2, padx=(8, 0))
        self.lbl_t = ttk.Label(f, text="Tiêu đề")
        self.lbl_t.pack(anchor="w", padx=10, pady=(10, 0))
        self.t_title = tk.Text(f, height=5, wrap="word", font=("Segoe UI", 11), undo=True)
        self.t_title.pack(fill="x", padx=10)
        self.lbl_d = ttk.Label(f, text="Mô tả")
        self.lbl_d.pack(anchor="w", padx=10, pady=(10, 0))
        self.t_desc = tk.Text(f, height=4, wrap="word", font=("Segoe UI", 11), undo=True)
        self.t_desc.pack(fill="x", padx=10)
        for v in self.rv.values():
            v.trace_add("write", lambda *a: self.form_to_row())
        for t in (self.t_title, self.t_desc):
            t.bind("<<Modified>>", self._text_modified)
        b = ttk.Frame(f)
        b.pack(fill="x", padx=10, pady=12)
        Primary(b, "Xong", f.withdraw).pack(side="right")
        ttk.Button(b, text="🎲 Bốc lại phần này", command=self.reroll).pack(side="left")
        note(f, "Sửa tới đâu app lưu tới đó. Muốn sửa video khác thì bấm vào video đó ở bảng, không cần đóng cửa sổ này.").pack(fill="x", padx=10, pady=(0, 10))

    def open_row(self, e=None):
        if e is not None and e.type == tk.EventType.ButtonPress and not self.tree.identify_row(e.y):
            return
        if not self.sel_idx():
            return messagebox.showinfo("Chưa chọn video", "Hãy bấm chọn 1 video ở bảng trước.")
        w = self.row_win
        if w.state() == "withdrawn":
            w.geometry(f"{px(560)}x{px(560)}+{self.winfo_rootx() + px(430)}+{self.winfo_rooty() + px(60)}")
        w.deiconify()
        w.lift()
        self.t_title.focus_set()

    def pop_label(self, path):
        for i, p in enumerate(self.pops):
            if p["file"] == path:
                return f"{i + 1}. {os.path.basename(path)}"
        return ""

    @property
    def pops(self):
        """Kho popup của phần đang chỉnh (Đầu/Giữa/Cuối)."""
        return self.popups[self.cur_seg.get()]

    def pop_by_path(self, path, seg=None):
        for p in self.popups[seg or self.cur_seg.get()]:
            if p["file"] == path:
                return p
        return None

    def on_seg_change(self):
        self._store_lists()
        self._shown_seg = self.cur_seg.get()
        self._show_lists()
        self.cur_pop = None
        self.refresh_popup_list()
        self.on_select()

    def on_select(self, _=None):
        idx = self.sel_idx()
        self._loading = True
        if idx:
            sg = self.rows[idx[0]]["segs"][self.cur_seg.get()]
            self.cb_rpopup["values"] = [f"{i + 1}. {os.path.basename(p['file'])}" for i, p in enumerate(self.pops)]
            self.rv["popup"].set(self.pop_label(sg["popup"]))
            self.rv["date"].set(sg["date"])
            self.rv["source"].set(sg["source"])
            for t, k in ((self.t_title, "title"), (self.t_desc, "desc")):
                nap_chu(t, sg[k])
        self.lbl_row.configure(text=os.path.basename(self.rows[idx[0]]["video"]) if idx else "Chưa chọn video")
        nap_chu(self.t_voice, self.rows[idx[0]]["voice"] if idx else "")
        self._loading = False
        self.update_voice_info()
        self.update_counters()
        self._bad_note()
        self._ed_refresh()
        self.schedule_preview(120)

    def _ed_refresh(self):
        """Vẽ lại khung chỉnh popup; tab đang ẩn thì để dành tới lúc mở tab."""
        if self.cur_pop is None or not getattr(self, "ed_canvas", None) or self.cur_pop >= len(self.pops):
            return
        self._ed_dirty = self.nb.select() != str(self.tabs["popup"])
        if not self._ed_dirty:
            self.ed_redraw()

    def _text_modified(self, e):
        if e.widget.edit_modified():
            e.widget.edit_modified(False)
            self.form_to_row()

    def form_to_row(self):
        if self._loading:
            return
        idx = self.sel_idx()
        if not idx:
            return
        r = self.rows[idx[0]]
        sg = r["segs"][self.cur_seg.get()]
        sel = self.rv["popup"].get()
        for i, p in enumerate(self.pops):
            if sel == f"{i + 1}. {os.path.basename(p['file'])}":
                sg["popup"] = p["file"]
        sg["date"], sg["source"] = self.rv["date"].get(), self.rv["source"].get()
        sg["title"], sg["desc"] = self.t_title.get("1.0", "end").strip(), self.t_desc.get("1.0", "end").strip()
        self.update_row_view(idx[0])
        self.update_counters()
        self.schedule_preview()

    def update_counters(self):
        idx = self.sel_idx()
        for lbl, k, t in ((self.lbl_t, "title", self.t_title), (self.lbl_d, "desc", self.t_desc)):
            txt = E.KIND_NAMES[k]
            colr = "black"
            if idx:
                sg = self.rows[idx[0]]["segs"][self.cur_seg.get()]
                p = self.pop_by_path(sg["popup"])
                n = len(t.get("1.0", "end").strip())
                if p and os.path.isfile(p["file"]):
                    z = p["zones"][k]
                    cap = E.max_chars(z, z["min_size"])
                    ok = E.fits(z, t.get("1.0", "end").strip())
                    txt += f"   {n} ký tự  (tối đa ≈ {cap})" + ("" if ok else "  — QUÁ DÀI, sẽ tràn khung!")
                    colr = GD.CHU if ok else GD.DO
            lbl.configure(text=txt, foreground=colr)

    def reroll(self):
        idx = self.sel_idx()
        if not idx:
            return
        seg = self.cur_seg.get()
        pops = [p["file"] for p in self.pops if p.get("on", True)]
        sg = self.rows[idx[0]]["segs"][seg]
        for k in E.KINDS:
            ls = self.lines(seg, k)
            sg[k] = random.choice(ls) if ls else ""
        if pops:
            sg["popup"] = random.choice(pops)
        self.update_row_view(idx[0])
        self.on_select()

    # ---- tab 2: popup
    def _tab_popup(self):
        tab = self.tabs["popup"]
        side = VScroll(tab, width=px(SIDE_W))                          # phải: điều khiển · trái: khung video tự co vừa màn hình
        side.pack(side="right", fill="y")
        lf = ttk.Frame(tab)
        lf.pack(side="left", fill="both", expand=True)
        note(lf, "Bấm vào popup, khung chữ hoặc logo để chọn. Kéo bên trong để dời, kéo góc hoặc cạnh để đổi cỡ.").pack(side="bottom", fill="x", padx=(8, 4), pady=(0, 4))
        self.ed_host = ttk.Frame(lf, width=300, height=400)
        self.ed_host.pack(fill="both", expand=True, padx=(8, 4), pady=6)
        self.ed_host.pack_propagate(False)
        self.ed_canvas = tk.Canvas(self.ed_host, width=300, height=400, bg="#6f7f8f", highlightthickness=0)
        self.ed_canvas.place(relx=0.5, rely=0, anchor="n")
        self.ed_canvas.bind("<Motion>", self._ed_motion)
        self.ed_canvas.bind("<ButtonPress-1>", self._ed_press)
        self.ed_canvas.bind("<B1-Motion>", self._ed_drag)
        self.ed_canvas.bind("<ButtonRelease-1>", self._ed_release)
        self._ed_job = None
        self.ed_host.bind("<Configure>", self._ed_resized)

        kho, chu, logo = (group(side.inner, t) for t in ("Kho popup", "Khung chữ trên popup", "Logo"))
        for x in (kho, chu, logo):
            x.pack(fill="x", padx=(4, 6), pady=(4, 6))
        bar = ttk.Frame(kho)
        bar.pack(fill="x")
        ttk.Button(bar, text="+ Thêm popup…", command=self.add_popup).pack(side="left")
        ttk.Button(bar, text="Xoá popup", command=self.del_popup).pack(side="left", padx=6)
        self.pop_list = tk.Listbox(kho, height=4, exportselection=False)
        self.pop_list.pack(fill="x", pady=6)
        self.pop_list.bind("<<ListboxSelect>>", lambda e: self.select_popup())
        self.pop_on = tk.BooleanVar(value=True)
        ttk.Checkbutton(kho, text="Dùng khi bốc ngẫu nhiên", variable=self.pop_on, command=self._pop_on_changed).pack(anchor="w")
        note(kho, "File PNG nền trong, rộng 1080px, cao 700-900px.").pack(fill="x", pady=(4, 2))
        ttk.Button(kho, text="Lưu file mẫu để thiết kế…", command=self.save_guide).pack(anchor="w")
        zb = ttk.Frame(chu)
        zb.pack(fill="x")
        self.ed_zone = tk.StringVar(value="title")
        for n, k in enumerate(E.KINDS):
            ttk.Radiobutton(zb, text=E.KIND_NAMES[k], value=k, variable=self.ed_zone,
                            command=self.on_zone_radio).grid(row=n // 2, column=n % 2, sticky="w", padx=(0, 14))
        self.zone_frame = ttk.Frame(chu)
        self.zone_frame.pack(fill="x", pady=(4, 0))
        self.logo_frame = ttk.Frame(logo)
        self.logo_frame.pack(fill="x")
        self.sel = ("zone", "title")
        self._logo_ph = {}
        self._drag = None
        self.ed_photo = None

    def _ed_resized(self, e):
        if self._ed_job:
            self.after_cancel(self._ed_job)
        self._ed_job = self.after(60, self._ed_refit)

    def _ed_refit(self):
        self._ed_job = None
        if self.cur_pop is None or self.cur_pop < len(self.pops):
            self.ed_redraw()

    def refresh_popup_list(self):
        self.pop_list.delete(0, "end")
        for i, p in enumerate(self.pops):
            self.pop_list.insert("end", f"{i + 1}. {os.path.basename(p['file'])}" + ("" if p.get("on", True) else "  (tắt)"))
        if self.pops:
            i = self.cur_pop if self.cur_pop is not None and self.cur_pop < len(self.pops) else 0
            self.pop_list.selection_set(i)
            self.select_popup()
        else:
            self.cur_pop = None
            self.ed_redraw()
            for w in self.zone_frame.winfo_children():
                w.destroy()
            self.zone_frame.configure(height=1)                   # khung rỗng không tự co lại
            self.refresh_logo_panel()

    def add_popup(self):
        trung, dau = None, len(self.pops)
        for p in filedialog.askopenfilenames(title="Chọn file popup (PNG)", filetypes=[("PNG", "*.png")]):
            cu = next((i for i, q in enumerate(self.pops) if os.path.normcase(os.path.abspath(q["file"])) == os.path.normcase(os.path.abspath(p))), None)
            if cu is not None:                                     # đã có rồi: mở popup đó ra, không thêm bản thứ hai
                trung = cu
                continue
            size = image_size(p)
            if not size:
                continue
            w = size[0]
            if w != E.STD_POPUP_W:
                messagebox.showwarning("Khác kích thước chuẩn", f"{os.path.basename(p)} rộng {w}px (chuẩn {E.STD_POPUP_W}px).\n"
                                       "Vẫn dùng được nhưng nên thiết kế đúng 1080px để chữ/khung chính xác.")
            self.pops.append(E.new_popup_cfg(p))
        self.cur_pop = trung if trung is not None and len(self.pops) == dau else len(self.pops) - 1 if self.pops else None
        self.refresh_popup_list()

    def del_popup(self):
        if self.cur_pop is None:
            return
        gone = self.pops.pop(self.cur_pop)["file"]
        seg = self.cur_seg.get()
        for r in self.rows:
            if r["segs"][seg]["popup"] == gone:
                r["segs"][seg]["popup"] = ""
        self.cur_pop = None
        self.refresh_popup_list()
        self.refresh_table()

    def save_guide(self):
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile="popup_chuan_1080x800.png", filetypes=[("PNG", "*.png")])
        if p:
            E.make_guide_png(p)
            messagebox.showinfo("Đã lưu", "Mở file này trong Photoshop/Figma/Canva, xoá nền xanh và khung gợi ý rồi vẽ popup của bạn trên đúng kích thước đó.")

    def _pop_on_changed(self):
        if self.cur_pop is not None:
            self.pops[self.cur_pop]["on"] = self.pop_on.get()
            self.refresh_popup_list()

    def select_popup(self):
        sel = self.pop_list.curselection()
        if not sel:
            return
        self.cur_pop = sel[0]
        self.pop_on.set(self.pops[self.cur_pop].get("on", True))
        self.sel = ("zone", self.ed_zone.get())
        self.ed_redraw()
        self.build_zone_panel()
        self.refresh_logo_panel()
        self.schedule_preview()

    def on_zone_radio(self):
        if self.cur_pop is not None and not self.zone()["enabled"]:
            self.zone()["enabled"] = True                  # chọn khung đang tắt (Ngày đăng/Nguồn) -> bật luôn để kéo được
            self.after_zone_change()
        self.sel = ("zone", self.ed_zone.get())
        self.build_zone_panel()
        self.refresh_logo_panel()

    def zone(self):
        return self.pops[self.cur_pop]["zones"][self.ed_zone.get()]

    def ed_image(self):
        return self._img(self.pops[self.cur_pop]["file"])

    # ---------------- khung chỉnh = KHUNG VIDEO: kéo thả popup, khung chữ, logo ngay trên video
    ZONE_COLORS = {"title": "#ffd400", "desc": "#00dcff", "date": "#ff78c8", "source": "#a0ff78"}
    HANDLE_PX = 9
    LOCK = ("popup", "glogo", "logo")                      # các vật đổi cỡ giữ tỉ lệ (chỉ kéo góc)

    def ed_base_frame(self):
        """Khung hình video của dòng đang chọn (nếu có)."""
        idx = self.sel_idx()
        if not idx:
            return None
        r = self.rows[idx[0]]
        m = self.video_meta(r["video"])
        if not m:
            return None
        return self.get_frame(r["video"], E.frame_time(self.cfg, self.cur_seg.get(), self.row_dur(r, m[2])))

    def ed_geo(self):
        """Hình học của khung chỉnh: sc = px canvas / px video; pr = vị trí popup trên video; k = popup → video."""
        base, idx = self.ed_base_frame(), self.sel_idx()
        m = self.meta.get(self.rows[idx[0]]["video"]) if idx else None
        vw, vh = base.size if base else m[:2] if m else (720, 1280)
        hw, hh = self.ed_host.winfo_width(), self.ed_host.winfo_height()
        if hw < 50 or hh < 50:                                     # tab chưa hiện lần nào
            hw, hh = 340, 600
        sc = min(hw / vw, hh / vh)                                 # luôn thấy trọn khung video, không phải cuộn
        im = self.ed_image()
        pr = E._popup_rect_from_size(im.size, vw, vh, self.cfg)
        return {"base": base, "vw": vw, "vh": vh, "sc": sc, "pr": pr, "k": pr[2] / im.width}

    def ed_redraw(self):
        c = self.ed_canvas
        c.delete("all")
        im = self.ed_image() if self.cur_pop is not None else None
        if im is None:
            self.geo = None
            w, h = max(200, self.ed_host.winfo_width()), max(200, self.ed_host.winfo_height())
            c.configure(width=w, height=h)
            c.create_text(w / 2, h / 2, fill="white", width=w - 40, justify="center", font=("Segoe UI", 11), text=(
                "Chưa có popup cho phần này.\nBấm «+ Thêm popup (PNG)…» ở bên phải để bắt đầu." if self.cur_pop is None else
                "Không mở được file popup (bị di chuyển, xoá hoặc hỏng?)."))
            return
        g = self.ed_geo()
        self.geo = g
        w, h = max(1, int(g["vw"] * g["sc"])), max(1, int(g["vh"] * g["sc"]))
        c.configure(width=w, height=h)
        if g["base"] is not None:
            bg = g["base"].convert("RGB").resize((w, h), Image.BILINEAR)
        else:
            bg = Image.new("RGB", (w, h), (70, 80, 90))
        self.ed_photo = ImageTk.PhotoImage(bg)
        c.create_image(0, 0, anchor="nw", image=self.ed_photo, tags="bg")
        self.draw_overlay()

    def _cached_photo(self, key, make):
        if key not in self._logo_ph:
            if len(self._logo_ph) > 80:
                self._logo_ph.clear()
            self._logo_ph[key] = make()
        return self._logo_ph[key]

    def _img(self, path):
        dau = file_id(path)                                         # vừa lưu đè file trong Photoshop thì phải đọc lại
        if self.imgcache.get(path, (None,))[0] != dau:
            try:
                with Image.open(path) as im:
                    self.imgcache[path] = dau, im.convert("RGBA")
            except (OSError, ValueError, SyntaxError):              # mất file hoặc file hỏng
                self.imgcache[path] = dau, None
        return self.imgcache[path][1]

    def _photo_of(self, path, wpx, opacity=100):
        def make():
            src = self._img(path)
            if src is None:
                return None
            im = src.resize((max(1, wpx), max(1, round(src.height * wpx / src.width))), Image.BILINEAR)
            if opacity < 100:
                im.putalpha(im.getchannel("A").point(lambda v: int(v * opacity / 100)))
            return ImageTk.PhotoImage(im)
        return self._cached_photo((*file_id(path), wpx, opacity), make)

    def logo_rect(self, lg):
        """(x, y, w, h) của logo trong popup, theo pixel popup gốc."""
        src = self._img(lg["file"])
        ratio = (src.height / src.width) if src else 1
        return lg["x"], lg["y"], lg["w"], max(1, round(lg["w"] * ratio))

    def ed_items(self):
        """Danh sách vật kéo được: (sel, rect, đơn vị→canvas, gốc canvas). Thứ tự = ưu tiên chạm (trên cùng trước)."""
        g, sc = self.geo, self.geo["sc"]
        px, py, pw, ph = g["pr"]
        u_in = g["k"] * sc                                  # 1 px popup gốc = u_in px canvas
        ox, oy = px * sc, py * sc
        p = self.pops[self.cur_pop]
        items = []
        gl = E.logo_rect(self.cfg, g["vw"], g["vh"])
        if gl:
            items.append((("glogo", 0), list(gl), sc, (0, 0)))
        for i, lg in enumerate(p.get("logos", [])):
            items.append((("logo", i), list(self.logo_rect(lg)), u_in, (ox, oy)))
        for k in reversed(E.KINDS):
            if p["zones"][k]["enabled"]:
                items.append((("zone", k), list(p["zones"][k]["box"]), u_in, (ox, oy)))
        items.append((("popup", 0), [px, py, pw, ph], sc, (0, 0)))
        return items

    def draw_overlay(self):
        c = self.ed_canvas
        c.delete("ov")
        if self.cur_pop is None or not getattr(self, "geo", None):
            return
        g = self.geo = self.ed_geo()
        sc = g["sc"]
        pop = self.pops[self.cur_pop]
        px, py, pw, ph = g["pr"]
        ph_img = self._photo_of(pop["file"], int(pw * sc))
        if ph_img:
            c.create_image(px * sc, py * sc, anchor="nw", image=ph_img, tags="ov")
        for sel, (x, y, w, h), u, (ox, oy) in reversed(self.ed_items()):
            X, Y, W, H = ox + x * u, oy + y * u, w * u, h * u
            selected = self.sel == sel
            if sel[0] == "logo":
                lg = pop["logos"][sel[1]]
                im = self._photo_of(lg["file"], int(W), lg.get("opacity", 100))
                if im:
                    c.create_image(X, Y, anchor="nw", image=im, tags="ov")
            elif sel[0] == "glogo":
                im = self._photo_of(self.cfg["logo_file"], int(W), self.cfg.get("logo_opacity", 100))
                if im:
                    c.create_image(X, Y, anchor="nw", image=im, tags="ov")
            col = {"popup": "#00dcff", "glogo": "#ff5050", "logo": "#ff9a3c"}.get(sel[0]) or self.ZONE_COLORS.get(sel[1], "#fff")
            c.create_rectangle(X, Y, X + W, Y + H, outline=col, width=2 if selected else 1,
                               dash=() if selected or sel[0] == "popup" else (4, 3), tags="ov")
            if sel[0] == "zone":
                c.create_text(X + 4, Y + 2, anchor="nw", fill=col, text=E.KIND_NAMES[sel[1]], font=("Segoe UI", 9, "bold"), tags="ov")
            if selected:
                self._handles(X, Y, W, H, col, corners_only=sel[0] in self.LOCK)
        name = {"popup": "popup", "glogo": "logo hiện suốt video", "logo": "logo hiện cùng popup"}
        t = c.create_text(8, 5, anchor="nw", fill="#ffffff", font=("Segoe UI", 9, "bold"), tags="ov",
                          text=("Đang chọn: " + (name.get(self.sel[0]) or E.KIND_NAMES.get(self.sel[1], ""))))
        x0, y0, x1, y1 = c.bbox(t)                                  # nền tối sau chữ, để video sáng màu vẫn đọc được
        c.tag_lower(c.create_rectangle(x0 - 6, y0 - 3, x1 + 6, y1 + 3, fill="#20262e", outline="", tags="ov"), t)

    def _handles(self, x, y, w, h, col, corners_only=False):
        pts = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        if not corners_only:
            pts += [(x + w / 2, y), (x + w / 2, y + h), (x, y + h / 2), (x + w, y + h / 2)]
        for hx, hy in pts:
            self.ed_canvas.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4, fill=col, outline="black", tags="ov")

    def _hit(self, ex, ey):
        """(sel, rect, handle, u, origin) hoặc None."""
        tol = self.HANDLE_PX
        items = self.ed_items()

        def test(it, handles_only):
            sel, (x, y, w, h), u, (ox, oy) = it
            X, Y, W, H = ox + x * u, oy + y * u, w * u, h * u
            if not (X - tol <= ex <= X + W + tol and Y - tol <= ey <= Y + H + tol):
                return None
            hd = ("n" if abs(ey - Y) <= tol else "s" if abs(ey - (Y + H)) <= tol else "") + \
                 ("w" if abs(ex - X) <= tol else "e" if abs(ex - (X + W)) <= tol else "")
            if sel[0] in self.LOCK and len(hd) == 1:
                hd = "" if handles_only else "move"
            if hd:
                return sel, [x, y, w, h], hd, u, (ox, oy)
            if not handles_only and X <= ex <= X + W and Y <= ey <= Y + H:
                return sel, [x, y, w, h], "move", u, (ox, oy)
            return None
        for it in items:                                    # vòng 1: tay nắm của vật ĐANG CHỌN
            if it[0] == self.sel:
                r = test(it, True)
                if r and r[2] != "move":
                    return r
        for it in items:                                    # vòng 2: chạm bất kỳ (trên cùng trước)
            r = test(it, False)
            if r:
                return r
        return None

    CURSORS = {"move": "fleur", "nw": "size_nw_se", "se": "size_nw_se", "ne": "size_ne_sw", "sw": "size_ne_sw",
               "n": "sb_v_double_arrow", "s": "sb_v_double_arrow", "e": "sb_h_double_arrow", "w": "sb_h_double_arrow"}

    def _ed_motion(self, e):
        if self.cur_pop is None or self._drag or not getattr(self, "geo", None):
            return
        hit = self._hit(e.x, e.y)
        try:
            self.ed_canvas.configure(cursor=self.CURSORS[hit[2]] if hit else "arrow")
        except tk.TclError:
            pass

    def _ed_press(self, e):
        if self.cur_pop is None or not getattr(self, "geo", None):
            return
        hit = self._hit(e.x, e.y)
        if not hit:
            return
        sel, rect, hd, u, org = hit
        self.sel = sel
        if sel[0] == "zone":
            self.ed_zone.set(sel[1])
        self._drag = {"mode": hd, "sel": sel, "rect": rect, "u": u, "x0": e.x, "y0": e.y}
        self.draw_overlay()

    def _apply_rect(self, sel, x, y, w, h):
        p = self.pops[self.cur_pop]
        g = self.geo
        if sel[0] == "zone":
            p["zones"][sel[1]]["box"] = [int(x), int(y), int(w), int(h)]
        elif sel[0] == "logo":
            lg = p["logos"][sel[1]]
            lg["x"], lg["y"], lg["w"] = int(x), int(y), max(1, int(w))
        elif sel[0] == "popup":
            self.cfg["popup_pos"] = "Tự do"
            self.cfg["popup_fx"] = round((x + w / 2) / g["vw"], 4)
            self.cfg["popup_fy"] = round(y / g["vh"], 4)
            self.cfg["popup_scale"] = max(5, int(round(w / g["vw"] * 100)))
        else:
            self.cfg["logo_corner"] = "Tự do"
            self.cfg["logo_fx"] = round(x / g["vw"], 4)
            self.cfg["logo_fy"] = round(y / g["vh"], 4)
            self.cfg["logo_pct"] = max(1, int(round(w / g["vw"] * 100)))

    def _ed_drag(self, e):
        d = self._drag
        if not d or self.cur_pop is None:
            return
        u = d["u"]
        dx, dy = (e.x - d["x0"]) / u, (e.y - d["y0"]) / u
        x, y, w, h = d["rect"]
        mode, sel = d["mode"], d["sel"]
        if mode == "move":
            x, y = x + dx, y + dy
        elif sel[0] in self.LOCK:                           # đổi cỡ giữ tỉ lệ, góc đối diện đứng yên
            ratio = h / max(1, w)
            nw = max(10 / u, w + dx if "e" in mode else w - dx)
            if "w" in mode:
                x = x + w - nw
            if "n" in mode:
                y = y + h - nw * ratio
            w = nw
        else:
            if "e" in mode:
                w = max(20, w + dx)
            if "w" in mode:
                nw = max(20, w - dx)
                x, w = x + w - nw, nw
            if "s" in mode:
                h = max(12, h + dy)
            if "n" in mode:
                nh = max(12, h - dy)
                y, h = y + h - nh, nh
        self._apply_rect(sel, x, y, w, h)
        self.draw_overlay()
        self.live_preview()

    def _ed_release(self, e):
        d, self._drag = self._drag, None
        if not d or self.cur_pop is None:
            return
        for k in ("popup_pos", "popup_fx", "popup_fy", "popup_scale", "logo_corner", "logo_fx", "logo_fy", "logo_pct"):
            v = self.sv.get(k)
            if v is not None and str(self.cfg[k]) != v.get():
                v.set(str(self.cfg[k]))
        self.ed_redraw()
        self.build_zone_panel()
        self.refresh_logo_panel()
        self.after_zone_change()

    def live_preview(self):
        """Cập nhật ảnh xem trước bên phải trong lúc kéo (giới hạn tần suất)."""
        if getattr(self, "_live_pending", False):
            return
        self._live_pending = True

        def go():
            self._live_pending = False
            self.render_preview()
        self.after(50, go)

    # ---------------- logo nằm trong popup
    def add_logo_to_popup(self):
        if self.cur_pop is None:
            return messagebox.showinfo("Chưa có popup", "Thêm hoặc chọn 1 popup trước.")
        p = filedialog.askopenfilename(title="Chọn logo (PNG nền trong)", filetypes=[("PNG", "*.png")])
        if not p:
            return
        size = image_size(p)
        if not size:
            return
        w = size[0]
        pop = self.pops[self.cur_pop]
        pw = self.ed_image().width if self.ed_image() else E.STD_POPUP_W
        dw = min(w, int(pw * 0.25))
        if w < dw * 1.5:
            messagebox.showwarning("Logo nhỏ", f"Logo rộng {w}px, nên dùng file rộng ≥ {int(dw * 2)}px để không bị mờ.")
        pop.setdefault("logos", []).append({"file": p, "x": 40, "y": 40, "w": dw, "opacity": 100})
        self.sel = ("logo", len(pop["logos"]) - 1)
        self.ed_redraw()
        self.refresh_logo_panel()
        self.after_zone_change()

    def add_video_logo(self):
        """Logo hiện suốt video (1 logo, dùng chung cho mọi video)."""
        if self.cur_pop is None:
            return messagebox.showinfo("Chưa có popup", "Thêm hoặc chọn 1 popup trước.")
        if not self.pick_logo():
            return
        self.sel = ("glogo", 0)
        self.ed_redraw()
        self.refresh_logo_panel()

    def del_logo_from_popup(self):
        if self.cur_pop is not None and self.sel[0] == "glogo":
            self.sv["logo_file"].set("")
            self.sel = ("zone", self.ed_zone.get())
            self.ed_redraw()
            return self.refresh_logo_panel()
        if self.cur_pop is None or self.sel[0] != "logo":
            return messagebox.showinfo("Chưa chọn logo", "Bấm vào logo trên khung video (viền cam hoặc đỏ) rồi xoá.")
        logos = self.pops[self.cur_pop].get("logos", [])
        if self.sel[1] < len(logos):
            logos.pop(self.sel[1])
        self.sel = ("zone", self.ed_zone.get())
        self.ed_redraw()
        self.refresh_logo_panel()
        self.after_zone_change()

    def refresh_logo_panel(self):
        for w in self.logo_frame.winfo_children():
            w.destroy()
        fr = self.logo_frame
        fr.columnconfigure(3, weight=1)
        bar = ttk.Frame(fr)
        bar.grid(row=1, column=0, columnspan=4, sticky="w", pady=2)
        ttk.Button(bar, text="+ Theo popup…", command=self.add_logo_to_popup).pack(side="left")
        ttk.Button(bar, text="+ Suốt video…", command=self.add_video_logo).pack(side="left", padx=4)

        def tail(text):
            note(fr, text).grid(row=9, column=0, columnspan=4, sticky="we", pady=2)
        kind = self.sel[0] if self.cur_pop is not None else ""
        if kind not in ("logo", "glogo") or kind == "glogo" and not self.cfg["logo_file"]:
            return tail("Kéo logo tới chỗ nào trên video cũng được. Viền cam: hiện theo popup. Viền đỏ: hiện suốt video.")
        ttk.Button(fr, text="Xoá logo đang chọn", command=self.del_logo_from_popup).grid(row=2, column=0, columnspan=4, sticky="w", pady=2)
        if kind == "glogo":
            return tail(f"Đang chọn logo hiện suốt video: {os.path.basename(self.cfg['logo_file'])} (độ đậm chỉnh ở tab 3)")
        logos = self.pops[self.cur_pop].get("logos", [])
        if self.sel[1] >= len(logos):
            return
        lg = logos[self.sel[1]]
        for i, (lab, key) in enumerate((("X", "x"), ("Y", "y"), ("Rộng", "w"), ("Đậm %", "opacity"))):
            ttk.Label(fr, text=lab).grid(row=3 + i // 2, column=i % 2 * 2, sticky="w", padx=(0, 4), pady=2)
            v = tk.StringVar(value=str(lg.get(key, 100)))
            ttk.Entry(fr, textvariable=v, width=6).grid(row=3 + i // 2, column=i % 2 * 2 + 1, sticky="w", padx=(0, 10))
            v.trace_add("write", lambda *a, key=key, v=v, lg=lg: self._lgset(lg, key, v.get()))
        tail("Đang chọn: " + os.path.basename(lg["file"]))

    def _lgset(self, lg, key, text):
        try:
            lg[key] = max(1, int(so(text))) if key == "w" else int(so(text))
        except ValueError:
            return
        self.draw_overlay()
        self.after_zone_change()

    def build_zone_panel(self):
        for w in self.zone_frame.winfo_children():
            w.destroy()
        self.ed_redraw()
        if self.cur_pop is None:
            return
        z = self.zone()
        fr = self.zone_frame
        self.zv = {}

        def ent(label, key, r, c, width=6, sub=None):
            ttk.Label(fr, text=label).grid(row=r, column=c * 2, sticky="w", padx=(0, 4), pady=2)
            val = (z[key][sub] if sub is not None else z[key])
            v = tk.StringVar(value=str(val))
            ttk.Entry(fr, textvariable=v, width=width).grid(row=r, column=c * 2 + 1, sticky="w", padx=(0, 10), pady=1)
            v.trace_add("write", lambda *a: self._zset(key, v.get(), sub))
            self.zv[(key, sub)] = v

        en = tk.BooleanVar(value=z["enabled"])
        ttk.Checkbutton(fr, text=f"Bật khung «{E.KIND_NAMES[self.ed_zone.get()]}»", variable=en,
                        command=lambda: (z.__setitem__("enabled", en.get()), self.ed_redraw(), self.after_zone_change())
                        ).grid(row=0, column=0, columnspan=4, sticky="w")
        for i, (lab, sub) in enumerate((("X", 0), ("Y", 1), ("Rộng", 2), ("Cao", 3))):
            ent(lab, "box", 1 + i // 2, i % 2, 6, sub)
        fr.columnconfigure(3, weight=1)
        self._ap_panel(fr)
        ent("Cỡ lớn nhất", "max_size", 4, 0)
        ent("nhỏ nhất", "min_size", 4, 1)
        ent("Giãn dòng", "line_height", 5, 0)
        ent("Viền (px)", "stroke", 5, 1)
        ttk.Label(fr, text="Font").grid(row=6, column=0, sticky="w")
        fonts = sorted({f for f in os.listdir(E.FONT_DIR) if f.lower().endswith((".ttf", ".otf"))} |
                       ({"bahnschrift.ttf", "arialbd.ttf", "arial.ttf", "tahomabd.ttf", "segoeuib.ttf", "impact.ttf", "calibrib.ttf"} if E.IS_WIN else
                        {"Arial Bold.ttf", "Arial.ttf", "Impact.ttf", "Tahoma Bold.ttf", "Verdana Bold.ttf"}))
        fv = tk.StringVar(value=z["font"])
        ttk.Combobox(fr, textvariable=fv, values=fonts, width=20).grid(row=6, column=1, columnspan=3, sticky="w", pady=2)
        fv.trace_add("write", lambda *a: (z.__setitem__("font", fv.get()), self.after_zone_change()))
        ttk.Button(fr, text="Chọn file font…", command=self.add_font).grid(row=7, column=1, columnspan=3, sticky="w")
        ttk.Label(fr, text="Kiểu font*").grid(row=8, column=0, sticky="w", pady=2)
        vv = tk.StringVar(value=z["variation"])
        ttk.Entry(fr, textvariable=vv, width=20).grid(row=8, column=1, columnspan=3, sticky="w")
        vv.trace_add("write", lambda *a: self._zset("variation", vv.get(), None))
        up = tk.BooleanVar(value=z["uppercase"])
        ttk.Checkbutton(fr, text="IN HOA", variable=up, command=lambda: (z.__setitem__("uppercase", up.get()), self.after_zone_change())).grid(row=9, column=0, columnspan=2, sticky="w")
        cb = tk.Label(fr, text="Màu chữ", width=9, relief="solid", bd=1, cursor="hand2",
                      bg=hexcol(z["color"]), fg="white" if sum(z["color"]) < 380 else "black")

        def pick():
            c = colorchooser.askcolor(color=hexcol(z["color"]), parent=self)
            if c and c[0]:
                z["color"] = [int(v) for v in c[0]]
                cb.configure(bg=hexcol(z["color"]), fg="white" if sum(z["color"]) < 380 else "black")
                self.after_zone_change()
        cb.bind("<Button-1>", lambda e: pick())
        cb.grid(row=9, column=2, columnspan=2, sticky="w", pady=4)
        self.lbl_cap = note(fr, "", GD.XANH_CHU, font=("Segoe UI", 9, "bold"))
        self.lbl_cap.grid(row=10, column=0, columnspan=4, sticky="we", pady=4)
        note(fr, "*Chỉ dành cho font như Bahnschrift, font khác để trống.").grid(
            row=11, column=0, columnspan=4, sticky="we")
        self.update_capacity()

    # ---- áp khung chữ đang chỉnh cho mọi popup
    CHU_KEYS = ("max_size", "min_size", "line_height", "stroke", "font", "variation", "uppercase")

    def _ap_panel(self, fr):
        b = ttk.Frame(fr)
        b.grid(row=3, column=0, columnspan=4, sticky="we", pady=(4, 6))
        ttk.Button(b, text="Áp dụng cho tất cả popup", command=self.ap_tat_ca).grid(row=0, column=0, sticky="w")
        self.btn_ap_undo = ttk.Button(b, text="Hoàn tác", command=self.ap_hoan_tac)
        self.btn_ap_undo.grid(row=0, column=1, padx=(6, 0))
        ttk.Checkbutton(b, text="Áp dụng cả cỡ chữ, giãn dòng, font", variable=self.ap_chu).grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))
        self.lbl_ap = note(b, self._ap_msg, GD.XANH_CHU)
        self.lbl_ap.grid(row=2, column=0, columnspan=2, sticky="we")
        b.columnconfigure(1, weight=1)
        self.btn_ap_undo.grid_configure(sticky="w")
        self._ap_show()

    def _ap_show(self):
        """Nút hoàn tác và dòng báo chỉ hiện khi vừa áp dụng xong."""
        self.lbl_ap.configure(text=self._ap_msg)
        for w in (self.btn_ap_undo, self.lbl_ap):
            w.grid() if self._ap_undo else w.grid_remove()

    def ap_tat_ca(self):
        """Chép X, Y, Rộng, Cao của khung đang chỉnh sang khung cùng tên ở mọi popup của cả Đầu, Giữa, Cuối."""
        z, kind, nay = self.zone(), self.ed_zone.get(), self.pops[self.cur_pop]
        khac = [p for s in E.SEGS for p in self.popups[s] if p is not nay]
        if not khac:
            return messagebox.showinfo("Chỉ có 1 popup", "Chưa có popup nào khác để áp dụng.")

        def be_rong(p):
            try:
                with Image.open(p["file"]) as im:
                    return im.width
            except OSError:
                return None
        rong, cu, bat = be_rong(nay) or E.STD_POPUP_W, [], 0
        for p in khac:
            d = p["zones"][kind]
            cu.append((d, copy.deepcopy(d)))
            k = (be_rong(p) or rong) / rong      # popup thiết kế khổ khác thì nhân theo bề rộng để nằm đúng chỗ
            d["box"] = [round(v * k) for v in z["box"]]
            if self.ap_chu.get():
                d.update({q: z[q] for q in self.CHU_KEYS if q not in ("max_size", "min_size", "stroke")},
                         **{q: round(z[q] * k) for q in ("max_size", "min_size", "stroke")})
            if z["enabled"] and not d["enabled"]:
                d["enabled"], bat = True, bat + 1
        self.after_zone_change()
        self._ap_undo = cu
        self._ap_msg = f"Đã áp dụng khung «{E.KIND_NAMES[kind]}» cho {len(khac)} popup khác" + (f", bật thêm khung này ở {bat} popup." if bat else ".")
        self._ap_show()

    def ap_hoan_tac(self):
        for d, cu in self._ap_undo or ():
            d.clear()
            d.update(cu)
        self.after_zone_change()

    def _zset(self, key, text, sub):
        z = self.zone()
        try:
            if key == "box":
                z["box"][sub] = int(so(text))
            elif key == "line_height":
                z[key] = so(text)
            elif key in ("max_size", "min_size", "stroke"):
                z[key] = int(so(text))
            else:
                z[key] = text
        except ValueError:
            return
        self.ed_redraw()
        self.after_zone_change()

    def after_zone_change(self):
        self._ap_undo, self._ap_msg = None, ""                     # đã chỉnh tiếp thì thôi cho hoàn tác, kẻo mất phần vừa chỉnh
        if getattr(self, "lbl_ap", None) and self.lbl_ap.winfo_exists():
            self._ap_show()
        self.update_capacity()
        self.schedule_preview()
        if self._flag_job:                                         # gộp nhiều lần chỉnh liên tiếp thành 1 lần kiểm tra
            self.after_cancel(self._flag_job)
        self._flag_job = self.after(300, self.refresh_table_flags)

    def update_capacity(self):
        if self.cur_pop is None or not hasattr(self, "lbl_cap"):
            return
        try:
            z = self.zone()
            a, b = E.max_chars(z, z["max_size"]), E.max_chars(z, z["min_size"])
            self.lbl_cap.configure(text=f"Tối đa ≈ {b} ký tự (chữ co về cỡ {z['min_size']}).\nMuốn chữ to nhất (cỡ {z['max_size']}): ≤ {a} ký tự.")
        except Exception:
            pass

    def add_font(self):
        p = filedialog.askopenfilename(title="Chọn file font", filetypes=[("Font", "*.ttf *.otf")])
        if p and self.cur_pop is not None:
            dst = os.path.join(E.FONT_DIR, os.path.basename(p))
            goc, n = os.path.splitext(dst), 1
            while os.path.isfile(dst) and not filecmp.cmp(p, dst, False):      # trùng tên nhưng là font khác
                n += 1
                dst = f"{goc[0]}_{n}{goc[1]}"
            if not os.path.isfile(dst):
                shutil.copy2(p, dst)
            self.zone()["font"] = os.path.basename(dst)
            self.zone()["variation"] = ""
            self.build_zone_panel()
            self.after_zone_change()

    # ---- tab 3: cài đặt
    def _tab_settings(self):
        sc = VScroll(self.tabs["set"])
        sc.pack(fill="both", expand=True)
        g = sc.inner
        g.columnconfigure((0, 1), weight=1, uniform="c")
        self.sv = {k: self.cvar(k) for k in E.DEFAULT_CFG if k not in ("out",)}

        def cell(box, r, c, label, w):
            ttk.Label(box, text=label).grid(row=r, column=c, sticky="w", pady=3, padx=(0, 10))
            w.grid(row=r, column=c + 1, sticky="w", pady=3, padx=(0, 24))

        def ent(box, key, tail=""):
            fr = ttk.Frame(box)
            ttk.Entry(fr, textvariable=self.sv[key], width=7).pack(side="left")
            ttk.Label(fr, text=tail, foreground=GD.MO).pack(side="left", padx=(6, 0))
            return fr

        a = group(g, "Vị trí popup")
        a.grid(row=0, column=0, sticky="nswe", padx=(12, 6), pady=(10, 6))
        cell(a, 0, 0, "Vị trí", ttk.Combobox(a, textvariable=self.sv["popup_pos"], values=POS_OPTS, state="readonly", width=10))
        cell(a, 1, 0, "Độ rộng", ent(a, "popup_scale", "% ngang video"))
        cell(a, 2, 0, "Cách mép", ent(a, "popup_margin", "px (khung 1080)"))

        t = group(g, "Popup hiện lúc nào (giây)")
        t.grid(row=0, column=1, sticky="nswe", padx=(6, 12), pady=(10, 6))
        for c, x in ((1, "Bắt đầu"), (2, "Hiện trong")):
            ttk.Label(t, text=x, foreground=GD.MO).grid(row=0, column=c, sticky="w", padx=(0, 14))
        for r, (seg, at) in enumerate((("start", None), ("mid", "ở giữa"), ("end", "sát cuối")), 1):
            ttk.Label(t, text=E.SEG_NAMES[seg]).grid(row=r, column=0, sticky="w", padx=(0, 14), pady=3)
            (ttk.Label(t, text=at, foreground=GD.MO) if at else ent(t, "seg_start_at")).grid(row=r, column=1, sticky="w", padx=(0, 14))
            ent(t, f"seg_{seg}_dur").grid(row=r, column=2, sticky="w", pady=3)
        ttk.Label(t, text="Mờ dần").grid(row=4, column=0, sticky="w", pady=3)
        ent(t, "fade").grid(row=4, column=2, sticky="w", pady=3)

        lg = group(g, "Logo hiện suốt video")
        lg.grid(row=1, column=0, columnspan=2, sticky="nswe", padx=12, pady=6)
        fr = ttk.Frame(lg)
        fr.grid(row=0, column=0, columnspan=6, sticky="we", pady=(0, 6))
        lg.columnconfigure(5, weight=1)
        ttk.Entry(fr, textvariable=self.sv["logo_file"]).pack(side="left", fill="x", expand=True)
        ttk.Button(fr, text="Chọn logo…", command=self.pick_logo).pack(side="left", padx=6)
        ttk.Button(fr, text="Bỏ logo", command=lambda: self.sv["logo_file"].set("")).pack(side="left")
        cell(lg, 1, 0, "Góc", ttk.Combobox(lg, textvariable=self.sv["logo_corner"], values=CORNER_OPTS, state="readonly", width=10))
        cell(lg, 1, 2, "Cỡ logo", ent(lg, "logo_pct", "% ngang video"))
        cell(lg, 2, 0, "Cách mép", ent(lg, "logo_margin", "px (khung 1080)"))
        cell(lg, 2, 2, "Độ đậm", ent(lg, "logo_opacity", "%"))
        note(lg, "File PNG nền trong, rộng từ 500px trở lên. Kéo logo ngay trên hình xem trước để đặt chỗ khác.").grid(row=3, column=0, columnspan=6, sticky="we", pady=(6, 0))

    def pick_logo(self):
        p = filedialog.askopenfilename(title="Chọn logo (PNG)", filetypes=[("PNG", "*.png")])
        size = image_size(p) if p else None
        if size:
            if size[0] < 500:
                messagebox.showwarning("Logo nhỏ", f"Logo rộng {size[0]}px (<500px) có thể bị mờ khi đặt lên video.")
            self.sv["logo_file"].set(p)
        return bool(size)

    # ---- tab 4: voice
    def _tab_voice(self):
        sc = VScroll(self.tabs["voice"])
        sc.pack(fill="both", expand=True)
        f = sc.inner
        h = ttk.Frame(f)
        h.pack(fill="x", padx=12, pady=(12, 6))
        ttk.Checkbutton(h, text="Bật giọng đọc AI khi xuất video", variable=self.sv["voice_on"]).pack(side="left")
        ttk.Button(h, text="📝 Nhiều kịch bản…", command=self.open_kb).pack(side="right")
        src, box, g = (group(f, t) for t in ("Chọn giọng", "Nội dung đọc", "Tốc độ và âm lượng (áp dụng cho tất cả video)"))
        nh = group(f, "Nhạc nền (áp dụng cho tất cả video)")
        for x in (src, box, g, nh):
            x.pack(fill="x", padx=12, pady=(2, 8))
        rb = ttk.Frame(src)
        rb.pack(fill="x", pady=(0, 6))
        for val, t in (("adam", "Adam"), ("nu", "Nữ bán hàng"), ("edge", "Edge TTS"), ("eleven", "ElevenLabs")):
            if val in AD.GIONG and val != AD.MAC_DINH and not AD.folder(val):
                continue                                   # bản cài này không kèm giọng đó
            ttk.Radiobutton(rb, text=t, value=val, variable=self.sv["voice_engine"], style="Phan.TRadiobutton").pack(side="left", padx=(0, 4))
        self.fr_edge, self.fr_el, self.fr_ad = ttk.Frame(src), ttk.Frame(src), ttk.Frame(src)
        self.fr_style = ttk.Frame(self.fr_ad)
        ttk.Label(self.fr_style, text="Kiểu đọc").pack(side="left", padx=(0, 12))
        ttk.Combobox(self.fr_style, textvariable=self.sv["voice_style"], values=E.VOICE_STYLE, state="readonly", width=28).pack(side="left")
        self.lbl_style = note(self.fr_ad, "")
        ttk.Label(self.fr_edge, text="Giọng").pack(side="left", padx=(0, 12))
        ttk.Combobox(self.fr_edge, textvariable=self.sv["voice_name"], values=list(V.VOICES), state="readonly", width=20).pack(side="left")
        self._eleven_panel(self.fr_el)
        self.lbl_vsrc = note(src, "")
        self.lbl_vsrc.pack(fill="x")

        self.lbl_vfor = note(box, "", GD.XANH_CHU, font=("Segoe UI", 10, "bold"))
        self.lbl_vfor.pack(fill="x", pady=(0, 4))
        self.t_voice = tk.Text(box, height=5, wrap="word", font=("Segoe UI", 11), undo=True)
        self.t_voice.pack(fill="x")
        self.t_voice.bind("<<Modified>>", self._voice_modified)
        self.lbl_vinfo = note(box, "", GD.CHU, font=("Segoe UI", 10, "bold"))
        self.lbl_vinfo.pack(fill="x", pady=(8, 0))
        self.lbl_vtip = note(box, "")
        self.lbl_vtip.pack(fill="x", pady=(2, 8))
        b = ttk.Frame(box)
        b.pack(fill="x")
        self.btn_voice = ttk.Button(b, text="🔊 Nghe thử & đo giây thật", command=self.try_voice)
        self.btn_voice.pack(side="left")
        ttk.Button(b, text="Dùng nội dung này cho TẤT CẢ video", command=self.voice_to_all).pack(side="left", padx=6)
        self.lbl_voice = note(box, "")
        self.lbl_voice.pack(fill="x", pady=(4, 0))

        def row(i, label, w):
            ttk.Label(g, text=label).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))
            w.grid(row=i, column=1, sticky="w", pady=2)

        row(0, "Tốc độ đọc (0% = bình thường)", self.thanh_keo(g, "voice_rate", -50, 100))
        row(1, "Âm lượng voice", self.thanh_keo(g, "voice_volume", 0, 200))
        row(2, "Bắt đầu đọc ở giây", ttk.Entry(g, textvariable=self.sv["voice_at"], width=8))
        row(3, "Tiếng gốc của video", ttk.Combobox(g, textvariable=self.sv["voice_goc"], values=E.TIENG_GOC, state="readonly", width=26))
        row(4, "Tiếng gốc khi đang đọc", self.thanh_keo(g, "voice_bg", 0, 100))
        self._goc_bg = g.grid_slaves(row=4)

        def hien_goc(*_):                                          # chỉ cần khi giữ tiếng gốc
            for x in self._goc_bg:
                x.grid() if self.cfg["voice_goc"] == E.TIENG_GOC[2] else x.grid_remove()
        self.sv["voice_goc"].trace_add("write", lambda *a: self.after_idle(hien_goc))
        hien_goc()
        self._nhac_panel(nh)
        for k in ("voice_engine", "voice_style"):
            self.sv[k].trace_add("write", lambda *a: self.after_idle(self.show_engine))
        self.show_engine()
        for k in ("voice_name", "voice_rate", "voice_at", "voice_el_voice", "voice_el_model"):
            self.sv[k].trace_add("write", lambda *a: self.after_idle(self.update_voice_info))
        self.update_voice_info()

    def _nhac_panel(self, g):
        self._nghe_den = 0.0                                       # đang phát thử voice với nhạc tới lúc nào
        ttk.Checkbutton(g, text="Chèn nhạc nền khi xuất video", variable=self.sv["nhac_on"]).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        g.columnconfigure(1, weight=1)
        fr = ttk.Frame(g)
        ttk.Entry(fr, textvariable=self.sv["nhac_path"]).pack(side="left", fill="x", expand=True)
        ttk.Button(fr, text="Chọn thư mục…", command=lambda: self._chon_nhac(filedialog.askdirectory(title="Thư mục chứa nhạc"))).pack(side="left", padx=(6, 0))
        ttk.Button(fr, text="Chọn 1 bài…", command=lambda: self._chon_nhac(filedialog.askopenfilename(
            title="Chọn bài nhạc", filetypes=[("Nhạc", " ".join("*" + x for x in E.NHAC_EXT))]))).pack(side="left", padx=(6, 0))
        self.lbl_nhac = note(g, "")
        self.btn_nhac = ttk.Button(g, text="🔊 Nghe thử voice và nhạc", command=lambda: self.try_voice(True))
        for i, (t, w) in enumerate((("Nhạc", fr), ("", self.lbl_nhac), ("Âm lượng nhạc khi đang đọc", self.thanh_keo(g, "nhac_doc", 0, 200, nghe=True)),
                                    ("Âm lượng nhạc khi không đọc", self.thanh_keo(g, "nhac_vang", 0, 200, nghe=True)), ("", self.btn_nhac)), 1):
            ttk.Label(g, text=t).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))
            w.grid(row=i, column=1, sticky="ew" if w in (fr, self.lbl_nhac) else "w", pady=2)
        self.lbl_nghe = note(g, "")                                # báo ngay dưới nút, khỏi phải cuộn lên khối trên
        self.lbl_nghe.grid(row=6, column=1, sticky="ew")
        for k in ("nhac_on", "nhac_path"):
            self.sv[k].trace_add("write", lambda *a: self.after_idle(self.show_nhac))
        self.show_nhac()

    def _nghe_lai(self):
        if time.time() < self._nghe_den and self.btn_nhac.instate(["!disabled"]):
            self.try_voice(True)

    def _chon_nhac(self, p):
        if p:
            self.sv["nhac_path"].set(p)
            self.sv["nhac_on"].set(True)

    def show_nhac(self):
        p, n = self.cfg["nhac_path"].strip(), len(E.nhac_files(self.cfg["nhac_path"]))
        loi = self.cfg["nhac_on"] and not n
        self.lbl_nhac.configure(foreground=GD.DO if loi else GD.MO, text=(
            "Không thấy bài nhạc nào ở đây." if p and not n else "Chọn thư mục thì mỗi video một bài, dùng hết các bài mới lặp lại." if not n
            else f"Có {n} bài, chia đều cho các video." if os.path.isdir(p) else "Mọi video dùng chung bài này.")
            + (" Bài ngắn hơn video thì tự lặp." if n else ""))
        self.btn_nhac.state(["!disabled" if n else "disabled"])

    def logo_mat(self, idx, segs):
        """Những file logo đang dùng mà không mở được: để vậy mà chạy thì cả loạt video ra thiếu logo."""
        ds = [self.cfg["logo_file"]] if self.cfg["logo_file"] else []
        for s in segs:
            for f in {self.rows[i]["segs"][s]["popup"] for i in idx}:
                ds += [lg["file"] for lg in (self.pop_by_path(f, s) or {}).get("logos", [])]
        return [f for f in dict.fromkeys(ds) if not doc_duoc_anh(f)]

    def nhac_ok(self):
        """Bật nhạc nền mà chưa có bài nào thì nhắc."""
        if not self.cfg["nhac_on"] or E.nhac_files(self.cfg["nhac_path"]):
            return True
        messagebox.showinfo("Chưa có nhạc", "Đang bật nhạc nền nhưng chưa chọn được bài nào.\nChọn nhạc ở cuối tab Voice, hoặc bỏ tích «Chèn nhạc nền».")
        return False

    def chia_nhac(self, idx):
        """Giao cho mỗi video một bài, bài ít dùng nhất trước. Đã có bài thì giữ, để chạy lại không bị xuất lại."""
        co = E.nhac_files(self.cfg["nhac_path"])
        dem = {p: 0 for p in co}
        for r in self.rows:
            if r.get("nhac") in dem:
                dem[r["nhac"]] += 1
        for i in idx:
            r = self.rows[i]
            if r.get("nhac") not in dem:
                it = min(dem.values())
                r["nhac"] = random.choice([p for p in co if dem[p] == it])
                dem[r["nhac"]] += 1

    def thanh_keo(self, g, key, lo, hi, dai=260, nghe=False):
        """Thanh kéo theo % gắn với một cài đặt; mấy thanh cùng cài đặt thì chạy theo nhau."""
        if not GD.WIN:
            return tk.Scale(g, variable=self.sv[key], from_=lo, to=hi, resolution=5, orient="horizontal", length=dai)
        fr, var = ttk.Frame(g), self.sv[key]
        sc = ttk.Scale(fr, from_=lo, to=hi, length=px(dai), command=lambda v: var.set(str(round(float(v) / 5) * 5)))
        num = ttk.Label(fr, width=6, font=("Segoe UI", 10, "bold"))

        def show(*_):
            try:                                        # đọc thẳng từ biến: hàm này chạy trước lúc self.cfg được ghi
                v = round(float(var.get()))
            except ValueError:
                return
            sc.configure(value=v)
            num.configure(text=f"{v}%")
        var.trace_add("write", show)
        show()
        sc.bind("<ButtonPress-1>", lambda e: (sc.tk.call("ttk::scale::Jump", sc, e.x, e.y), "break")[1])
        if nghe:                                                    # đang nghe thử mà kéo thì phát lại với mức mới
            sc.bind("<ButtonRelease-1>", lambda e: self.after(150, self._nghe_lai), add="+")
        sc.pack(side="left")
        num.pack(side="left", padx=8)
        return fr

    # ---- ElevenLabs
    def _eleven_panel(self, p):
        st = EL.load()
        self.el_key, self.el_voices, self.el_usage = st["key"], st["voices"], None
        p.columnconfigure(1, weight=1)
        ttk.Label(p, text="API key").grid(row=0, column=0, sticky="w", pady=3, padx=(0, 12))
        k = ttk.Frame(p)
        k.grid(row=0, column=1, sticky="w")
        self.el_entry = tk.StringVar()
        ttk.Entry(k, textvariable=self.el_entry, show="•", width=26).pack(side="left")
        self.btn_el = ttk.Button(k, text="Lưu & kiểm tra", command=self.el_check)
        self.btn_el.pack(side="left", padx=4)
        ttk.Button(k, text="Xoá key", command=self.el_forget).pack(side="left")
        ttk.Button(k, text="Lấy key ↗", command=lambda: webbrowser.open(EL.KEY_PAGE)).pack(side="left", padx=4)
        self.lbl_el = note(p, "")
        self.lbl_el.grid(row=1, column=0, columnspan=2, sticky="we")
        ttk.Label(p, text="Giọng").grid(row=2, column=0, sticky="w", pady=3)
        self.el_name = tk.StringVar()
        self.cb_el = ttk.Combobox(p, textvariable=self.el_name, state="readonly", width=44)
        self.cb_el.grid(row=2, column=1, sticky="w")
        self.cb_el.bind("<<ComboboxSelected>>", lambda e: self.sv["voice_el_voice"].set(self.el_voices.get(self.el_name.get(), "")))
        ttk.Label(p, text="Model").grid(row=3, column=0, sticky="w", pady=3)
        ttk.Combobox(p, textvariable=self.sv["voice_el_model"], values=list(EL.MODELS), state="readonly", width=44).grid(row=3, column=1, sticky="w")
        self.el_status("Đã lưu key. Bấm «Lưu & kiểm tra» để xem credit còn lại." if self.el_key else
                       "Bấm «Lấy key» để mở trang ElevenLabs, tạo key rồi dán vào đây. Không cần đăng nhập trong app.")
        self.el_show_voices()

    def el_status(self, text, color=GD.MO):
        self.lbl_el.configure(text=(f"Key …{self.el_key[-4:]}  ·  " if self.el_key else "") + text, foreground=color)

    def el_show_voices(self):
        self.cb_el["values"] = list(self.el_voices)
        cur = self.cfg["voice_el_voice"]
        if self.el_voices and cur not in self.el_voices.values():
            cur = next(iter(self.el_voices.values()))
            self.sv["voice_el_voice"].set(cur)
        self.el_name.set(next((n for n, i in self.el_voices.items() if i == cur), ""))

    def el_check(self):
        key = self.el_entry.get().strip() or self.el_key
        if not key:
            return self.el_status("Hãy dán API key vào ô trên trước.", GD.DO)
        self.btn_el.state(["disabled"])
        self.el_status("Đang kiểm tra…")

        def go():
            try:
                self.q.put(("eleven", key, EL.voices(key), EL.usage(key)))
            except Exception as e:
                self.q.put(("eleven", key, None, E.loi_chu(e)))
        threading.Thread(target=go, daemon=True).start()

    def el_checked(self, key, voices, info):
        self.btn_el.state(["!disabled"])
        if voices is None:
            return self.el_status(f"Lỗi: {info}", GD.DO)
        try:
            EL.save(key, voices)
        except (OSError, ValueError) as e:
            return self.el_status(f"Lỗi: không lưu được key ({e})", GD.DO)
        self.el_key, self.el_voices, self.el_usage = key, voices, info
        self.el_entry.set("")
        self.el_show_voices()
        left = f"gói {info[2]}  ·  còn {max(0, info[1] - info[0]):,}/{info[1]:,} credit".replace(",", ".") if info else "key không có quyền xem credit"
        self.el_status(f"Key dùng được  ·  {len(voices)} giọng  ·  {left}", GD.XANH_CHU)

    def el_forget(self):
        if self.el_key and messagebox.askyesno("Xoá key", "Xoá API key ElevenLabs khỏi máy này?"):
            EL.forget()
            self.el_key, self.el_voices, self.el_usage = "", {}, None
            self.sv["voice_el_voice"].set("")
            self.el_show_voices()
            self.el_status("Đã xoá key khỏi máy này.")

    def show_engine(self):
        eng = self.cfg["voice_engine"]
        el, frames = eng == "eleven", {**{g: self.fr_ad for g in AD.GIONG}, "eleven": self.fr_el}
        may = AD.GIONG.get(eng)
        if may:
            self.fr_style.pack_forget()
            self.lbl_style.pack_forget()
            if eng in NN.GIONG:
                self.fr_style.pack(anchor="w", pady=(4, 0))
                self.lbl_style.pack(anchor="w")
                self.lbl_style.configure(text="Muốn tự chọn chỗ nhấn thì đặt chữ đó giữa hai dấu sao, ví dụ: vải *siêu mềm* luôn." if V.co_nhan(self.cfg) else
                                         "Đọc đều cả câu, hợp với video kể chuyện." if NN.folder() else "Thiếu bộ dò chữ (thư mục do_chu) nên chưa nhấn được, hãy cài lại app.")
        for fr in (self.fr_ad, self.fr_edge, self.fr_el):
            fr.pack_forget()
        frames.get(eng, self.fr_edge).pack(fill="x", pady=(0, 6), before=self.lbl_vsrc)
        self.lbl_vsrc.configure(text=(
            (may["mo_ta"].rstrip(".") + ". Miễn phí, không cần mạng, chữ không gửi đi đâu. Câu đầu tiên hơi lâu vì phải nạp giọng."
             if AD.folder(eng) else f"Thiếu bộ giọng {may['ten']} (thư mục {may['thu_muc']}), hãy cài lại app.")
            if may else
            "Chữ được gửi lên ElevenLabs và trừ credit của bạn. Câu đã tạo thì dùng lại, không tốn thêm. Gói Free không được dùng thương mại." if el else
            "Miễn phí nhưng cần mạng: chữ được gửi lên dịch vụ của Microsoft Edge, có lúc chậm hoặc không dùng được."))
        self.update_voice_info()

    def _voice_modified(self, _):
        if self.t_voice.edit_modified():
            self.t_voice.edit_modified(False)
            idx = self.sel_idx()
            if idx and not self._loading:
                self.rows[idx[0]]["voice"] = self.t_voice.get("1.0", "end").strip()
                self.tree.set(str(idx[0]), "voice", "✓" if self.rows[idx[0]]["voice"] else "")
            self.update_voice_info()

    def update_voice_info(self):
        """Voice dài bao nhiêu giây so với video, và nên viết khoảng bao nhiêu ký tự."""
        if not hasattr(self, "lbl_vtip"):
            return
        cfg, idx = self.cfg, self.sel_idx()
        self.lbl_vtip.configure(text="Ước chừng số ký tự: " + "  ·  ".join(f"{s} giây ≈ {V.chars_for(s, cfg)}" for s in (5, 10, 15, 30, 60)))
        if not idx:
            self.lbl_vfor.configure(text="Chọn 1 video ở bảng trái để nhập nội dung riêng cho video đó.")
            return self.lbl_vinfo.configure(text="", foreground=GD.CHU)
        r = self.rows[idx[0]]
        self.lbl_vfor.configure(text="Cho video: " + os.path.basename(r["video"]))
        m = self.video_meta(r["video"])
        if r["video"] not in self.meta:
            return self.lbl_vinfo.configure(text="Đang đọc độ dài video…", foreground=GD.MO)
        if not m:
            return self.lbl_vinfo.configure(text="Không đọc được video này.", foreground=GD.DO)
        dur, text = m[2], V.text_of(r, cfg)
        room = max(0.0, dur - max(0.0, float(cfg["voice_at"])) - 0.3)
        con = self.row_dur(r, dur)
        cat = f", sẽ cắt còn {con:.1f} giây cho vừa voice" if con < dur - 0.05 else ""
        msg, color = f"Video {dur:.1f} giây{cat}  ·  nên viết tối đa khoảng {V.chars_for(room, cfg)} ký tự", GD.CHU
        if text:
            real = V.measured(text, cfg)
            d = real or V.estimate(text, cfg)
            msg += f"\nĐang có {len(text)} ký tự  →  voice {'dài' if real else 'ước tính'} {d:.1f} giây"
            try:
                E.voice_check(cfg, dur, d)
                msg, color = msg + "  ·  VỪA", GD.XANH_CHU
            except ValueError:
                msg, color = msg + "  ·  QUÁ DÀI, hãy rút chữ hoặc tăng tốc độ", GD.DO
        else:
            msg += "\nChưa có nội dung: video này sẽ không có voice."
        self.lbl_vinfo.configure(text=msg, foreground=color)

    def voice_to_all(self):
        text = self.t_voice.get("1.0", "end").strip()
        if not self.rows:
            return messagebox.showinfo("Chưa có video", "Thêm video trước.")
        n = len(self.rows)
        if messagebox.askyesno("Áp dụng cho tất cả", (f"Dùng nội dung này cho cả {n} video?" if text else f"Ô đang trống. Xoá nội dung đọc của cả {n} video?")
                               + "\nNội dung đọc đã nhập riêng cho từng video sẽ bị ghi đè."):
            for r in self.rows:
                r["voice"] = text
            self.update_voice_info()

    def try_voice(self, nhac=False):
        idx = self.sel_idx()
        text = (V.text_of(self.rows[idx[0]], self.cfg) if idx else V.clean(self.t_voice.get("1.0", "end"), V.co_nhan(self.cfg))) or E.SAMPLE_TEXT.strip() + "."
        cfg = dict(self.cfg)
        bai, self._lbl_phat = "", self.lbl_nghe if nhac else self.lbl_voice
        self.lbl_voice.configure(text="")
        self.lbl_nghe.configure(text="")
        if nhac:
            co = E.nhac_files(cfg["nhac_path"])
            if not co:
                return self.show_nhac()
            cu = self.rows[idx[0]].get("nhac") if idx else ""
            bai = cu if cu in co else random.choice(co)
        self.btn_voice.state(["disabled"])
        self.btn_nhac.state(["disabled"])
        self._lbl_phat.configure(text="Đang tạo giọng đọc… " + ("(câu đầu phải nạp giọng nên hơi lâu)" if cfg["voice_engine"] in AD.GIONG else "(máy chủ có lúc chậm)"), foreground=GD.MO)

        def go():
            try:
                wav, d = V.synth(text, cfg)
                if bai:
                    out = os.path.join(tempfile.gettempdir(), f"popupvid_nghe_{os.getpid()}.wav")
                    V.stop_play()
                    E.nghe_thu(wav, d, bai, out, cfg)
                    wav = out
                self.q.put(("voice", wav, d, os.path.basename(bai)))
            except Exception as e:
                self.q.put(("voice", None, E.loi_chu(e), ""))
        threading.Thread(target=go, daemon=True).start()

    def voice_ready(self, path, info, bai=""):
        self.btn_voice.state(["!disabled"])
        self.show_nhac()
        self.update_voice_info()
        if path:
            try:
                V.play(path)
                self._nghe_den = time.time() + info if bai else 0.0
                return self._lbl_phat.configure(text=f"Đang phát, voice dài {info:.1f} giây " + (f"với nhạc «{bai}». Kéo âm lượng nhạc là nghe lại ngay." if bai else "(chưa trộn nhạc, chưa chỉnh âm lượng)."), foreground=GD.XANH_CHU)
            except Exception as e:
                info = f"không phát được âm thanh ({e})"
        self._lbl_phat.configure(text=f"Lỗi: {info}", foreground=GD.DO)

    # ---- tab 5: xuất
    def _tab_run(self):
        f = self.tabs["run"]
        g = group(f, "Cài đặt xuất")
        g.pack(fill="x", padx=12, pady=(10, 6))
        self.out_var = tk.StringVar(value=self.cfg["out"])
        self.out_var.trace_add("write", lambda *a: self.cfg.__setitem__("out", self.out_var.get()))
        g.columnconfigure(1, weight=1)
        ttk.Label(g, text="Chèn popup vào").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 12))
        sg = ttk.Frame(g)
        sg.grid(row=0, column=1, columnspan=2, sticky="w")
        for s, txt in (("start", "Đầu video"), ("mid", "Giữa video"), ("end", "Cuối video")):
            ttk.Checkbutton(sg, text=txt, variable=self.sv[f"seg_{s}_on"],
                            command=lambda: (self.refresh_table(), self.schedule_preview())).pack(side="left", padx=(0, 18))
        ttk.Label(g, text="Thư mục xuất").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(g, textvariable=self.out_var).grid(row=1, column=1, sticky="we")
        ttk.Button(g, text="Chọn…", command=lambda: self.out_var.set(filedialog.askdirectory() or self.out_var.get())).grid(row=1, column=2, padx=(6, 0))
        ttk.Label(g, text="Chạy cùng lúc").grid(row=2, column=0, sticky="w", pady=4)
        wk = ttk.Frame(g)
        wk.grid(row=2, column=1, columnspan=2, sticky="w")
        ttk.Entry(wk, textvariable=self.sv["workers"], width=5).pack(side="left")
        ttk.Label(wk, text="video", foreground=GD.MO).pack(side="left", padx=6)
        ttk.Checkbutton(g, text="Dùng card đồ hoạ để mã hoá (nhanh hơn)", variable=self.sv["gpu"]).grid(row=3, column=0, columnspan=3, sticky="w")
        ttk.Checkbutton(g, text="Bỏ qua video đã xuất (tự xuất lại nếu đã đổi chữ, popup, cài đặt)", variable=self.sv["skip"]).grid(row=4, column=0, columnspan=3, sticky="w")
        self.lbl_sum = note(f, "", GD.CHU)
        self.lbl_sum.pack(fill="x", padx=12, pady=(6, 6))
        for k in ("voice_on", "nhac_on", "logo_file", "seg_start_on", "seg_mid_on", "seg_end_on"):
            self.sv[k].trace_add("write", lambda *a: self.after_idle(self._summary))
        b = ttk.Frame(f)
        b.pack(fill="x", padx=12)
        self.btn_all = Primary(b, "▶ Chạy TẤT CẢ", lambda: self.run(False))
        self.btn_all.pack(side="left", padx=(0, 6))
        self.btn_sel = ttk.Button(b, text="▶ Chạy dòng đã chọn", command=lambda: self.run(True))
        self.btn_sel.pack(side="left", padx=(0, 6))
        self.btn_stop = ttk.Button(b, text="■ Dừng", command=self.stop_run)
        self.btn_stop.pack(side="left")
        self.btn_retry = ttk.Button(b, text="↻ Chạy lại video lỗi", command=self.run_failed)
        self.btn_retry.pack(side="left", padx=(6, 0))
        self.prog = ttk.Progressbar(f)
        self.prog.pack(fill="x", padx=12, pady=(12, 4))
        self.lbl_prog = note(f, "", GD.CHU, font=("Segoe UI", 10, "bold"))
        self.lbl_prog.pack(fill="x", padx=12)
        hd = ttk.Frame(f)
        hd.pack(fill="x", padx=12, pady=(6, 4))
        ttk.Label(hd, text="Nhật ký", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(hd, text="Mở thư mục xuất", command=self.mo_xuat).pack(side="right")
        lg = ttk.Frame(f)
        lg.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        lsb = ttk.Scrollbar(lg, orient="vertical")
        lsb.pack(side="right", fill="y")
        self.log = tk.Text(lg, height=6, width=20, state="disabled", wrap="word", font=("Segoe UI", 10), yscrollcommand=lsb.set)
        self.log.pack(side="left", fill="both", expand=True)
        self.log.tag_configure("err", foreground=GD.DO)
        lsb.configure(command=self.log.yview)
        self._run_buttons()

    def _run_buttons(self):
        """Bật/tắt nút theo trạng thái: đang chạy thì chỉ còn nút Dừng."""
        self._summary()
        on, off = ["!disabled"], ["disabled"]
        self.btn_all.state(off if self.running else on)
        self.btn_sel.state(off if self.running else on)
        self.btn_stop.state(on if self.running else off)
        self.btn_retry.state(on if not self.running and self.failed_idx() else off)
        if self.mix_win:
            self.btn_mix.state(off if self.running else on)
            self.btn_mix_stop.state(on if self.running else off)
        if self.kb_win:
            self.kb_win.nut()

    def _summary(self):
        """Một dòng nhắc lại sắp xuất gì, để khỏi quên bật popup hay voice."""
        c = self.cfg
        segs = [E.SEG_NAMES[s].replace(" video", "").lower() for s in E.SEGS if c[f"seg_{s}_on"]]
        self.lbl_sum.configure(text=f"Sắp xuất {len(self.rows)} video:  " + "  ·  ".join((
            "popup ở " + ", ".join(segs) if segs else "không popup", "có logo" if c["logo_file"] else "không logo", "có giọng đọc" if c["voice_on"] else "không giọng đọc", "có nhạc nền" if c["nhac_on"] else "không nhạc nền"))
            if self.rows else "Chưa có video nào, hãy thêm video ở cột bên trái.")

    def failed_idx(self):
        return [i for i, r in enumerate(self.rows) if r.get("status", "").startswith("LỖI")]

    def run_failed(self):
        self.run(False, self.failed_idx())

    def show_progress(self, end=False):
        c = self.counts
        s = f"{self.done}/{self.total}  ·  Xong {c['ok']}  ·  Bỏ qua {c['skip']}  ·  Lỗi {c['err']}" + (f"  ·  Đã dừng {c['stop']}" if c["stop"] else "")
        spent, real = time.time() - self.t0, c["ok"] + c["err"]
        if end:
            s += f"  ·  Mất {fmt_time(spent)}"
        elif real and self.total > self.done:
            s += f"  ·  Còn khoảng {fmt_time(spent / real * (self.total - self.done))}"
        self.lbl_prog.configure(text=s)
        return s

    def _out(self):
        o = self.cfg["out"].strip().strip('"') or DEFAULT_OUT
        os.makedirs(o, exist_ok=True)
        return o

    def _out_ok(self):
        """Thư mục xuất đã sẵn sàng, hoặc None (đã báo cho người dùng)."""
        try:
            return self._out()
        except OSError as e:
            messagebox.showerror("Không dùng được thư mục xuất", f"{self.cfg['out']}\n\n{e.strerror or e}\nHãy chọn thư mục khác ở tab Xuất.")
            return None

    def mo_xuat(self):
        d = self._out_ok()
        if d:
            self.open_folder(d)

    @staticmethod
    def open_folder(path):
        if E.IS_WIN:
            os.startfile(path)
        else:
            subprocess.Popen(["open" if E.IS_MAC else "xdg-open", path])

    def log_line(self, s):
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n", ("err",) if "LỖI" in s else ())
        self.log.see("end")
        self.log.configure(state="disabled")

    # ------------------------------------------------------------ bảng video
    @staticmethod
    def ma_moi():
        return uuid.uuid4().hex[:12]

    def new_row(self, path):
        empty = {"popup": "", "title": "", "desc": "", "date": "", "source": ""}
        return {"video": path, "ma": self.ma_moi(), "status": "", "voice": "", "segs": {s: dict(empty) for s in E.SEGS}}

    def row_dur(self, r, dur):
        """Số giây của video khi xuất: dòng làm từ kịch bản được cắt cho vừa voice."""
        text = V.text_of(r, self.cfg) if r.get("khop") and self.cfg["voice_on"] else ""
        if not text:
            return dur
        return min(dur, max(0.0, float(self.cfg["voice_at"])) + (V.measured(text, self.cfg) or V.estimate(text, self.cfg)) + E.VOICE_DUOI)

    def row_bad(self, r):
        for s in E.SEGS:
            if not self.cfg[f"seg_{s}_on"]:
                continue
            sg = r["segs"][s]
            p = self.pop_by_path(sg["popup"], s)
            if not p:
                continue
            for k in E.KINDS:
                z = p["zones"][k]
                if z["enabled"] and sg[k] and not E.fits(z, sg[k]):
                    return True
        return False

    def row_values(self, r):
        st = r["segs"]["start"]
        return [os.path.basename(r["video"]), "✓" if r["voice"].strip() else "", r.get("status", ""), os.path.basename(st["popup"]) if st["popup"] else "",
                st["title"].replace("\n", " "), st["desc"].replace("\n", " "),
                "✓" if self.cfg["seg_mid_on"] else "", "✓" if self.cfg["seg_end_on"] else ""]

    def row_tags(self, r):
        st = r.get("status", "")
        return (("err",) if st.startswith("LỖI") else ("done",) if st.startswith("OK") else ()) + (("bad",) if self.row_bad(r) else ())

    def refresh_table(self, keep_sel=True):
        sel = set(self.tree.selection()) if keep_sel else set()
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(self.rows):
            self.tree.insert("", "end", iid=str(i), values=self.row_values(r), tags=self.row_tags(r))
        sel = [s for s in sel if self.tree.exists(s)]
        if sel:                                                    # chọn một lần: chọn từng dòng thì mỗi dòng lại vẽ lại cả màn hình
            self.tree.selection_set(sel)
        self.lbl_count.configure(text=f"Danh sách video ({len(self.rows)})")
        if self.rb_bang:
            self.rb_bang.configure(text=f"Tất cả video trong bảng ({len(self.tu_bang('mix'))})")
        if self.kb_win:
            self.kb_win.dem_nguon()
        if self.rows:
            self.lbl_empty.place_forget()
        else:
            self.lbl_empty.place(relx=0.5, rely=0.4, anchor="center")
        self._bad_note()
        self._run_buttons()

    def _bad_note(self):
        n = len(self.tree.tag_has("bad"))
        idx = self.sel_idx()
        st = self.rows[idx[0]].get("status", "") if idx and idx[0] < len(self.rows) else ""
        if st.startswith("LỖI"):                                    # cột Trạng thái hẹp, lý do lỗi hay bị cắt
            return self.lbl_bad.configure(foreground=GD.DO, text=st)
        self.lbl_bad.configure(foreground=GD.DO if n else GD.MO, text=f"{n} video (dòng đỏ) có chữ dài hơn khung popup, bấm đúp để sửa." if n else
                               "Bấm đúp vào video để sửa chữ riêng cho video đó." if self.rows else "")

    def refresh_table_flags(self, start=0):
        """Kiểm tra chữ dài theo từng nhóm nhỏ để giao diện không bị khựng khi có hàng trăm video."""
        end = min(len(self.rows), start + 20)
        for i in range(start, end):
            if self.tree.exists(str(i)):
                self.tree.item(str(i), tags=self.row_tags(self.rows[i]))
        self._flag_job = self.after(1, lambda: self.refresh_table_flags(end)) if end < len(self.rows) else None
        if not self._flag_job:
            self._bad_note()

    def update_row_view(self, i):
        r = self.rows[i]
        self.tree.item(str(i), values=self.row_values(r), tags=self.row_tags(r))
        self._bad_note()

    def sel_idx(self):
        return [int(s) for s in self.tree.selection()]

    def add_files(self):
        for p in filedialog.askopenfilenames(filetypes=[("Video", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v")]):
            self.rows.append(self.new_row(p))
        self.refresh_table()

    def add_folder(self):
        d = filedialog.askdirectory()
        if d:
            for fn in sorted(os.listdir(d)):
                if fn.lower().endswith(VIDEO_EXT):
                    self.rows.append(self.new_row(os.path.join(d, fn)))
            self.refresh_table()

    def delete_rows(self):
        for i in sorted(self.sel_idx(), reverse=True):
            del self.rows[i]
        self.refresh_table(False)

    def delete_all(self):
        if self.rows and messagebox.askyesno("Xoá hết", f"Xoá cả {len(self.rows)} video khỏi danh sách? (không xoá file video)"):
            self.rows = []
            self.refresh_table(False)

    # ------------------------------------------------------------ nhiều kịch bản
    def open_kb(self):
        """Cửa sổ Kịch bản: đọc hàng loạt, tự chọn video dài khớp với voice (xem kich_ban.py)."""
        if self.kb_win:
            self.kb_win.deiconify()
            self.kb_win.lift()
            return self.kb_win.dem()
        self.kb_win = KB.CuaSo(self, UI)

    @staticmethod
    def la_ghep(k, r):
        """Dòng này là video do chính app ghép ra (theo tên file) thì không lấy làm nguồn nữa."""
        return bool(VIDEO_GHEP[k].match(os.path.basename(r["video"])))

    def tu_bang(self, k):
        """Mọi video trong bảng dùng làm nguồn cho cửa sổ Trộn (mix) hoặc Kịch bản (kb), không phụ thuộc dòng đang chọn."""
        return list(dict.fromkeys(r["video"] for r in self.rows if not self.la_ghep(k, r)))

    def boc_thieu(self):
        """Bốc popup và chữ cho dòng chưa có, dòng có rồi thì giữ nguyên. Trả về tên các phần đang bật mà kho chưa có popup."""
        thieu = []
        for s in (s for s in E.SEGS if self.seg_on(s)):
            kho = [p["file"] for p in self.popups[s] if p.get("on", True)]
            co = {p["file"] for p in self.popups[s]}
            rows = [r for r in self.rows if r["segs"][s]["popup"] not in co]
            if rows and not kho:
                thieu.append(f"«{E.SEG_NAMES[s]}»")
                continue
            pop, chu = Deck(kho), {k: Deck(self.lines(s, k)) for k in E.KINDS}
            for r in rows:
                sg = r["segs"][s]
                sg["popup"] = pop.next()
                for k in E.KINDS:
                    sg[k] = sg[k] or chu[k].next()
        return thieu

    # ------------------------------------------------------------ trộn video
    def mix_vars(self):
        """Biến cài đặt trộn, cửa sổ Trộn và cửa sổ Kịch bản dùng chung."""
        if not self._mv:
            self._mv = {k: self.cvar(k) for k in E.DEFAULT_CFG if k.startswith("mix_")}
            if not self._mv["mix_out"].get():
                self._mv["mix_out"].set(os.path.join(os.path.dirname(os.path.abspath(self.cfg["out"] or DEFAULT_OUT)), "video_tron"))
        return self._mv

    def open_mix(self):
        """Cửa sổ trộn: cắt video nguồn thành đoạn ngắn, bốc ngẫu nhiên, ghép thành video mới rồi đưa vào bảng."""
        if self.mix_win:
            self.mix_win.deiconify()
            self.mix_win.lift()
            return
        w = self.mix_win = tk.Toplevel(self)
        w.title("Trộn video")
        w.transient(self)
        w.geometry(f"{px(640)}x{px(640)}+{self.winfo_rootx() + 60}+{self.winfo_rooty() + 40}")
        w.minsize(px(600), px(620))
        w.protocol("WM_DELETE_WINDOW", w.withdraw)                 # đang trộn mà đóng cửa sổ thì vẫn chạy tiếp
        mv = self.mix_vars()
        note(w, "Cắt video nguồn thành đoạn ngắn, bốc ngẫu nhiên rồi ghép thành video mới. Trộn xong, video tự vào bảng để chèn popup, logo, voice.").pack(fill="x", padx=14, pady=(12, 6))
        src, new, sav = (group(w, t) for t in ("Lấy nguồn từ", "Video tạo ra", "Lưu vào"))
        for x in (src, new, sav):
            x.pack(fill="x", padx=12, pady=(2, 6))
        src.columnconfigure(1, weight=1)
        sav.columnconfigure(0, weight=1)

        def pick(key):
            d = filedialog.askdirectory(parent=w)
            if d:
                mv[key].set(d)
                if key == "mix_dir":
                    mv["mix_from"].set("folder")

        def line(r, text, *parts):
            ttk.Label(new, text=text).grid(row=r, column=0, sticky="w", pady=3, padx=(0, 12))
            fr = ttk.Frame(new)
            fr.grid(row=r, column=1, sticky="w", pady=3)
            for p in parts:
                (ttk.Label(fr, text=p) if p not in mv else ttk.Entry(fr, textvariable=mv[p], width=6)).pack(side="left", padx=(0, 6))

        ttk.Radiobutton(src, text="Thư mục", value="folder", variable=mv["mix_from"]).grid(row=0, column=0, sticky="w", padx=(0, 10))
        ttk.Entry(src, textvariable=mv["mix_dir"]).grid(row=0, column=1, sticky="we")
        ttk.Button(src, text="Chọn…", command=lambda: pick("mix_dir")).grid(row=0, column=2, padx=(6, 0))
        self.rb_bang = ttk.Radiobutton(src, text=f"Tất cả video trong bảng ({len(self.tu_bang('mix'))})", value="table", variable=mv["mix_from"])
        self.rb_bang.grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Checkbutton(src, text="Bỏ qua video chỉ có hình đứng yên", variable=mv["mix_yen"]).grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))
        line(0, "Số lượng", "mix_count", "video, mỗi video dài", "mix_len", "giây")
        line(1, "Mỗi đoạn dài", "từ", "mix_min", "đến", "mix_max", "giây")
        line(2, "Bỏ bớt ở nguồn", "đầu", "mix_head", "giây, cuối", "mix_tail", "giây (đoạn chào, logo cuối)")
        for r, text, key, vals in ((3, "Khung hình", "mix_size", list(M.SIZES)), (4, "Video khác khung", "mix_fit", M.FITS)):
            ttk.Label(new, text=text).grid(row=r, column=0, sticky="w", pady=3)
            ttk.Combobox(new, textvariable=mv[key], values=vals, state="readonly", width=28).grid(row=r, column=1, sticky="w", pady=3)
        ttk.Checkbutton(new, text="Giữ tiếng gốc (tiếng sẽ đứt đoạn theo từng cảnh)", variable=mv["mix_audio"]).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Entry(sav, textvariable=mv["mix_out"]).grid(row=0, column=0, sticky="we")
        ttk.Button(sav, text="Chọn…", command=lambda: pick("mix_out")).grid(row=0, column=1, padx=(6, 0))
        b = ttk.Frame(w)
        b.pack(fill="x", padx=12, pady=(10, 4))
        self.btn_mix = Primary(b, "🔀 Trộn", self.run_mix)
        self.btn_mix.pack(side="left")
        self.btn_mix_stop = ttk.Button(b, text="■ Dừng", command=self.stop_run)
        self.btn_mix_stop.pack(side="left", padx=6)
        ttk.Button(b, text="Mở thư mục lưu", command=self.open_mix_dir).pack(side="left")
        self.mix_prog = ttk.Progressbar(w)
        self.mix_prog.pack(fill="x", padx=12, pady=6)
        self.lbl_mix = note(w, "", GD.CHU)
        self.lbl_mix.pack(fill="x", padx=12, pady=(0, 10))
        self._run_buttons()

    def open_mix_dir(self):
        try:
            os.makedirs(self.cfg["mix_out"], exist_ok=True)
            self.open_folder(self.cfg["mix_out"])
        except OSError as e:
            messagebox.showerror("Không mở được thư mục", str(e), parent=self.mix_win)

    def run_mix(self):
        if self.running:
            return
        cfg = copy.deepcopy(self.cfg)
        out_dir = cfg["mix_out"].strip()
        try:
            M.check(cfg)
            if cfg["mix_from"] == "folder":
                d = cfg["mix_dir"].strip()
                if not os.path.isdir(d):
                    raise M.MixError("Hãy chọn thư mục chứa video nguồn.")
                if out_dir and os.path.normcase(os.path.abspath(d)) == os.path.normcase(os.path.abspath(out_dir)):
                    raise M.MixError("Thư mục lưu phải khác thư mục nguồn, nếu không lần sau sẽ trộn lại cả video đã trộn.")
                paths = [os.path.join(d, fn) for fn in sorted(os.listdir(d)) if fn.lower().endswith(VIDEO_EXT)]
            else:
                paths = self.tu_bang("mix")
            paths = list(dict.fromkeys(paths))
            if not paths:
                raise M.MixError("Nguồn chưa có video nào.")
            if not out_dir:
                raise M.MixError("Hãy chọn thư mục lưu.")
            os.makedirs(out_dir, exist_ok=True)
        except (M.MixError, OSError) as e:
            return messagebox.showinfo("Chưa trộn được", str(e), parent=self.mix_win)
        self._save_state()
        self.stop_flag, self.running = False, True
        self._run_buttons()
        self.mix_prog.configure(maximum=cfg["mix_count"], value=0)
        self.lbl_mix.configure(text=f"Đang đọc {len(paths)} video nguồn…", foreground=GD.CHU)
        stamp, stop = time.strftime("%Y%m%d_%H%M%S"), lambda: self.stop_flag

        def runner():
            made, errs, info = {}, [], ""
            try:
                src, audio, bad = [], {}, 0
                for p in paths:
                    if stop():
                        raise E.Stopped()
                    try:
                        src.append((p, E.probe(p)[2]))
                        audio[p] = bool(E.audio_kind(p)) if cfg["mix_audio"] else False
                    except Exception:                              # file hỏng thì bỏ qua, vẫn trộn các file còn lại
                        bad += 1
                src, ghi = M.loc(src, cfg, stop)
                if stop():
                    raise E.Stopped()
                pieces = M.cut(src, cfg)
                videos = M.plan(pieces, cfg)
                again = sum(map(len, videos)) / len(pieces)
                info = f"Nguồn: {len(src)} video, {len(pieces)} đoạn. {ghi}".strip()
                if bad:
                    info += f" Bỏ qua {bad} file không đọc được."
                if again > 1:
                    info += f" Mỗi đoạn dùng trung bình {again:.1f} lần, muốn ít trùng hơn thì thêm nguồn."
                self.q.put(("mix", 0, info))

                def work(n):
                    if stop():
                        raise E.Stopped()
                    out = os.path.join(out_dir, f"tron_{stamp}_{n + 1:03d}.mp4")
                    M.render(videos[n], out, cfg, stop, audio)
                    return out

                with ThreadPoolExecutor(max_workers=max(1, int(cfg["workers"]))) as ex:
                    futs = {ex.submit(work, n): n for n in range(len(videos))}
                    for fut in as_completed(futs):
                        try:
                            made[futs[fut]] = fut.result()
                        except E.Stopped:
                            pass
                        except subprocess.CalledProcessError as e:
                            errs.append(E.loi_ffmpeg(e.stderr, cfg["gpu"]))
                        except Exception as e:
                            errs.append(E.loi_chu(e))
                        self.q.put(("mix", len(made) + len(errs), info))
            except E.Stopped:
                pass
            except Exception as e:
                errs.append(E.loi_chu(e))
            self.q.put(("mixend", [made[n] for n in sorted(made)], errs, info))
        self._runner = threading.Thread(target=runner, daemon=True)
        self._runner.start()

    def mix_progress(self, n, info):
        self.mix_prog.configure(value=n)
        self.lbl_mix.configure(text=f"Đang trộn: xong {n}/{int(self.mix_prog['maximum'])}. {info}")

    def mix_finished(self, made, errs, info):
        self.running = False
        first = len(self.rows)
        self.rows += [self.new_row(p) for p in made]
        self.refresh_table(False)
        if made:                                                   # chọn sẵn video mới để bốc popup / chạy riêng chúng
            ids = [str(i) for i in range(first, len(self.rows))]
            self.tree.selection_set(ids)
            self.tree.see(ids[-1])
        s = ("ĐÃ DỪNG. " if self.stop_flag else "") + f"Đã trộn {len(made)} video, đã thêm vào bảng và chọn sẵn. " if made else \
            "ĐÃ DỪNG, chưa có video nào. " if self.stop_flag else "Chưa tạo được video nào. "
        if errs:
            s += f"LỖI {len(errs)}: {errs[0]} "
        s += info
        if made:
            s += " Bước tiếp: tab 1 «Chỉ dòng đã chọn», rồi tab 5 «Chạy dòng đã chọn»."
        self.lbl_mix.configure(text=s, foreground=GD.DO if errs else GD.XANH_CHU)
        self.log_line(s)
        self._save_state()

    # ------------------------------------------------------------ xem trước
    def schedule_preview(self, delay=350):
        if self.preview_job:
            self.after_cancel(self.preview_job)
        self.preview_job = self.after(delay, self.render_preview)

    # đọc video ở luồng riêng để bấm chọn dòng không bị khựng; đọc xong thì _loaded vẽ lại
    def _loader(self):
        while True:
            key, fn = self._jobs.get()
            if self._want.get(key[0]) != key:                      # người dùng đã sang video khác
                self.q.put(("loaded", key, None, True))
                continue
            try:
                r = fn()
            except Exception:
                r = None
            self.q.put(("loaded", key, r, False))

    def _request(self, key, fn):
        self._want[key[0]] = key
        if key not in self._pending:
            self._pending.add(key)
            self._jobs.put((key, fn))

    def _loaded(self, key, r, skipped):
        self._pending.discard(key)
        idx = self.sel_idx()
        cur = self.rows[idx[0]]["video"] if idx else None
        if not skipped:
            if key[0] == "meta":
                self.meta[key[1]] = r
            else:
                self.frames[key[1:]] = r
                while len(self.frames) > 1 and sum(im.width * im.height * 4 for im in self.frames.values() if im) > 120e6:
                    self.frames.pop(next(iter(self.frames)))        # khung hình 4K nặng 33 MB: giữ tối đa khoảng 120 MB, bỏ cái cũ nhất
        elif self._want.get(key[0]) != key:
            return
        if key[1] != cur:
            return
        if key[0] == "meta":
            self.update_voice_info()
        if not self._drag:
            self._ed_refresh()
        if not self._pv_state:
            self.schedule_preview(1)

    def video_meta(self, v):
        """(rộng, cao, giây); None nếu hỏng hoặc đang đọc (đang đọc thì v chưa có trong self.meta)."""
        dau = file_id(v)
        if self._dau_v.get(v, dau) != dau:                          # file vừa chép xong hoặc bị thay
            self.meta.pop(v, None)
            self.frames = {q: im for q, im in self.frames.items() if q[0] != v}
        self._dau_v[v] = dau
        if v not in self.meta:
            self._request(("meta", v), lambda: E.probe(v))
        return self.meta.get(v)

    def get_frame(self, v, t):
        if (v, t) not in self.frames:
            self._request(("frame", v, t), lambda: E.frame_at(v, t))
        return self.frames.get((v, t))

    def render_preview(self):
        self.preview_job = None
        idx = self.sel_idx()
        seg = self.cur_seg.get()
        base, texts, pcfg, wait = None, {}, None, False
        if idx:
            r = self.rows[idx[0]]
            sg = r["segs"][seg]
            pcfg = self.pop_by_path(sg["popup"])
            texts = sg
            m = self.video_meta(r["video"])
            wait = r["video"] not in self.meta
            if m:
                t = E.frame_time(self.cfg, seg, self.row_dur(r, m[2]))
                base = self.get_frame(r["video"], t)
                wait = (r["video"], t) not in self.frames
        self.lbl_pv.configure(text="Đang đọc video…" if wait else "Xem trước")
        if wait and self.photo:                                    # giữ hình cũ, đọc xong sẽ tự vẽ lại
            return
        editing = self.cur_pop is not None and self.cur_pop < len(self.pops) and \
            self.nb.select() == str(self.tabs["popup"])
        if editing:                                    # đang ở tab Popup: xem popup đang sửa với chữ của dòng chọn
            pcfg = self.pops[self.cur_pop]
        if pcfg is None and self.pops:
            pcfg = self.pops[self.cur_pop] if self.cur_pop is not None else self.pops[0]
            if not texts:
                texts = {"title": E.SAMPLE_TEXT.strip(), "desc": "Mô tả mẫu hiển thị ở đây", "date": "21/12/2026", "source": "tenkenh"}
            elif not any(texts.get(k) for k in E.KINDS):
                texts = {"title": E.SAMPLE_TEXT.strip(), "desc": "Mô tả mẫu", "date": "21/12/2026", "source": "tenkenh"}
        if base is None:
            base = Image.new("RGBA", (720, 1280), (70, 80, 90, 255))
        else:
            base = base.copy()                             # không làm bẩn khung hình đã lưu đệm
        pr = lr = None
        try:
            if pcfg and os.path.isfile(pcfg["file"]):
                base.alpha_composite(E.compose_popup(pcfg, texts, base.width, base.height, self.cfg))
                pr = E.popup_rect(pcfg, base.width, base.height, self.cfg)
            lg = E.compose_logo(self.cfg, base.width, base.height)
            if lg:
                base.alpha_composite(lg)
                lr = E.logo_rect(self.cfg, base.width, base.height)
        except Exception as e:
            self.q.put(("log", f"Lỗi xem trước: {e}"))
            return
        w, h = max(200, self.canvas.winfo_width() - 8), max(300, self.canvas.winfo_height() - 8)
        s = min(w / base.width, h / base.height)
        img = base.convert("RGB").resize((max(1, int(base.width * s)), max(1, int(base.height * s))), Image.LANCZOS)
        from PIL import ImageDraw
        d = ImageDraw.Draw(img)
        for rect, col in ((pr, (0, 220, 255)), (lr, (255, 80, 80))):          # viền để biết kéo được
            if rect:
                x, y, rw, rh = [v * s for v in rect]
                d.rectangle([x, y, x + rw - 1, y + rh - 1], outline=col, width=1)
                for cx, cy in ((x, y), (x + rw, y), (x, y + rh), (x + rw, y + rh)):
                    d.rectangle([cx - 4, cy - 4, cx + 4, cy + 4], fill=col, outline=(0, 0, 0))
        self.pv = {"s": s, "vw": base.width, "vh": base.height, "iw": img.width, "ih": img.height,
                   "popup": pr, "logo": lr, "pcfg": pcfg}
        self.photo = ImageTk.PhotoImage(img)
        self.canvas.configure(image=self.photo)

    # ---- kéo thả popup / logo trên ảnh xem trước
    def _pv_to_video(self, ex, ey):
        pv = self.pv
        ox = (self.canvas.winfo_width() - pv["iw"]) / 2
        oy = (self.canvas.winfo_height() - pv["ih"]) / 2
        return (ex - ox) / pv["s"], (ey - oy) / pv["s"]

    def _pv_hit(self, ex, ey):
        """Trả về (tên, rect, handle) — logo ưu tiên hơn popup."""
        if not self.pv:
            return None
        vx, vy = self._pv_to_video(ex, ey)
        tol = 11 / self.pv["s"]
        for name in ("logo", "popup"):
            rect = self.pv.get(name)
            if not rect:
                continue
            x, y, w, h = rect
            if not (x - tol <= vx <= x + w + tol and y - tol <= vy <= y + h + tol):
                continue
            hd = ("n" if abs(vy - y) <= tol else "s" if abs(vy - (y + h)) <= tol else "") + \
                 ("w" if abs(vx - x) <= tol else "e" if abs(vx - (x + w)) <= tol else "")
            if len(hd) == 2:
                return name, rect, hd
            if x <= vx <= x + w and y <= vy <= y + h:
                return name, rect, "move"
        return None

    def _pv_motion(self, e):
        if self._pv_state:
            return
        hit = self._pv_hit(e.x, e.y)
        cur = "arrow"
        if hit:
            cur = {"move": "fleur", "nw": "size_nw_se", "se": "size_nw_se", "ne": "size_ne_sw", "sw": "size_ne_sw"}[hit[2]]
        try:
            self.canvas.configure(cursor=cur)
        except tk.TclError:
            pass

    def _pv_press(self, e):
        hit = self._pv_hit(e.x, e.y)
        if hit:
            name, rect, hd = hit
            vx, vy = self._pv_to_video(e.x, e.y)
            self._pv_state = {"name": name, "rect": rect, "mode": hd, "vx": vx, "vy": vy}

    def _pv_drag(self, e):
        st = self._pv_state
        if not st or not self.pv:
            return
        vx, vy = self._pv_to_video(e.x, e.y)
        dx, dy = vx - st["vx"], vy - st["vy"]
        x, y, w, h = st["rect"]
        vw, vh = self.pv["vw"], self.pv["vh"]
        mode = st["mode"]
        if mode == "move":
            x, y = x + dx, y + dy
        else:                                               # đổi cỡ theo góc, giữ tỉ lệ, góc đối diện đứng yên
            ratio = h / max(1, w)
            nw = max(vw * 0.05, w + dx if "e" in mode else w - dx)
            nw = min(nw, vw * 2)
            if "w" in mode:
                x = x + w - nw
            if "n" in mode:
                y = y + h - nw * ratio
            w = nw
        if st["name"] == "popup":
            self.cfg["popup_pos"] = "Tự do"
            self.cfg["popup_fx"] = round((x + w / 2) / vw, 4)
            self.cfg["popup_fy"] = round(y / vh, 4)
            if mode != "move":
                self.cfg["popup_scale"] = int(round(w / vw * 100))
        else:
            self.cfg["logo_corner"] = "Tự do"
            self.cfg["logo_fx"] = round(x / vw, 4)
            self.cfg["logo_fy"] = round(y / vh, 4)
            if mode != "move":
                self.cfg["logo_pct"] = max(1, int(round(w / vw * 100)))
        if getattr(self, "_pv_busy", False):
            return
        self._pv_busy = True
        self.render_preview()
        self.after(15, lambda: setattr(self, "_pv_busy", False))

    def _pv_release(self, e):
        if self._pv_state:
            self._pv_state = None
            for k in ("popup_pos", "popup_fx", "popup_fy", "popup_scale", "logo_corner", "logo_fx", "logo_fy", "logo_pct"):
                v = self.sv.get(k)
                if v is not None and str(self.cfg[k]) != v.get():
                    v.set(str(self.cfg[k]))              # đồng bộ lại các ô ở tab Cài đặt
            if self.cur_pop is not None and self.cur_pop < len(self.pops):
                self.ed_redraw()
            self.render_preview()

    # ------------------------------------------------------------ chạy hàng loạt
    def stop_run(self):
        if self.running and not self.stop_flag:
            self.stop_flag = True
            self.log_line("Đang dừng…")

    def el_ok(self, texts):
        """Dùng ElevenLabs thì phải có key, giọng, và người dùng đồng ý tốn credit. Giọng khác thì luôn được."""
        if self.cfg["voice_engine"] != "eleven":
            return True
        if any(texts) and not (self.el_key and self.cfg["voice_el_voice"]):
            messagebox.showinfo("Chưa có ElevenLabs", "Tab 4: hãy dán API key, bấm «Lưu & kiểm tra» rồi chọn giọng.")
            return False
        need = V.credits(texts, self.cfg)
        left = f"\nLần kiểm tra gần nhất còn {max(0, self.el_usage[1] - self.el_usage[0])} credit." if self.el_usage else ""
        return not need or messagebox.askyesno("Dùng credit ElevenLabs", f"Sẽ dùng khoảng {need} credit để tạo giọng đọc mới.{left}\nTiếp tục?")

    def run(self, only_selected, idx=None):
        if self.running:
            return
        if idx is None:
            idx = self.sel_idx() if only_selected else list(range(len(self.rows)))
        if not idx:
            return messagebox.showinfo("Trống", "Chưa có video để chạy.")
        segs = [s for s in E.SEGS if self.cfg[f"seg_{s}_on"]]
        if not segs and not self.cfg["logo_file"] and not self.cfg["voice_on"] and not self.cfg["nhac_on"]:
            return messagebox.showinfo("Chưa bật gì", "Tab 5: hãy tích ít nhất 1 phần (Đầu / Giữa / Cuối video), chọn logo ở tab 3, hoặc bật voice, nhạc nền ở tab 4.")
        if not self.nhac_ok():
            return
        mat = self.logo_mat(idx, segs)
        if mat:
            return messagebox.showwarning("Không thấy file logo", "Các file logo này đã bị dời, xoá hoặc hỏng, xuất ra sẽ thiếu logo:\n\n" + "\n".join(mat[:8]) +
                                          "\n\nChọn lại logo (tab Cài đặt, hoặc trên popup ở tab Popup), hoặc bỏ logo rồi chạy lại.")
        out_dir = self._out_ok()
        if not out_dir:
            return
        bad = sum(self.row_bad(self.rows[i]) for i in idx)
        if bad and not messagebox.askyesno("Chữ quá dài", f"{bad} video có chữ dài hơn khung (dòng đỏ), chữ sẽ tràn khung.\nVẫn chạy?"):
            return
        if self.cfg["voice_on"] and not self.el_ok([V.text_of(self.rows[i], self.cfg) for i in idx]):
            return
        if self.cfg["nhac_on"]:
            self.chia_nhac(idx)
        self._save_state()
        cfg = copy.deepcopy(self.cfg)
        popups = copy.deepcopy(self.popups)
        pmap = {s: {p["file"]: p for p in reversed(popups[s])} for s in E.SEGS}      # trùng file: lấy cái đầu, giống lúc xem trước
        rows = copy.deepcopy(self.rows)
        live = list(self.rows)                                     # giữ đúng dòng, dù bảng bị xoá/thêm lúc đang chạy
        book = Exported(out_dir)
        names = book.plan(rows, idx, lambda i: job_sig(rows[i], segs, pmap, cfg))
        tmpdir = tempfile.mkdtemp(prefix="popupvid_")
        workers = max(1, int(cfg["workers"]))
        self.stop_flag = False
        self.running = True
        self._run_buttons()
        self.prog.configure(maximum=len(idx), value=0)
        self.done, self.total, self.t0 = 0, len(idx), time.time()
        self.counts = {"ok": 0, "skip": 0, "err": 0, "stop": 0}
        self.show_progress()
        self.log_line(f"Bắt đầu {len(idx)} video…")

        def work(i):
            r = rows[i]
            if self.stop_flag:
                return "đã dừng"
            v = r["video"]
            if not os.path.isfile(v):
                return "LỖI: không thấy file video"
            out = os.path.join(out_dir, names[i])
            sig = job_sig(r, segs, pmap, cfg)
            if cfg["skip"] and book.is_done(names[i], sig):
                return "bỏ qua (đã có)"
            vw, vh, dur = E.probe(v)
            layers, voices, cat = [], [], False
            text = V.text_of(r, cfg) if cfg["voice_on"] else ""
            if text:
                try:
                    wav, d = V.synth(text, cfg, lambda: self.stop_flag)
                except E.Stopped:
                    return "đã dừng"
                voices.append((wav, E.voice_check(cfg, dur, d), d))
                if r.get("khop") and voices[0][1] + d + E.VOICE_DUOI < dur - 0.05:
                    dur, cat = voices[0][1] + d + E.VOICE_DUOI, True
            for s in segs:
                sg = r["segs"][s]
                p = pmap[s].get(sg["popup"])
                if not p or not os.path.isfile(p["file"]):
                    return f"LỖI: chưa có popup ({E.SEG_NAMES[s]}) — bấm Bốc ngẫu nhiên"
                a, b = E.seg_window(cfg, s, dur)
                if b - a < 0.05:
                    return f"LỖI: popup {E.SEG_NAMES[s]} bắt đầu ở giây {a:g} nhưng video chỉ dài {dur:.1f} giây — sửa ở tab Cài đặt"
                png = os.path.join(tmpdir, f"{i}_{s}.png")
                E.compose_popup(p, sg, vw, vh, cfg).save(png)
                layers.append((png, a, b))
            lg = E.compose_logo(cfg, vw, vh)
            lgp = None
            if lg:
                lgp = os.path.join(tmpdir, f"{i}_logo.png")
                lg.save(lgp)
            try:
                E.render(v, out, layers, lgp, dur, float(cfg["fade"]), cfg["gpu"],
                         stop=lambda: self.stop_flag, voices=voices, cfg=cfg, cat=cat, nhac=r["nhac"] if cfg["nhac_on"] else None)
                book.add(names[i], r, sig)
            except E.Stopped:
                return "đã dừng"
            finally:
                for pth, _, _ in layers:
                    if os.path.isfile(pth):
                        os.remove(pth)
                if lgp and os.path.isfile(lgp):
                    os.remove(lgp)
            return "OK" if names[i] == os.path.splitext(os.path.basename(v))[0] + ".mp4" else f"OK → {names[i]}"

        def runner():
            try:
                V.prune()
                if cfg["gpu"] and not E.gpu_ok():
                    self.q.put(("log", "Máy này không có card NVIDIA dùng được, app tự xuất bằng CPU (chậm hơn)."))
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    futs = {ex.submit(work, i): i for i in idx}
                    for fut in as_completed(futs):
                        i = futs[fut]
                        try:
                            st = fut.result()
                        except subprocess.CalledProcessError as e:
                            st = E.loi_ffmpeg(e.stderr, cfg["gpu"])
                        except Exception as e:
                            st = f"LỖI: {E.loi_chu(e)}"
                        self.q.put(("row", live[i], st))
            except Exception as e:
                self.q.put(("log", f"LỖI: {E.loi_chu(e)}"))
            finally:                                               # có trục trặc gì thì nút cũng phải mở lại
                shutil.rmtree(tmpdir, ignore_errors=True)
                self.q.put(("end",))
        self._runner = threading.Thread(target=runner, daemon=True)
        self._runner.start()

    def report_callback_exception(self, exc, val, tb):
        """Lỗi bất ngờ ở giao diện: ghi lại và báo một lần, thay vì bấm nút mà không thấy gì xảy ra."""
        f = os.path.join(os.path.dirname(STATE), "loi.txt")
        try:
            with open(f, "a" if os.path.isfile(f) and os.path.getsize(f) < 500_000 else "w", encoding="utf-8") as fh:
                fh.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + "".join(traceback.format_exception(exc, val, tb)) + "\n")
        except OSError:
            pass
        if str(val) == getattr(self, "_loi_cuoi", None):
            return
        self._loi_cuoi = str(val)
        messagebox.showerror("Có lỗi", f"{val or exc.__name__}\n\nApp vẫn chạy tiếp được. Chi tiết đã ghi ở:\n{f}")

    def _poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                try:
                    self._nhan_tin(m)
                except Exception:                                  # một tin hỏng không được làm đứng cả app
                    self.report_callback_exception(*sys.exc_info())
        except queue.Empty:
            pass
        finally:
            self.after(25 if self._pending else 100, self._poll)   # đang chờ khung hình thì hỏi dày hơn cho nhanh hiện

    def _nhan_tin(self, m):
        if m[0] == "log":
            self.log_line(m[1])
        elif m[0] == "row":
            _, r, st = m
            if st != "đã dừng" or not r["status"].startswith(("OK", "LỖI")):       # chưa tới lượt đã dừng: giữ kết quả lần trước
                r["status"] = st
            i = next((n for n, x in enumerate(self.rows) if x is r), None)
            if i is not None and self.tree.exists(str(i)):
                self.update_row_view(i)
            self.log_line(f"{os.path.basename(r['video'])}: {st}")
            self.done += 1
            self.prog.configure(value=self.done)
            self.counts["ok" if st.startswith("OK") else "skip" if st.startswith("bỏ qua") else
                        "stop" if st == "đã dừng" else "err"] += 1
            self.show_progress()
        elif m[0] == "eleven":
            self.el_checked(*m[1:])
        elif m[0] == "voice":
            self.voice_ready(*m[1:])
        elif m[0] == "loaded":
            self._loaded(*m[1:])
        elif m[0] == "mix":
            self.mix_progress(*m[1:])
        elif m[0] == "mixend":
            self.mix_finished(*m[1:])
        elif m[0] == "kb":
            self.kb_win.tien_do(*m[1:])
        elif m[0] == "kbend":
            self.kb_win.xong(*m[1:])
        elif m[0] == "end":
            self.running = False
            self._run_buttons()
            self.log_line(("ĐÃ DỪNG. " if self.stop_flag else "XONG. ") + self.show_progress(True))
            self._save_state()


def selftest(video, out_mp4):
    """Kiểm tra bản exe: tạo popup chuẩn, dựng chữ, chạy ffmpeg đủ 3 thời điểm + logo."""
    msg = "OK"
    try:
        d = os.path.dirname(os.path.abspath(out_mp4))
        pp = os.path.join(d, "_guide.png")
        E.make_guide_png(pp)
        lg = os.path.join(d, "_logo.png")
        Image.new("RGBA", (600, 300), (255, 0, 0, 255)).save(lg)
        cfg = copy.deepcopy(E.DEFAULT_CFG)
        cfg.update(seg_mid_on=True, seg_end_on=True, logo_file=lg)
        pc = E.new_popup_cfg(pp)
        vw, vh, dur = E.probe(video)
        layers = []
        for s in E.SEGS:
            png = os.path.join(d, f"_{s}.png")
            E.compose_popup(pc, {"title": "Thử nghiệm tiếng Việt ạ ế ă ờ ữ", "desc": "mô tả"}, vw, vh, cfg).save(png)
            a, b = E.seg_window(cfg, s, dur)
            layers.append((png, a, b))
        lgp = os.path.join(d, "_logo_full.png")
        E.compose_logo(cfg, vw, vh).save(lgp)
        E.render(video, out_mp4, layers, lgp, dur, 0.3, False)
        msg = "OK size=%d" % os.path.getsize(out_mp4)
        wav, vd = V.synth("Xin chào, đây là giọng đọc thử.", cfg)
        E.render(video, out_mp4, layers, lgp, dur, 0.3, False, voices=[(wav, 0.3, vd)], cfg=cfg, nhac=wav)     # lấy luôn voice làm nhạc
        msg += " voice=%.1fs (%s)" % (vd, cfg["voice_engine"])
        V.synth(f"Áo này hôm nay chỉ còn {random.randint(101, 999)}k thôi nhé.", dict(cfg, voice_style=E.VOICE_STYLE[0]))
        msg += " nhan=%d" % NN.so_cum                       # kiểu bán hàng: phải nhấn được cụm giá (giá ngẫu nhiên để không lấy câu đã lưu)
        for g in AD.GIONG:                                 # mọi giọng chạy trên máy đều phải đọc được
            if g != cfg["voice_engine"] and AD.folder(g):
                msg += " +%.1fs (%s)" % (V.synth("Xin chào, đây là giọng đọc thử.", dict(cfg, voice_engine=g))[1], g)
        mc = dict(cfg, mix_count=1, mix_len=min(5.0, dur * 0.6), mix_min=1.0, mix_max=1.5, mix_audio=True, gpu=False)
        mix = os.path.join(d, "_mix.mp4")
        M.render(M.plan(M.cut([(video, dur)], mc), mc)[0], mix, mc, audio={video: bool(E.audio_kind(video))})
        msg += " mix=%.1fs" % E.probe(mix)[2]
        try:
            EL.voices("khong-hop-le")
        except EL.ElevenError as e:                                # phải báo key sai = đã nối được máy chủ
            msg += " | " + str(e)
    except Exception as e:
        msg = "FAIL: %r" % (e,)
    with open(out_mp4 + ".txt", "w", encoding="utf-8") as fh:
        fh.write(msg)


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:2]:
        if len(sys.argv) < 4:
            sys.exit("cach dung: --selftest VIDEO OUT.mp4")
        selftest(sys.argv[2], sys.argv[3])
    elif mo_mot_lan():
        app = App()
        app.update_idletasks()
        ghi_cua_so(app)
        threading.Thread(target=don_tam, args=(2 * 86400, "popupvid_", "popupmix_"), daemon=True).start()
        app.mainloop()

