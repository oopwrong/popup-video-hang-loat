"""Hai bước đầu của luồng. Bước 1: tải video từ link TikTok. Bước 2, phần «AI viết»: AI xem hình trong video rồi viết lời đọc, tiêu đề, mô tả,
app đọc thử và bắt viết lại cho vừa độ dài video, vừa khung popup."""
import hashlib, json, os, random, threading, webbrowser
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import ttk, filedialog, messagebox
import engine as E
import voice as V
import tai_video as TV
import viet_ai as AI
import giao_dien as GD
from giao_dien import px

DOC_DAI = 60                                                        # lời đọc dài nhất chừng này giây, dù video dài hơn
DOC_NGAN = 3                                                        # video còn ít hơn chừng này giây thì không đủ chỗ đọc
DAY = 0.76                                                          # lời bán hàng nhiều dấu phẩy, nhiều giá nên đọc chậm hơn V.chars_for tính chừng này (đo ở cả 2 giọng)
CUNG_LUC = 3                                                        # key Gemini miễn phí thì từng video một, vì Google giới hạn số lần gọi mỗi phút
MAX_CHU = {"title": 70, "desc": 160}
CHU = ("title", "desc")
VIET_XONG = "AI viết xong"


def _khoa(p):
    return os.path.normcase(os.path.abspath(p))


def dau_tin(tin):
    """Dấu của thông tin sản phẩm: video viết với cùng thông tin thì cùng dấu, để tiêu đề của chúng không trùng nhau."""
    return hashlib.sha1(json.dumps([tin[k].split() for k in ("sp", "tu", "mau")], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def cho_doc(cfg, goc):
    """(số giây nên đọc, số giây tối đa đọc được) của video gốc dài goc giây, tính theo tốc độ xuất."""
    k, at = E.toc(cfg), max(0.0, float(cfg["voice_at"]))
    return min(DOC_DAI, goc / k - at - E.VOICE_DUOI), goc / min(k, 1.0) - at - 0.1       # nhanh quá không đủ chỗ thì lúc xuất app tự giảm về 1x


def khung_mac_dinh():
    """Chưa có popup nào thì viết cho vừa khung chữ của popup chuẩn."""
    return {"file": "", "zones": {k: E.default_zone(k, E.STD_POPUP_W, 800) for k in E.KINDS}}


def can_viet(cfg, pops, giay):
    """Các ô AI phải viết cho 1 video: {tên ô: (mô tả, số ký tự)}."""
    o = {"voice": ("lời đọc thành tiếng", V.chars_for(giay * DAY, cfg))} if cfg["voice_on"] else {}
    for s, p in pops.items():
        for k, ten in (("title", "tiêu đề"), ("desc", "mô tả")):
            z = p["zones"][k]
            if z["enabled"]:
                n = E.max_chars(z, (z["max_size"] + z["min_size"]) // 2)
                o[f"{s}_{k}"] = (f"{ten} hiện trên hình ở {E.SEG_NAMES[s].lower()}", max(8, min(MAX_CHU[k], int(n * 0.9))))
    return o


def soat(cfg, pops, giay, toi_da, stop, bao):
    """Hàm kiểm tra bài AI viết: chữ có vừa khung popup không, đọc lên có vừa video không."""
    def lam(ra):
        loi = []
        for s, p in pops.items():
            for k in CHU:
                z, o = p["zones"][k], f"{s}_{k}"
                if o in ra and not E.fits(z, ra[o]):
                    loi.append(f"«{o}» dài {len(ra[o])} ký tự, không vừa khung. Rút còn dưới {max(6, int(E.max_chars(z, z['min_size']) * 0.9))} ký tự.")
        if loi or "voice" not in ra:
            return loi
        chu = V.clean(ra["voice"], V.co_nhan(cfg))
        if cfg["voice_engine"] == "eleven":                         # đọc thử là tốn credit, nên chỉ ước tính, chừa thêm cho chắc
            d = V.estimate(chu, cfg) * 1.1
        else:
            bao("đang đọc thử…")
            d = V.synth(chu, cfg, stop)[1]
        if d > toi_da or d < giay * 0.6:
            return [f"«voice» đọc mất {d:.1f} giây, {'quá dài' if d > toi_da else 'quá ngắn'}. Viết lại khoảng {max(20, int(len(chu) * giay * 0.9 / d / 10) * 10)} ký tự."]
        return []
    return lam


class Viet:
    """Một lần AI viết. Cài đặt và nội dung chụp lại lúc bấm nút, nên lúc đang chạy người dùng sửa gì ở app cũng không ảnh hưởng.
    viec: [{"ma", "video", "chu" (chú thích gốc trên TikTok), "pops": {phần: cài đặt popup}}]"""
    def __init__(self, cfg, key, tin, viec, tieu_de, stop, gui):
        self.cfg, self.key, self.tin, self.viec, self.tieu_de, self.stop, self.gui = cfg, key, tin, viec, list(tieu_de), stop, gui
        self.khoa, self.tien, self.chet = threading.Lock(), 0.0, ""
        self.goc_nhin = random.sample(AI.GOC_NHIN, len(AI.GOC_NHIN))

    def mot(self, i):
        """Viết và đọc thử cho 1 video. Trả về {"voice", "segs", "khop"}."""
        v, cfg = self.viec[i], self.cfg
        bao = lambda chu: self.gui("tam", v["ma"], chu)
        if self.stop():
            raise E.Stopped()
        if self.chet:
            raise AI.AIError(self.chet)
        bao("AI đang xem hình…")
        if not os.path.isfile(v["video"]):
            raise AI.AIError("không thấy file video")
        goc = E.probe(v["video"])[2]
        giay, toi_da = cho_doc(cfg, goc)
        if cfg["voice_on"] and giay < DOC_NGAN:
            raise AI.AIError(f"video chỉ dài {goc:.1f} giây, không đủ chỗ đọc")
        with self.khoa:
            da_dung = list(self.tieu_de)
        try:
            ra, tien = AI.viet(self.key, cfg["td_model"], v["video"], goc, dict(self.tin, chu_thich=v["chu"]), can_viet(cfg, v["pops"], giay),
                               soat(cfg, v["pops"], giay, toi_da, self.stop, bao), da_dung, self.goc_nhin[i % len(self.goc_nhin)], self.stop, bao)
        except AI.AIError as e:
            if e.dung:
                self.chet = str(e)
            raise
        with self.khoa:
            self.tien += tien
            self.tieu_de += [t for k, t in ra.items() if k.endswith("_title")][:1]
        d = V.measured(V.clean(ra["voice"], V.co_nhan(cfg)), cfg) or giay if "voice" in ra else 0
        return {"voice": ra.get("voice"), "khop": d >= giay * 0.7 and giay < DOC_DAI,
                "segs": {s: {"popup": p["file"], **{k: ra[f"{s}_{k}"] for k in CHU if f"{s}_{k}" in ra}} for s, p in v["pops"].items()}}

    def chay(self):
        def lam(i):
            try:
                self.gui("viet", i, self.mot(i), "")
            except E.Stopped:
                self.gui("viet", i, None, "")
            except Exception as e:
                self.gui("viet", i, None, E.loi_chu(e))
        free = AI.MODELS[AI.ten_model(self.cfg["td_model"])][0] == "gemini_free"
        with ThreadPoolExecutor(max_workers=1 if free else CUNG_LUC) as ex:
            list(ex.map(lam, range(len(self.viec))))


def tai_het(links, thu_muc, stop, gui):
    """Tải từng link vào thu_muc. Báo từng link qua gui("taixong", i, loại, dữ liệu): "xong", "trung" (cùng video với link khác), "loi", "dung"."""
    khoa, ma_cua = threading.Lock(), {}

    def nhan(i, ma):
        with khoa:
            return ma_cua.setdefault(ma, i) == i

    def lam(i):
        try:
            if stop():
                raise E.Stopped()
            gui("tai", i, "đang tải…")
            v = TV.tai(links[i], thu_muc, stop, lambda ma: nhan(i, ma))
            gui("taixong", i, "xong" if v else "trung", v)
        except E.Stopped:
            gui("taixong", i, "dung", None)
        except Exception as e:
            gui("taixong", i, "loi", E.loi_chu(e))
    with ThreadPoolExecutor(max_workers=CUNG_LUC) as ex:
        list(ex.map(lam, range(len(links))))


def o_chu(app, cha, key, cao, wrap, doi=None):
    """Ô chữ nhiều dòng gắn với một cài đặt, tự lưu. Trả về (khung, ô chữ). doi: gọi mỗi khi chữ đổi."""
    k = ttk.Frame(cha)
    t = tk.Text(k, height=cao, width=20, wrap=wrap, font=("Segoe UI", 10), undo=True)
    sb = ttk.Scrollbar(k, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    t.pack(side="left", fill="both", expand=True)
    t.insert("1.0", app.cfg[key])
    t.edit_reset()
    t.edit_modified(False)

    def sua(_):
        if t.edit_modified():
            t.edit_modified(False)
            app.cfg[key] = t.get("1.0", "end").strip()
            if doi:
                doi()
    t.bind("<<Modified>>", sua)
    return k, t


# ------------------------------------------------------------------ bước 1
class BuocVideo:
    """Ô link là hàng đợi: tải xong video nào thì video đó vào bảng và link của nó rời khỏi ô. Link lỗi ở lại để thử lại hoặc bỏ đi."""
    def __init__(self, app, ui, cha):
        self.app, self.hong, self.links = app, {}, []               # hong: link -> lý do không tải được
        note, group = ui.note, ui.group
        self.fr_cu = ttk.Frame(cha)                                  # chỉ hiện khi bảng đang có video
        ttk.Button(self.fr_cu, text="Dọn bảng, làm lô mới", command=app.lam_lo_moi).pack(side="right")
        self.lbl_cu = note(self.fr_cu, "", GD.CHU, width=1)
        self.lbl_cu.pack(side="left", fill="x", expand=True, padx=(2, 8))

        san = group(cha, "Hoặc lấy video có sẵn trong máy")
        san.pack(side="bottom", fill="x", padx=12, pady=(4, 10))
        k = ttk.Frame(san)
        k.pack(fill="x")
        for t, lenh in (("+ Thêm video…", app.add_files), ("+ Thêm cả thư mục…", app.add_folder), ("🔀 Trộn video…", app.open_mix)):
            ttk.Button(k, text=t, command=lenh).pack(side="left", padx=(0, 6))
        note(san, "Trộn video: cắt nhiều video thành đoạn ngắn rồi ghép ra video mới.").pack(fill="x", pady=(4, 0))

        g = self.g = group(cha, "Dán link TikTok")
        g.pack(fill="both", expand=True, padx=12, pady=(8, 6))
        g.columnconfigure(0, weight=1)
        g.rowconfigure(1, weight=1)
        g.rowconfigure(3, weight=1)
        note(g, "Mỗi dòng một link, dán cả danh sách được. App tải bản không watermark, tải xong thì video vào bảng bên trái.").grid(row=0, column=0, sticky="we", pady=(0, 4))
        k, self.t = o_chu(app, g, "td_links", 4, "none", self.dem)
        k.grid(row=1, column=0, sticky="nsew")
        h = ttk.Frame(g)
        h.grid(row=2, column=0, sticky="we", pady=(6, 4))
        self.lbl_dem = ttk.Label(h, text="", font=("Segoe UI", 10, "bold"))
        self.lbl_dem.pack(side="left")
        self.btn_bo = ttk.Button(h, text="Bỏ link lỗi", command=self.bo_loi)
        self.btn_lai = ttk.Button(h, text="↻ Thử lại link lỗi", command=self.thu_lai)
        k = self.fr_kq = ttk.Frame(g)
        k.grid(row=3, column=0, sticky="nsew", pady=(0, 4))
        self.tree = ttk.Treeview(k, columns=("so", "link", "tt"), show="headings", height=3, selectmode="browse")
        for c, t, r, dan in (("so", "#", 34, False), ("link", "Link / video", 250, True), ("tt", "Trạng thái", 300, True)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=px(r), minwidth=px(30), anchor="w", stretch=dan)
        for t, mau in (("done", GD.XANH_CHU), ("err", GD.DO), ("bo", GD.MO)):
            self.tree.tag_configure(t, foreground=mau)
        sb = ttk.Scrollbar(k, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.ly_do)
        self.lbl_loi = note(g, "", GD.DO)                            # lý do dài quá cột thì đọc đủ ở đây
        self.lbl_loi.grid(row=4, column=0, sticky="we")
        self.lbl_loi.grid_remove()
        k = ttk.Frame(g)
        k.grid(row=5, column=0, sticky="we", pady=(2, 0))
        ttk.Label(k, text="Lưu video gốc ở").pack(side="left", padx=(0, 10))
        ttk.Button(k, text="Chọn…", command=self.chon_cho).pack(side="right", padx=(6, 0))
        ttk.Entry(k, textvariable=app.sv["td_dir"]).pack(side="left", fill="x", expand=True)
        self.bo_link({(r.get("goc") or {}).get("link") for r in app.rows})            # bản cũ để nguyên link đã tải trong ô
        self.dem()

    def chon_cho(self):
        d = filedialog.askdirectory(parent=self.app)
        if d:
            self.app.sv["td_dir"].set(d)

    def thu_muc(self):
        cfg = self.app.cfg
        return cfg["td_dir"].strip() or os.path.join(os.path.dirname(os.path.abspath(cfg["out"].strip() or ".")), "video_goc_tai_ve")

    def bo_link(self, bo):
        """Bỏ khỏi ô những dòng chỉ gồm các link này."""
        cu = self.t.get("1.0", "end").strip("\n").splitlines()
        moi = [d for d in cu if not (lk := TV.tach_link(d)[0]) or any(x not in bo for x in lk)]
        if len(moi) != len(cu):
            self.t.delete("1.0", "end")
            self.t.insert("1.0", "\n".join(moi))
            self.t.edit_reset()
            self.app.cfg["td_links"] = self.t.get("1.0", "end").strip()

    def con(self):
        """Link trong ô chưa thử tải lần nào."""
        return [x for x in TV.tach_link(self.app.cfg["td_links"])[0] if x not in self.hong]

    def loi(self):
        return [x for x in TV.tach_link(self.app.cfg["td_links"])[0] if x in self.hong]

    def ly_do(self, _=None):
        s = self.tree.selection()
        chu = str(self.tree.item(s[0], "values")[2]) if s else ""
        self.lbl_loi.configure(text=chu)
        self.lbl_loi.grid() if chu.startswith("LỖI") else self.lbl_loi.grid_remove()

    def dem(self):
        """Đếm lại link và vẽ lại bảng tiến độ. Đang tải thì để yên bảng."""
        app = self.app
        links, la = TV.tach_link(app.cfg["td_links"])
        loi = [x for x in links if x in self.hong]
        self.lbl_dem.configure(text=(f"{len(links)} link" + (f", {len(loi)} link lỗi" if loi else "") if links else "Chưa có link nào") + (f", {la} dòng không phải link TikTok" if la else ""),
                               foreground=GD.DO if la or loi else GD.CHU)
        for b in (self.btn_bo, self.btn_lai):
            b.pack(side="right", padx=(6, 0)) if loi and not app.running else b.pack_forget()
        if not app.running:
            self.tree.delete(*self.tree.get_children())
            for i, x in enumerate(links):
                self.tree.insert("", "end", iid=str(i), values=(i + 1, x, f"LỖI: {self.hong[x]}" if x in self.hong else "chưa tải"), tags=("err",) if x in self.hong else ())
            self.ly_do()
        co = bool(self.tree.get_children())
        self.fr_kq.grid() if co else self.fr_kq.grid_remove()
        self.g.rowconfigure(3, weight=int(co))                      # không có bảng tiến độ thì nhường hết chỗ cho ô dán link
        app.hen_ve()

    def ve_cu(self):
        """Dòng nhắc bảng đang có video của lần trước."""
        n, xong = len(self.app.rows), sum(map(self.app.da_xuat, self.app.rows))
        self.lbl_cu.configure(text=f"Bảng đang có {n} video" + (f", {xong} video đã xuất." if xong else "."))
        if n and not self.app.running:
            self.fr_cu.pack(side="top", fill="x", padx=12, pady=(8, 0), before=self.g)
        else:
            self.fr_cu.pack_forget()

    def viec_tiep(self, sang):
        """(chữ nút xanh, hàm, câu nhắc, màu) khi đang ở bước 1. sang: (chữ, hàm) để qua bước 2."""
        app, con, loi = self.app, self.con(), self.loi()
        if con:
            return f"Tải {len(con)} video rồi sang Kịch bản  →", self.chay, "Link được gửi lên tikwm.com để lấy bản không watermark.", GD.CHU
        if app.rows:
            return (*sang, *(app.cau.get("video") or ((f"{len(loi)} link chưa tải được, xem dòng đỏ. Bỏ qua thì bấm nút xanh để đi tiếp.", GD.DO) if loi else (f"Có {len(app.rows)} video trong bảng.", GD.CHU))))
        if loi:
            return f"↻ Thử lại {len(loi)} link lỗi", self.thu_lai, "Chưa tải được video nào, xem lý do ở dòng đỏ.", GD.DO
        return sang[0], None, "Dán link TikTok, hoặc thêm video có sẵn trong máy để bắt đầu.", GD.CHU

    def thu_lai(self):
        self.chay(self.loi())

    def bo_loi(self):
        self.bo_link(set(self.loi()))
        self.app.cau.pop("video", None)
        self.dem()

    def chay(self, links=None):
        app = self.app
        links = links or self.con()
        if app.running or not links:
            return
        thu_muc = self.thu_muc()
        try:
            os.makedirs(thu_muc, exist_ok=True)
        except OSError as e:
            return messagebox.showerror("Không dùng được thư mục lưu video gốc", f"{thu_muc}\n\n{e.strerror or e}\nHãy chọn thư mục khác.")
        cu = [r for r in app.rows if app.da_xuat(r)]
        if cu and messagebox.askyesno("Làm lô mới", f"Bảng còn {len(cu)} video đã xuất của lần trước. Bỏ chúng khỏi bảng để làm lô mới cho gọn?\n\n"
                                                    "File trong máy vẫn còn nguyên. Chọn No thì video mới xếp chung với video cũ."):
            app.bo_dong(cu)
        app.sv["td_dir"].set(thu_muc)
        self.links, self.moi, self.kq = links, [], {"xong": 0, "co": 0, "trung": 0, "loi": 0, "dung": 0}
        for x in links:
            self.hong.pop(x, None)
        self.tree.delete(*self.tree.get_children())
        for i, x in enumerate(links):
            self.tree.insert("", "end", iid=str(i), values=(i + 1, x, "đang chờ"))
        app.cau.pop("video", None)
        app.bat_dau("Đang tải…", f"Đang tải {len(links)} video…", len(links))
        self.ly_do()
        self.dem()

        def runner():
            loi = ""
            try:
                tai_het(links, thu_muc, lambda: app.stop_flag, lambda *a: app.q.put(a))
            except Exception as e:
                loi = E.loi_chu(e)
            app.q.put(("taihet", loi))
        app._runner = threading.Thread(target=runner, daemon=True)
        app._runner.start()

    def ghi(self, i, chu, tag="", link=None):
        if self.tree.exists(str(i)):
            c = self.tree.item(str(i), "values")
            self.tree.item(str(i), values=(c[0], link or c[1], chu), tags=(tag,) if tag else ())
            self.tree.see(str(i))

    def mot_xong(self, i, loai, v):
        app, link = self.app, self.links[i]
        if loai == "xong":
            r = next((x for x in app.rows if _khoa(x["video"]) == _khoa(v["file"])), None)
            loai = "co" if r else "xong"
            if r is None:
                r = app.new_row(v["file"])
                app.rows.append(r)
                self.moi.append(r)
            r["goc"] = {"link": link, "dau": (r.get("goc") or {}).get("dau", ""), "chu": v["chu_thich"]}
            app.refresh_table()
        self.kq[loai] += 1
        if loai == "loi":
            self.hong[link] = v
        elif loai != "dung":
            self.bo_link({link})
        self.ghi(i, *{"xong": ("đã tải, đã vào bảng", "done"), "co": ("đã có sẵn trong bảng", "bo"), "trung": ("trùng với một link khác", "bo"),
                      "loi": (f"LỖI: {v}", "err"), "dung": ("đã dừng, chưa tải", "bo")}[loai], os.path.basename(v["file"]) if loai in ("xong", "co") else None)
        n = sum(self.kq.values())
        app.tien_do(n, f"Đang tải video: xong {n}/{len(self.links)}…")
        app._save_state()

    def xong(self, loi):
        app, k = self.app, self.kq
        app.ket_thuc()
        s = ". ".join(x for x in (f"LỖI: {loi}" if loi else "", f"Đã tải {k['xong']} video" if k["xong"] else "", f"{k['co']} video đã có sẵn trong bảng" if k["co"] else "", f"{k['trung']} link trùng" if k["trung"] else "",
                                  f"{k['loi']} link lỗi, xem dòng đỏ" if k["loi"] else "", "Đã dừng giữa chừng" if k["dung"] else "") if x) + "."
        app.log_line(f"Tải từ link TikTok: {s}")
        xau = bool(loi or k["loi"])
        app.cau["video"] = (s, GD.DO if xau else GD.CHU)
        if self.moi:
            app.chon_dong(self.moi[0])
        if not xau and not k["dung"] and app.rows and app.buoc == "video":
            app.sang("content")
        self.dem()


# ------------------------------------------------------------------ bước 2, phần AI viết
class BangAI:
    def __init__(self, app, ui, cha):
        self.app, self.keys, self.t, self.viec, self.dong, self._dang_thu, self._mo_key = app, {loai: AI.doc_key(loai) for loai in AI.KEY}, {}, None, [], False, False
        app.sv["td_model"].set(AI.ten_model(app.cfg["td_model"]))   # tên model lưu từ bản cũ thì đổi sang tên mới
        note, group = ui.note, ui.group
        dam = ("Segoe UI", 10, "bold")
        g = self.g = group(cha, "Nội dung để AI viết")
        self.lbl_cu = note(g, "Đây là nội dung của lô trước. Lô này là sản phẩm khác thì sửa lại trước khi bấm viết.", GD.DO)
        self.lbl_sp = ttk.Label(g, text="Thông tin sản phẩm: tên, giá, ưu đãi, chất liệu, màu, size…", font=dam)
        self.lbl_sp.pack(anchor="w", pady=(0, 2))
        k, self.t["td_sp"] = o_chu(app, g, "td_sp", 4, "word", self.da_sua)
        k.pack(fill="x")
        k = ttk.Frame(g)
        k.pack(fill="x", pady=(6, 2))
        k.columnconfigure((0, 1), weight=1, uniform="k")
        for c, (key, ten) in enumerate((("td_tu", "Keyword cần có"), ("td_mau", "Kịch bản mẫu (không bắt buộc)"))):
            ttk.Label(k, text=ten, font=dam).grid(row=0, column=c, sticky="w", padx=(c * 10, 0), pady=(0, 2))
            f, self.t[key] = o_chu(app, k, key, 2, "word", self.da_sua)
            f.grid(row=1, column=c, sticky="we", padx=(c * 10, 0))
        note(g, "Giá và ưu đãi AI chỉ được dùng đúng những gì ghi ở đây.").pack(fill="x", pady=(0, 4))

        k = ttk.Frame(g)
        k.pack(fill="x")
        k.columnconfigure(1, weight=1)
        ttk.Label(k, text="Model AI").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=2)
        h = ttk.Frame(k)
        h.grid(row=0, column=1, sticky="we")
        self.o_model = ttk.Combobox(h, textvariable=app.sv["td_model"], values=list(AI.MODELS), state="readonly", width=32)
        self.o_model.pack(side="left")
        self.btn_doi = ttk.Button(h, text="Đổi key…", command=self.mo_key)
        self.btn_xoa = ttk.Button(h, text="Xoá key", command=self.xoa_key)
        self.ten_key = ttk.Label(k, text="")
        self.ten_key.grid(row=1, column=0, sticky="w", padx=(0, 12), pady=2)
        h = self.fr_nhap = ttk.Frame(k)
        h.grid(row=1, column=1, sticky="we")
        self.o_key = tk.StringVar()
        self.e_key = ttk.Entry(h, textvariable=self.o_key, show="•", width=12)
        self.btn_key = ttk.Button(h, text="Lưu & kiểm tra", command=self.thu_key)
        ttk.Button(h, text="Lấy key ↗", command=lambda: webbrowser.open(AI.KEY[self.loai()][1])).pack(side="right")
        self.btn_key.pack(side="right", padx=4)
        self.e_key.pack(side="left", fill="x", expand=True)
        self.lbl_key = note(k, "", width=1)
        self.lbl_key.grid(row=2, column=1, sticky="we")
        app.sv["td_model"].trace_add("write", self.doi_model)

    def khung_viet(self, cha):
        """Phần «viết cho video nào», đặt sau phần chọn giọng."""
        self.pham, self.rb = tk.StringVar(value="moi"), {}
        for v in ("moi", "chon"):
            self.rb[v] = ttk.Radiobutton(cha, value=v, variable=self.pham, command=self.app.ve_luong)
            self.rb[v].pack(anchor="w")
        ttk.Checkbutton(cha, text="Chạy một mạch: viết xong thì gắn popup và xuất luôn, không dừng lại cho xem", variable=self.app.sv["td_luon"],
                        command=self.app.ve_luong).pack(anchor="w", pady=(6, 0))
        self.hien_key()

    def da_sua(self):
        self.app.cfg["td_cu"] = False
        self.app.hen_ve()

    def ve(self):
        """Cập nhật số video và lời nhắc theo bảng."""
        app = self.app
        moi, chon = len(self.chua_co()), len(app.sel_idx())
        self.rb["moi"].configure(text=f"Các video chưa có kịch bản ({moi} video)")
        self.rb["chon"].configure(text=f"Viết lại video đang chọn ở bảng ({chon} video)")
        if app.cfg["td_cu"]:
            self.lbl_cu.pack(fill="x", pady=(0, 4), before=self.lbl_sp)
        else:
            self.lbl_cu.pack_forget()
        for x in (self.o_model, self.btn_key, self.btn_doi, self.btn_xoa):
            x.state(["disabled"] if app.running or self._dang_thu else ["!disabled"])

    # ---- key
    def loai(self, model=None):
        """Model (mặc định là model đang chọn) dùng loại key nào."""
        return AI.MODELS[AI.ten_model(model or self.app.sv["td_model"].get())][0]

    def doi_model(self, *_):
        self._mo_key = False
        self.hien_key()

    def mo_key(self):
        self._mo_key = not self._mo_key
        self.hien_key()
        if self._mo_key:
            self.e_key.focus_set()

    def hien_key(self, chu="", mau=GD.MO):
        """Có key rồi thì gọn lại một dòng, chưa có thì hiện ô nhập."""
        loai = self.loai()
        key = self.keys[loai]
        self.ten_key.configure(text="API key " + AI.KEY[loai][0])
        hang = "Claude" if loai == "claude" else "Gemini"
        self.lbl_key.configure(foreground=mau, text=(f"Key …{key[-4:]}  ·  " if key else "") + (chu or (
            f"Đã lưu trên máy này. Khi viết, hình trong video và nội dung ở trên được gửi lên {hang}." if key else AI.KEY[loai][2])))
        nhap = not key or self._mo_key
        for x in (self.ten_key, self.fr_nhap):
            x.grid() if nhap else x.grid_remove()
        self.btn_doi.configure(text="Thôi đổi" if self._mo_key else "Đổi key…")
        for x in (self.btn_doi, self.btn_xoa):
            x.pack(side="left", padx=(6, 0)) if key else x.pack_forget()
        self.app.hen_ve()

    def thu_key(self):
        loai, model = self.loai(), self.app.sv["td_model"].get()
        key = self.o_key.get().strip() or self.keys[loai]
        if not key:
            self.e_key.focus_set()
            return self.hien_key("Hãy dán API key vào ô trên trước.", GD.DO)
        self._dang_thu = True                                       # đang thử thì khoá, kẻo lưu nhầm key sang loại khác
        self.ve()
        self.hien_key("Đang kiểm tra…")

        def go():
            nhac = loi = ""
            try:
                nhac = AI.thu_key(key, model)
            except Exception as e:
                loi = E.loi_chu(e)
            self.app.q.put(("aikey", loai, key, loi, nhac))
        threading.Thread(target=go, daemon=True).start()

    def key_xong(self, loai, key, loi, nhac):
        self._dang_thu = False
        if not loi:
            try:
                AI.luu_key(loai, key)
            except (OSError, ValueError) as e:
                loi = f"không lưu được key ({e})"
        if loi:
            self.ve()
            return self.hien_key(f"Lỗi: {loi}", GD.DO)
        self.keys[loai], self._mo_key = key, False
        self.o_key.set("")
        self.ve()
        self.hien_key(f"Key dùng được, đã lưu trên máy này. {nhac}".strip(), GD.DO if nhac else GD.XANH_CHU)

    def xoa_key(self):
        loai = self.loai()
        if self.keys[loai] and messagebox.askyesno("Xoá key", f"Xoá API key {AI.KEY[loai][0]} khỏi máy này?"):
            AI.quen_key(loai)
            self.keys[loai], self._mo_key = "", False
            self.hien_key("Đã xoá key khỏi máy này. " + AI.KEY[loai][2])

    # ---- chạy
    def chua_co(self):
        return [i for i, r in enumerate(self.app.rows) if not self.app.co_chu(r)]

    def idx(self):
        """Các dòng sẽ viết khi bấm nút xanh."""
        return self.app.sel_idx() if self.pham.get() == "chon" else self.chua_co()

    def thieu(self):
        """(còn thiếu gì, ô cần điền), ("", None) nếu đủ rồi."""
        app = self.app
        if not (app.cfg["td_sp"].strip() or app.cfg["td_tu"].strip()):
            return "Nhập thông tin sản phẩm hoặc keyword để AI biết viết gì.", self.t["td_sp"]
        if not self.keys[self.loai()]:
            return f"Chưa có API key {AI.KEY[self.loai()][0]}. Dán key rồi bấm «Lưu & kiểm tra», hoặc chọn model khác.", self.e_key
        if not app.cfg["voice_on"] and not any(map(app.seg_on, E.SEGS)):
            return "Đang chọn «Không đọc» và cũng không chèn popup ở phần nào, nên AI không có gì để viết.", None
        return "", None

    def viec_tiep(self, sang):
        """(chữ nút xanh, hàm, câu nhắc, màu) khi đang ở bước 2 và chọn AI viết. sang: (chữ, hàm) để qua bước 3."""
        app, idx = self.app, self.idx()
        cau = app.cau.get("content")
        if self.pham.get() == "chon":
            nhan = f"AI viết lại {len(idx)} video đang chọn" if idx else "AI viết lại"
            if not idx:
                return nhan, None, "Bấm chọn video cần viết lại ở bảng bên trái.", GD.CHU
        elif not idx:
            return (*sang, *(cau or (f"Cả {len(app.rows)} video đã có kịch bản. Bấm vào từng video ở bảng để xem và sửa.", GD.XANH_CHU)))
        else:
            nhan = f"AI viết kịch bản cho {len(idx)} video"
        loi = self.thieu()[0]
        if not loi and cau and cau[1] == GD.DO:
            return nhan, self.chay, *cau
        return nhan, self.chay, loi or ("Viết xong app gắn popup và xuất luôn." if app.cfg["td_luon"] else "Viết xong app dừng lại cho bạn xem và sửa, rồi mới sang Popup."), GD.DO if loi else GD.CHU

    def chay(self, idx=None):
        """Viết cho các dòng idx (mặc định theo lựa chọn «Viết cho»)."""
        app = self.app
        if app.running:
            return
        loi, o = self.thieu()
        if loi:                                                     # lý do đã hiện đỏ ở thanh dưới, đưa con trỏ tới đúng ô còn thiếu
            if o:
                app.sc_chu.hien(o)
                o.focus_set()
            return app.bell()
        idx = self.idx() if idx is None else idx
        co = sum(app.co_chu(app.rows[i]) for i in idx)
        if not idx or co and not messagebox.askyesno("AI viết lại", f"{co} video đã có kịch bản. Chữ mới của AI sẽ thay chữ đang có. Tiếp tục?"):
            return
        cfg = json.loads(json.dumps(app.cfg))
        if cfg["td_luon"] and not app.xuat_duoc():                  # chạy một mạch thì chỗ xuất phải sẵn sàng từ đầu
            return
        tin = {"sp": cfg["td_sp"], "tu": cfg["td_tu"], "mau": cfg["td_mau"]}
        self.dau = dau_tin(tin)
        segs = [s for s in E.SEGS if app.seg_on(s)]
        kho = {s: app.deck([p for p in app.popups[s] if p.get("on", True)]) for s in segs}
        self.dong, viec = [app.rows[i] for i in idx], []
        for r in self.dong:
            pops = {s: app.pop_by_path(r["segs"][s]["popup"], s) or kho[s].next() or khung_mac_dinh() for s in segs}
            viec.append({"ma": r["ma"], "video": r["video"], "chu": (r.get("goc") or {}).get("chu", ""), "pops": json.loads(json.dumps(pops))})
        lam = {r["ma"] for r in self.dong}
        cu = [next((r["segs"][s]["title"] for s in E.SEGS if r["segs"][s]["title"]), "") for r in app.rows if r["ma"] not in lam and (r.get("goc") or {}).get("dau") == self.dau]
        self.kq, cfg["td_cu"], app.cfg["td_cu"] = {"ok": 0, "loi": 0, "dung": 0}, False, False
        v = self.viec = Viet(cfg, self.keys[self.loai(cfg["td_model"])], tin, viec, [t for t in cu if t], lambda: app.stop_flag, lambda *a: app.q.put(a))
        app._save_state()
        app.cau.pop("content", None)
        app.bat_dau("AI đang viết…", f"AI đang viết cho {len(viec)} video…", len(viec))
        for r in self.dong:
            app.ghi_tam(r["ma"], "chờ AI viết")

        def runner():
            loi = ""
            try:
                v.chay()
            except Exception as e:
                loi = E.loi_chu(e)
            app.q.put(("viethet", loi))
        app._runner = threading.Thread(target=runner, daemon=True)
        app._runner.start()

    def mot_xong(self, i, du, loi):
        """Một video viết xong: ghi vào bảng và lưu ngay, để có dừng giữa chừng cũng không mất phần đã trả tiền AI."""
        app, r = self.app, self.dong[i]
        self.kq["ok" if du else "loi" if loi else "dung"] += 1
        if du and any(x is r for x in app.rows):
            if du["voice"] is not None:
                r["voice"] = du["voice"]
                r.pop("khop", None)
                if du["khop"]:
                    r["khop"] = True
            for s, sg in du["segs"].items():
                r["segs"][s].update({k: v for k, v in sg.items() if v or k != "popup"})
            r["status"], r["goc"] = "", {"link": "", "chu": "", **(r.get("goc") or {}), "dau": self.dau}
            app._save_state()
        app.ghi_tam(r["ma"], VIET_XONG if du else f"LỖI: {loi}" if loi else "")
        if app.la_dang_chon(r):
            app.on_select()
        n = sum(self.kq.values())
        app.tien_do(n, f"AI đang viết: xong {n}/{len(self.dong)} video…")

    def xong(self, loi):
        app, k = self.app, self.kq
        app.ket_thuc()
        self.pham.set("moi")
        free = self.loai(self.viec.cfg["td_model"]) == "gemini_free"
        s = ". ".join(x for x in (f"LỖI: {loi}" if loi else "", f"AI đã viết {k['ok']} video" if k["ok"] else "", f"{k['loi']} video chưa viết được, xem lý do ở dòng đỏ" if k["loi"] else "", "Đã dừng" if k["dung"] else "",
                                  f"Tiền AI khoảng ${self.viec.tien:.2f}" + (" (key miễn phí thì không mất tiền)" if free else "") if self.viec.tien else "") if x) + "."
        app.log_line(f"AI viết kịch bản: {s}")
        xau, viet_roi = bool(loi or k["loi"]), [r for r in self.dong if app.tam.get(r["ma"]) == VIET_XONG]
        app.cau["content"] = (s + ("" if xau or k["dung"] else " Bấm vào từng video để xem và sửa, ổn rồi thì đi tiếp."), GD.DO if xau else GD.XANH_CHU)
        xem = next((r for r in self.dong if app.tam.get(r["ma"], "").startswith("LỖI")), None) if xau and not viet_roi else viet_roi[0] if viet_roi else None
        if xem:
            app.chon_dong(xem)
        if viet_roi and not loi and not k["dung"] and app.cfg["td_luon"]:
            return app.xuat_mot_mach(viet_roi)
        if viet_roi and app.buoc == "content":
            app.after_idle(lambda: app.sc_chu.hien(app.fr_dong))
        app.ve_luong()
