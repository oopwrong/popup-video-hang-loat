"""Bước Popup: kho popup bằng hình, kéo thả ngay trên khung video, tự căn hay chỉnh riêng cho từng video. Là một phần của App (app.py)."""
import copy, filecmp, hashlib, os, shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageDraw, ImageTk
import engine as E
import can_hinh as C
import cau_hook as H
import voice as V
import phong as P
import giao_dien as GD
from giao_dien import VScroll, nap_chu, note, px
from tien_ich import Deck, file_id, hexcol, image_size, so

COT = 300                                                           # bề rộng cột điều khiển bên phải khung chỉnh popup
POS_OPTS = ["Tự do", "Sát đáy", "Giữa khung", "Sát đỉnh"]
_MAU = {"title": "Tiêu đề chỉ 149k", "desc": "Mô tả ngắn về sản phẩm.", "date": "21/12/2026", "source": "tenkenh"}     # chữ mẫu khi video chưa có chữ
MAU = {"start": _MAU, "mid": dict(_MAU, title="Một điểm đáng mua"), "end": dict(_MAU, title="Chỉ 149k", desc="Bấm giỏ hàng để xem mẫu"), "all": dict(_MAU, title="Giá 149k")}
BANG_MAU = ("#FFFFFF", "#FFF1D6", "#FFDC94", "#F2B8B0", "#C8502B", "#8E2F3C", "#5B3A29", "#2F5D46", "#1F3A5F", "#20262E")
GACH = "#00dcff"                                                    # màu khung popup, vùng an toàn
# mã SHA-1 của 8 popup đi kèm bản cũ (màu gắt, che nhiều hình): dự án nào chỉ dùng mấy cái này thì đổi sang bộ mới
BO_CU = {"155d22dbce5e5469ce168ff8d4c9328793c4705f", "6b254f6327db68d573815440c0f5595e181c11ef", "2477f35ba1b2889e2dfa9145d79eeb86a5a2eeaf", "babb41c57bcc30f252f953ce2f156ec2abb25ebe",
         "b6684026c83544093a11e7d5b20e3615a556abe4", "7dbbdc0c6ebfd4f2d1d9a5e835769bdb8ab69361", "db86b95811fd284bf6f11e51c483818b579a14a8", "198d34e633c65a04727ca266690eb867186946dc"}


def ten_phan(s):
    """Tên ngắn của một phần cho nút bấm: Đầu, Giữa, Cuối, Suốt video."""
    return E.SEG_NAMES[s] if s == "all" else E.SEG_NAMES[s].replace(" video", "")


def ten_pop(p):
    return p.get("ten") or os.path.basename(p["file"])


# ------------------------------------------------------------------ dữ liệu lưu từ trước
def doc_rieng(v):
    """Phần chỉnh riêng của một video đọc từ file lưu, None nếu hỏng."""
    la_so = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if not isinstance(v, dict) or not isinstance(v.get("popup"), str):
        return None
    ra = {"popup": v["popup"]}
    if isinstance(v.get("pos"), list) and len(v["pos"]) == 3 and all(map(la_so, v["pos"])):
        ra["pos"] = v["pos"]
    doi = {k: dict(d) for k, d in v["doi"].items() if k in E.KINDS and isinstance(d, dict)} if isinstance(v.get("doi"), dict) else {}
    if doi:
        ra["doi"] = doi
    if la_so(v.get("cao")):
        ra.update({k: v[k] for k in E.KHO_THE if la_so(v.get(k))})
    return ra if len(ra) > 1 else None


def duong_san(popups, rows):
    """Bộ popup có sẵn nằm trong thư mục app: cài app sang chỗ khác thì đường dẫn trong file lưu phải đổi theo."""
    san, doi = {p["san"]: p["file"] for s in E.SEGS for p in E.bo_san(s)}, {}
    for s in E.SEGS:
        for p in popups[s]:
            moi = san.get(p.get("san"))
            if moi and moi != p["file"]:
                doi[p["file"]] = p["file"] = moi
    for r in rows if doi else ():
        for sg in r["segs"].values():
            sg["popup"] = doi.get(sg["popup"], sg["popup"])
            if sg.get("rieng"):
                sg["rieng"]["popup"] = doi.get(sg["rieng"]["popup"], sg["rieng"]["popup"])


def nang_cap(popups, rows, cfg):
    """Mở dự án lần đầu ở bản có bộ popup sẵn: phần nào chưa có popup thì cho bộ có sẵn vào kho.
    Dự án mới, hoặc chỉ dùng mấy popup màu gắt đi kèm bản cũ, thì dùng luôn bộ mới cho cả Đầu, Giữa, Cuối, Suốt video. Dự án có popup tự làm thì giữ nguyên cách đang dùng.
    Bản cũ giữ trong cfg["popup_cu"] để lấy lại được."""
    if cfg.get("popup_moi"):
        return
    cfg["popup_moi"] = True

    def cu(p):
        try:
            with open(p["file"], "rb") as fh:
                return hashlib.sha1(fh.read()).hexdigest() in BO_CU
        except OSError:
            return False
    san = {s: E.bo_san(s) for s in E.SEGS}
    if not all(san.values()):
        return
    trong = not any(popups.values())
    thay = [s for s in E.SEGS if popups[s] and all(map(cu, popups[s]))]
    if thay:
        cfg["popup_cu"] = {"popups": {s: popups[s] for s in thay}, "cfg": {k: cfg[k] for k in ("popup_pos", "popup_fx", "popup_fy", "popup_scale", "popup_margin", "hook_on", *(f"seg_{s}_on" for s in E.SEGS))},
                           "rows": {r["ma"]: {s: r["segs"][s]["popup"] for s in thay} for r in rows}}
    for s in E.SEGS:
        if s in thay or not popups[s]:
            popups[s] = san[s]
            for r in rows:
                r["segs"][s]["popup"] = ""
    if trong or thay:
        cfg.update(popup_pos=E.TU_CAN, popup_scale=100, popup_margin=0, hook_on=True, **{f"seg_{s}_on": True for s in E.SEGS})


# ------------------------------------------------------------------ kho popup bằng hình
def hinh_nho(p, w, h):
    """Hình nhỏ của một popup với chữ mẫu trên nền xám, None nếu mất file."""
    try:
        chu = {"title": {"giua": "Vải mềm, mát", "cuoi": "Chỉ 149k", "gia": "Giá 149k"}.get(p.get("vai"), "Tiêu đề 149k"), "desc": "Bấm giỏ hàng" if p.get("vai") == "cuoi" else "Mô tả ngắn"}
        im = E.compose_popup(E.vua_chu(p, chu), chu, 1080, 1920, dict(E.DEFAULT_CFG, popup_pos="Tự do", popup_fx=0.5, popup_fy=0, popup_scale=100))
    except (OSError, ValueError, SyntaxError):
        return None
    o = im.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox()
    if not o:
        return None
    im = im.crop((max(0, o[0] - 16), max(0, o[1] - 16), o[2] + 16, o[3] + 22))
    trai = px(14)                                                   # chừa chỗ cho ô tích ở góc, không để nó đè lên chữ
    k = min((w - trai - px(5)) / im.width, (h - px(6)) / im.height, 0.5 * GD.K if p.get("thuc") else 9)              # thẻ nhỏ thì để nhỏ, đừng kéo to cho mờ
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    nen = Image.linear_gradient("L").resize((w, h))
    nen = Image.merge("RGB", [nen.point(lambda v, a=a, b=b: a + (b - a) * v // 255) for a, b in zip((156, 166, 176), (112, 122, 133))]).convert("RGBA")
    nen.alpha_composite(im, (trai + (w - trai - px(3) - im.width) // 2, (h - im.height) // 2))
    return nen


class KhoHinh(tk.Canvas):
    """Kho popup, 2 cột. Bấm vào hình là chọn popup; bấm ô tích ở góc là cho hay thôi không chia popup đó cho các video."""
    CAO, HO = 62, 8

    def __init__(self, cha, chon, tich):
        super().__init__(cha, highlightthickness=0, bd=0, width=px(200), height=px(self.CAO), cursor="hand2")
        self.chon, self.tich, self.ds, self.nay, self.re = chon, tich, [], None, None
        self.goc, self.anh, self.viec, self.ngang = {}, {}, None, 0
        self.bind("<Configure>", lambda e: e.width != self.ngang and self.ve())
        self.bind("<Button-1>", self._bam)
        self.bind("<Motion>", lambda e: self._qua(self.tai(e.x, e.y)))
        self.bind("<Leave>", lambda e: self._qua(None))

    def dat(self, ds, nay):
        self.ds, self.nay = ds, nay
        self.ve()

    def o(self, i):
        """(x, y, rộng, cao) của hình thứ i."""
        w = (self.ngang - px(self.HO)) // 2
        return i % 2 * (w + px(self.HO)), i // 2 * (px(self.CAO) + px(self.HO)), w, px(self.CAO)

    def tai(self, x, y):
        return next((i for i in range(len(self.ds)) for a, b, w, h in (self.o(i),) if a <= x < a + w and b <= y < b + h), None)

    def _qua(self, i):
        if i != self.re:
            self.re = i
            self.ve()

    def _bam(self, e):
        i = self.tai(e.x, e.y)
        if i is not None:
            x, y, _, _ = self.o(i)
            (self.tich if e.x - x < px(25) and e.y - y < px(25) else self.chon)(i)

    def _hinh(self, i, w, h):
        """Ô hình thứ i đúng trạng thái đang có: đang chọn, đang tắt, đang rê chuột. None nếu hình gốc chưa vẽ xong."""
        p = self.ds[i]
        dau = (*file_id(p["file"]), w, h, repr([p["zones"], p.get("cao"), p.get("rong"), p.get("logos")]))
        if dau not in self.goc:
            return None
        bat, nay, re_ = p.get("on", True), i == self.nay, i == self.re
        kieu = (dau, bat, nay, re_)
        if kieu not in self.anh:
            if len(self.anh) > 200:
                self.anh.clear()
            goc = self.goc[dau]
            im = goc.copy() if goc else Image.new("RGBA", (w, h), (214, 220, 226, 255))
            if not bat:
                im = Image.blend(im, Image.new("RGBA", (w, h), (244, 246, 248, 255)), 0.55)
            m = GD._bo(w, h, px(6), "#ffffff").getchannel("A")
            ra = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ra.paste(im, (0, 0), m)
            if nay or re_:
                ra.alpha_composite(GD._bo(w, h, px(6), (0, 0, 0, 0), GD.XANH if nay else "#6b7884", 3 * GD.K if nay else 1.5 * GD.K))
            n = px(17)
            ra.alpha_composite(GD._dau(bat, False, GD.XANH if bat else "#ffffff", "#ffffff" if bat else "#8b97a3").crop((0, 0, n, n)), (px(4), px(4)))
            self.anh[kieu] = ImageTk.PhotoImage(ra, master=self)
        return self.anh[kieu]

    def ve(self):
        self.ngang = self.winfo_width()
        cao = ((len(self.ds) + 1) // 2) * (px(self.CAO) + px(self.HO))
        if int(self.cget("height")) != max(1, cao):
            self.configure(height=max(1, cao))
        if self.ngang < px(80):
            return
        self.delete("all")
        thieu = False
        for i, p in enumerate(self.ds):
            x, y, w, h = self.o(i)
            im = self._hinh(i, w, h)
            thieu |= im is None
            if im:
                self.create_image(x, y, anchor="nw", image=im)
            else:
                self.create_rectangle(x, y, x + w - 1, y + h - 1, fill="#d6dce2", outline="")
            if im and not self.goc[(*file_id(p["file"]), w, h, repr([p["zones"], p.get("cao"), p.get("rong"), p.get("logos")]))]:
                self.create_text(x + w / 2, y + h / 2, text="Mất file ảnh", fill=GD.DO, font=("Segoe UI", 9))
        if thieu and not self.viec:
            self.viec = self.after(1, self._ve_tiep)

    def _ve_tiep(self):
        """Vẽ mỗi lần một hình để giao diện không khựng khi kho có nhiều popup."""
        self.viec = None
        for i, p in enumerate(self.ds):
            _, _, w, h = self.o(i)
            dau = (*file_id(p["file"]), w, h, repr([p["zones"], p.get("cao"), p.get("rong"), p.get("logos")]))
            if dau not in self.goc:
                if len(self.goc) > 120:
                    self.goc.clear()
                self.goc[dau] = hinh_nho(p, w, h)
                break
        self.ve()


class BuocPopup:
    def _tab_popup(self):
        tab = self.tabs["popup"]
        tren = ttk.Frame(tab)
        tren.pack(side="top", fill="x", padx=10, pady=(8, 0))
        k = ttk.Frame(tren)
        k.pack(fill="x", pady=(0, 2))
        ttk.Label(k, text="Chèn popup vào", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 12))
        for s in E.SEGS:
            ttk.Checkbutton(k, text=ten_phan(s), variable=self.sv[f"seg_{s}_on"], command=self.doi_phan).pack(side="left", padx=(0, 16))
        self.btn_chia = ttk.Button(k, text="🎲 Chia lại popup", command=self.chia_popup)
        self.nut_phan(tren, "Đang chỉnh phần").pack(fill="x")
        self.fr_moi = ttk.Frame(tren)                                   # báo đã thay bộ popup cũ, chỉ hiện ở dự án làm từ bản trước
        for t, lenh in (("Đã hiểu", self.bo_bao), ("Dùng lại popup cũ", self.lay_lai_cu)):
            ttk.Button(self.fr_moi, text=t, command=lenh).pack(side="right", padx=(6, 0))
        note(self.fr_moi, "Bộ popup cũ màu gắt đã được thay bằng bộ mới: màu dịu, gọn, nằm trong vùng an toàn TikTok.", GD.XANH_CHU, width=1).pack(side="left", fill="x", expand=True)
        phai = ttk.Frame(tab, width=px(COT) + px(16))                   # phải: 4 mục điều khiển · trái: khung video tự co vừa màn hình
        phai.pack(side="right", fill="y", pady=(6, 0))
        phai.pack_propagate(False)
        self.muc, h, self.khung_muc = tk.StringVar(value="kho"), ttk.Frame(phai), {}
        h.pack(fill="x", padx=(4, 6), pady=(0, 6))
        for k, t in (("kho", "Popup"), ("chu", "Chữ"), ("vt", "Vị trí"), ("logo", "Logo")):
            ttk.Radiobutton(h, text=t, value=k, variable=self.muc, style="Phan.TRadiobutton", command=self.mo_muc).pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.cuon = VScroll(phai, width=px(COT))
        self.cuon.pack(fill="both", expand=True)
        for k in ("kho", "chu", "vt", "logo"):
            self.khung_muc[k] = ttk.Frame(self.cuon.inner)
        lf = ttk.Frame(tab)
        lf.pack(side="left", fill="both", expand=True)
        self.day_ed = d = ttk.Frame(lf, height=px(60))                   # cao cố định: câu chữ dài ngắn, có nút hay không thì khung video vẫn đứng yên
        d.pack(side="bottom", fill="x", padx=(8, 6), pady=(0, 6))
        d.pack_propagate(False)
        self.fr_cach = ttk.Frame(d)
        self.fr_cach.pack(side="right", anchor="n")
        self.btn_vung = ttk.Button(self.fr_cach, text="Đưa vào vùng an toàn", command=self.dua_vao_vung)
        self.btn_rieng = ttk.Button(self.fr_cach, text="", command=self.doi_rieng)
        self.lbl_cach = note(d, "", GD.CHU, width=1)
        self.lbl_cach.pack(side="left", fill="x", expand=True, anchor="n", padx=(0, 8))
        self.ed_host = ttk.Frame(lf, width=300, height=400)
        self.ed_host.pack(fill="both", expand=True, padx=(8, 4), pady=6)
        self.ed_host.pack_propagate(False)
        self.ed_canvas = tk.Canvas(self.ed_host, width=300, height=400, bg="#6f7f8f", highlightthickness=0)
        self.ed_canvas.place(relx=0.5, rely=0, anchor="n")
        self.ed_canvas.bind("<Motion>", self._ed_motion)
        self.ed_canvas.bind("<ButtonPress-1>", self._ed_press)
        self.ed_canvas.bind("<B1-Motion>", self._ed_drag)
        self.ed_canvas.bind("<ButtonRelease-1>", self._ed_release)
        self._ed_job = self._day_hep = None
        self.ed_host.bind("<Configure>", self._ed_resized)

        self._khung_kho(self.khung_muc["kho"])
        self._khung_vi_tri(self.khung_muc["vt"])
        chu = self.khung_muc["chu"]
        zb = ttk.Frame(chu)
        zb.pack(fill="x")
        self.ed_zone = tk.StringVar(value="title")
        for n, k in enumerate(E.KINDS):
            ttk.Radiobutton(zb, text=E.KIND_NAMES[k], value=k, variable=self.ed_zone, command=self.on_zone_radio).grid(row=n // 2, column=n % 2, sticky="w", padx=(0, 24))
        self.zone_frame = ttk.Frame(chu)
        self.zone_frame.pack(fill="x", pady=(4, 0))
        self.logo_frame = ttk.Frame(self.khung_muc["logo"])
        self.logo_frame.pack(fill="x")
        self.sel, self.zv, self.geo = ("popup", 0), {}, None
        self._logo_ph, self._drag, self.ed_photo, self._ov_photo = {}, None, None, None
        self.mo_muc()

    def mo_muc(self, muc=None):
        """Mở một mục ở cột phải: Popup, Chữ, Vị trí hay Logo."""
        if muc:
            self.muc.set(muc)
        for k, f in self.khung_muc.items():
            f.pack(fill="x", padx=(4, 6)) if k == self.muc.get() else f.pack_forget()
        self.cuon.cv.yview_moveto(0)

    def _khung_kho(self, g):
        self.kho = KhoHinh(g, self.chon_popup, self.tich_popup)
        self.kho.pack(fill="x")
        self.lbl_kho = note(g, "", GD.CHU)
        self.lbl_kho.pack(fill="x", pady=(0, 4))
        b = ttk.Frame(g)
        b.pack(fill="x")
        self.btn_het = ttk.Button(b, text="Dùng popup này cho mọi video", command=self.dung_het)
        ttk.Button(b, text="+ Thêm popup…", command=self.add_popup).grid(row=1, column=0, sticky="w")
        self.btn_xoa_pop = ttk.Button(b, text="Xoá popup này", command=self.del_popup)
        self.btn_xoa_pop.grid(row=1, column=1, sticky="w", padx=(6, 0))
        self.btn_san = ttk.Button(b, text="Thêm lại bộ popup có sẵn", command=self.them_bo_san)
        ttk.Button(b, text="Lưu file mẫu để tự thiết kế…", command=self.save_guide).grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        note(g, "Ô tích xanh ở góc: popup được đem chia cho các video. Popup tự làm là file PNG nền trong, rộng 1080px.").pack(fill="x", pady=(6, 0))

    def _khung_vi_tri(self, g):
        self.v_cach = tk.StringVar()
        ttk.Radiobutton(g, text="Tự căn theo hình từng video", value="tu", variable=self.v_cach, command=self.doi_cach).pack(anchor="w")
        note(g, "App xem hình rồi đặt popup vào chỗ ít che người và sản phẩm nhất, tự đổi màu chữ khi khó đọc.").pack(fill="x", padx=(px(24), 0), pady=(0, 6))
        ttk.Radiobutton(g, text="Giống nhau ở mọi video", value="chung", variable=self.v_cach, command=self.doi_cach).pack(anchor="w")
        self.fr_chung = {}                                              # chỉ hiện khi đặt chung cho mọi video. Nhãn suốt video có chỗ đặt riêng
        for q in ("popup", "all"):
            f = self.fr_chung[q] = ttk.Frame(g)
            for r, (ten, o, duoi) in enumerate((("Vị trí", ttk.Combobox(f, textvariable=self.sv[q + "_pos"], values=POS_OPTS, state="readonly", width=11), ""),
                                                ("Cỡ popup", ttk.Entry(f, textvariable=self.sv[q + "_scale"], width=6), "%"), ("Cách mép", ttk.Entry(f, textvariable=self.sv[q + "_margin"], width=6), "px"))):
                ttk.Label(f, text=ten).grid(row=r, column=0, sticky="w", padx=(px(24), 10), pady=2)
                o.grid(row=r, column=1, sticky="w")
                ttk.Label(f, text=duoi, foreground=GD.MO).grid(row=r, column=2, sticky="w", padx=(6, 0))
        self.sau_chung = ttk.Separator(g)
        self.sau_chung.pack(fill="x", pady=8)
        self.btn_moi = ttk.Button(g, text="Đặt mọi video giống video này", command=self.dat_moi)
        ttk.Checkbutton(g, text="Hiện vùng an toàn TikTok", variable=self.sv["xem_vung"], command=self.ed_redraw).pack(anchor="w")
        note(g, "Phần sáng trong khung nét đứt là chỗ không bị tên kênh, chú thích, nút tim, giỏ hàng của TikTok che.").pack(fill="x", padx=(px(24), 0))
        for k in ("popup_pos", "popup_scale", "popup_margin", "all_pos", "all_scale", "all_margin"):
            self.sv[k].trace_add("write", lambda *a: self._drag or self._pv_state or self.after_idle(self._ed_refresh))

    # ---------------- video nào, popup nào, đang chỉnh cho ai
    def dong(self):
        """Dòng đang chọn trong bảng, None nếu chưa chọn."""
        idx = self.sel_idx()
        return self.rows[idx[0]] if idx and idx[0] < len(self.rows) else None

    @staticmethod
    def rieng_cua(sg):
        """Phần người dùng chỉnh riêng cho video này, None nếu chưa chỉnh hoặc đã đổi sang popup khác."""
        rg = sg.get("rieng")
        return rg if rg and rg["popup"] == sg["popup"] and len(rg) > 1 else None

    def rieng(self):
        r = self.dong()
        return self.rieng_cua(r["segs"][self.cur_seg.get()]) if r else None

    def lay_rieng(self):
        """Chỗ ghi phần chỉnh riêng của video đang chọn."""
        sg = self.dong()["segs"][self.cur_seg.get()]
        if (sg.get("rieng") or {}).get("popup") != sg["popup"]:
            sg["rieng"] = {"popup": sg["popup"]}
        return sg["rieng"]

    def cho_rieng(self):
        """Kéo popup lúc này chỉ dời ở video đang chọn (True) hay dời ở mọi video."""
        return self.dong() is not None and (self.dang_tu_can() or bool((self.rieng() or {}).get("pos")))

    def nhom_cho(self):
        """Tên nhóm cài đặt giữ chỗ đặt của phần đang chỉnh: nhãn suốt video một nhóm, các popup khác chung một nhóm."""
        return "all" if self.cur_seg.get() == "all" else "popup"

    def dang_tu_can(self):
        return self.cfg[self.nhom_cho() + "_pos"] == E.TU_CAN

    def dat_chung(self, fx, fy, co):
        """Đặt phần đang chỉnh vào cùng một chỗ ở mọi video."""
        q = self.nhom_cho()
        self.dat_cfg(**{q + "_pos": "Tự do", q + "_fx": fx, q + "_fy": fy, q + "_scale": co})

    def chu_rieng(self):
        """Sửa khung chữ lúc này chỉ đổi ở video đang chọn (True) hay đổi ở mọi video dùng popup này."""
        return self.dong() is not None and self.pham_chu.get() == "video"

    @staticmethod
    def tinh_rieng(p, rg):
        """Popup p sau khi tính các khung chữ chỉnh riêng rg của một video."""
        if not p or not rg or not rg.get("doi"):
            return p
        return dict(p, zones={k: dict(z, **rg["doi"].get(k, {})) for k, z in p["zones"].items()}, **{k: rg[k] for k in E.KHO_THE if k in rg})

    def pop_cua(self, r, s):
        """Popup của phần s ở dòng r, đã tính các khung chữ chỉnh riêng cho dòng này. None nếu chưa có popup."""
        return self.tinh_rieng(self.pop_by_path(r["segs"][s]["popup"], s), self.rieng_cua(r["segs"][s]))

    def hook_cua(self, r, dur):
        """Câu hook hiện trên hình ở dòng r: (chữ, giây hiện, giây tắt), None nếu không có. dur: số giây của video khi xuất."""
        return H.lich(V.text_of(r, self.cfg), self.cfg, dur) if self.cfg["voice_on"] else None

    @staticmethod
    def kieu_hook(r, tim):
        """Kiểu thẻ popup của dòng r, để câu hook cùng tông màu. tim(phần, file) → popup"""
        return next((p["kieu"] for s in E.SEGS if (p := tim(s, r["segs"][s]["popup"])) and p.get("kieu")), "")

    def lich(self, r, dur, xem=None):
        """Lịch hiện của các popup ở dòng r: {phần: (bắt đầu, kết thúc)}. xem: phần đang xem thì luôn có mặt, kể cả khi chưa có chữ hay video ngắn quá không đủ chỗ."""
        segs = [s for s in E.SEGS if s == xem or self.seg_on(s) and self.pop_by_path(r["segs"][s]["popup"], s) and not self.la_trong(r, s)]
        hk = self.hook_cua(r, dur)
        ra = E.cac_doan(self.cfg, segs, dur, hk[2] if hk else 0.0)
        if xem and xem not in ra:
            ra[xem] = E.seg_window(self.cfg, xem, dur)
        return ra

    def xep_dong(self, r, xem=None, chu=None, het=True):
        """Mọi popup của dòng r đúng chỗ, đúng giờ như lúc xuất: {phần: (popup, cài đặt, bắt đầu, kết thúc)}. xem: phần đang xem; chu: chữ dùng thay cho chữ của phần đó.
        het=False: chỉ xếp phần đang xem và nhãn suốt video (popup nào cũng phải né nhãn này)."""
        m = self.video_meta(r["video"])
        vw, vh, goc = m or (720, 1280, 15.0)
        ds, doan = {}, self.lich(r, self.row_dur(r, goc), xem)
        for s in doan:
            sg = r["segs"][s]
            p = self.pop_by_path(sg["popup"], s)
            if p and (het or s in (xem, "all")) and os.path.isfile(p["file"]):
                ds[s] = p, chu if chu and s == xem else sg, self.rieng_cua(sg)
        self._cho_nhan, self._cung = False, C.doan_doc(ds, doan, self.cfg)
        return C.xep(ds, doan, self.cfg, vw, vh, lambda s, *a: self._tu_can(r, m, s, *a))

    def bo_cuc(self, r, s, chu=None):
        """(popup, cài đặt) thật sự dùng cho phần s của dòng r, None nếu chưa có popup. chu: chữ dùng thay cho chữ của dòng."""
        return self.xep_dong(r, s, chu, False).get(s, ())[:2] or None

    def _tu_can(self, r, m, s, a, b, p, chu, cfg, rg, tranh):
        """Kết quả tự căn của phần s ở dòng r. Chưa có thì nhờ luồng nền tính, trong lúc chờ giữ chỗ của lần trước."""
        if not m:
            return rg
        v, nhanh = r["video"], self.row_toc(r, m[2])
        co, nho = C.da_can(kh := C.khoa(v, a, b, nhanh, p, chu, cfg, rg, tranh)), self._can_cu.get((r["ma"], s))
        if co is not None:
            self._can_cu[(r["ma"], s)] = p["file"], co
            return co
        if kh in self._can_hong:                                    # video không đọc được hình: đừng thử mãi
            return rg
        if not self._drag and not self._pv_state and not self._cho_nhan:                    # nhãn suốt video còn đang tìm chỗ thì các phần khác đợi, vì phải né nó
            p2, chu2, cfg2, rg2, cung = copy.deepcopy(p), {k: chu.get(k) or "" for k in E.KINDS}, dict(cfg), copy.deepcopy(rg), self._cung
            self._request(("can_" + s, v, kh), lambda: (C.doc_truoc(v, cung, nhanh, cfg2, *m[:2]), C.can_video(v, a, b, nhanh, p2, chu2, cfg2, *m[:2], rg2, tranh))[1])
        self._cho_nhan = self._cho_nhan or s == "all"
        if nho and nho[0] == p["file"]:
            return {**{k: nho[1][k] for k in ("pos", "sua") if k in nho[1]}, **(rg or {})}
        return rg

    def dang_can(self):
        """App còn đang xem hình để căn cho video đang chọn."""
        return any(k[0].startswith("can_") for k in self._pending)

    @staticmethod
    def co_chu_o(sg):
        return any((sg.get(k) or "").strip() for k in E.KINDS)

    @staticmethod
    def the_trong(p, sg):
        """Popup có sẵn mà chưa có chữ nào để hiện: xuất ra thì bỏ qua, không chèn cái thẻ trống."""
        return bool(p and p.get("san")) and not any(p["zones"][k]["enabled"] and (sg.get(k) or "").strip() for k in E.KINDS)

    def la_trong(self, r, s):
        return self.the_trong(self.pop_cua(r, s), r["segs"][s])

    # ---------------- kho popup
    def theo_dong(self):
        """Khung chỉnh và kho luôn mở đúng popup của video đang chọn."""
        r = self.dong()
        f = r["segs"][self.cur_seg.get()]["popup"] if r else None
        i = next((n for n, p in enumerate(self.pops) if p["file"] == f), None)
        if i is None and self.pops:
            i = self.cur_pop if self.cur_pop is not None and self.cur_pop < len(self.pops) else 0
        if i != self.cur_pop:
            self.cur_pop, self.sel = i, ("popup", 0)

    def ve_popup(self):
        """Vẽ lại cả bước Popup cho video đang chọn. Đang ở bước khác thì để dành tới lúc mở ra."""
        self.theo_dong()
        self._ed_dirty = self.buoc != "popup"
        if self._ed_dirty:
            return
        self.ve_kho()
        self.build_zone_panel()
        self.refresh_logo_panel()

    def ve_kho(self):
        self.kho.dat(self.pops, self.cur_pop)
        co, nhieu = self.cur_pop is not None, len(self.rows) > 1
        p = self.pops[self.cur_pop] if co else None
        n = sum(r["segs"][self.cur_seg.get()]["popup"] == p["file"] for r in self.rows) if co else 0
        self.lbl_kho.configure(text=(f"Đang dùng «{ten_pop(p)}»" + (f", {n} video có popup này." if nhieu else ".")) if co and self.rows else f"«{ten_pop(p)}»" if co else "Kho đang trống.")
        self.btn_het.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)) if co and nhieu and n < len(self.rows) else self.btn_het.grid_remove()
        self.btn_xoa_pop.state(["!disabled"] if co else ["disabled"])
        thieu = {p["san"] for p in E.bo_san(self.cur_seg.get())} - {p.get("san") for p in self.pops}
        self.btn_san.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0)) if thieu else self.btn_san.grid_remove()
        self.fr_moi.pack(fill="x", pady=(4, 0)) if self.cfg.get("popup_cu") else self.fr_moi.pack_forget()

    def refresh_popup_list(self):
        self.ve_popup()
        if self.cur_pop is None:
            self.ed_redraw()

    def gan_cho(self, idx, f):
        """Đặt popup f cho các dòng idx ở phần đang chỉnh. Phần khác của video đang dùng thẻ cùng kiểu thì đổi theo, để cả video một kiểu."""
        s = self.cur_seg.get()
        for i in idx:
            r = self.rows[i]
            sg = r["segs"][s]
            if sg["popup"] == f:
                continue
            cu, sg["popup"] = (self.pop_by_path(sg["popup"], s) or {}).get("kieu"), f
            moi = (self.pop_by_path(f, s) or {}).get("kieu")
            for t in E.SEGS if cu and moi and cu != moi else ():
                q = self.pop_by_path(r["segs"][t]["popup"], t)
                if t != s and q and q.get("kieu") == cu:
                    r["segs"][t]["popup"] = next((x["file"] for x in self.popups[t] if x.get("kieu") == moi and x.get("on", True)), q["file"])
            self.da_sua(r)
            self.update_row_view(i)

    def chon_popup(self, i):
        """Bấm vào hình trong kho: các video đang chọn dùng popup này."""
        self.gan_cho(self.sel_idx(), self.pops[i]["file"])
        self.cur_pop, self.sel = i, ("popup", 0)
        self.on_select()
        self.hen_ve()

    def dung_het(self):
        self.gan_cho(range(len(self.rows)), self.pops[self.cur_pop]["file"])
        self.on_select()

    def tich_popup(self, i):
        """Bật hay tắt một popup khi chia. Tắt thì video nào đang dùng nó được chia popup khác ngay."""
        p, s = self.pops[i], self.cur_seg.get()
        p["on"] = not p.get("on", True)
        if not p["on"] and any(q.get("on", True) for q in self.pops):
            for r in self.rows:
                if r["segs"][s]["popup"] == p["file"]:
                    r["segs"][s]["popup"] = ""
                    self.da_sua(r)
        self.refresh_table()
        self.on_select()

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
            if size[0] != E.STD_POPUP_W:
                messagebox.showwarning("Khác kích thước chuẩn", f"{os.path.basename(p)} rộng {size[0]}px (chuẩn {E.STD_POPUP_W}px).\n"
                                       "Vẫn dùng được nhưng nên thiết kế đúng 1080px để chữ/khung chính xác.")
            self.pops.append(E.new_popup_cfg(p))
        them = len(self.pops) > dau
        if not them and trung is None:
            return
        if them:
            self.pham_chu.set("popup")                              # popup mới cần đặt khung chữ một lần cho mọi video dùng nó
            if not self.seg_on(self.cur_seg.get()):                # đang tắt hết các phần mà thêm popup thì bật phần đó lên
                self.sv[f"seg_{self.cur_seg.get()}_on"].set(True)
                self.ve_phan()
        self.cur_pop = len(self.pops) - 1 if them else trung
        self.gan_cho(self.sel_idx(), self.pops[self.cur_pop]["file"])
        self.refresh_table()                                       # chia popup mới cho các video chưa có
        self.on_select()

    def them_popup_cho(self, seg):
        if self.cur_seg.get() != seg:
            self.cur_seg.set(seg)
            self.on_seg_change()
        self.add_popup()

    def them_bo_san(self, segs=None):
        """Thêm các popup có sẵn còn thiếu vào kho của phần đang chỉnh (hoặc của các phần segs)."""
        for s in segs or (self.cur_seg.get(),):
            co = {p.get("san") for p in self.popups[s]}
            self.popups[s] += [p for p in E.bo_san(s) if p["san"] not in co]
        self.refresh_table()
        self.on_select()

    def gan_popup(self, lai=False):
        """Gắn popup cho dòng chưa có, chia đều các popup đang dùng, trong một video thì các phần dùng thẻ cùng kiểu. lai=True: chia lại từ đầu cho mọi dòng."""
        kieu = {}                                                   # mã dòng -> kiểu thẻ của phần đã gắn trước
        for s in (s for s in E.SEGS if self.seg_on(s)):
            kho, co = [p for p in self.popups[s] if p.get("on", True)], {p["file"]: p for p in self.popups[s]}
            bo, theo = Deck(kho), {p["kieu"]: p for p in kho if p.get("kieu")}
            for r in self.rows:
                sg = r["segs"][s]
                p = None if lai else co.get(sg["popup"])
                if not p and kho:
                    p = theo.get(kieu.get(r["ma"])) or bo.next()
                    sg["popup"] = p["file"]
                if p and p.get("kieu"):
                    kieu.setdefault(r["ma"], p["kieu"])

    def chia_popup(self):
        dang = lambda: [r["segs"][s]["popup"] for r in self.rows for s in E.SEGS]
        cu = dang()
        for _ in range(8):                                         # ít video thì bốc lại hay ra y như cũ, nhìn tưởng nút hỏng
            self.gan_popup(True)
            if dang() != cu:
                break
        self.refresh_table()
        self.on_select()

    def thieu_popup(self):
        """Các phần đang bật mà chưa có popup để dùng."""
        ra = []
        for s in E.SEGS:
            if self.seg_on(s) and not any(p.get("on", True) for p in self.popups[s]):
                co = {p["file"] for p in self.popups[s]}
                if not self.rows or any(r["segs"][s]["popup"] not in co for r in self.rows):
                    ra.append(s)
        return ra

    def del_popup(self):
        if self.cur_pop is None:
            return
        gone = self.pops.pop(self.cur_pop)["file"]
        seg = self.cur_seg.get()
        for r in self.rows:
            if r["segs"][seg]["popup"] == gone:
                r["segs"][seg]["popup"] = ""
        self.cur_pop = None
        self.refresh_table()
        self.on_select()
        if self.cur_pop is None:
            self.refresh_popup_list()

    def save_guide(self):
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile="popup_chuan_1080x800.png", filetypes=[("PNG", "*.png")])
        if p:
            E.make_guide_png(p)
            messagebox.showinfo("Đã lưu", "Mở file này trong Photoshop/Figma/Canva, xoá nền xanh và khung gợi ý rồi vẽ popup của bạn trên đúng kích thước đó.")

    def bo_bao(self):
        self.cfg.pop("popup_cu", None)
        self.ve_kho()

    def lay_lai_cu(self):
        """Lấy lại bộ popup và vị trí của bản trước."""
        cu = self.cfg.pop("popup_cu", None)
        if cu:
            for s, ds in cu["popups"].items():
                self.popups[s] = ds
                for r in self.rows:
                    r["segs"][s]["popup"] = cu["rows"].get(r["ma"], {}).get(s, "")
            for k, v in cu["cfg"].items():
                self.sv[k].set(str(v))
                self.cfg[k] = v
        self.cur_pop = None
        self.refresh_table()
        self.on_select()

    # ---------------- vị trí: tự căn, đặt chung, chỉnh riêng
    def ve_cach_dat(self):
        """Dòng dưới khung chỉnh: video này đang đặt theo kiểu nào, kéo thì đổi cho ai, chữ có bị TikTok che không."""
        tu, rg, r, g, s = self.dang_tu_can(), self.rieng() or {}, self.dong(), self.geo, self.cur_seg.get()
        if self.v_cach.get() != ("tu" if tu else "chung"):
            self.v_cach.set("tu" if tu else "chung")
        for q, f in self.fr_chung.items():
            f.pack_forget() if tu or q != self.nhom_cho() else f.pack(fill="x", pady=(4, 0), before=self.sau_chung)
        ngoai = C.ngoai_vung(g["pop"], g["chu"], g["cfg"], g["vw"], g["vh"]) if g else []
        dat, keo = bool(rg.get("pos")), "Kéo thẻ để dời, kéo góc để đổi cỡ, bấm vào chữ để sửa chữ."
        if not g:
            chu, mau = "", GD.MO
        elif ngoai:
            chu, mau = f"{' và '.join(E.KIND_NAMES[k] for k in ngoai)} nằm ngoài vùng an toàn, lên TikTok sẽ bị tên kênh, chú thích hoặc các nút che mất.", GD.DO
        elif not r:
            chu, mau = "Chưa có video nên đang hiện chữ mẫu. " + keo, GD.MO
        elif g["bo"]:
            chu, mau = f"Video này ngắn, không đủ chỗ cho cả ba popup nên lúc xuất app bỏ phần {E.SEG_NAMES[s].lower()}.", GD.CAM
        elif g["mau"]:
            chu, mau = f"Đang hiện chữ mẫu. Phần {E.SEG_NAMES[s].lower()} của video này chưa có chữ nên lúc xuất sẽ không hiện thẻ, bấm vào chữ để gõ.", GD.CHU
        elif dat:
            chu, mau = "Video này bạn đã tự đặt chỗ, các video khác không đổi theo.", GD.XANH_CHU
        elif tu and self.dang_can():
            chu, mau = "App đang xem hình để chọn chỗ đặt popup…", GD.MO
        elif tu:
            chu, mau = ("Nhãn hiện từ đầu tới cuối video, app đã đặt sát mép, chỗ ít che hình nhất. " if s == "all" else "App đã chọn chỗ ít che hình nhất. ") + keo + " Chỉ video này đổi.", GD.CHU
        else:
            chu, mau = keo + " Kéo ở đây là dời ở mọi video.", GD.CHU
        hep = self.day_ed.winfo_width() < px(400)                       # cửa sổ nhỏ: nút nằm dưới câu chữ, để câu chữ còn đủ chỗ
        if hep != self._day_hep:
            self._day_hep = hep
            self.day_ed.configure(height=px(92 if hep else 60))
            self.lbl_cach.pack_forget()
            self.fr_cach.pack(side="bottom" if hep else "right", anchor="w" if hep else "n")
            self.lbl_cach.pack(side="left", fill="x", expand=True, anchor="n", padx=(0, 8))
        self.lbl_cach.configure(text=chu, foreground=mau)
        self.btn_rieng.configure(text=("Để app căn lại" if tu else "Bỏ chỉnh riêng") if dat else "Chỉnh riêng video này")
        for x, hien in ((self.btn_vung, ngoai), (self.btn_rieng, g and r and (dat or not tu and len(self.rows) > 1))):
            x.pack_forget()
            if hien:
                x.pack(side="left", padx=(0, 6)) if hep else x.pack(anchor="e", pady=(0, 3))
        self.fr_cach.configure(width=1, height=1)
        self.btn_moi.pack(anchor="w", pady=(0, 8), after=self.sau_chung) if g and r and len(self.rows) > 1 and (dat or tu) else self.btn_moi.pack_forget()

    def dat_cfg(self, **kw):
        """Đổi cài đặt và cả ô nhập tương ứng."""
        self.cfg.update(kw)
        for k, v in kw.items():
            if str(self.sv[k].get()) != str(v):
                self.sv[k].set(str(v))

    def cho_dang_dat(self):
        """[giữa ngang, mép trên, cỡ %] của popup đang thấy trên khung chỉnh."""
        g = self.geo
        x, y, w, _ = g["pr"]
        return [round((x + w / 2) / g["vw"], 4), round(y / g["vh"], 4), g["cfg"]["popup_scale"]]

    def doi_cach(self):
        """Chọn «Tự căn» hoặc «Giống nhau ở mọi video». Sang đặt chung thì bắt đầu từ chỗ đang thấy, popup không nhảy đi đâu."""
        if self.v_cach.get() == "tu":
            self.dat_cfg(**{self.nhom_cho() + "_pos": E.TU_CAN})
        elif self.dang_tu_can():
            self.dat_chung(*(self.cho_dang_dat() if self.geo else (0.5, 0.6, 100)))
        self._ed_refresh()
        self.schedule_preview(1)

    def doi_rieng(self):
        rg = self.rieng() or {}
        if rg.get("pos"):
            rg.pop("pos")
        elif self.geo:
            self.lay_rieng()["pos"] = self.cho_dang_dat()
        self._sua_dong()

    def dua_vao_vung(self):
        g = self.geo
        if not g:
            return
        fx, fy, co = C.vao_vung(g["pop"], g["chu"], g["cfg"], g["vw"], g["vh"])
        if self.cho_rieng():
            self.lay_rieng()["pos"] = [fx, fy, co]
        else:
            self.dat_chung(fx, fy, co)
        self._sua_dong()

    def dat_moi(self):
        """Đặt popup của mọi video đúng chỗ như video đang chọn."""
        s, r = self.cur_seg.get(), self.dong()
        khac = [q for q in self.rows if q is not r and (self.rieng_cua(q["segs"][s]) or {}).get("pos")]
        if khac and not messagebox.askyesno("Đặt mọi video giống nhau", f"{len(khac)} video khác bạn đã tự đặt chỗ. Bỏ hết để dùng chung chỗ này?"):
            return
        pos = self.cho_dang_dat()
        for q in (*khac, r):
            (q["segs"][s].get("rieng") or {}).pop("pos", None)
        self.dat_chung(*pos)
        self._sua_dong()
        self.refresh_table()

    def _sua_dong(self):
        """Vừa đổi cách hiện của video đang chọn: vẽ lại, và video đã xuất lần trước không còn đúng nữa."""
        idx = self.sel_idx()
        if idx:
            self.da_sua(self.rows[idx[0]])
            self.update_row_view(idx[0])
        self.ed_redraw()
        self.schedule_preview(1)
        self.hen_ve()

    def dat_cho(self, q, cfg, vw, vh, khung, doi_co):
        """Người dùng vừa kéo phần nhìn thấy của popup tới khung = (x, y, rộng, …) trên video."""
        le = C.nhin_thay(q)[0]
        k = khung[2] / max(1, le[2] - le[0])
        x, y, w = khung[0] - le[0] * k, khung[1] - le[1] * k, E.co_popup(q)[0] * k
        co = min(250, E.co_tu_rong(q, w, vw, vh)) if doi_co else cfg["popup_scale"]
        fx, fy = round((x + w / 2) / vw, 4), round(y / vh, 4)
        if self.cho_rieng():
            self.lay_rieng()["pos"] = [fx, fy, co]
        else:                                                       # đang kéo: ô nhập đợi nhả chuột mới đổi theo (dong_bo)
            q = self.nhom_cho()
            self.cfg.update({q + "_pos": "Tự do", q + "_fx": fx, q + "_fy": fy, q + "_scale": co})

    # ---------------- khung chỉnh = KHUNG VIDEO: kéo thả popup, khung chữ, logo ngay trên video
    ZONE_COLORS = {"title": "#ffd400", "desc": "#38e07b", "date": "#ff78c8", "source": "#a0ff78"}
    HANDLE_PX = 9
    LOCK = ("popup", "glogo", "logo")                      # các vật đổi cỡ giữ tỉ lệ (chỉ kéo góc)

    def _ed_resized(self, e):
        if self._ed_job:
            self.after_cancel(self._ed_job)
        self._ed_job = self.after(60, self._ed_refit)

    def _ed_refit(self):
        self._ed_job = None
        self.ed_redraw()

    def _ed_refresh(self):
        """Vẽ lại khung chỉnh; đang ở bước khác thì để dành tới lúc mở ra."""
        self._ed_dirty = self._ed_dirty or self.buoc != "popup"
        if self.buoc == "popup":
            self.ed_redraw()

    def ed_base_frame(self):
        """Khung hình video của dòng đang chọn (nếu có)."""
        r = self.dong()
        m = self.video_meta(r["video"]) if r else None
        if not m:
            return None
        t = self.giay_xem(r, self.cur_seg.get(), m[2])
        im, dau = self.get_frame(r["video"], t), (r["video"], t, P.muc(self.cfg), self.cfg["zoom_nen"])
        if not dau[2]:
            return im
        if self._zoom_nho[0] != dau or self._zoom_nho[1] is not im:  # giữ bản đã phóng để kéo popup không bị giật
            self._zoom_nho = (dau, im, P.anh(im, self.cfg))
        return self._zoom_nho[2]

    def giay_xem(self, r, s, goc):
        """Giây trong video gốc dùng làm hình nền khi xem phần s của dòng r."""
        dur = self.row_dur(r, goc)
        return round(E.frame_time(self.cfg, s, dur, self.lich(r, dur, s)) * self.row_toc(r, goc), 2)

    def ed_geo(self):
        """Khung chỉnh đang vẽ gì: sc = px canvas / px video; pop, cfg, chu = popup, cài đặt, chữ thật sự dùng cho video này; pr, thay = khung cả ảnh popup và khung phần nhìn thấy; k = popup → video."""
        base, r, s = self.ed_base_frame(), self.dong(), self.cur_seg.get()
        m = self.meta.get(r["video"]) if r else None
        vw, vh = base.size if base else m[:2] if m else (720, 1280)
        hw, hh = self.ed_host.winfo_width(), self.ed_host.winfo_height()
        if hw < 50 or hh < 50:                                     # bước này chưa mở lần nào
            hw, hh = 340, 600
        p = self.pops[self.cur_pop]
        mau = not r or self.la_trong(r, s) or not self.co_chu_o(r["segs"][s])
        chu, xep = MAU[s] if mau else r["segs"][s], {}
        if r and r["segs"][s]["popup"] == p["file"]:
            xep = self.xep_dong(r, s, chu, False)
        q, c = xep.get(s, ())[:2] or E.bo_cuc(p, chu, E.cfg_cua(self.cfg, s))
        pr = E.popup_rect(q, vw, vh, c)
        bo = bool(r and m) and not mau and self.seg_on(s) and s not in self.lich(r, self.row_dur(r, m[2]))
        return {"base": base, "vw": vw, "vh": vh, "sc": min(hw / vw, hh / vh), "pop": q, "cfg": c, "chu": chu, "pr": pr, "thay": C.khung_thay(q, c, vw, vh), "k": pr[2] / E.co_popup(q)[0],
                "mau": bool(r) and mau, "bo": bo, "nhan": xep.get("all") if s != "all" else None}

    def ed_redraw(self):
        c = self.ed_canvas
        c.delete("all")
        co = self.cur_pop is not None and self.cur_pop < len(self.pops)
        if not co or self._img(self.pops[self.cur_pop]["file"]) is None:
            self.geo = None
            w, h = max(200, self.ed_host.winfo_width()), max(200, self.ed_host.winfo_height())
            c.configure(width=w, height=h)
            c.create_text(w / 2, h / 2, fill="white", width=w - 40, justify="center", font=("Segoe UI", 11), text=(
                "Không mở được file popup (bị di chuyển, xoá hoặc hỏng?)." if co else "Chưa có popup cho phần này.\nBấm «Dùng bộ popup có sẵn» ở dưới, hoặc «+ Thêm popup…» ở bên phải."))
            return self.ve_cach_dat()
        g = self.geo = self.ed_geo()
        w, h = max(1, int(g["vw"] * g["sc"])), max(1, int(g["vh"] * g["sc"]))
        c.configure(width=w, height=h)
        bg = g["base"].convert("RGB").resize((w, h), Image.BILINEAR) if g["base"] is not None else Image.new("RGB", (w, h), (112, 122, 133))
        if g["nhan"]:                                              # nhãn suốt video lúc nào cũng có mặt nên vẽ kèm, để đặt popup khỏi đè lên nó
            lop = E.compose_popup(g["nhan"][0], self.dong()["segs"]["all"], w, h, g["nhan"][1])
            bg.paste(lop, (0, 0), lop)
        if self.cfg["xem_vung"]:                                   # tối bớt phần bị tên kênh, chú thích, các nút của TikTok che
            m = Image.new("L", (w, h), 255)
            for o in E.vung_an_toan(w, h):
                ImageDraw.Draw(m).rectangle([o[0], o[1], o[2] - 1, o[3] - 1], fill=0)
            bg.paste(Image.blend(bg, Image.new("RGB", (w, h), (16, 20, 26)), 0.42), (0, 0), m)
        self.ed_photo = ImageTk.PhotoImage(bg, master=self)
        c.create_image(0, 0, anchor="nw", image=self.ed_photo, tags="bg")
        self.draw_overlay()
        self.ve_cach_dat()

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
            return ImageTk.PhotoImage(im, master=self)
        return self._cached_photo((*file_id(path), wpx, opacity), make)

    def logo_rect(self, lg):
        """(x, y, w, h) của logo trong popup, theo pixel popup gốc."""
        src = self._img(lg["file"])
        ratio = (src.height / src.width) if src else 1
        return lg["x"], lg["y"], lg["w"], max(1, round(lg["w"] * ratio))

    def ed_items(self):
        """Danh sách vật kéo được: (sel, rect, đơn vị→canvas, gốc canvas). Thứ tự = ưu tiên chạm (trên cùng trước)."""
        g, sc = self.geo, self.geo["sc"]
        x, y, _, _ = g["pr"]
        u_in = g["k"] * sc                                  # 1 px popup gốc = u_in px canvas
        ox, oy = x * sc, y * sc
        items = []
        gl = E.logo_rect(self.cfg, g["vw"], g["vh"])
        if gl:
            items.append((("glogo", 0), list(gl), sc, (0, 0)))
        for i, lg in enumerate(g["pop"].get("logos", [])):
            items.append((("logo", i), list(self.logo_rect(lg)), u_in, (ox, oy)))
        for k in reversed(E.KINDS):
            if g["pop"]["zones"][k]["enabled"]:
                items.append((("zone", k), list(g["pop"]["zones"][k]["box"]), u_in, (ox, oy)))
        items.append((("popup", 0), list(g["thay"]), sc, (0, 0)))
        return items

    def draw_overlay(self):
        c = self.ed_canvas
        c.delete("ov")
        if self.cur_pop is None or not self.geo:
            return
        g = self.geo = self.ed_geo() if self._drag else self.geo
        sc, W, H = g["sc"], max(1, int(g["vw"] * g["sc"])), max(1, int(g["vh"] * g["sc"]))
        if self.cfg["xem_vung"]:
            (x0, y0, x1, y1), (_, _, x2, y2) = E.vung_an_toan(W, H)
            c.create_line(x0, y0, x2, y0, x2, y2, x1, y2, x1, y1, x0, y1, x0, y0, fill="#ffffff", dash=(4, 4), tags="ov")
            c.create_text(x0 + 4, y1 + 3, anchor="nw", fill="#ffffff", font=("Segoe UI", 8), text="Vùng an toàn TikTok", tags="ov")
        im = E.compose_popup(g["pop"], g["chu"], W, H, g["cfg"])     # vẽ đúng như lúc xuất, có cả chữ và logo theo popup
        o = im.getbbox()
        if o:
            self._ov_photo = ImageTk.PhotoImage(im.crop(o), master=self)
            c.create_image(o[0], o[1], anchor="nw", image=self._ov_photo, tags="ov")
        for sel, (x, y, w, h), u, (ox, oy) in reversed(self.ed_items()):
            X, Y, R, C_ = ox + x * u, oy + y * u, w * u, h * u
            chon = self.sel == sel
            if sel[0] == "glogo":
                lg = self._photo_of(self.cfg["logo_file"], int(R), self.cfg.get("logo_opacity", 100))
                if lg:
                    c.create_image(X, Y, anchor="nw", image=lg, tags="ov")
            col = {"popup": GACH, "glogo": "#ff5050", "logo": "#ff9a3c"}.get(sel[0]) or self.ZONE_COLORS.get(sel[1], "#fff")
            trong = sel[0] == "zone" and not (g["chu"].get(sel[1]) or "").strip() and not g["pop"].get("gian")          # thẻ tự co theo chữ thì không có chỗ trống nào để chỉ
            if chon or sel[0] != "zone" or trong:                    # khung chữ chưa chọn thì khỏi vẽ, chữ đã hiện sẵn
                c.create_rectangle(X, Y, X + R, Y + C_, outline=col, width=2 if chon else 1, dash=() if chon or sel[0] == "popup" else (4, 3), tags="ov")
            if trong:
                c.create_text(X + R / 2, Y + C_ / 2, fill=col, text=f"{E.KIND_NAMES[sel[1]]} (trống)", font=("Segoe UI", 8), tags="ov")
            if chon:
                self._handles(X, Y, R, C_, col, corners_only=sel[0] in self.LOCK)
        ten = {"popup": "popup", "glogo": "logo hiện suốt video", "logo": "logo hiện cùng popup"}
        t = c.create_text(8, 5, anchor="nw", fill="#ffffff", font=("Segoe UI", 9, "bold"), tags="ov", text="Đang chọn: " + (ten.get(self.sel[0]) or E.KIND_NAMES.get(self.sel[1], "")).lower())
        x0, y0, x1, y1 = c.bbox(t)                                  # nền tối sau chữ, để video sáng màu vẫn đọc được
        c.tag_lower(c.create_rectangle(x0 - 6, y0 - 3, x1 + 6, y1 + 3, fill="#20262e", outline="", tags="ov"), t)

    def _handles(self, x, y, w, h, col, corners_only=False):
        pts = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        if not corners_only:
            pts += [(x + w / 2, y), (x + w / 2, y + h), (x, y + h / 2), (x + w, y + h / 2)]
        for hx, hy in pts:
            self.ed_canvas.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4, fill="#ffffff", outline=col, width=2, tags="ov")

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
                return r if r[0][0] != "zone" or r[0] == self.sel else (*r[:2], "move", *r[3:])       # khung chữ chưa chọn thì chưa đổi cỡ được
        return None

    CURSORS = {"move": "fleur", "nw": "size_nw_se", "se": "size_nw_se", "ne": "size_ne_sw", "sw": "size_ne_sw",
               "n": "sb_v_double_arrow", "s": "sb_v_double_arrow", "e": "sb_h_double_arrow", "w": "sb_h_double_arrow"}

    def _ed_motion(self, e):
        if self.cur_pop is None or self._drag or not self.geo:
            return
        hit = self._hit(e.x, e.y)
        try:
            self.ed_canvas.configure(cursor=self.CURSORS[hit[2]] if hit else "arrow")
        except tk.TclError:
            pass

    def _ed_press(self, e):
        if self.cur_pop is None or not self.geo:
            return
        self.ed_canvas.focus_set()                              # rời ô nhập, để con trỏ không còn nằm trong ô cũ
        hit = self._hit(e.x, e.y)
        if not hit:
            return
        sel, rect, hd, u, _ = hit
        trong = None
        if sel[0] == "zone" and sel != self.sel:                # chữ nằm kín thẻ: kéo là dời cả thẻ, bấm rồi nhả tại chỗ mới chọn chữ
            trong, sel, hd, rect, u = sel, ("popup", 0), "move", list(self.geo["thay"]), self.geo["sc"]
        self.sel = sel
        self._drag = {"mode": hd, "sel": sel, "rect": rect, "u": u, "x0": e.x, "y0": e.y, "trong": trong, "keo": False}
        self.draw_overlay()

    def _hut(self, x, y, w, h):
        """Kéo popup lại gần mép vùng an toàn hoặc gần giữa thì tự hút vào cho thẳng."""
        g = self.geo
        ((x0, y0, x1, y1), dai), gan = E.vung_an_toan(g["vw"], g["vh"]), 6 / g["sc"]
        x = next((v for v in (g["vw"] / 2 - w / 2, (x0 + x1) / 2 - w / 2, x0, x1 - w, dai[2] - w) if abs(x - v) <= gan), x)
        y = next((v for v in (y0, y1 - h) if abs(y - v) <= gan), y)
        return x, y

    def _apply_rect(self, sel, x, y, w, h, doi_co=False):
        g = self.geo
        if sel[0] == "zone":
            self._co_dinh()
            self._doi(sel[1], box=[int(x), int(y), int(w), int(h)])
        elif sel[0] == "logo":
            lg = self.pops[self.cur_pop]["logos"][sel[1]]
            lg["x"], lg["y"], lg["w"] = int(x), int(y), max(1, int(w))
        elif sel[0] == "popup":
            self.dat_cho(g["pop"], g["cfg"], g["vw"], g["vh"], (x, y, w), doi_co)
        else:
            self.cfg.update(logo_corner="Tự do", logo_fx=round(x / g["vw"], 4), logo_fy=round(y / g["vh"], 4), logo_pct=max(1, int(round(w / g["vw"] * 100))))

    def _ed_drag(self, e):
        d = self._drag
        if not d or self.cur_pop is None or not self.geo:
            return
        if not d["keo"] and abs(e.x - d["x0"]) + abs(e.y - d["y0"]) < 4:                     # tay hơi rung khi bấm thì chưa tính là kéo
            return
        d["keo"] = True
        u = d["u"]
        dx, dy = (e.x - d["x0"]) / u, (e.y - d["y0"]) / u
        x, y, w, h = d["rect"]
        mode, sel = d["mode"], d["sel"]
        if mode == "move":
            x, y = x + dx, y + dy
            if sel[0] == "popup":
                x, y = self._hut(x, y, w, h)
        elif sel[0] in self.LOCK:                           # đổi cỡ giữ tỉ lệ, góc đối diện đứng yên
            ratio = h / max(1, w)
            nw = max(30 / u, w + dx if "e" in mode else w - dx)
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
        self._apply_rect(sel, x, y, w, h, mode != "move")
        self.draw_overlay()
        self.live_preview()

    def _ed_release(self, e):
        d, self._drag = self._drag, None
        if not d or self.cur_pop is None:
            return
        if not d["keo"]:
            if d["trong"]:
                self.sel = d["trong"]
                self.ed_zone.set(d["trong"][1])
            if self.sel[0] != "popup":
                self.mo_muc("chu" if self.sel[0] == "zone" else "logo")
            self.build_zone_panel()
            return self.refresh_logo_panel()
        self.dong_bo()
        if d["sel"][0] in ("popup", "zone") and (self.cho_rieng() if d["sel"][0] == "popup" else self.chu_rieng()):
            self._sua_dong()
        self.build_zone_panel()
        self.refresh_logo_panel()
        self.after_zone_change()

    def dong_bo(self):
        """Kéo xong mới chép vị trí vào các ô nhập, kẻo vừa kéo vừa vẽ lại hai lần."""
        for k in ("popup_pos", "popup_fx", "popup_fy", "popup_scale", "all_pos", "all_fx", "all_fy", "all_scale", "logo_corner", "logo_fx", "logo_fy", "logo_pct"):
            if str(self.cfg[k]) != self.sv[k].get():
                self.sv[k].set(str(self.cfg[k]))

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
        goc = self._img(pop["file"])
        dw = min(w, int((goc.width if goc else E.STD_POPUP_W) * 0.25))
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
            self.sel = ("popup", 0)
            self.ed_redraw()
            return self.refresh_logo_panel()
        if self.cur_pop is None or self.sel[0] != "logo":
            return messagebox.showinfo("Chưa chọn logo", "Bấm vào logo trên khung video (viền cam hoặc đỏ) rồi xoá.")
        logos = self.pops[self.cur_pop].get("logos", [])
        if self.sel[1] < len(logos):
            logos.pop(self.sel[1])
        self.sel = ("popup", 0)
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
            return tail(f"Đang chọn logo hiện suốt video: {os.path.basename(self.cfg['logo_file'])} (độ đậm chỉnh ở bước Cài đặt)")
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
        self.ed_redraw()
        self.after_zone_change()

    # ---------------- chữ trên popup
    CHU_KEYS = ("max_size", "min_size", "line_height", "stroke", "font", "variation", "uppercase")

    def zone(self):
        """Khung chữ đang chỉnh, tính cả phần chỉnh riêng của video đang chọn. Chỉ để đọc, muốn đổi thì gọi _doi."""
        k, z = self.ed_zone.get(), self.pops[self.cur_pop]["zones"][self.ed_zone.get()]
        return dict(z, **((self.rieng() or {}).get("doi") or {}).get(k, {}))

    def zone_that(self):
        """Khung chữ đang chỉnh như đang thấy trên hình: popup tự co theo chữ thì toạ độ và cỡ chữ là số sau khi co."""
        return self.geo["pop"]["zones"][self.ed_zone.get()] if self.geo else self.zone()

    def _doi(self, k, **gt):
        """Đổi vài thứ ở khung chữ k, cho riêng video đang chọn hay cho mọi video dùng popup này tuỳ nút «Đổi cho»."""
        if self.chu_rieng():
            self.lay_rieng().setdefault("doi", {}).setdefault(k, {}).update(gt)
            return
        self.pops[self.cur_pop]["zones"][k].update(gt)
        doi = (self.rieng() or {}).get("doi") or {}
        for q in gt if k in doi else ():                           # phần riêng của video này thôi che mất món vừa đổi chung
            doi[k].pop(q, None)

    def _co_dinh(self):
        """Popup tự co theo chữ: sắp chỉnh khung chữ bằng tay thì chốt khổ thẻ và các khung chữ như đang thấy."""
        p, rg = self.pops[self.cur_pop], self.rieng() or {}
        if not p.get("gian") or not self.geo:
            return
        rieng, q = self.chu_rieng(), self.geo["pop"]
        if (rg if rieng else p).get("cao"):
            return
        (self.lay_rieng() if rieng else p).update({k: q[k] for k in E.KHO_THE})
        for k, z in q["zones"].items():
            self._doi(k, box=list(z["box"]), max_size=z["max_size"], min_size=min(z["max_size"], p["zones"][k]["min_size"]))
        if not rieng:
            for k in E.KHO_THE:
                rg.pop(k, None)

    def bo_chu_rieng(self):
        """Bỏ phần chữ chỉnh riêng của video đang chọn."""
        rg = self.rieng() or {}
        for k in ("doi", *E.KHO_THE):
            rg.pop(k, None)
        self._sua_dong()
        self.build_zone_panel()

    def ve_goc(self):
        """Popup có sẵn: trả khung chữ, màu, font về như lúc đầu."""
        p = self.pops[self.cur_pop]
        goc = next(q for q in E.bo_san(self.cur_seg.get()) if q["san"] == p["san"])
        for k in E.KHO_THE:
            p.pop(k, None)
        p["zones"] = goc["zones"]
        self.ed_redraw()
        self.build_zone_panel()
        self.after_zone_change()

    def on_zone_radio(self):
        k = self.ed_zone.get()
        if self.cur_pop is not None:
            if not self.zone()["enabled"]:
                self._doi(k, enabled=True)                         # chọn khung đang tắt (Ngày đăng/Nguồn) -> bật luôn để kéo được
                self.after_zone_change()
            self.sel = ("zone", k)
        self.build_zone_panel()
        self.refresh_logo_panel()

    def build_zone_panel(self):
        for w in self.zone_frame.winfo_children():
            w.destroy()
        self.ed_redraw()
        self.zv = {}
        if self.cur_pop is None or self.cur_pop >= len(self.pops):
            self.zone_frame.configure(height=1)                    # khung rỗng không tự co lại
            return
        k, p, fr = self.ed_zone.get(), self.pops[self.cur_pop], self.zone_frame
        z, that = self.zone(), self.zone_that()
        if len(self.rows) > 1 and self.dong():
            h = ttk.Frame(fr)
            h.pack(fill="x", pady=(0, 4))
            ttk.Label(h, text="Đổi cho").pack(side="left", padx=(0, 10))
            for val, t in (("video", "Video này"), ("popup", "Mọi video dùng popup này")):
                ttk.Radiobutton(h, text=t, value=val, variable=self.pham_chu, command=self.build_zone_panel).pack(anchor="w")
        r = self.dong()
        if r:
            t = self.t_o = tk.Text(fr, height=3 if k in ("title", "desc") else 1, width=20, wrap="word", font=("Segoe UI", 11), undo=True)
            t.pack(fill="x", pady=(0, 6))
            nap_chu(t, r["segs"][self.cur_seg.get()][k])
            t.bind("<<Modified>>", lambda e: self._sua_chu(t, k))
        en = tk.BooleanVar(value=z["enabled"])
        ttk.Checkbutton(fr, text=f"Hiện {E.KIND_NAMES[k].lower()}", variable=en, command=lambda: self._chu_doi(enabled=en.get())).pack(anchor="w")

        def o(cha, key, sub=None, width=6):
            """Ô nhập nối với một món của khung chữ."""
            v = self.zv[(key, sub)] = tk.StringVar(value=str(that["box"][sub] if key == "box" else z[key]))
            v.trace_add("write", lambda *a: self._zset(key, v.get(), sub))
            return ttk.Entry(cha, textvariable=v, width=width)
        h = ttk.Frame(fr)
        h.pack(fill="x", pady=(4, 0))
        ttk.Label(h, text="Cỡ chữ").pack(side="left", padx=(0, 10))
        ttk.Button(h, text="−", width=3, command=lambda: self.co_chu_them(-2)).pack(side="left")
        o(h, "max_size", width=5).pack(side="left", padx=4)
        ttk.Button(h, text="+", width=3, command=lambda: self.co_chu_them(2)).pack(side="left")
        up = tk.BooleanVar(value=z["uppercase"])
        ttk.Checkbutton(h, text="IN HOA", variable=up, command=lambda: self._chu_doi(uppercase=up.get())).pack(side="left", padx=(12, 0))
        self._bang_mau(fr, z)
        h = ttk.Frame(fr)
        h.pack(fill="x", pady=(6, 0))
        ttk.Label(h, text="Font").pack(side="left", padx=(0, 10))
        fonts = sorted({f for f in os.listdir(E.FONT_DIR) if f.lower().endswith((".ttf", ".otf"))} |
                       ({"bahnschrift.ttf", "arialbd.ttf", "arial.ttf", "tahomabd.ttf", "segoeuib.ttf", "seguisb.ttf", "palab.ttf", "impact.ttf", "calibrib.ttf"} if E.IS_WIN else
                        {"Arial Bold.ttf", "Arial.ttf", "Impact.ttf", "Tahoma Bold.ttf", "Verdana Bold.ttf"}))
        fv = tk.StringVar(value=z["font"])
        ttk.Combobox(h, textvariable=fv, values=fonts, width=18).pack(side="left")
        fv.trace_add("write", lambda *a: self._chu_doi(font=fv.get()))
        ttk.Button(fr, text="Chọn file font…", command=self.add_font).pack(anchor="w", pady=(4, 0))

        self.lbl_cap = note(fr, "", GD.XANH_CHU)
        self.lbl_cap.pack(fill="x", pady=(6, 0))
        nut = ttk.Frame(fr)
        nut.pack(fill="x", pady=(4, 0))
        rg = self.rieng() or {}
        if rg.get("doi"):
            ttk.Button(nut, text="Bỏ chỉnh chữ của video này", command=self.bo_chu_rieng).pack(anchor="w", pady=(0, 4))
        if p.get("san") and not self.chu_rieng() and (p.get("cao") or p["zones"] != next((q["zones"] for q in E.bo_san(self.cur_seg.get()) if q["san"] == p["san"]), None)):
            ttk.Button(nut, text="Trả popup này về mẫu gốc", command=self.ve_goc).pack(anchor="w", pady=(0, 4))
        self.btn_ky = ttk.Button(nut, text="Chỉnh kỹ hơn ▾", command=lambda: (self.ky.set(not self.ky.get()), self._ve_ky()))
        self.btn_ky.pack(anchor="w")
        ky = self.fr_ky = ttk.Frame(fr)
        ky.columnconfigure(3, weight=1)
        for n, (lab, key, sub) in enumerate((("X", "box", 0), ("Y", "box", 1), ("Rộng", "box", 2), ("Cao", "box", 3), ("Cỡ nhỏ nhất", "min_size", None), ("Giãn dòng", "line_height", None),
                                             ("Viền (px)", "stroke", None), ("Kiểu font*", "variation", None))):
            ttk.Label(ky, text=lab).grid(row=n // 2, column=n % 2 * 2, sticky="w", padx=(0, 4), pady=2)
            o(ky, key, sub).grid(row=n // 2, column=n % 2 * 2 + 1, sticky="w", padx=(0, 10), pady=1)
        note(ky, "*Chỉ dành cho font như Bahnschrift, font khác để trống.").grid(row=4, column=0, columnspan=4, sticky="we")
        self._ap_panel(ky, not self.chu_rieng() and (not p.get("gian") or bool(p.get("cao"))))
        self._ve_ky()
        self.update_capacity()

    def _sua_chu(self, t, k):
        """Gõ chữ ngay ở bước Popup: chữ trên hình, ô chữ ở bước Kịch bản và bảng video đổi theo."""
        if not t.edit_modified():
            return
        t.edit_modified(False)
        r, s, chu = self.dong(), self.cur_seg.get(), t.get("1.0", "end").strip()
        if not r or r["segs"][s][k] == chu:
            return
        r["segs"][s][k] = chu
        self.nap_o_chu()
        self._sua_dong()
        self.update_counters()

    def _ve_ky(self):
        self.btn_ky.configure(text="Thu gọn ▴" if self.ky.get() else "Chỉnh kỹ hơn ▾")
        self.fr_ky.pack(fill="x", pady=(6, 0)) if self.ky.get() else self.fr_ky.pack_forget()

    def _bang_mau(self, fr, z):
        """Hàng ô màu: bấm là đổi màu chữ hoặc màu số giá."""
        h = ttk.Frame(fr)
        h.pack(fill="x", pady=(6, 2))
        ttk.Label(h, text="Màu").pack(side="left", padx=(0, 10))
        for val, t in ((False, "Chữ"), (True, "Số giá")):
            ttk.Radiobutton(h, text=t, value=val, variable=self.mau_gia, command=lambda: ve()).pack(side="left", padx=(0, 10))
        n, ho = px(20), px(5)
        cv = tk.Canvas(fr, height=n + 2, width=(n + ho) * (len(BANG_MAU) + 1), highlightthickness=0, bd=0, cursor="hand2")
        cv.pack(anchor="w")

        def nay():
            y = self.zone()
            return hexcol((y["o_gia"]["mau"] if (y.get("o_gia") or {}).get("kieu") == "vien" else y.get("nhan") or y["color"]) if self.mau_gia.get() else y["color"]).upper()

        def ve():
            cv.delete("all")
            co = nay()
            for i, m in enumerate((*BANG_MAU, None)):
                x = i * (n + ho) + 1
                if m:
                    cv.create_oval(x, 1, x + n - 1, n, fill=m, outline=GD.XANH if m == co else "#a9b4bf", width=px(2) if m == co else 1)
                else:                                              # ô cuối: màu đang dùng nếu không có trong hàng, bấm để chọn màu khác
                    cv.create_oval(x, 1, x + n - 1, n, fill=GD.TRANG if co in BANG_MAU else co, outline="#a9b4bf" if co in BANG_MAU else GD.XANH, width=1 if co in BANG_MAU else px(2))
                    cv.create_text(x + n / 2, n / 2 + 1, text="…", fill=GD.CHU if co in BANG_MAU or sum(int(co[j:j + 2], 16) for j in (1, 3, 5)) > 380 else "white", font=("Segoe UI", 9, "bold"))

        def bam(e):
            i = int(e.x // (n + ho))
            if i > len(BANG_MAU):
                return
            if i == len(BANG_MAU):
                c = colorchooser.askcolor(color=nay(), parent=self)
                c = c and c[0]
            else:
                c = tuple(int(BANG_MAU[i][j:j + 2], 16) for j in (1, 3, 5))
            if c:
                self.dat_mau([int(v) for v in c])
                ve()
        cv.bind("<Button-1>", bam)
        self.cv_mau = cv
        ve()

    def dat_mau(self, mau):
        z = self.zone()
        if not self.mau_gia.get():
            return self._chu_doi(color=mau)
        if (z.get("o_gia") or {}).get("kieu") == "vien":            # số giá nằm trong ô màu: đổi màu ô, chữ số tự lấy trắng hoặc đen cho dễ đọc
            return self._chu_doi(o_gia=dict(z["o_gia"], mau=mau), nhan=[255, 255, 255] if sum(mau) < 430 else [32, 38, 46])
        self._chu_doi(nhan=mau)

    def co_chu_them(self, n):
        """Nút − và + ở ô Cỡ chữ."""
        self.zv[("max_size", None)].set(str(max(12, int(self.zone()["max_size"]) + n)))

    def _chu_doi(self, **gt):
        self._doi(self.ed_zone.get(), **gt)
        self.ed_redraw()
        self.after_zone_change()

    def _zset(self, key, text, sub):
        try:
            if key == "box":
                self._co_dinh()
                gt = list(self.zone_that()["box"])
                gt[sub] = int(so(text))
            else:
                gt = so(text) if key == "line_height" else int(so(text)) if key in ("max_size", "min_size", "stroke") else text
        except ValueError:
            return
        if key == "max_size" and gt < 1 or key == "line_height" and gt <= 0:
            return
        self._chu_doi(**{key: gt})

    # ---- áp khung chữ đang chỉnh cho mọi popup
    def _ap_panel(self, fr, hien):
        b = ttk.Frame(fr)
        if hien:
            b.grid(row=5, column=0, columnspan=4, sticky="we", pady=(6, 2))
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
        """Chép X, Y, Rộng, Cao của khung đang chỉnh sang khung cùng tên ở mọi popup tự làm của cả Đầu, Giữa, Cuối. Popup có sẵn tự co theo chữ nên không chép."""
        nay = self.pops[self.cur_pop]
        z, kind = nay["zones"][self.ed_zone.get()], self.ed_zone.get()
        khac = [p for s in E.SEGS for p in self.popups[s] if p is not nay and (not p.get("gian") or p.get("cao"))]
        if not khac:
            return messagebox.showinfo("Chỉ có 1 popup", "Chưa có popup tự làm nào khác để áp dụng.")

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

    def after_zone_change(self):
        self._ap_undo, self._ap_msg = None, ""                     # đã chỉnh tiếp thì thôi cho hoàn tác, kẻo mất phần vừa chỉnh
        if getattr(self, "lbl_ap", None) and self.lbl_ap.winfo_exists():
            self._ap_show()
        r = self.dong()
        if r and self.chu_rieng():
            self.da_sua(r)
        self.update_capacity()
        self.schedule_preview()
        if self._flag_job:                                         # gộp nhiều lần chỉnh liên tiếp thành 1 lần kiểm tra
            self.after_cancel(self._flag_job)
        self._flag_job = self.after(300, self.refresh_table_flags)

    def update_capacity(self):
        if self.cur_pop is None or not getattr(self, "lbl_cap", None) or not self.lbl_cap.winfo_exists():
            return
        z, p = self.zone_that(), self.geo["pop"] if self.geo else self.pops[self.cur_pop]
        if self.pops[self.cur_pop].get("gian") and not p.get("cao"):
            return self.lbl_cap.configure(text="")
        co_dinh = not p.get("gian") or (self.rieng() or {}).get("cao") or self.pops[self.cur_pop].get("cao")
        a, b = E.max_chars(z, z["max_size"]), E.max_chars(z, z["min_size"])
        self.lbl_cap.configure(text=f"Khung này chứa tối đa khoảng {b} ký tự (chữ co về cỡ {z['min_size']}), chữ to nhất thì {a} ký tự." if co_dinh else "Thẻ tự co theo chữ, tiêu đề càng ngắn chữ càng to.")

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
            self._doi(self.ed_zone.get(), font=os.path.basename(dst), variation="")
            self.build_zone_panel()
            self.after_zone_change()
