"""Nhiều kịch bản một lúc: đọc từng kịch bản ra giọng, đo số giây thật, rồi chọn video dài khớp để ghép.
Không có video nào vừa thì cắt đoạn từ các video nguồn, ghép thành video dài đúng bằng voice."""
import csv, io, os, re, subprocess, threading, time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from tkinter import ttk, filedialog, messagebox
import engine as E
import voice as V
import mixer as M
import adam as AD
import giao_dien as GD
from giao_dien import px

CACH = ["Chọn video dài khớp, thiếu thì tự ghép đoạn", "Chỉ chọn video dài khớp", "Luôn ghép từ nhiều đoạn"]
LECH = 0.5                                                         # voice lệch khoảng cho phép chừng này giây thì vẫn nhận

# ------------------------------------------------------------------ tách kịch bản
_DAU = re.compile(r"^[\s*#_>\-•]*(?:kịch bản|kich ban|kb|script)\s*(?:số\s*)?\d+\s*(?:\([^)\n]*\))?[\s*_]*(?:[:.)|–—-][\s*_]*(.*)|)$", re.I)
_KE = re.compile(r"^\s*[-=*_–—]{3,}\s*$")                           # dòng gạch ngang ngăn cách
_MOC = re.compile(r"^[\s*_]*[\[(]\s*\d+(?::\d+)?\s*(?:s|giây)?\s*[-–—]\s*\d+(?::\d+)?\s*(?:s|giây)?\s*[\])][\s*_:]*", re.I)  # [0-3s]
_SO = re.compile(r"^\s*(\d{1,3})\s*[.)]\s+(?=\S)")
_HET = ".!?…,;:"


def _noi(lines):
    """Nối các dòng của một kịch bản; dòng chưa có dấu câu thì thêm dấu chấm để giọng đọc biết nghỉ."""
    lines = [t for t in (_MOC.sub("", x).strip() for x in lines) if t]
    out = ""
    for i, t in enumerate(lines):
        moi = i + 1 < len(lines) and t.rstrip("*_\"”)")[-1:] not in _HET and lines[i + 1].lstrip("*_\"“(")[:1].isupper()
        out += t + (". " if moi else " ")
    return out.strip()


def _o_dai(cells):
    return max((c.strip() for c in cells), key=len, default="")


def tach(text):
    """Chữ dán vào -> danh sách kịch bản. Có dòng «Kịch bản 1» thì tách theo đó, không thì theo dòng trống, không có nữa thì mỗi dòng một cái."""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\ufeff", "")
    ngoai, n = re.subn(r'(?:^|(?<=\n)|(?<=\t))"[^"]*\n[^"]*(?:""[^"]*)*"(?=\n|\t|$)', "o", text)       # chép từ Excel: ô nhiều dòng nằm trong ngoặc kép
    ngoai = ngoai.strip("\n").split("\n")                       # bài viết thường cũng có đoạn trong ngoặc kép: khi đó có dòng trống hoặc dòng «Kịch bản 1»
    if n and ("\t" in text or not any(not d.strip() or _DAU.match(d) for d in ngoai)):
        return [k for k in (_noi(_o_dai(r).split("\n")) for r in csv.reader(io.StringIO(text), delimiter="\t")) if k]
    lines = ["" if _KE.match(x) else _o_dai(x.split("\t")) for x in text.split("\n")]
    if any(_DAU.match(x) for x in lines):
        nhom, dau = [], []
        for x in lines:
            m = _DAU.match(x)
            if m:
                nhom.append([])
                dau.append((m.group(1) or "").strip(" *_"))
            elif nhom:
                nhom[-1].append(x)
            elif x:                                                # chữ nằm trước «Kịch bản 1» là lời dẫn, không đọc
                continue
        for g, d in zip(nhom, dau):
            if d and not (any(g) and len(d) < 60 and d[-1] not in ".!?…"):          # «Kịch bản 1: Váy ngủ» rồi mới tới lời đọc: đó là tên
                g.insert(0, d)
    elif "" in "\n".join(lines).strip("\n").split("\n"):
        nhom = [[]]
        for x in lines:
            nhom[-1].append(x) if x else nhom.append([])
    else:
        nhom = [[x] for x in lines]
    nhom = [g for g in nhom if any(g)]
    so = [_SO.match(next(x for x in g if x)) for g in nhom]
    if len(nhom) > 1 and all(m and int(m.group(1)) == i for i, m in enumerate(so, 1)):   # 1. 2. 3. … là số thứ tự, không đọc
        for g in nhom:
            k = next(i for i, x in enumerate(g) if x)
            g[k] = _SO.sub("", g[k])
    return [k for k in map(_noi, nhom) if any(c.isalnum() for c in k)]


def doc_file(path):
    """Lấy kịch bản từ .txt, .csv, .xlsx (cột tên «kịch bản / nội dung / voice», không có thì cột chữ dài nhất)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            rows = [[("" if c is None else str(c)).strip() for c in r] for r in wb.worksheets[0].iter_rows(values_only=True)]
        finally:
            wb.close()
    else:
        raw = open(path, "rb").read()
        for enc in ("utf-8-sig", *(["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else []), "cp1258"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeError:
                continue
        else:
            text = raw.decode("utf-8", "ignore")
        if ext != ".csv":
            return tach(text)
        rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text, newline=""), delimiter=";" if text[:2000].count(";") > text[:2000].count(",") else ",")]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    ten = re.compile(r"kịch bản|kich ban|nội dung|noi dung|voice|script|lời đọc|lời thoại", re.I)
    cot = next((i for i, c in enumerate(rows[0]) if len(c) < 40 and ten.search(c)), None)
    if cot is not None:
        rows = rows[1:]
    else:
        cot = max(range(max(map(len, rows))), key=lambda i: sum(len(r[i]) for r in rows if i < len(r)))
    return [k for k in (_noi(r[cot].split("\n")) for r in rows if cot < len(r)) if any(c.isalnum() for c in k)]


# ------------------------------------------------------------------ chọn video
def chon(can, co, du):
    """can: số giây cần của từng video ra; co: [(đường dẫn, giây)]; du: video được dài hơn tối đa bấy nhiêu giây.
    Trả về chỉ số trong co (None nếu không có). Mỗi video dùng 1 lần; xét từ ngắn tới dài nên ghép được nhiều cặp nhất."""
    con, ra = sorted(range(len(co)), key=lambda i: co[i][1]), [None] * len(can)
    for k in sorted(range(len(can)), key=lambda k: can[k]):
        for i in con:
            if co[i][1] >= can[k] - 0.03:
                if co[i][1] <= can[k] + du + 0.03:
                    ra[k] = i
                    con.remove(i)
                break
    return ra


def check(cfg):
    if not 0 < cfg["kb_min"] <= cfg["kb_max"]:
        raise M.MixError("Khoảng giây của voice không hợp lệ: số «từ» phải lớn hơn 0 và không lớn hơn số «đến».")
    if cfg["kb_lan"] < 1 or cfg["kb_du"] < 0:
        raise M.MixError("Số video cho mỗi kịch bản phải từ 1, số giây dư không được âm.")
    if cfg["kb_cach"] != CACH[1]:
        M.check(dict(cfg, mix_count=1, mix_len=max(cfg["mix_len"], cfg["mix_min"])))


def lam(cfg, kb, paths, da_dung, out_dir, stamp, stop, bao):
    """Đọc, đo, chọn, ghép. bao(i, giây hoặc None, chữ, trạng thái) báo cho từng kịch bản, i = None là báo chung.
    Trả về ([(thứ tự kịch bản, đường dẫn video)], số kịch bản không làm được)."""
    bao(None, None, f"Đang đọc độ dài {len(paths)} video nguồn…", "")

    def do(p):
        try:
            return None if stop() else (p, E.probe(p)[2])
        except Exception:                                          # file hỏng thì bỏ qua
            return None
    with ThreadPoolExecutor(max_workers=6) as ex:
        src = [x for x in ex.map(do, paths) if x]
    if stop():
        raise E.Stopped()
    if not src:
        raise M.MixError("Không đọc được video nguồn nào.")
    giay, hong = {}, set()

    def doc(i):
        if stop():
            raise E.Stopped()
        bao(i, None, "đang đọc…", "")
        return V.synth(V.clean(kb[i], V.co_nhan(cfg)), cfg, stop)[1]
    may = cfg["voice_engine"] in AD.GIONG                          # giọng trên máy đọc lần lượt, giọng qua mạng đọc vài cái cùng lúc
    with ThreadPoolExecutor(max_workers=1 if may else 3) as ex:
        futs = {ex.submit(doc, i): i for i in range(len(kb))}
        for n, fut in enumerate(as_completed(futs), 1):
            i = futs[fut]
            try:
                d = giay[i] = fut.result()
                if not cfg["kb_min"] - LECH <= d <= cfg["kb_max"] + LECH:
                    hong.add(i)
                    bao(i, d, f"BỎ QUA: voice ngoài khoảng {cfg['kb_min']:g}–{cfg['kb_max']:g} giây", "err")
                else:
                    bao(i, d, "đã đọc xong", "")
            except E.Stopped:
                continue
            except Exception as e:
                hong.add(i)
                bao(i, None, f"LỖI: {E.loi_chu(e)}", "err")
            bao(None, n / len(kb) * 0.6, f"Đã đọc {n}/{len(kb)} kịch bản.", "")
    if stop():
        raise E.Stopped()

    at = max(0.0, float(cfg["voice_at"]))
    viec = [(i, at + giay[i] + E.VOICE_DUOI) for i in range(len(kb)) if i not in hong for _ in range(cfg["kb_lan"])]
    co = [x for x in src if os.path.normcase(os.path.abspath(x[0])) not in da_dung]
    khop = chon([c for _, c in viec], co, cfg["kb_du"]) if cfg["kb_cach"] != CACH[2] else [None] * len(viec)
    ra, noi, thieu = {}, {i: [] for i in range(len(kb))}, []
    for k, (i, c) in enumerate(viec):
        if khop[k] is None:
            thieu.append(k)
        else:
            p, d = co[khop[k]]
            ra[k] = p
            noi[i].append(f"{os.path.basename(p)} ({d:.1f}s)")
            bao(i, giay[i], " + ".join(noi[i]), "done")
    if thieu and cfg["kb_cach"] == CACH[1]:
        for k in thieu:
            i, c = viec[k]
            noi[i].append(f"KHÔNG CÓ video dài {c:.1f}–{c + cfg['kb_du']:.1f} giây")
            bao(i, giay[i], " + ".join(noi[i]), "err")
        thieu = []
    if thieu:
        os.makedirs(out_dir, exist_ok=True)
        pieces = M.cut(src, cfg)
        dung_roi = {co[x][0] for x in khop if x is not None}
        used = [int(p in dung_roi or os.path.normcase(os.path.abspath(p)) in da_dung) for p, _, _ in pieces]
        audio = {p: bool(E.audio_kind(p)) if cfg["mix_audio"] else False for p, _ in src}
        ke = {}
        for k in thieu:
            try:
                ke[k] = M.plan(pieces, dict(cfg, mix_len=viec[k][1], mix_count=1), used=used)[0]
            except M.MixError as e:
                noi[viec[k][0]].append(f"LỖI: {E.loi_chu(e)}")
                bao(viec[k][0], giay[viec[k][0]], " + ".join(noi[viec[k][0]]), "err")

        def ghep(k):
            if stop():
                raise E.Stopped()
            out = os.path.join(out_dir, f"kichban_{stamp}_{k + 1:03d}.mp4")
            M.render(ke[k], out, cfg, stop, audio)
            return out
        with ThreadPoolExecutor(max_workers=max(1, int(cfg["workers"]))) as ex:
            futs = {ex.submit(ghep, k): k for k in ke}
            for n, fut in enumerate(as_completed(futs), 1):
                k = futs[fut]
                i, tt = viec[k][0], "done"
                try:
                    ra[k] = fut.result()
                    noi[i].append(f"ghép từ {len(ke[k])} đoạn ({viec[k][1]:.1f}s)")
                except E.Stopped:
                    continue
                except subprocess.CalledProcessError as e:
                    tt = "err"
                    noi[i].append(E.loi_ffmpeg(e.stderr, cfg["gpu"]))
                except Exception as e:
                    noi[i].append(f"LỖI: {E.loi_chu(e)}")
                    tt = "err"
                bao(i, giay[i], " + ".join(noi[i]), tt)
                bao(None, 0.6 + 0.4 * n / len(ke), f"Đã ghép {n}/{len(ke)} video.", "")
    return [(viec[k][0], ra[k]) for k in sorted(ra)], len(set(range(len(kb))) - {viec[k][0] for k in ra})


# ------------------------------------------------------------------ cửa sổ
class CuaSo(tk.Toplevel):
    def __init__(self, app, ui, video_ext):
        super().__init__(app)
        self.app, self.ext, self.kb, self._hen = app, video_ext, [], None
        note, group = ui.note, ui.group
        self.title("Nhiều kịch bản: đọc giọng AI rồi tự chọn video")
        self.transient(app)
        w, h = px(980), min(px(720), int(app.winfo_screenheight() * 0.86))
        self.geometry(f"{w}x{h}+{app.winfo_rootx() + 40}+{app.winfo_rooty() + 10}")
        self.minsize(px(880), min(px(600), h))
        self.protocol("WM_DELETE_WINDOW", self.withdraw)           # đang chạy mà đóng cửa sổ thì vẫn chạy tiếp
        v = self.v = {k: app.cvar(k) for k in E.DEFAULT_CFG if k.startswith("kb_") and k != "kb_text"}
        mv = app.mix_vars()

        duoi = ttk.Frame(self)
        duoi.pack(side="bottom", fill="x", padx=12, pady=(4, 10))
        tren = ttk.Frame(self)
        tren.pack(fill="both", expand=True, padx=12, pady=(10, 0))
        tren.columnconfigure(0, weight=1, uniform="c")
        tren.columnconfigure(1, weight=0, minsize=px(440))
        tren.rowconfigure(0, weight=3)
        tren.rowconfigure(1, weight=2)

        g = group(tren, "1. Dán kịch bản")
        g.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 6))
        note(g, "Mỗi kịch bản cách nhau một dòng trống, hoặc bắt đầu bằng «Kịch bản 1», «Kịch bản 2»…").pack(fill="x", pady=(0, 6))
        b = ttk.Frame(g)
        b.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(b, text="Lấy từ file Excel / TXT…", command=self.lay_file).pack(side="left")
        self.lbl_dem = ttk.Label(b, text="", font=("Segoe UI", 10, "bold"))
        self.lbl_dem.pack(side="left", padx=10)
        k = ttk.Frame(g)
        k.pack(fill="both", expand=True)
        self.t = tk.Text(k, height=6, width=20, wrap="word", font=("Segoe UI", 11), undo=True)
        sb = ttk.Scrollbar(k, orient="vertical", command=self.t.yview)
        self.t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.t.pack(side="left", fill="both", expand=True)
        self.t.insert("1.0", app.cfg["kb_text"])
        self.t.edit_reset()
        self.t.edit_modified(False)
        self.t.bind("<<Modified>>", self._sua)

        g = group(tren, "2. Chọn video thế nào")
        g.grid(row=0, column=1, sticky="nsew", pady=(0, 6))
        g.columnconfigure(1, weight=1)

        def pick(var, tu=None):
            d = filedialog.askdirectory(parent=self)
            if d:
                var.set(d)
                if tu:
                    v["kb_from"].set("folder")
        ttk.Radiobutton(g, text="Thư mục", value="folder", variable=v["kb_from"]).grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(g, textvariable=v["kb_dir"], width=18).grid(row=0, column=1, sticky="we")
        ttk.Button(g, text="Chọn…", command=lambda: pick(v["kb_dir"], 1)).grid(row=0, column=2, padx=(6, 0))
        ttk.Radiobutton(g, text="Video trong bảng (chọn dòng nào thì chỉ lấy dòng đó)", value="table", variable=v["kb_from"]).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(4, 6))
        ttk.Label(g, text="Cách ghép").grid(row=2, column=0, sticky="w")
        ttk.Combobox(g, textvariable=v["kb_cach"], values=CACH, state="readonly", width=38).grid(row=2, column=1, columnspan=2, sticky="we", pady=3)

        def line(r, *parts):
            fr = ttk.Frame(g)
            fr.grid(row=r, column=0, columnspan=3, sticky="w", pady=3)
            for p in parts:
                (ttk.Entry(fr, textvariable=v[p], width=5) if p in v else ttk.Label(fr, text=p)).pack(side="left", padx=(0, 6))
        line(3, "Video dài hơn voice tối đa", "kb_du", "giây, phần dư tự cắt")
        line(4, "Chỉ nhận voice từ", "kb_min", "đến", "kb_max", "giây")
        line(5, "Mỗi kịch bản làm", "kb_lan", "video khác nhau")
        fr = ttk.Frame(g)
        fr.grid(row=8, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.fr_nhac = []                                           # chỉ hiện khi đang bật nhạc nền
        for i, (t, x) in enumerate((("Tốc độ đọc", app.thanh_keo(fr, "voice_rate", -50, 100, 220)), ("Âm lượng nhạc", app.thanh_keo(fr, "nhac_doc", 0, 200, 220)))):
            lb = ttk.Label(fr, text=t)
            lb.grid(row=i, column=0, sticky="w", padx=(0, 10), pady=2)
            x.grid(row=i, column=1, sticky="w")
            self.fr_nhac = [lb, x]
        ttk.Label(g, text="Lưu video ghép").grid(row=6, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(g, textvariable=mv["mix_out"], width=18).grid(row=6, column=1, sticky="we", pady=3)
        ttk.Button(g, text="Chọn…", command=lambda: pick(mv["mix_out"])).grid(row=6, column=2, padx=(6, 0))
        self.lbl_giong = note(g, "")
        self.lbl_giong.grid(row=9, column=0, columnspan=3, sticky="we", pady=(6, 0))

        g = group(tren, "3. Kết quả")
        g.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.tree = ttk.Treeview(g, columns=("so", "giay", "chu", "kq"), show="headings", height=4, selectmode="browse")
        for c, t, r, dan in (("so", "#", 36, False), ("giay", "Voice", 90, False), ("chu", "Kịch bản", 360, True), ("kq", "Video được chọn", 400, True)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=px(r), minwidth=px(30), anchor="w", stretch=dan)
        self.tree.tag_configure("done", foreground=GD.XANH_CHU)
        self.tree.tag_configure("err", foreground=GD.DO)
        sb = ttk.Scrollbar(g, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        b = ttk.Frame(duoi)
        b.pack(fill="x", pady=(4, 0))
        self.btn = ui.Primary(b, "▶ Đọc và ghép video", self.chay)
        self.btn.pack(side="left")
        self.btn_dung = ttk.Button(b, text="■ Dừng", command=app.stop_run)
        self.btn_dung.pack(side="left", padx=6)
        ttk.Checkbutton(b, text="Xong thì bốc popup và xuất luôn", variable=v["kb_xuat"]).pack(side="left", padx=8)
        self.prog = ttk.Progressbar(duoi, maximum=1.0)
        self.prog.pack(fill="x", pady=(8, 4))
        self.lbl = note(duoi, "", GD.CHU)
        self.lbl.pack(fill="x")
        for x in ("voice_engine", "voice_style", "voice_rate", "voice_name", "voice_el_voice", "voice_at", "nhac_on", "nhac_path"):
            app.sv[x].trace_add("write", lambda *a: self._hen_dem())
        for x in ("kb_min", "kb_max"):
            v[x].trace_add("write", lambda *a: self._hen_dem())
        self.dem()
        self.nut()

    # ---- chữ và danh sách
    def _sua(self, _):
        if self.t.edit_modified():
            self.t.edit_modified(False)
            self.app.cfg["kb_text"] = self.t.get("1.0", "end").strip()
            self._hen_dem()

    def _hen_dem(self):
        if self._hen:
            self.after_cancel(self._hen)
        self._hen = self.after(250, self.dem)

    def lay_file(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Kịch bản", "*.xlsx *.csv *.txt")])
        if not p:
            return
        try:
            ds = doc_file(p)
        except Exception as e:
            return messagebox.showerror("Không đọc được file", str(e), parent=self)
        if not ds:
            return messagebox.showinfo("File trống", "Không thấy kịch bản nào trong file này.", parent=self)
        cu = self.t.get("1.0", "end").strip()
        self.t.delete("1.0", "end")
        self.t.insert("1.0", "\n\n".join(tach(cu) + ds))

    def dem(self):
        """Tách lại kịch bản, ước tính số giây. Đang chạy thì để yên bảng kết quả."""
        self._hen = None
        cfg = self.app.cfg
        for x in self.fr_nhac:
            x.grid() if self.app.cfg["nhac_on"] else x.grid_remove()
        self.lbl_giong.configure(text=f"Giọng đọc: {self.ten_giong()}. Nhạc nền: {self.ten_nhac()}. Đổi giọng, nhạc ở tab Voice; độ dài mỗi đoạn, khung hình ở cửa sổ Trộn video.")
        if self.app.running:
            return
        self.kb = tach(self.t.get("1.0", "end"))
        self.tree.delete(*self.tree.get_children())
        ngoai = 0
        for i, k in enumerate(self.kb):
            t = V.clean(k, V.co_nhan(cfg))
            that = V.measured(t, cfg)
            d = that or V.estimate(t, cfg)
            le = 0 if that else d * 0.12                           # số ước tính lệch được chừng này
            xau = d + le < cfg["kb_min"] - LECH or d - le > cfg["kb_max"] + LECH
            ngoai += xau
            self.tree.insert("", "end", iid=str(i), values=(i + 1, f"{d:.1f}s" if that else f"≈ {d:.0f}s", k,
                             ("ngắn quá, cần viết thêm" if d < cfg["kb_min"] else "dài quá, cần rút bớt") if xau else ""), tags=("err",) if xau else ())
        self.lbl_dem.configure(text=f"{len(self.kb)} kịch bản" + (f", {ngoai} cái ngoài khoảng giây" if ngoai else "") if self.kb else "Chưa có kịch bản nào",
                               foreground=GD.DO if ngoai else GD.CHU)

    def ten_giong(self):
        c = self.app.cfg
        if c["voice_engine"] in AD.GIONG:
            return AD.GIONG[c["voice_engine"]]["ten"] + (", kiểu bán hàng" if V.co_nhan(c) else "")
        return "ElevenLabs" if c["voice_engine"] == "eleven" else "Edge TTS " + c["voice_name"]

    def ten_nhac(self):
        n = len(E.nhac_files(self.app.cfg["nhac_path"])) if self.app.cfg["nhac_on"] else 0
        return f"{n} bài" if n else "bật nhưng chưa có bài" if self.app.cfg["nhac_on"] else "tắt"

    def nut(self):
        dang = self.app.running
        self.btn.state(["disabled"] if dang else ["!disabled"])
        self.btn_dung.state(["!disabled"] if dang else ["disabled"])

    # ---- chạy
    def chay(self):
        app = self.app
        if app.running:
            return
        self.dem()
        cfg = {k: v for k, v in app.cfg.items()}
        out_dir = cfg["mix_out"].strip()
        try:
            if not self.kb:
                raise M.MixError("Hãy dán ít nhất 1 kịch bản.")
            check(cfg)
            if cfg["kb_from"] == "folder":
                d = cfg["kb_dir"].strip()
                if not os.path.isdir(d):
                    raise M.MixError("Hãy chọn thư mục chứa video.")
                if out_dir and os.path.normcase(os.path.abspath(d)) == os.path.normcase(os.path.abspath(out_dir)):
                    raise M.MixError("Chỗ lưu video ghép phải khác thư mục nguồn, nếu không lần sau app sẽ lấy lại chính video đã ghép.")
                paths = [os.path.join(d, fn) for fn in sorted(os.listdir(d)) if fn.lower().endswith(self.ext)]
            else:
                paths = [app.rows[i]["video"] for i in app.sel_idx() or range(len(app.rows)) if not app.rows[i].get("khop")]
            paths = list(dict.fromkeys(paths))
            if not paths:
                raise M.MixError("Nguồn chưa có video nào.")
            if cfg["kb_cach"] != CACH[1] and not out_dir:
                raise M.MixError("Hãy chọn chỗ lưu video ghép.")
        except (M.MixError, OSError) as e:
            return messagebox.showinfo("Chưa chạy được", str(e), parent=self)
        if not app.el_ok([V.clean(k, V.co_nhan(cfg)) for k in self.kb]) or (cfg["kb_xuat"] and not app.nhac_ok()):
            return
        app._save_state()
        app.stop_flag, app.running = False, True
        app._run_buttons()
        for i in self.tree.get_children():
            self.tree.item(i, tags=(), values=(*self.tree.item(i, "values")[:3], ""))
        self.prog.configure(value=0)
        kb, q, stop = list(self.kb), app.q, lambda: app.stop_flag
        da_dung = {os.path.normcase(os.path.abspath(r["video"])) for r in app.rows if r.get("khop")}
        stamp, t0 = time.strftime("%Y%m%d_%H%M%S"), time.time()

        def runner():
            ra, hong, loi = [], 0, ""
            try:
                ra, hong = lam(cfg, kb, paths, da_dung, out_dir, stamp, stop, lambda *a: q.put(("kb", *a)))
            except E.Stopped:
                pass
            except Exception as e:
                loi = E.loi_chu(e)
            q.put(("kbend", [(kb[i], p) for i, p in ra], hong, loi, time.time() - t0))
        app._runner = threading.Thread(target=runner, daemon=True)
        app._runner.start()

    def tien_do(self, i, giay, chu, tag):
        if i is None:
            if giay is not None:
                self.prog.configure(value=giay)
            return self.lbl.configure(text=chu, foreground=GD.CHU)
        if self.tree.exists(str(i)):
            c = list(self.tree.item(str(i), "values"))
            self.tree.item(str(i), values=(c[0], f"{giay:.1f}s" if giay else c[1], c[2], chu), tags=(tag,) if tag else ())
            self.tree.see(str(i))

    def xong(self, ra, hong, loi, giay):
        app = self.app
        app.running = False
        dau = len(app.rows)
        for chu, p in ra:
            r = app.new_row(p)
            r.update(voice=chu, khop=True)
            app.rows.append(r)
        if ra:
            app.sv["voice_on"].set(True)
        app.refresh_table(False)
        if ra:
            ids = [str(i) for i in range(dau, len(app.rows))]
            app.tree.selection_set(ids)
            app.tree.see(ids[-1])
        s = ("ĐÃ DỪNG. " if app.stop_flag else "") + (f"LỖI: {loi} " if loi else "")
        s += f"Xong {len(ra)} video, đã thêm vào bảng và chọn sẵn. " if ra else "Chưa có video nào. "
        if hong and not app.stop_flag:
            s += f"{hong} kịch bản chưa làm được, xem dòng đỏ ở bảng trên. "
        tu_xuat = ra and app.cfg["kb_xuat"] and not app.stop_flag
        if ra and not tu_xuat:
            s += "Bước tiếp: bốc chữ và popup ở tab Nội dung (nếu cần), rồi bấm «Chạy dòng đã chọn» ở tab Xuất."
        self.prog.configure(value=1.0 if ra and not app.stop_flag else 0)
        self.lbl.configure(text=s, foreground=GD.DO if loi or hong else GD.XANH_CHU)
        app.log_line(f"Kịch bản: {s}")
        app._save_state()
        if tu_xuat:
            app.boc_va_xuat()
