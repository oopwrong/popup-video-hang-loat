"""Popup Video Hàng Loạt - app giao diện (bản 2).
Mở bằng: Mo_App.bat  (hoặc: python tool\\app.py)
"""
import copy, io, json, os, queue, random, shutil, subprocess, sys, tempfile, threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageTk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E

STATE = os.path.join(E.DATA_DIR, "project.json")
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v")
DEFAULT_OUT = (os.path.join(os.path.expanduser("~"), "Documents", "PopupVideo", "output")
               if getattr(sys, "frozen", False) else os.path.join(os.path.dirname(E.BASE), "output"))
COLS = [("video", "Video", 220), ("popup", "Popup", 110), ("title", "Tiêu đề (đầu)", 240),
        ("desc", "Mô tả (đầu)", 160), ("mid", "Giữa", 45), ("end", "Cuối", 45), ("status", "Trạng thái", 110)]
EDITOR_W = 540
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


class VScroll(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.cv = tk.Canvas(self, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.inner = ttk.Frame(self.cv)
        self.inner.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.win = self.cv.create_window((0, 0), window=self.inner, anchor="nw")
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self.win, width=e.width))
        self.cv.configure(yscrollcommand=sb.set)
        self.cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.cv.bind("<Enter>", lambda e: self.cv.bind_all("<MouseWheel>", lambda ev: self.cv.yview_scroll(int(-ev.delta if E.IS_MAC else -ev.delta / 120), "units")))
        self.cv.bind("<Leave>", lambda e: self.cv.unbind_all("<MouseWheel>"))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Popup Video Hàng Loạt")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1500, int(sw * 0.96)), min(900, int(sh * 0.88))
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{20 if E.IS_MAC else 10}")
        self.minsize(min(1180, sw), min(620, sh))
        self.rows = []
        self.popups = {s: [] for s in E.SEGS}                      # kho popup riêng cho Đầu / Giữa / Cuối
        self.lists = {s: {k: "" for k in E.KINDS} for s in E.SEGS}  # danh sách chữ riêng từng phần
        self.cur_seg = tk.StringVar(value="start")
        self._shown_seg = "start"
        self.cfg = copy.deepcopy(E.DEFAULT_CFG)
        self.cfg["out"] = DEFAULT_OUT
        self.q = queue.Queue()
        self.meta, self.frames, self.imgcache = {}, {}, {}
        self.preview_job = None
        self.stop_flag = False
        self.cur_pop = None
        self._loading = False
        self._zupd = False
        os.makedirs(E.FONT_DIR, exist_ok=True)
        self._load_state()
        self._build_ui()
        self.refresh_table(False)
        self.refresh_popup_list()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll)
        self.after(120, self._init_sashes)
        self.after(300, self.schedule_preview)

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
        except Exception:
            pass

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
        return {"video": r["video"], "status": str(r.get("status", "")), "segs": fixed}

    def _save_state(self):
        self._store_lists()
        with open(STATE, "w", encoding="utf-8") as fh:
            json.dump({"rows": self.rows, "popups": self.popups, "lists": self.lists, "cfg": self.cfg},
                      fh, ensure_ascii=False)

    def _on_close(self):
        self._save_state()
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
                    val = int(float(val))
                elif isinstance(d, float):
                    val = float(val)
            except (ValueError, tk.TclError):
                return
            self.cfg[key] = val
            self.schedule_preview()
        v.trace_add("write", cb)
        return v

    # ------------------------------------------------------------ UI
    def _build_ui(self):
        # 3 cột: kéo thanh xám giữa các cột để đổi độ rộng (tk.PanedWindow có tay nắm to, dễ kéo trên Mac)
        main = tk.PanedWindow(self, orient="horizontal", sashwidth=10, sashrelief="raised", sashcursor="sb_h_double_arrow",
                              opaqueresize=True, bd=0, bg="#8a8a8a")
        main.pack(fill="both", expand=True)
        self.main_pw = main
        # trái: bảng video
        left = ttk.Frame(main)
        main.add(left, minsize=300, stretch="always", width=420)
        bar = ttk.Frame(left)
        bar.pack(fill="x", padx=6, pady=6)
        for text, cmd in (("+ Thêm video", self.add_files), ("+ Thêm thư mục", self.add_folder),
                          ("Xoá dòng chọn", self.delete_rows), ("Xoá hết", self.delete_all)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=2)
        self.lbl_count = ttk.Label(bar, text="")
        self.lbl_count.pack(side="right")
        ttk.Label(left, text="Dòng chữ đỏ = chữ dài hơn khung popup (xem tab 'Dòng chọn')", foreground="#c00000").pack(side="bottom", anchor="w", padx=6)
        hsb = ttk.Scrollbar(left, orient="horizontal")
        hsb.pack(side="bottom", fill="x", padx=(6, 0))
        self.tree = ttk.Treeview(left, columns=[c[0] for c in COLS], show="headings", selectmode="extended")
        for k, t, w in COLS:
            self.tree.heading(k, text=t)
            self.tree.column(k, width=w, minwidth=40, anchor="w", stretch=False)
        self.tree.tag_configure("bad", foreground="#c00000")
        sb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set, xscrollcommand=hsb.set)
        hsb.configure(command=self.tree.xview)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=(0, 2))
        sb.pack(side="left", fill="y", pady=(0, 2))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Control-a>", lambda e: (self.tree.selection_set(self.tree.get_children()), "break")[1])

        # giữa: tab
        mid = ttk.Frame(main)
        main.add(mid, minsize=560, stretch="always", width=600)
        segbar = ttk.LabelFrame(mid, text="Đang chỉnh phần nào của video?")
        segbar.pack(fill="x", padx=4, pady=(6, 0))
        for s in E.SEGS:
            ttk.Radiobutton(segbar, text=E.SEG_NAMES[s], value=s, variable=self.cur_seg,
                            command=self.on_seg_change).pack(side="left", padx=10, pady=2)
        ttk.Label(segbar, text="(mỗi phần có popup + danh sách chữ riêng)", foreground="#777").pack(side="left", padx=6)
        self.nb = nb = ttk.Notebook(mid)
        nb.pack(fill="both", expand=True, padx=4, pady=6)
        self.tabs = {}
        for key, text in (("content", " 1. Nội dung "), ("row", " 2. Dòng chọn "), ("popup", " 3. Popup "),
                          ("set", " 4. Cài đặt "), ("run", " 5. Xuất ")):
            f = ttk.Frame(nb)
            nb.add(f, text=text)
            self.tabs[key] = f
        self._tab_content()
        self._tab_row()
        self._tab_popup()
        self._tab_settings()
        self._tab_run()
        nb.bind("<<NotebookTabChanged>>", lambda e: self.schedule_preview(100))

        # phải: xem trước
        right = ttk.Frame(main)
        main.add(right, minsize=260, stretch="always", width=380)
        ttk.Label(right, text="Xem trước (theo phần đang chỉnh)").pack(pady=(8, 2))
        ttk.Label(right, text="Kéo POPUP / LOGO ngay trên ảnh để dời · kéo góc để đổi cỡ",
                  foreground="#0a5", font=("Segoe UI", 9, "bold")).pack()
        self.canvas = tk.Label(right, bg="#222")
        self.canvas.pack(fill="both", expand=True, padx=6, pady=6)
        self.canvas.bind("<Configure>", lambda e: self.schedule_preview(150))
        self.canvas.bind("<Motion>", self._pv_motion)
        self.canvas.bind("<ButtonPress-1>", self._pv_press)
        self.canvas.bind("<B1-Motion>", self._pv_drag)
        self.canvas.bind("<ButtonRelease-1>", self._pv_release)
        self.photo = None
        self.pv = None
        self._pv_state = None

    def _init_sashes(self):
        """Chia 3 cột theo tỉ lệ ~ 30% / 42% / 28% (cột giữa đủ rộng cho khung chỉnh video)."""
        try:
            self.update_idletasks()
            W = self.main_pw.winfo_width()
            if W < 900:
                return self.after(150, self._init_sashes)
            x1 = max(300, int(W * 0.30))
            x2 = max(x1 + 580, int(W * 0.72))
            x2 = min(x2, W - 270)
            self.main_pw.sash_place(0, x1, 0)
            self.main_pw.sash_place(1, x2, 0)
        except tk.TclError:
            pass

    # ---- tab 1: danh sách chữ
    def _tab_content(self):
        f = self.tabs["content"]
        ttk.Label(f, text="Mỗi dòng = 1 nội dung. App bốc NGẦU NHIÊN từng cái cho từng video (xáo bài, hết danh sách mới lặp lại).\n"
                          "Ngày đăng và Nguồn có thể để trống = không hiện.", wraplength=560, foreground="#555").pack(anchor="w", padx=10, pady=8)
        self.list_texts, self.list_lbls = {}, {}
        sc = VScroll(f)
        sc.pack(fill="both", expand=True)
        self.lbl_list_seg = ttk.Label(sc.inner, text="", font=("Segoe UI", 11, "bold"), foreground="#0a5")
        self.lbl_list_seg.pack(anchor="w", padx=10)
        for k in E.KINDS:
            fr = ttk.Frame(sc.inner)
            fr.pack(fill="x", padx=10, pady=4)
            lbl = ttk.Label(fr, text=E.KIND_NAMES[k], font=("Segoe UI", 10, "bold"))
            lbl.pack(anchor="w")
            h = 9 if k in ("title", "desc") else 4
            t = tk.Text(fr, height=h, wrap="word", font=("Segoe UI", 10), undo=True)
            t.insert("1.0", self.lists[self._shown_seg].get(k, ""))
            t.pack(fill="x")
            t.bind("<KeyRelease>", lambda e, k=k: self._count_list(k))
            self.list_texts[k], self.list_lbls[k] = t, lbl
            self._count_list(k)
        b = ttk.Frame(sc.inner)
        b.pack(fill="x", padx=10, pady=10)
        ttk.Button(b, text="🎲 Bốc ngẫu nhiên cho TẤT CẢ video", command=lambda: self.assign(False)).pack(side="left", padx=2)
        ttk.Button(b, text="🎲 Chỉ dòng đã chọn", command=lambda: self.assign(True)).pack(side="left", padx=2)
        ttk.Label(sc.inner, text="Nút bốc sẽ bốc cho CÁC PHẦN ĐANG ĐƯỢC TÍCH XUẤT (đầu luôn có; giữa/cuối tích ở tab 5).",
                  foreground="#777", wraplength=540).pack(anchor="w", padx=10)
        self._refresh_list_title()

    def _refresh_list_title(self):
        self.lbl_list_seg.configure(text=f"Danh sách chữ cho: {E.SEG_NAMES[self.cur_seg.get()].upper()}")

    def _store_lists(self):
        for k, t in self.list_texts.items():
            self.lists[self._shown_seg][k] = t.get("1.0", "end").strip("\n")

    def _show_lists(self):
        for k, t in self.list_texts.items():
            t.delete("1.0", "end")
            t.insert("1.0", self.lists[self._shown_seg].get(k, ""))
            self._count_list(k)
        self._refresh_list_title()

    def _count_list(self, k):
        n = len([l for l in self.list_texts[k].get("1.0", "end").splitlines() if l.strip()])
        self.list_lbls[k].configure(text=f"{E.KIND_NAMES[k]}  ({n} dòng)")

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
                                              "Chọn phần đó ở trên rồi sang tab 3 để thêm popup (PNG).")
        if any(self.rows[i]["segs"][s]["title"] for i in idx for s in segs) and \
                not messagebox.askyesno("Bốc lại", "Một số dòng đã có chữ. Bốc ngẫu nhiên sẽ GHI ĐÈ. Tiếp tục?"):
            return
        decks = {s: {k: Deck(self.lines(s, k)) for k in E.KINDS} for s in segs}
        pdecks = {s: Deck([p["file"] for p in self.popups[s] if p.get("on", True)]) for s in segs}
        for i in idx:
            for s in segs:
                self.rows[i]["segs"][s] = {"popup": pdecks[s].next(), **{k: decks[s][k].next() for k in E.KINDS}}
        self.refresh_table()
        self.on_select()

    # ---- tab 2: dòng chọn
    def _tab_row(self):
        f = self.tabs["row"]
        ttk.Label(f, text="Chọn 1 video ở bảng trái, rồi sửa tay nội dung của từng thời điểm (Đầu / Giữa / Cuối).",
                  foreground="#555", wraplength=560).pack(anchor="w", padx=10, pady=8)
        self.rv = {"popup": tk.StringVar(), "date": tk.StringVar(), "source": tk.StringVar()}
        form = ttk.Frame(f)
        form.pack(fill="x", padx=10)
        ttk.Label(form, text="Popup").grid(row=0, column=0, sticky="w", pady=3)
        self.cb_rpopup = ttk.Combobox(form, textvariable=self.rv["popup"], state="readonly", width=40)
        self.cb_rpopup.grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Ngày đăng").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(form, textvariable=self.rv["date"], width=24).grid(row=1, column=1, sticky="w")
        ttk.Label(form, text="Nguồn").grid(row=2, column=0, sticky="w", pady=3)
        ttk.Entry(form, textvariable=self.rv["source"], width=40).grid(row=2, column=1, sticky="w")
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
        ttk.Button(f, text="🎲 Bốc lại ngẫu nhiên (video này, thời điểm đang xem)", command=self.reroll).pack(anchor="w", padx=10, pady=12)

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
                t.delete("1.0", "end")
                t.insert("1.0", sg[k])
                t.edit_modified(False)
        self._loading = False
        self.update_counters()
        if self.cur_pop is not None and getattr(self, "ed_canvas", None) and self.cur_pop < len(self.pops):
            self.ed_redraw()
        self.schedule_preview()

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
                    colr = "black" if ok else "#c00000"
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

    # ---- tab 3: popup
    def _tab_popup(self):
        _sc = VScroll(self.tabs["popup"])
        _sc.pack(fill="both", expand=True)
        f = _sc.inner
        self.lbl_pop_seg = ttk.Label(f, text="", font=("Segoe UI", 11, "bold"), foreground="#0a5")
        self.lbl_pop_seg.pack(anchor="w", padx=10, pady=(6, 0))
        ttk.Label(f, text="Chuẩn popup: PNG nền trong, RỘNG 1080px, cao ≤ 900px (nên ~700-800px). Vẽ logo, màu, hoa văn ngay trong file.",
                  foreground="#555", wraplength=560).pack(anchor="w", padx=10, pady=(8, 2))
        bar = ttk.Frame(f)
        bar.pack(fill="x", padx=8, pady=4)
        for text, cmd in (("+ Thêm popup (PNG)…", self.add_popup), ("Xoá popup", self.del_popup),
                          ("Lưu file chuẩn để thiết kế…", self.save_guide)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=2)
        self.pop_list = tk.Listbox(f, height=4, exportselection=False)
        self.pop_list.pack(fill="x", padx=10)
        self.pop_list.bind("<<ListboxSelect>>", lambda e: self.select_popup())
        self.pop_on = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Dùng popup này khi bốc ngẫu nhiên", variable=self.pop_on, command=self._pop_on_changed).pack(anchor="w", padx=10)
        zb = ttk.Frame(f)
        zb.pack(fill="x", padx=10, pady=(6, 0))
        ttk.Label(zb, text="Bật/chọn khung chữ:").pack(side="left")
        self.ed_zone = tk.StringVar(value="title")
        for k in E.KINDS:
            ttk.Radiobutton(zb, text=E.KIND_NAMES[k], value=k, variable=self.ed_zone, command=self.on_zone_radio).pack(side="left", padx=4)
        self.ed_canvas = tk.Canvas(f, width=EDITOR_W, height=260, bg="#6f7f8f", highlightthickness=0)
        self.ed_canvas.pack(padx=10, pady=4)
        self.ed_canvas.bind("<Motion>", self._ed_motion)
        self.ed_canvas.bind("<ButtonPress-1>", self._ed_press)
        self.ed_canvas.bind("<B1-Motion>", self._ed_drag)
        self.ed_canvas.bind("<ButtonRelease-1>", self._ed_release)
        ttk.Label(f, text="Khung này LÀ KHUNG VIDEO. Bấm vào popup (viền xanh), khung chữ hoặc logo để chọn · kéo bên trong để DỜI · "
                          "kéo góc/cạnh để ĐỔI CỠ. Ảnh xem trước bên phải cập nhật trực tiếp.",
                  foreground="#0a5", wraplength=560).pack(anchor="w", padx=10)
        self.logo_frame = ttk.Frame(f)
        self.logo_frame.pack(fill="x", padx=10, pady=(6, 0))
        self.zone_frame = ttk.Frame(f)
        self.zone_frame.pack(fill="both", expand=True, padx=10)
        self.sel = ("zone", "title")
        self._logo_ph = {}
        self._drag = None
        self.ed_photo = None
        self.ed_scale = 1.0

    def refresh_popup_list(self):
        self.lbl_pop_seg.configure(text=f"Kho popup cho: {E.SEG_NAMES[self.cur_seg.get()].upper()}")
        self.pop_list.delete(0, "end")
        for i, p in enumerate(self.pops):
            self.pop_list.insert("end", f"{i + 1}. {os.path.basename(p['file'])}" + ("" if p.get("on", True) else "  (tắt)"))
        if self.pops:
            i = self.cur_pop if self.cur_pop is not None and self.cur_pop < len(self.pops) else 0
            self.pop_list.selection_set(i)
            self.select_popup()
        else:
            self.cur_pop = None
            self.ed_canvas.delete("all")
            for w in self.zone_frame.winfo_children():
                w.destroy()

    def add_popup(self):
        for p in filedialog.askopenfilenames(title="Chọn file popup (PNG)", filetypes=[("PNG", "*.png")]):
            with Image.open(p) as im:
                w, h = im.size
            if w != E.STD_POPUP_W:
                messagebox.showwarning("Khác kích thước chuẩn", f"{os.path.basename(p)} rộng {w}px (chuẩn {E.STD_POPUP_W}px).\n"
                                       "Vẫn dùng được nhưng nên thiết kế đúng 1080px để chữ/khung chính xác.")
            self.pops.append(E.new_popup_cfg(p))
        self.cur_pop = len(self.pops) - 1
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
        p = self.pops[self.cur_pop]["file"]
        if p not in self.imgcache:
            self.imgcache[p] = Image.open(p).convert("RGBA") if os.path.isfile(p) else None
        return self.imgcache[p]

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
        return self.get_frame(r["video"], E.frame_time(self.cfg, self.cur_seg.get(), m[2]))

    def ed_geo(self):
        """Hình học của khung chỉnh: sc = px canvas / px video; pr = vị trí popup trên video; k = popup → video."""
        base = self.ed_base_frame()
        vw, vh = base.size if base else (720, 1280)
        im = self.ed_image()
        pr = E.popup_rect(self.pops[self.cur_pop], vw, vh, self.cfg)
        return {"base": base, "vw": vw, "vh": vh, "sc": EDITOR_W / vw, "pr": pr, "k": pr[2] / im.width}

    def ed_redraw(self):
        c = self.ed_canvas
        c.delete("all")
        if self.cur_pop is None:
            return
        im = self.ed_image()
        if im is None:
            c.create_text(20, 20, anchor="nw", fill="white", text="Không thấy file popup (đã bị di chuyển?)")
            return
        g = self.ed_geo()
        self.geo = g
        h = int(g["vh"] * g["sc"])
        c.configure(height=h)
        if g["base"] is not None:
            bg = g["base"].convert("RGB").resize((EDITOR_W, h), Image.BILINEAR)
        else:
            bg = Image.new("RGB", (EDITOR_W, h), (70, 80, 90))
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
        if path not in self.imgcache:
            self.imgcache[path] = Image.open(path).convert("RGBA") if os.path.isfile(path) else None
        return self.imgcache[path]

    def _photo_of(self, path, wpx, opacity=100):
        def make():
            src = self._img(path)
            if src is None:
                return None
            im = src.resize((max(1, wpx), max(1, round(src.height * wpx / src.width))), Image.BILINEAR)
            if opacity < 100:
                im.putalpha(im.getchannel("A").point(lambda v: int(v * opacity / 100)))
            return ImageTk.PhotoImage(im)
        return self._cached_photo((path, wpx, opacity), make)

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
        c.create_text(6, 4, anchor="nw", fill="#ffffff", font=("Segoe UI", 9, "bold"), tags="ov",
                      text=("Đang chọn: " + (name.get(self.sel[0]) or E.KIND_NAMES.get(self.sel[1], ""))))

    def _handles(self, x, y, w, h, col, corners_only=False):
        pts = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        if not corners_only:
            pts += [(x + w / 2, y), (x + w / 2, y + h), (x, y + h / 2), (x + w, y + h / 2)]
        for px, py in pts:
            self.ed_canvas.create_rectangle(px - 4, py - 4, px + 4, py + 4, fill=col, outline="black", tags="ov")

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
            if hd and not (handles_only and False):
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
        with Image.open(p) as im:
            w, h = im.size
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
        bar = ttk.Frame(fr)
        bar.grid(row=0, column=0, columnspan=8, sticky="w")
        ttk.Label(bar, text="Logo:", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(bar, text="+ Hiện cùng popup…", command=self.add_logo_to_popup).pack(side="left", padx=(6, 2))
        ttk.Button(bar, text="+ Hiện suốt video…", command=self.add_video_logo).pack(side="left", padx=2)
        ttk.Button(bar, text="Xoá logo đang chọn", command=self.del_logo_from_popup).pack(side="left", padx=2)
        if self.cur_pop is not None and self.sel[0] == "glogo" and self.cfg["logo_file"]:
            ttk.Label(fr, text=f"Đang chọn logo hiện suốt video: {os.path.basename(self.cfg['logo_file'])} (độ đậm chỉnh ở tab 4)",
                      foreground="#777", wraplength=540).grid(row=1, column=0, columnspan=8, sticky="w")
            return
        if self.cur_pop is None or self.sel[0] != "logo":
            ttk.Label(fr, text="Cả hai loại logo đều kéo thả được tới BẤT KỲ ĐÂU trên video. Viền cam = hiện cùng popup, viền đỏ = hiện suốt video.",
                      foreground="#777", wraplength=540).grid(row=1, column=0, columnspan=8, sticky="w")
            return
        logos = self.pops[self.cur_pop].get("logos", [])
        if self.sel[1] >= len(logos):
            return
        lg = logos[self.sel[1]]
        for i, (lab, key) in enumerate((("X", "x"), ("Y", "y"), ("Rộng", "w"), ("Đậm %", "opacity"))):
            ttk.Label(fr, text=lab).grid(row=1, column=i * 2, sticky="w", padx=(0, 4), pady=2)
            v = tk.StringVar(value=str(lg.get(key, 100)))
            ttk.Entry(fr, textvariable=v, width=6).grid(row=1, column=i * 2 + 1, padx=(0, 8))
            v.trace_add("write", lambda *a, key=key, v=v, lg=lg: self._lgset(lg, key, v.get()))
        ttk.Label(fr, text=os.path.basename(lg["file"]), foreground="#777").grid(row=2, column=0, columnspan=8, sticky="w")

    def _lgset(self, lg, key, text):
        try:
            lg[key] = max(1, int(float(text))) if key == "w" else int(float(text))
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
            ttk.Entry(fr, textvariable=v, width=width).grid(row=r, column=c * 2 + 1, sticky="w", padx=(0, 10))
            v.trace_add("write", lambda *a: self._zset(key, v.get(), sub))
            self.zv[(key, sub)] = v

        en = tk.BooleanVar(value=z["enabled"])
        ttk.Checkbutton(fr, text=f"Bật khung «{E.KIND_NAMES[self.ed_zone.get()]}»", variable=en,
                        command=lambda: (z.__setitem__("enabled", en.get()), self.ed_redraw(), self.after_zone_change())
                        ).grid(row=0, column=0, columnspan=4, sticky="w")
        for i, (lab, sub) in enumerate((("X", 0), ("Y", 1), ("Rộng", 2), ("Cao", 3))):
            ent(lab, "box", 1 + i // 2, i % 2, 6, sub)
        ent("Cỡ chữ lớn nhất", "max_size", 3, 0)
        ent("Cỡ chữ nhỏ nhất", "min_size", 3, 1)
        ent("Giãn dòng", "line_height", 4, 0)
        ent("Viền chữ (px)", "stroke", 4, 1)
        ttk.Label(fr, text="Font").grid(row=5, column=0, sticky="w")
        fonts = sorted({f for f in os.listdir(E.FONT_DIR) if f.lower().endswith((".ttf", ".otf"))} |
                       ({"bahnschrift.ttf", "arialbd.ttf", "arial.ttf", "tahomabd.ttf", "segoeuib.ttf", "impact.ttf", "calibrib.ttf"} if E.IS_WIN else
                        {"Arial Bold.ttf", "Arial.ttf", "Impact.ttf", "Tahoma Bold.ttf", "Verdana Bold.ttf"}))
        fv = tk.StringVar(value=z["font"])
        ttk.Combobox(fr, textvariable=fv, values=fonts, width=22).grid(row=5, column=1, columnspan=2, sticky="w")
        fv.trace_add("write", lambda *a: (z.__setitem__("font", fv.get()), self.after_zone_change()))
        ttk.Button(fr, text="Chọn file font…", command=self.add_font).grid(row=5, column=3, sticky="w")
        ent("Kiểu font*", "variation", 6, 0, 18)
        up = tk.BooleanVar(value=z["uppercase"])
        ttk.Checkbutton(fr, text="IN HOA", variable=up, command=lambda: (z.__setitem__("uppercase", up.get()), self.after_zone_change())).grid(row=6, column=2, sticky="w")
        cb = tk.Label(fr, text="Màu chữ", width=9, relief="solid", bd=1, cursor="hand2",
                      bg=hexcol(z["color"]), fg="white" if sum(z["color"]) < 380 else "black")

        def pick():
            c = colorchooser.askcolor(color=hexcol(z["color"]), parent=self)
            if c and c[0]:
                z["color"] = [int(v) for v in c[0]]
                cb.configure(bg=hexcol(z["color"]), fg="white" if sum(z["color"]) < 380 else "black")
                self.after_zone_change()
        cb.bind("<Button-1>", lambda e: pick())
        cb.grid(row=6, column=3, sticky="w")
        ttk.Label(fr, text="*Kiểu font chỉ dùng cho font biến thiên như Bahnschrift (vd: Bold Condensed). Font khác để trống.",
                  foreground="#777", wraplength=540).grid(row=7, column=0, columnspan=4, sticky="w", pady=2)
        self.lbl_cap = ttk.Label(fr, text="", foreground="#0a5", font=("Segoe UI", 10, "bold"), wraplength=540)
        self.lbl_cap.grid(row=8, column=0, columnspan=4, sticky="w", pady=6)
        self.update_capacity()

    def _zset(self, key, text, sub):
        z = self.zone()
        try:
            if key == "box":
                z["box"][sub] = int(float(text))
            elif key == "line_height":
                z[key] = float(text)
            elif key in ("max_size", "min_size", "stroke"):
                z[key] = int(float(text))
            else:
                z[key] = text
        except ValueError:
            return
        self.ed_redraw()
        self.after_zone_change()

    def after_zone_change(self):
        self.update_capacity()
        self.schedule_preview()
        self.after(50, self.refresh_table_flags)

    def update_capacity(self):
        if self.cur_pop is None or not hasattr(self, "lbl_cap"):
            return
        try:
            z = self.zone()
            a, b = E.max_chars(z, z["max_size"]), E.max_chars(z, z["min_size"])
            self.lbl_cap.configure(text=f"Khung {z['box'][2]}x{z['box'][3]}px:  chữ to nhất (cỡ {z['max_size']}) ≈ {a} ký tự  ·  "
                                        f"chữ nhỏ nhất (cỡ {z['min_size']}) ≈ {b} ký tự = SỐ KÝ TỰ TỐI ĐA")
        except Exception:
            pass

    def add_font(self):
        p = filedialog.askopenfilename(title="Chọn file font", filetypes=[("Font", "*.ttf *.otf")])
        if p and self.cur_pop is not None:
            dst = os.path.join(E.FONT_DIR, os.path.basename(p))
            shutil.copy2(p, dst)
            self.zone()["font"] = os.path.basename(p)
            self.zone()["variation"] = ""
            self.build_zone_panel()
            self.after_zone_change()

    # ---- tab 4: cài đặt
    def _tab_settings(self):
        f = self.tabs["set"]
        sc = VScroll(f)
        sc.pack(fill="both", expand=True)
        g = sc.inner
        self.sv = {k: self.cvar(k) for k in E.DEFAULT_CFG if k not in ("out",)}
        r = [0]

        def row(label, widget_fn):
            ttk.Label(g, text=label).grid(row=r[0], column=0, sticky="w", padx=10, pady=3)
            widget_fn().grid(row=r[0], column=1, sticky="w")
            r[0] += 1

        def head(t):
            ttk.Label(g, text=t, font=("Segoe UI", 10, "bold")).grid(row=r[0], column=0, columnspan=3, sticky="w", padx=10, pady=(12, 2))
            r[0] += 1

        head("Vị trí popup trên video")
        row("Vị trí", lambda: ttk.Combobox(g, textvariable=self.sv["popup_pos"], values=POS_OPTS, state="readonly", width=14))
        row("Cách mép (px, tính trên 1080)", lambda: ttk.Entry(g, textvariable=self.sv["popup_margin"], width=8))
        row("Độ rộng popup (% rộng video)", lambda: ttk.Entry(g, textvariable=self.sv["popup_scale"], width=8))
        head("Thời điểm hiện popup (bật/tắt từng phần ở tab 5 · Xuất)")
        row("   bắt đầu ở giây", lambda: ttk.Entry(g, textvariable=self.sv["seg_start_at"], width=8))
        row("   hiện bao nhiêu giây", lambda: ttk.Entry(g, textvariable=self.sv["seg_start_dur"], width=8))
        row("   hiện bao nhiêu giây", lambda: ttk.Entry(g, textvariable=self.sv["seg_mid_dur"], width=8))
        row("   hiện bao nhiêu giây", lambda: ttk.Entry(g, textvariable=self.sv["seg_end_dur"], width=8))
        row("Thời gian mờ dần (giây)", lambda: ttk.Entry(g, textvariable=self.sv["fade"], width=8))
        head("Logo (hiện suốt video)  —  PNG nền trong, rộng ≥ 500px")
        fr = ttk.Frame(g)
        ttk.Entry(fr, textvariable=self.sv["logo_file"], width=34).pack(side="left")
        ttk.Button(fr, text="Chọn…", command=self.pick_logo).pack(side="left", padx=4)
        ttk.Button(fr, text="Bỏ logo", command=lambda: self.sv["logo_file"].set("")).pack(side="left")
        row("File logo", lambda: fr)
        row("Góc", lambda: ttk.Combobox(g, textvariable=self.sv["logo_corner"], values=CORNER_OPTS, state="readonly", width=14))
        row("Cỡ logo (% rộng video)", lambda: ttk.Entry(g, textvariable=self.sv["logo_pct"], width=8))
        row("Cách mép (px, tính trên 1080)", lambda: ttk.Entry(g, textvariable=self.sv["logo_margin"], width=8))
        row("Độ đậm (%)", lambda: ttk.Entry(g, textvariable=self.sv["logo_opacity"], width=8))

    def pick_logo(self):
        p = filedialog.askopenfilename(title="Chọn logo (PNG)", filetypes=[("PNG", "*.png")])
        if p:
            with Image.open(p) as im:
                if im.width < 500:
                    messagebox.showwarning("Logo nhỏ", f"Logo rộng {im.width}px (<500px) có thể bị mờ khi đặt lên video.")
            self.sv["logo_file"].set(p)
        return bool(p)

    # ---- tab 5: xuất
    def _tab_run(self):
        f = self.tabs["run"]
        g = ttk.Frame(f)
        g.pack(fill="x", padx=10, pady=10)
        self.out_var = tk.StringVar(value=self.cfg["out"])
        self.out_var.trace_add("write", lambda *a: self.cfg.__setitem__("out", self.out_var.get()))
        ttk.Label(g, text="Thư mục xuất").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Entry(g, textvariable=self.out_var, width=44).grid(row=0, column=1, sticky="w")
        ttk.Button(g, text="Chọn…", command=lambda: self.out_var.set(filedialog.askdirectory() or self.out_var.get())).grid(row=0, column=2, padx=4)
        ttk.Label(g, text="Chèn popup vào:", font=("Segoe UI", 10, "bold")).grid(row=4, column=0, sticky="w", pady=(10, 0))
        for i, (s, txt) in enumerate((("start", "Đầu video"), ("mid", "Giữa video"), ("end", "Cuối video"))):
            v = self.sv[f"seg_{s}_on"]
            ttk.Checkbutton(g, text=txt, variable=v, command=lambda: (self.refresh_table(), self.schedule_preview())).grid(row=5 + i, column=0, columnspan=3, sticky="w")
        ttk.Label(g, text="Số video chạy song song").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(g, textvariable=self.sv["workers"], width=8).grid(row=1, column=1, sticky="w")
        ttk.Checkbutton(g, text="Dùng card đồ hoạ để mã hoá (nhanh hơn)", variable=self.sv["gpu"]).grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Checkbutton(g, text="Bỏ qua video đã xuất", variable=self.sv["skip"]).grid(row=3, column=0, columnspan=3, sticky="w")
        b = ttk.Frame(f)
        b.pack(fill="x", padx=10)
        self.btn_all = ttk.Button(b, text="▶ Chạy TẤT CẢ", command=lambda: self.run(False))
        self.btn_all.pack(side="left", padx=2)
        self.btn_sel = ttk.Button(b, text="▶ Chạy dòng đã chọn", command=lambda: self.run(True))
        self.btn_sel.pack(side="left", padx=2)
        ttk.Button(b, text="■ Dừng", command=lambda: setattr(self, "stop_flag", True)).pack(side="left", padx=2)
        ttk.Button(b, text="Mở thư mục xuất", command=lambda: self.open_folder(self._out())).pack(side="left", padx=2)
        self.prog = ttk.Progressbar(f)
        self.prog.pack(fill="x", padx=10, pady=8)
        self.lbl_prog = ttk.Label(f, text="")
        self.lbl_prog.pack(anchor="w", padx=10)
        self.log = tk.Text(f, height=14, state="disabled", font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=10, pady=6)

    def _out(self):
        o = self.cfg["out"] or DEFAULT_OUT
        os.makedirs(o, exist_ok=True)
        return o

    @staticmethod
    def open_folder(path):
        if E.IS_WIN:
            os.startfile(path)
        else:
            subprocess.Popen(["open" if E.IS_MAC else "xdg-open", path])

    def log_line(self, s):
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    # ------------------------------------------------------------ bảng video
    def new_row(self, path):
        empty = {"popup": "", "title": "", "desc": "", "date": "", "source": ""}
        return {"video": path, "status": "", "segs": {s: dict(empty) for s in E.SEGS}}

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
        return [os.path.basename(r["video"]), os.path.basename(st["popup"]) if st["popup"] else "",
                st["title"].replace("\n", " "), st["desc"].replace("\n", " "),
                "✓" if self.cfg["seg_mid_on"] else "", "✓" if self.cfg["seg_end_on"] else "", r.get("status", "")]

    def refresh_table(self, keep_sel=True):
        sel = set(self.tree.selection()) if keep_sel else set()
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(self.rows):
            self.tree.insert("", "end", iid=str(i), values=self.row_values(r), tags=("bad",) if self.row_bad(r) else ())
        for s in sel:
            if self.tree.exists(s):
                self.tree.selection_add(s)
        self.lbl_count.configure(text=f"{len(self.rows)} video")

    def refresh_table_flags(self):
        for i, r in enumerate(self.rows):
            if self.tree.exists(str(i)):
                self.tree.item(str(i), tags=("bad",) if self.row_bad(r) else ())

    def update_row_view(self, i):
        r = self.rows[i]
        self.tree.item(str(i), values=self.row_values(r), tags=("bad",) if self.row_bad(r) else ())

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

    # ------------------------------------------------------------ xem trước
    def schedule_preview(self, delay=350):
        if self.preview_job:
            self.after_cancel(self.preview_job)
        self.preview_job = self.after(delay, self.render_preview)

    def video_meta(self, v):
        if v not in self.meta:
            try:
                self.meta[v] = E.probe(v)
            except Exception:
                self.meta[v] = None
        return self.meta[v]

    def get_frame(self, v, t):
        key = (v, t)
        if key not in self.frames:
            if len(self.frames) > 30:
                self.frames.clear()
            try:
                self.frames[key] = E.frame_at(v, t)
            except Exception:
                self.frames[key] = None
        return self.frames[key]

    def render_preview(self):
        self.preview_job = None
        idx = self.sel_idx()
        seg = self.cur_seg.get()
        base, texts, pcfg = None, {}, None
        if idx:
            r = self.rows[idx[0]]
            sg = r["segs"][seg]
            pcfg = self.pop_by_path(sg["popup"])
            texts = sg
            m = self.video_meta(r["video"])
            if m:
                base = self.get_frame(r["video"], E.frame_time(self.cfg, seg, m[2]))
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
    def run(self, only_selected):
        idx = self.sel_idx() if only_selected else list(range(len(self.rows)))
        if not idx:
            return messagebox.showinfo("Trống", "Chưa có video để chạy.")
        segs = [s for s in E.SEGS if self.cfg[f"seg_{s}_on"]]
        if not segs and not self.cfg["logo_file"]:
            return messagebox.showinfo("Chưa bật gì", "Tab 4: hãy bật ít nhất 1 thời điểm hiện popup hoặc chọn logo.")
        bad = sum(self.row_bad(self.rows[i]) for i in idx)
        if bad and not messagebox.askyesno("Chữ quá dài", f"{bad} video có chữ dài hơn khung (dòng đỏ), chữ sẽ tràn khung.\nVẫn chạy?"):
            return
        self._save_state()
        cfg = copy.deepcopy(self.cfg)
        popups = copy.deepcopy(self.popups)
        pmap = {s: {p["file"]: p for p in popups[s]} for s in E.SEGS}
        rows = copy.deepcopy(self.rows)
        names = [os.path.splitext(os.path.basename(r["video"]))[0] for r in rows]
        out_dir = self._out()
        tmpdir = tempfile.mkdtemp(prefix="popupvid_")
        workers = max(1, int(cfg["workers"]))
        self.stop_flag = False
        self.btn_all.state(["disabled"])
        self.btn_sel.state(["disabled"])
        self.prog.configure(maximum=len(idx), value=0)
        self.done, self.total = 0, len(idx)
        self.log_line(f"Bắt đầu {len(idx)} video…")

        def work(i):
            r = rows[i]
            if self.stop_flag:
                return "đã dừng"
            v = r["video"]
            if not os.path.isfile(v):
                return "LỖI: không thấy file video"
            name = names[i] + (f"_{i + 1}" if names.count(names[i]) > 1 else "")
            out = os.path.join(out_dir, name + ".mp4")
            if cfg["skip"] and os.path.isfile(out):
                return "bỏ qua (đã có)"
            vw, vh, dur = E.probe(v)
            layers = []
            for s in segs:
                sg = r["segs"][s]
                p = pmap[s].get(sg["popup"])
                if not p or not os.path.isfile(p["file"]):
                    return f"LỖI: chưa có popup ({E.SEG_NAMES[s]}) — bấm Bốc ngẫu nhiên"
                png = os.path.join(tmpdir, f"{i}_{s}.png")
                E.compose_popup(p, sg, vw, vh, cfg).save(png)
                a, b = E.seg_window(cfg, s, dur)
                layers.append((png, a, b))
            lg = E.compose_logo(cfg, vw, vh)
            lgp = None
            if lg:
                lgp = os.path.join(tmpdir, f"{i}_logo.png")
                lg.save(lgp)
            try:
                E.render(v, out, layers, lgp, dur, float(cfg["fade"]), cfg["gpu"])
            finally:
                for pth, _, _ in layers:
                    if os.path.isfile(pth):
                        os.remove(pth)
                if lgp and os.path.isfile(lgp):
                    os.remove(lgp)
            return "OK"

        def runner():
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [(i, ex.submit(work, i)) for i in idx]
                for i, fut in futs:
                    try:
                        st = fut.result()
                    except subprocess.CalledProcessError as e:
                        st = "LỖI ffmpeg: " + (e.stderr or b"").decode(errors="ignore")[-160:]
                        if cfg["gpu"] and "nvenc" in st.lower():
                            st += " (thử bỏ tick dùng card đồ hoạ)"
                    except Exception as e:
                        st = f"LỖI: {e}"
                    self.q.put(("row", i, st))
            shutil.rmtree(tmpdir, ignore_errors=True)
            self.q.put(("end",))
        threading.Thread(target=runner, daemon=True).start()

    def _poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "log":
                    self.log_line(m[1])
                elif m[0] == "row":
                    _, i, st = m
                    if i < len(self.rows):
                        self.rows[i]["status"] = st
                        self.update_row_view(i)
                        self.log_line(f"{os.path.basename(self.rows[i]['video'])}: {st}")
                    self.done += 1
                    self.prog.configure(value=self.done)
                    self.lbl_prog.configure(text=f"{self.done}/{self.total}")
                elif m[0] == "end":
                    self.btn_all.state(["!disabled"])
                    self.btn_sel.state(["!disabled"])
                    self.log_line("XONG.")
                    self._save_state()
        except queue.Empty:
            pass
        self.after(100, self._poll)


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
    except Exception as e:
        msg = "FAIL: %r" % (e,)
    with open(out_mp4 + ".txt", "w", encoding="utf-8") as fh:
        fh.write(msg)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--selftest":
        selftest(sys.argv[2], sys.argv[3])
    else:
        App().mainloop()

