"""Nhiều kịch bản một lúc: đọc từng kịch bản ra giọng, đo số giây thật, rồi gắn voice vào video dài khớp ngay trong bảng.
Số video trong bảng là chuẩn: kịch bản không có video vừa thì bỏ. Có tích «Ghép thêm video mới» thì mới cắt đoạn ghép thành video mới."""
import csv, heapq, io, os, re, subprocess, threading, time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from tkinter import ttk, filedialog, messagebox
import engine as E
import voice as V
import mixer as M
import adam as AD
import giao_dien as GD
from giao_dien import px

LECH = 0.5                                                         # voice lệch khoảng cho phép chừng này giây thì vẫn nhận
SAI = 0.15                                                         # số giây ước tính từ chữ lệch số thật tối đa chừng này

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
def _gan(khoang, vid):
    """khoang: {k: (từ, đến)} là số giây video mà k nhận; vid: [(giây, chỉ số)] xếp từ ngắn tới dài.
    Video ngắn đi trước, đưa cho k sắp hết hạn nhất: ghép được nhiều cặp nhất. Trả về {k: chỉ số video}."""
    doi, cho, ra, n = sorted((a, b, k) for k, (a, b) in khoang.items()), [], {}, 0
    for d, j in vid:
        while n < len(doi) and doi[n][0] <= d + 0.03:
            heapq.heappush(cho, doi[n][1:])
            n += 1
        while cho and cho[0][0] < d - 0.03:
            heapq.heappop(cho)
        if cho:
            ra[heapq.heappop(cho)[1]] = j
    return ra


def _nhan(thu_tu, vid):
    """thu_tu: [(k, khoảng giây hoặc None)], đứng trước được ưu tiên. Nhận thêm k khi vẫn còn đủ video cho mọi k đã nhận."""
    lay = {}
    for k, r in thu_tu:
        if len(lay) == len(vid):
            break
        if r and k not in lay and len(_gan({**lay, k: r}, vid)) > len(lay):
            lay[k] = r
    return _gan(lay, vid)


def chon(can, co, du):
    """can: số giây cần của từng video ra; co: [(đường dẫn, giây)]; du: video được dài hơn tối đa bấy nhiêu giây.
    Trả về chỉ số trong co (None nếu không có). Mỗi video dùng 1 lần, ghép được nhiều cặp nhất."""
    ra = _nhan([(k, (c, c + du)) for k, c in enumerate(can)], sorted((d, i) for i, (_, d) in enumerate(co)))
    return [ra.get(k) for k in range(len(can))]


def _khoa(p):
    return os.path.normcase(os.path.abspath(p))


def check(cfg):
    if not 0 < cfg["kb_min"] <= cfg["kb_max"]:
        raise M.MixError("Khoảng giây của voice không hợp lệ: số «từ» phải lớn hơn 0 và không lớn hơn số «đến».")
    if cfg["kb_lan"] < 1 or cfg["kb_du"] < 0:
        raise M.MixError("Số video cho mỗi kịch bản phải từ 1, số giây dư không được âm.")
    if cfg["kb_ghep"]:
        M.check(dict(cfg, mix_count=1, mix_len=max(cfg["mix_len"], cfg["mix_min"])))


def lam(cfg, kb, paths, da_dung, out_dir, stamp, stop, bao):
    """Đọc, đo, chọn, ghép. bao(i, giây hoặc None, chữ, trạng thái) báo cho từng kịch bản, i = None là báo chung.
    Trả về ([(thứ tự kịch bản, đường dẫn video)], số kịch bản không làm được, câu báo về nguồn)."""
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
        raise M.MixError("Không đọc được video nào trong bảng.")
    src, ghi = M.loc(src, cfg, stop)
    if stop():
        raise E.Stopped()
    chu = [V.clean(k, V.co_nhan(cfg)) for k in kb]
    uoc = [V.estimate(t, cfg) for t in chu]
    giay, hong, at, vach = {}, set(), max(0.0, float(cfg["voice_at"])), [0.0]
    nhanh = E.toc(cfg)                                             # video xuất ra ngắn / dài theo tốc độ: chọn theo số giây lúc xuất
    co = [(p, d / nhanh) for p, d in src if _khoa(p) not in da_dung]
    vid = sorted((d, j) for j, (_, d) in enumerate(co))
    ngoai = f"BỎ QUA: voice ngoài khoảng {cfg['kb_min']:g}–{cfg['kb_max']:g} giây"
    may = cfg["voice_engine"] in AD.GIONG                          # giọng trên máy đọc lần lượt, giọng qua mạng đọc vài cái cùng lúc

    def doc(i):
        if stop():
            raise E.Stopped()
        bao(i, None, "đang đọc…", "")
        return V.synth(chu[i], cfg, stop)[1]

    def doc_lo(lo):
        """Đọc một lô kịch bản, ghi số giây thật vào giay."""
        truoc = len(giay) + len(hong - set(giay))
        with ThreadPoolExecutor(max_workers=1 if may else 3) as ex:
            futs = {ex.submit(doc, i): i for i in lo}
            for n, fut in enumerate(as_completed(futs), 1):
                i = futs[fut]
                try:
                    d = giay[i] = fut.result()
                    if not cfg["kb_min"] - LECH <= d <= cfg["kb_max"] + LECH:
                        hong.add(i)
                        bao(i, d, ngoai, "err")
                    else:
                        bao(i, d, "đã đọc xong", "")
                except E.Stopped:
                    continue
                except Exception as e:
                    hong.add(i)
                    bao(i, None, f"LỖI: {E.loi_chu(e)}", "err")
                vach[0] = max(vach[0], (truoc + n) / (truoc + len(lo)) * (0.6 if cfg["kb_ghep"] else 0.95))
                bao(None, vach[0], f"Đã đọc {truoc + n}/{truoc + len(lo)} kịch bản cần dùng.", "")
        if stop():
            raise E.Stopped()

    def khoang(i, sai=0.0):
        """Kịch bản i nhận video dài từ bao nhiêu tới bao nhiêu giây. Chưa đọc thì ước tính, cho lệch sai phần."""
        if i in giay:
            a = b = giay[i]
        else:
            ti = sorted(giay[x] / uoc[x] for x in giay if uoc[x])   # đọc được vài cái thì chỉnh ước tính theo giọng thật
            d = uoc[i] * (ti[len(ti) // 2] if len(ti) > 2 else 1)
            a, b = max(d * (1 - sai), cfg["kb_min"] - LECH), min(d * (1 + sai), cfg["kb_max"] + LECH)
        return (at + a + E.VOICE_DUOI, at + b + E.VOICE_DUOI + cfg["kb_du"]) if a <= b else None

    def xep():
        """Chia video cho kịch bản: cái đã đọc trước, rồi cái ước tính là vừa, rồi cái có thể vừa. Trả về {(lượt, kịch bản): chỉ số trong co}."""
        da, chua = [i for i in range(len(kb)) if i in giay and i not in hong], [i for i in range(len(kb)) if i not in giay and i not in hong]
        return _nhan([((lan, i), khoang(i, sai)) for lan in range(cfg["kb_lan"]) for nhom, sai in ((da, 0), (chua, 0), (chua, SAI)) for i in nhom], vid)

    if cfg["kb_ghep"]:
        doc_lo(range(len(kb)))
    else:                                                          # chỉ đọc kịch bản có thể vừa video, đủ video thì thôi
        lo = [i for i in range(len(kb)) if vid and V.measured(chu[i], cfg) is not None]
        while True:
            if lo:
                doc_lo(lo)
            lo = sorted({i for _, i in xep()} - set(giay))
            if not lo:
                break

    khop, noi = xep(), {i: [] for i in range(len(kb))}
    viec = [(i, at + giay[i] + E.VOICE_DUOI, khop.get((lan, i))) for i in range(len(kb)) if i in giay and i not in hong for lan in range(cfg["kb_lan"])]
    ra, thieu, bo = {}, [], 0
    for k, (i, c, j) in enumerate(viec):
        if j is None:
            thieu.append(k)
        else:
            p, d = co[j]
            ra[k] = p
            noi[i].append(f"{os.path.basename(p)} ({d:.1f}s)")
            bao(i, giay[i], " + ".join(noi[i]), "done")
    if not cfg["kb_ghep"]:
        thieu = []
        for i in range(len(kb)):
            if i in hong or noi[i]:
                continue
            r = khoang(i, 0 if i in giay else SAI)
            if r is None:
                hong.add(i)
                bao(i, None, ngoai, "err")
            else:
                bo += 1
                bao(i, giay.get(i), f"bỏ, không còn video dài {r[0]:.0f}–{r[1]:.0f} giây", "bo")
        if not co:
            ghi += "Video nào cũng đã có voice, muốn gắn lại thì bấm «Gỡ voice đã gắn…». "
        elif bo:
            ghi = f"Bỏ {bo} kịch bản vì không còn video vừa độ dài. " + ghi
    if thieu:
        os.makedirs(out_dir, exist_ok=True)
        pieces = M.cut(src, cfg)
        dung_roi = {co[x][0] for x in khop.values()}
        used = [int(p in dung_roi or _khoa(p) in da_dung) for p, _, _ in pieces]
        audio = {p: bool(E.audio_kind(p)) if cfg["mix_audio"] else False for p, _ in src}
        ke = {}
        for k in thieu:
            try:
                ke[k] = M.plan(pieces, dict(cfg, mix_len=viec[k][1] * nhanh, mix_count=1), used=used)[0]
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
                    noi[i].append(f"video mới, ghép {len(ke[k])} đoạn từ {len({p for p, _, _ in ke[k]})} video ({viec[k][1]:.1f}s)")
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
    return [(viec[k][0], ra[k]) for k in sorted(ra)], len(set(range(len(kb))) - {viec[k][0] for k in ra}) - bo, ghi


# ------------------------------------------------------------------ cửa sổ
class CuaSo(tk.Toplevel):
    def __init__(self, app, ui):
        super().__init__(app)
        self.app, self.kb, self._hen, self.file_ra = app, [], None, {}
        note, group = ui.note, ui.group
        self.title("Nhiều kịch bản: đọc giọng AI rồi gắn vào video trong bảng")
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

        g = group(tren, "2. Gắn vào video nào")
        g.grid(row=0, column=1, sticky="nsew", pady=(0, 6))
        g.columnconfigure(1, weight=1)

        def pick(var):
            d = filedialog.askdirectory(parent=self)
            if d:
                var.set(d)
        fr = ttk.Frame(g)
        fr.grid(row=0, column=0, columnspan=3, sticky="we")
        self.lbl_nguon = ttk.Label(fr, font=("Segoe UI", 10, "bold"))
        self.lbl_nguon.pack(side="left")
        ttk.Button(fr, text="+ Thêm thư mục video…", command=app.add_folder).pack(side="right")
        note(g, "Bảng có bao nhiêu video thì xuất bấy nhiêu. Kịch bản không có video vừa độ dài thì bỏ.", width=1).grid(row=1, column=0, columnspan=3, sticky="we", pady=(4, 6))
        ttk.Checkbutton(g, text="Bỏ qua video chỉ có hình đứng yên", variable=mv["mix_yen"]).grid(row=5, column=0, columnspan=3, sticky="w", pady=(2, 0))
        ttk.Checkbutton(g, text="Ghép thêm video mới cho kịch bản còn dư", variable=v["kb_ghep"]).grid(row=6, column=0, columnspan=3, sticky="w", pady=(2, 0))

        def line(r, *parts):
            fr = ttk.Frame(g)
            fr.grid(row=r, column=0, columnspan=3, sticky="w", pady=3)
            for p in parts:
                (ttk.Entry(fr, textvariable=v[p], width=5) if p in v else ttk.Label(fr, text=p)).pack(side="left", padx=(0, 6))
        line(2, "Video dài hơn voice tối đa", "kb_du", "giây, phần dư tự cắt")
        line(3, "Chỉ nhận voice từ", "kb_min", "đến", "kb_max", "giây")
        line(4, "Mỗi kịch bản gắn vào tối đa", "kb_lan", "video")
        fr = ttk.Frame(g)
        fr.grid(row=8, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.fr_nhac = []                                           # chỉ hiện khi đang bật nhạc nền
        for i, (t, x) in enumerate((("Tốc độ đọc", app.thanh_keo(fr, "voice_rate", -50, 100, 220)), ("Âm lượng nhạc", app.thanh_keo(fr, "nhac_doc", 0, 200, 220)))):
            lb = ttk.Label(fr, text=t)
            lb.grid(row=i, column=0, sticky="w", padx=(0, 10), pady=2)
            x.grid(row=i, column=1, sticky="w")
            self.fr_nhac = [lb, x]
        lb, o, nut = ttk.Label(g, text="Lưu video ghép"), ttk.Entry(g, textvariable=mv["mix_out"], width=18), ttk.Button(g, text="Chọn…", command=lambda: pick(mv["mix_out"]))
        lb.grid(row=7, column=0, sticky="w", padx=(0, 8))
        o.grid(row=7, column=1, sticky="we", pady=3)
        nut.grid(row=7, column=2, padx=(6, 0))
        self.fr_ghep = [lb, o, nut]                                 # chỉ hiện khi có ghép thêm video
        self.lbl_giong = note(g, "", width=1)                         # width=1: chữ dài không được đẩy khung rộng ra
        self.lbl_giong.grid(row=9, column=0, columnspan=3, sticky="we", pady=(6, 0))

        g = group(tren, "3. Kết quả (bấm đúp một dòng để xem video)")
        g.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.tree = ttk.Treeview(g, columns=("so", "giay", "chu", "kq"), show="headings", height=4, selectmode="browse")
        for c, t, r, dan in (("so", "#", 36, False), ("giay", "Voice", 90, False), ("chu", "Kịch bản", 360, True), ("kq", "Gắn vào video", 400, True)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=px(r), minwidth=px(30), anchor="w", stretch=dan)
        self.tree.tag_configure("done", foreground=GD.XANH_CHU)
        self.tree.bind("<Double-1>", self.xem)
        self.tree.tag_configure("err", foreground=GD.DO)
        self.tree.tag_configure("bo", foreground=GD.MO)
        sb = ttk.Scrollbar(g, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        b = ttk.Frame(duoi)
        b.pack(fill="x", pady=(4, 0))
        self.btn = ui.Primary(b, "▶ Đọc và gắn vào video", self.chay)
        self.btn.pack(side="left")
        self.btn_dung = ttk.Button(b, text="■ Dừng", command=app.stop_run)
        self.btn_dung.pack(side="left", padx=6)
        ttk.Checkbutton(b, text="Xong thì xuất tất cả video luôn", variable=v["kb_xuat"]).pack(side="left", padx=8)
        self.btn_go = ttk.Button(b, text="Gỡ voice đã gắn…", command=self.go)
        self.btn_go.pack(side="right")
        self.prog = ttk.Progressbar(duoi, maximum=1.0)
        self.prog.pack(fill="x", pady=(8, 4))
        self.lbl = note(duoi, "", GD.CHU)
        self.lbl.pack(fill="x")
        for x in ("voice_engine", "voice_style", "voice_rate", "voice_name", "voice_el_voice", "voice_at", "nhac_on", "nhac_path", "tocdo_on", "tocdo"):
            app.sv[x].trace_add("write", lambda *a: self._hen_dem())
        for x in ("kb_min", "kb_max", "kb_ghep"):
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
        if self._hen:                                               # còn lần đếm đang hẹn thì bỏ, kẻo chạy xong nhanh quá nó xoá mất bảng kết quả
            self.after_cancel(self._hen)
        self._hen = None
        cfg = self.app.cfg
        self.dem_nguon()
        for x in self.fr_nhac:
            x.grid() if cfg["nhac_on"] else x.grid_remove()
        for x in self.fr_ghep:
            x.grid() if cfg["kb_ghep"] else x.grid_remove()
        self.lbl_giong.configure(text=f"Giọng đọc: {self.ten_giong()}. Nhạc nền: {self.ten_nhac()}. " + (f"Tốc độ video {E.toc(cfg):g}x (bước Cài đặt). " if E.toc(cfg) != 1 else "") + "Đổi giọng ở bước Kịch bản, đổi nhạc ở bước Cài đặt" + ("; độ dài mỗi đoạn, khung hình ở cửa sổ Trộn video." if cfg["kb_ghep"] else "."))
        if self.app.running:
            return
        self.kb, self.file_ra = tach(self.t.get("1.0", "end")), {}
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

    def dem_nguon(self):
        co = sum(bool(r["voice"].strip()) for r in self.app.rows)
        self.lbl_nguon.configure(text=f"{len(self.app.rows)} video trong bảng" + (f", {co} đã có voice" if co else "") if self.app.rows else "Bảng chưa có video nào",
                                 foreground=GD.CHU if self.app.rows else GD.DO)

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
        self.btn_go.state(["disabled"] if dang else ["!disabled"])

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
            paths = app.tu_bang("kb")                              # luôn lấy mọi video trong bảng, không theo dòng đang chọn
            if not paths:
                raise M.MixError("Bảng chưa có video nào. Hãy thêm video hoặc thư mục video trước.")
            if cfg["kb_ghep"] and not out_dir:
                raise M.MixError("Hãy chọn chỗ lưu video ghép.")
        except (M.MixError, OSError) as e:
            return messagebox.showinfo("Chưa chạy được", str(e), parent=self)
        if not app.el_ok([V.clean(k, V.co_nhan(cfg)) for k in self.kb]) or (cfg["kb_xuat"] and not app.nhac_ok()):
            return
        cu = [r for r in app.rows if app.la_ghep("kb", r)]
        if cu and not cfg["kb_ghep"] and messagebox.askyesno("Video ghép lần trước", f"Bảng đang có {len(cu)} video do app ghép ra ở lần trước.\n" +
                                                               "Bỏ chúng khỏi bảng để chỉ còn video gốc? Không xoá file nào.", parent=self):
            bo = {id(r) for r in cu}
            app.rows = [r for r in app.rows if id(r) not in bo]
            app.refresh_table(False)
        app._save_state()
        app.bat_dau("Đang đọc kịch bản…", "Đang đọc và gắn kịch bản vào video…", 1)
        for i in self.tree.get_children():
            self.tree.item(i, tags=(), values=(*self.tree.item(i, "values")[:3], ""))
        self.prog.configure(value=0)
        kb, q, stop = list(self.kb), app.q, lambda: app.stop_flag
        da_dung = {_khoa(r["video"]) for r in app.rows if r.get("khop") or r["voice"].strip()}    # video đã có voice thì để yên
        stamp = time.strftime("%Y%m%d_%H%M%S")

        def runner():
            ra, hong, ghi, loi = [], 0, "", ""
            try:
                ra, hong, ghi = lam(cfg, kb, paths, da_dung, out_dir, stamp, stop, lambda *a: q.put(("kb", *a)))
            except E.Stopped:
                pass
            except Exception as e:
                loi = E.loi_chu(e)
            q.put(("kbend", [(i, kb[i], p) for i, p in ra], hong, loi, ghi))
        app._runner = threading.Thread(target=runner, daemon=True)
        app._runner.start()

    def tien_do(self, i, giay, chu, tag):
        if i is None:
            if giay is not None:
                self.prog.configure(value=giay)
                self.app.tien_do(giay, chu)
            return self.lbl.configure(text=chu, foreground=GD.CHU)
        if self.tree.exists(str(i)):
            c = list(self.tree.item(str(i), "values"))
            self.tree.item(str(i), values=(c[0], f"{giay:.1f}s" if giay else c[1], c[2], chu), tags=(tag,) if tag else ())
            self.tree.see(str(i))

    def xem(self, _=None):
        p = self.file_ra.get((self.tree.selection() or ("",))[0])
        if p and os.path.isfile(p):
            self.app.open_folder(p)

    def go(self):
        """Gỡ voice mà cửa sổ này đã gắn, để đọc và gắn lại từ đầu. File đã xuất và file video đều giữ nguyên."""
        app = self.app
        co = [r for r in app.rows if r.get("khop")]
        if app.running or not co:
            return app.running or messagebox.showinfo("Chưa có gì để gỡ", "Chưa có video nào được gắn voice từ cửa sổ này.", parent=self)
        ghep = [r for r in co if app.la_ghep("kb", r)]
        if not messagebox.askyesno("Gỡ voice đã gắn", f"Gỡ voice khỏi {len(co) - len(ghep)} video" + (f", và bỏ {len(ghep)} video app tự ghép ra khỏi bảng" if ghep else "") +
                                   ".\nKhông xoá file video nào, file đã xuất vẫn còn. Tiếp tục?", parent=self):
            return
        bo = {id(r) for r in ghep}
        app.rows = [r for r in app.rows if id(r) not in bo]
        for r in app.rows:
            if r.pop("khop", None):
                r.update(voice="", status="", ma=app.ma_moi())     # mã mới: lần xuất sau ra file khác, không đè video đã xuất với voice cũ
        app.refresh_table(False)
        app._save_state()

    def xong(self, ra, hong, loi, ghi):
        app = self.app
        app.running, app.nut_ban = False, ""
        trong = {}                                                  # video trong bảng chưa có voice: gắn thẳng vào dòng đó
        for j, r in enumerate(app.rows):
            if not r.get("khop") and not r["voice"].strip():
                trong.setdefault(_khoa(r["video"]), []).append(j)
        chon, moi = [], 0
        for i, chu, p in ra:
            self.file_ra.setdefault(str(i), p)
            j = trong.get(_khoa(p))
            if j:
                j = j.pop(0)
            elif not app.la_ghep("kb", {"video": p}):               # dòng này bị xoá lúc đang chạy
                continue
            else:                                                   # video mới ghép
                j, moi = len(app.rows), moi + 1
                app.rows.append(app.new_row(p))
            app.rows[j].update(voice=chu, khop=True, status="")
            chon.append(str(j))
        if chon:
            app.sv["voice_on"].set(True)
        thieu = app.boc_thieu() if chon else []
        app.refresh_table(False)
        if chon:
            app.tree.selection_set(chon)
            app.tree.see(chon[0])
        s = ("ĐÃ DỪNG. " if app.stop_flag else "") + (f"LỖI: {loi} " if loi else "")
        if chon:
            khong = sum(not r["voice"].strip() for r in app.rows)
            s += f"Đã gắn voice vào {len(chon) - moi} video" + (f", ghép thêm {moi} video mới" if moi else "") + f". Bảng có {len(app.rows)} video" + \
                 (f", {khong} video không có voice. " if khong else ", đều có voice. ") + ghi
        else:
            s += "Chưa gắn được voice nào. " + ghi
        if hong and not app.stop_flag:
            s += f"{hong} kịch bản chưa làm được, xem dòng đỏ ở bảng trên. "
        if thieu:
            s += f"Phần {', '.join(thieu)} chưa có popup, thêm ở bước Popup rồi mới xuất được. "
        tu_xuat = chon and not thieu and app.cfg["kb_xuat"] and not app.stop_flag
        if chon and not tu_xuat:
            s += "Đóng cửa sổ này rồi bấm nút xanh ở dưới để đi tiếp. Video có voice hay không đều được xuất."
        self.prog.configure(value=1.0 if chon and not app.stop_flag else 0)
        self.lbl.configure(text=s, foreground=GD.DO if loi or hong or thieu else GD.XANH_CHU)
        app.log_line(f"Kịch bản: {s}")
        app._save_state()
        app._run_buttons()
        if tu_xuat:
            app.nb.select(app.tabs["run"])
            app.run(False, app.phan_loai()[0])
