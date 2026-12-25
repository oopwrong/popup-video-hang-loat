"""Soi quy định TikTok Shop ngay trong app: mọi chữ sẽ được đọc hoặc hiện lên hình của từng video. Luật nằm ở chinh_sach.py.
Chỗ bị cấm tô đỏ, còn chỗ đó thì app giữ video lại không xuất. Chỗ chỉ được nói khi đúng sự thật thì tô cam, hỏi một lần trước khi xuất.
Thứ đáng ngại AI thấy trong hình thì xét riêng từng video: cho qua ở video này không có nghĩa là cho qua ở video khác."""
import functools, os, re
from tkinter import messagebox, ttk

import chinh_sach as CS, engine as E, giao_dien as GD, viet_ai as AI
from giao_dien import note, px

NEN = {CS.CAM: "#fbd0d0", CS.XEM: "#fde0b8"}
MAU = {CS.CAM: GD.DO, CS.XEM: GD.CAM}
DOC, HINH = ("voice", "voice"), ("hinh", "hinh")
NHAC = ("Khi đăng nhớ: gắn đúng sản phẩm, giá trong video khớp giỏ hàng. Video của người khác phải xin phép, "
        "sửa lại rồi vẫn có thể bị tính là không nguyên bản. App chỉ soi chữ, còn hình thì AI mới xem vài khung lúc viết lời, nên hãy tự xem lại. "
        "Muốn thử trước khi đăng: mở TikTok Studio trên máy tính, bật phần kiểm tra nội dung (content check) rồi tải video lên.")

# Thứ AI thấy trong hình, xét từ trên xuống, gặp nhóm nào trước thì theo nhóm đó: (mức, mẫu, vì sao, cách sửa)
_DOI = "cắt bỏ đoạn đó hoặc dùng video khác"
HINH_LUAT = [(m, CS._tu(*mau), vi, sua) for m, mau, vi, sua in (
    (CS.CAM, (r"(?:trẻ|bé|học sinh)\b.*(?:hở|bikini|đồ (?:lót|bơi)|cởi trần|không mặc áo)", r"(?:hở|bikini|đồ (?:lót|bơi)|cởi trần|không mặc áo)\b.*(?:trẻ|bé|học sinh)"), "Trẻ em mặc hở hay mặc đồ bơi là lỗi TikTok phạt rất nặng", "bỏ hẳn video này"),
    (CS.CAM, (r"số điện thoại", r"sđt", r"hotline", r"(?:mã )?qr(?: code)?", CS._SAN, r"link", r"đường dẫn", r"số tài khoản"), "TikTok tính là kéo khách ra ngoài", "che kín chỗ đó bằng logo, hoặc dùng video khác"),
    (CS.CAM, (r"vén(?!\s+(?:tóc|tay|rèm|màn))", r"tốc (?:váy|áo)", r"(?:kéo|vạch|lật) (?:\w+ )?(?:áo|váy|quần|vai)", r"cởi(?!\s+(?:\w+\s+)?(?:khoác|giày|dép|mũ|nón))", r"thay đồ", r"hở\w*", r"lộ (?:\w+ )?(?:bụng|eo|ngực|lưng|mông|đùi|nội y|áo lót|quần lót|rốn|da|hàng)", r"(?:khe|vòng|sát|cận|khoe|rõ|vào|hở|bầu)(?:\s+\w+){0,2}?\s+(?:ngực|mông)(?!\s+áo)", r"khe ngực", r"nội y", r"đồ lót", r"áo lót", r"quần lót", r"áo ngực",
              r"bikini", r"đồ bơi", r"khoả thân", r"không mặc áo", r"gợi (?:cảm|dục)", r"khêu gợi", r"nhạy cảm", r"phản cảm", r"xuyên thấu"), "TikTok phạt cảnh hở hang, vén hay cởi đồ, kể cả khi chỉ để khoe dáng áo", _DOI),
    (CS.CAM, (r"thuốc lá", r"hút thuốc", r"vape", r"shisha", r"vũ khí", r"súng", r"dao găm", r"ma tuý", r"cờ bạc", r"máu", r"bạo lực"), "TikTok cấm cảnh này trong video bán hàng", _DOI),
    (CS.XEM, (r"trẻ(?: em| nhỏ| con)?", r"em bé", r"bé (?:gái|trai)", r"học sinh"), "Có trẻ em thì phải có người lớn cùng khung hình và phải được ba mẹ cho phép", "không chắc thì dùng video khác"),
    (CS.XEM, (r"rượu", r"bia"), "TikTok hạn chế rượu bia trong video bán hàng", _DOI),
    (CS.XEM, (r"tiktok", r"kênh", r"id", r"@\S+", r"watermark", r"logo", r"tên (?:shop|người dùng|tài khoản)"), "Nếu là tên kênh hay hãng của người khác thì dễ bị trừ điểm vì nội dung không nguyên bản. Của chính shop bạn thì không sao", "dùng video tự quay, hoặc được chủ video cho phép"),
    (CS.XEM, (r"giá",), "Giá trên hình khác giá trong giỏ hàng thì bị tính là gây hiểu lầm", "che giá đó, hoặc dùng video khác"))]


def loi_hinh(h):
    """Thứ đáng ngại AI thấy trong hình -> Loi, nặng hay nhẹ tuỳ TikTok phạt cảnh đó tới đâu."""
    muc, vi, sua = next(((m, v, s) for m, mau, v, s in HINH_LUAT if mau.search(CS.chuan(h))), (CS.XEM, "TikTok soi cả hình trong video", "che chỗ đó bằng logo, hoặc dùng video khác"))
    return CS.Loi("hinh", muc, h, vi, sua)


def khoa(r, x):
    """Tên của một chỗ vướng, để nhớ rằng người dùng đã cho qua. Chữ thì nhớ cho cả bảng, hình thì chỉ nhớ cho đúng video đó."""
    return CS.khoa(x) + (f"|{r['ma']}" if x.ma == "hinh" else "")



def cac_o(cfg, r):
    """((phần, ô), chữ) của mọi chữ sẽ được đọc hoặc hiện lên hình. Câu hook hiện trên hình lấy từ lời đọc nên khỏi soi riêng."""
    if cfg["voice_on"]:
        yield DOC, r["voice"]
    for s in E.SEGS:
        if cfg[f"seg_{s}_on"]:
            for k in E.KINDS:
                yield (s, k), r["segs"][s][k]


_gia = functools.lru_cache(maxsize=20000)(lambda chu: tuple(AI.gia(chu).items()))


def gia_lech(chu, tin):
    """Giá trên hình khác giá trong lời đọc. Không có lời đọc thì so với chữ đầu video. Giá có trong thông tin người bán đưa thì không tính là lệch."""
    goc, ten = chu.get(DOC, ""), "lời đọc"
    if not _gia(goc):
        goc, ten = "\n".join(chu.get(("start", k), "") for k in ("title", "desc")), "chữ đầu video"
    if not _gia(goc):
        return
    nen = f"{goc}\n{tin}"
    for o, t in chu.items():
        if o != DOC and t.strip() and not (ten != "lời đọc" and o[0] == "start"):
            for g, viet in _gia(t):
                if not AI.co_gia(nen, {g: viet}):
                    yield o, CS.Loi("lech", CS.XEM, viet, f"khác giá trong {ten} ({', '.join(v for _, v in _gia(goc))}), người xem thấy hai giá thì dễ bị tính là gây hiểu lầm về giá", "sửa cho khớp giá trong giỏ hàng")


def soi_dong(cfg, r):
    """[((phần, ô), Loi)] của một video, kể cả chỗ người dùng đã xem và vẫn muốn dùng."""
    tin, chu = (r.get("goc") or {}).get("tin", ""), dict(cac_o(cfg, r))
    ra = [(HINH, loi_hinh(h)) for h in r.get("hinh") or ()]
    ra += [(o, x) for o, t in chu.items() if t.strip() for x in CS.soi(t, tin)]
    return ra + list(gia_lech(chu, tin))


def cho_o(o, nhieu=True):
    """Tên ô để người dùng biết phải sửa ở đâu."""
    return "trong hình" if o == HINH else "lời đọc" if o == DOC else E.KIND_NAMES[o[1]].lower() + (f" {E.SEG_NAMES[o[0]].lower()}" if nhieu else "")


def vi_tri(chu, cum):
    """Các khoảng (đầu, cuối) của cụm này trong chữ."""
    return [m.span() for m in re.finditer(r"(?<!\w)" + r"\s+".join(map(re.escape, cum.split())) + r"(?!\w)", chu, re.I)] if cum else []


def to_chu(t, ds, chu=None, dau=0):
    """Tô các chỗ vướng ds trong ô chữ t."""
    for x in ds:
        for a, b in vi_tri(t.get("1.0", "end-1c") if chu is None else chu, x.cum):
            t.tag_add(x.muc, f"1.0+{dau + a}c", f"1.0+{dau + b}c")


class DsLoi(ttk.Frame):
    """Các chỗ vướng, mỗi chỗ một dòng: chữ bên trái, nút bên phải. Chỉ dựng lại khi danh sách đổi, để lúc gõ không nháy."""
    TOI_DA = 6

    def __init__(self, cha):
        super().__init__(cha)
        self.cu, self.giu = (), ttk.Frame(self, height=1)            # khung rỗng không tự co lại, cần một món để giữ chỗ
        self.giu.pack()

    def dat(self, ds):
        """ds: [(chữ, màu, chữ trên nút, việc của nút)]"""
        moi = tuple(x[:3] for x in ds)
        if moi == self.cu:
            return
        self.cu = moi
        for w in self.winfo_children():
            if w is not self.giu:
                w.destroy()
        for chu, mau, nut, lenh in ds[:self.TOI_DA]:
            f = ttk.Frame(self)
            f.pack(fill="x", pady=(px(4), 0))
            ttk.Button(f, text=nut, command=lenh).pack(side="right", anchor="n", padx=(px(8), 0))
            note(f, chu, mau, width=1).pack(side="left", fill="x", expand=True, pady=(px(3), 0))
        if len(ds) > self.TOI_DA:
            note(self, f"Và {len(ds) - self.TOI_DA} chỗ nữa, sửa bớt thì hiện tiếp.", GD.MO).pack(fill="x", pady=(px(4), 0))


class BangSoi:
    def __init__(self, app):
        self.app = app

    # ---- kết quả soi
    def con(self, r):
        """Các chỗ còn vướng của một video: [((phần, ô), Loi)], nặng trước nhẹ sau."""
        bo = set(self.app.cfg["soi_bo"])
        return sorted((x for x in soi_dong(self.app.cfg, r) if khoa(r, x[1]) not in bo), key=lambda x: x[1].muc != CS.CAM)

    def cam(self, r):
        return [x for x in self.con(r) if x[1].muc == CS.CAM]

    def muc(self, r):
        """CAM, XEM hoặc None."""
        ds = self.con(r)
        return ds[0][1].muc if ds else None

    def nhan(self, st, muc):
        """Chữ ở cột Trạng thái, ghép với trạng thái đang có."""
        if muc == CS.CAM and not st.startswith("LỖI") and not st.endswith("…"):
            return "đã xuất · có từ bị cấm" if st.startswith("OK") else "có từ bị cấm"
        return "cần xem lại chữ" if muc == CS.XEM and not st else st

    def dem(self, muc=CS.CAM):
        return len(self.app.tree.tag_has(muc))

    # ---- bước Kịch bản
    def dong_tren(self, cha):
        """Dòng kết quả ở đầu khung kịch bản, và thứ đáng ngại AI thấy trong hình."""
        f = self.fr_tren = ttk.Frame(cha)
        f.pack(fill="x", pady=(0, 6))
        h = ttk.Frame(f)
        h.pack(fill="x")
        self.btn_lai = ttk.Button(h, text="Soi lại", command=self.soi_lai)
        self.lbl = note(h, "", width=1)
        self.lbl.pack(side="left", fill="x", expand=True)
        self.ds_hinh = DsLoi(f)
        self.ds_hinh.pack(fill="x")

    def ds(self, cha):
        x = DsLoi(cha)
        x.pack(fill="x", pady=(0, 4))
        return x

    @staticmethod
    def dat_mau(t):
        for m, c in NEN.items():
            t.tag_configure(m, background=c, foreground=MAU[m])
        t.tag_raise(CS.CAM)
        t.tag_raise("sel")

    def ve(self):
        """Tô chữ và liệt kê chỗ vướng của video đang chọn."""
        a = self.app
        idx = a.sel_idx()
        r = a.rows[idx[0]] if idx and idx[0] < len(a.rows) else None
        tat_ca = soi_dong(a.cfg, r) if r else []
        bo, seg = set(a.cfg["soi_bo"]), a.cur_seg.get()
        con, da = sorted((x for x in tat_ca if khoa(r, x[1]) not in bo), key=lambda x: x[1].muc != CS.CAM), [x for x in tat_ca if khoa(r, x[1]) in bo]
        for t, o in ((a.t_voice, DOC), (a.t_title, (seg, "title")), (a.t_desc, (seg, "desc"))):
            for m in NEN:
                t.tag_remove(m, "1.0", "end")
            to_chu(t, [x for q, x in con if q == o])
        nhieu = a.nhieu_phan()
        for khung, loc in ((self.ds_hinh, lambda o: o == HINH), (a.ds_doc, lambda o: o == DOC), (a.ds_chu, lambda o: o not in (HINH, DOC))):
            gop = {}                                               # một cụm nằm ở nhiều ô thì gộp thành một dòng
            for o, x in con:
                if loc(o):
                    gop.setdefault(x, []).append(o)
            khung.dat([(self.cau(o, x, nhieu), MAU[x.muc], "Vẫn dùng", functools.partial(self.cho_dung, r, x)) for x, o in gop.items()])
        cum = {CS.khoa(x): x.muc for _, x in con}
        cam = sum(m == CS.CAM for m in cum.values())
        xem, co = len(cum) - cam, r and a.co_chu(r)
        chu = ", ".join([*([f"{cam} chỗ bị cấm (tô đỏ)"] if cam else []), *([f"{xem} chỗ cần xem lại (tô cam)"] if xem else [])])
        chu = f"Soi quy định TikTok: {chu}. " + ("Còn chỗ bị cấm thì app chưa xuất video này." if cam else "Đúng với sản phẩm của bạn thì bấm «Vẫn dùng».") if con else "Soi quy định TikTok: chưa thấy chỗ nào vướng." if co else ""
        cum = list(dict.fromkeys(f"«{x.cum}»" for _, x in da if x.cum))
        self.lbl.configure(text=chu + (f" Bạn đã cho dùng {', '.join(cum[:4])}{'…' if len(cum) > 4 else ''}." if cum else ""), foreground=GD.DO if cam else GD.CAM if xem else GD.XANH_CHU)
        self.btn_lai.pack(side="right", anchor="n", padx=(px(8), 0), before=self.lbl) if da else self.btn_lai.pack_forget()

    @staticmethod
    def cau(ds, x, nhieu=True):
        """Câu báo cho cụm x nằm ở các ô ds."""
        o = ", ".join(cho_o(o, nhieu) for o in ds)
        cho = "Trong hình: " + x.cum if ds[0] == HINH else f"«{x.cum}» ở {o}" if x.cum else o[:1].upper() + o[1:]
        return f"{'Bị cấm' if x.muc == CS.CAM else 'Xem lại'}: {cho}. {x.vi_sao[:1].upper()}{x.vi_sao[1:]}. Cách sửa: {x.sua}."

    def cho_dung(self, r, x):
        """Người dùng đã xem và vẫn muốn dùng. Chữ thì áp dụng cho mọi video trong bảng, hình thì chỉ cho video r."""
        hinh = x.ma == "hinh"
        if x.muc == CS.CAM and not messagebox.askyesno("Cảnh TikTok cấm" if hinh else "Chữ TikTok cấm", f"«{x.cum}»: {x.vi_sao}.\n\nĐăng video có {'cảnh' if hinh else 'chữ'} này thì dễ bị gỡ video, trừ điểm tài khoản. Chỉ giữ lại khi bạn chắc là "
                                                       f"{'AI nhìn nhầm' if hinh else 'app bắt nhầm'}.\n\nVẫn dùng cho {'riêng video này' if hinh else 'mọi video trong bảng'}?", icon="warning", default="no"):
            return
        self.nho([(r, x)])

    def nho(self, ds):
        """ds: [(video, Loi)]"""
        self.app.cfg["soi_bo"] = list(dict.fromkeys([*self.app.cfg["soi_bo"], *(khoa(r, x) for r, x in ds)]))
        self.app.refresh_table()
        self.ve()

    def soi_lai(self):
        """Bỏ những cụm đã cho dùng ở video đang chọn."""
        idx = self.app.sel_idx()
        cua = {khoa(r, x) for r in [self.app.rows[idx[0]]] for _, x in soi_dong(self.app.cfg, r)} if idx else set()
        self.app.cfg["soi_bo"] = [k for k in self.app.cfg["soi_bo"] if k not in cua]
        self.app.refresh_table()
        self.ve()

    def to_ds(self, t):
        """Tô chỗ vướng trong ô danh sách (mỗi dòng một nội dung). Trả về số dòng có từ bị cấm."""
        chu, dau, cam, bo = t.get("1.0", "end-1c"), 0, 0, set(self.app.cfg["soi_bo"])
        for m in NEN:
            t.tag_remove(m, "1.0", "end")
        for dong in chu.split("\n"):
            ds = [x for x in CS.soi(dong) if CS.khoa(x) not in bo] if dong.strip() else ()
            to_chu(t, ds, dong, dau)
            cam += any(x.muc == CS.CAM for x in ds)
            dau += len(dong) + 1
        return cam

    def viec(self, kq):
        """Chữ đã đủ, sắp sang bước sau: còn từ bị cấm thì nút xanh dẫn tới chỗ đó trước."""
        cam, xem = self.dem(), self.dem(CS.XEM)
        if cam:
            return f"Sửa {cam} video vướng quy định", self.toi, f"{cam} video có từ TikTok cấm (dòng đỏ). Còn từ đó thì app giữ lại, không xuất video đó.", GD.DO
        return (*kq[:2], f"{xem} video có chữ cần xem lại (tô cam). Đúng với sản phẩm của bạn thì bấm «Vẫn dùng», không thì sửa.", GD.CAM) if xem else kq

    def toi(self, muc=CS.CAM):
        """Mở video còn vướng, đưa con trỏ tới đúng chỗ. Đang ở video có lỗi thì ở lại video đó."""
        a = self.app
        dau = (a.sel_idx() or [0])[0]
        for n in range(len(a.rows)):
            r = a.rows[(dau + n) % len(a.rows)]
            ds = [x for x in self.con(r) if x[1].muc == muc]
            if ds:
                break
        else:
            return
        a.chon_dong(r)
        a.open_row()
        o, x = ds[0]
        if o[0] in E.SEGS and a.cur_seg.get() != o[0]:
            a.cur_seg.set(o[0])
            a.on_seg_change()
        t = {"voice": a.t_voice, "title": a.t_title, "desc": a.t_desc}.get(o[1])
        a.update_idletasks()
        a.sc_chu.hien(self.fr_tren if t is None or o == DOC else a.fr_chu)
        if t is not None:
            t.focus_set()
            for a1, b1 in vi_tri(t.get("1.0", "end-1c"), x.cum)[:1]:
                t.mark_set("insert", f"1.0+{b1}c")
                t.see(f"1.0+{a1}c")

    # ---- bước Xuất
    def o_xuat(self, cha):
        g = GD.group(cha, "Soi quy định TikTok")
        h = ttk.Frame(g)
        h.pack(fill="x")
        self.btn_sua = ttk.Button(h, text="Tới chỗ đó", command=lambda: self.toi(CS.CAM if self.dem() else CS.XEM))
        self.lbl_x = note(h, "", width=1)
        self.lbl_x.pack(side="left", fill="x", expand=True)
        note(g, NHAC).pack(fill="x", pady=(px(4), 0))
        return g

    def tong(self):
        """Kết quả soi cả bảng ở bước Xuất."""
        n, cam, xem = sum(map(self.app.co_chu, self.app.rows)), self.dem(), self.dem(CS.XEM)
        chu = f"{cam} video có từ TikTok cấm (dòng đỏ). App không xuất video còn từ bị cấm." if cam else ""
        chu += (" " if cam else "") + f"{xem} video có chữ cần xem lại, lúc xuất app sẽ hỏi." if xem else ""
        self.lbl_x.configure(text=chu or (f"Đã soi chữ của {n} video, chưa thấy chỗ nào vướng." if n else "Chưa có chữ nào để soi."), foreground=GD.DO if cam else GD.CAM if xem else GD.XANH_CHU if n else GD.MO)
        self.btn_sua.pack(side="right", anchor="n", padx=(px(8), 0), before=self.lbl_x) if cam or xem else self.btn_sua.pack_forget()

    def loc(self, idx, im=False):
        """Các dòng được xuất trong idx. Dòng còn từ bị cấm thì giữ lại; chữ cần xem lại thì hỏi một lần. im: đang chạy một mạch, không hỏi, chỉ ghi nhật ký."""
        a = self.app
        cam = {i: ds for i in idx if (ds := self.cam(a.rows[i]))}
        for i, ds in cam.items():
            a.log_line(f"{os.path.basename(a.rows[i]['video'])}: giữ lại, chưa xuất vì có từ TikTok cấm: " + ", ".join(dict.fromkeys(f"«{x.cum}» ({cho_o(o)})" for o, x in ds)))
        con = [i for i in idx if i not in cam]
        if not con:
            chu = f"{'Video này' if len(cam) == 1 else f'Cả {len(cam)} video'} có từ TikTok cấm nên app chưa xuất."
            a.cau["run"] = f"{chu} Sửa chỗ tô đỏ ở bước Kịch bản rồi xuất.", GD.DO
            if im:
                a.ve_luong()
            else:
                o, x = next(iter(cam.values()))[0]
                messagebox.showwarning("Chưa xuất", f"{chu}\n\n«{x.cum}» ở {cho_o(o)}: {x.vi_sao}.\nCách sửa: {x.sua}.")
                self.toi()
            return []
        xem, canh = {}, []                                         # xem: chữ, hỏi gộp cho cả bảng · canh: hình, hỏi theo từng video
        for i in con:
            r = a.rows[i]
            for x in {khoa(r, x): x for _, x in self.con(r)}.values():
                if x.ma == "hinh":
                    canh.append((r, x))
                else:
                    xem.setdefault(CS.khoa(x), [r, x, 0])[2] += 1
        if im:
            if xem:
                a.log_line("Nên xem lại trước khi đăng: " + ", ".join(f"«{x.cum}» ({n} video)" for _, x, n in xem.values()))
            for r, x in canh:
                a.log_line(f"{os.path.basename(r['video'])}: nên xem lại hình trước khi đăng, có {x.cum}")
            return con
        them = lambda ds: "\n".join(ds[:8]) + (f"\n… và {len(ds) - 8} chỗ nữa" if len(ds) > 8 else "")
        for ds, ten, dau, hoi, chon in (
                ([f"•  «{x.cum}» ({n} video): {x.vi_sao}" if x.cum else f"•  {n} video: {x.vi_sao}" for _, x, n in xem.values()], "Xem lại trước khi xuất", "TikTok chỉ cho dùng những chữ này khi đúng sự thật:",
                 "Tất cả đều đúng với sản phẩm của bạn thì bấm Yes để xuất. Chưa chắc thì bấm No để sửa.", [(r, x) for r, x, _ in xem.values()]),
                ([f"•  {os.path.basename(r['video'])}: {x.cum}. {x.vi_sao}" for r, x in canh], "Xem lại hình trước khi xuất", "AI thấy trong hình có thứ dễ làm video bị phạt:",
                 "Bạn đã mở từng video này ra xem và thấy ổn thì bấm Yes để xuất. Chưa xem thì bấm No.", canh)):
            if ds and not messagebox.askyesno(ten, f"{dau}\n\n{them(ds)}\n\n{hoi}", **({"icon": "warning", "default": "no"} if chon is canh else {})):
                self.toi(CS.XEM)
                return []
            if ds:
                self.nho(chon)
        return con
