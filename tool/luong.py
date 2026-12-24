"""Khung của luồng làm việc: thanh 5 bước nối nhau ở trên cùng và chồng trang của từng bước. Mỗi bước làm gì thì xem app.py và tu_dong.py."""
import tkinter as tk
from tkinter import ttk, font as tkfont
from PIL import Image, ImageDraw, ImageTk
import giao_dien as GD
from giao_dien import px

BUOC = {"video": "Video", "content": "Kịch bản", "popup": "Popup", "set": "Cài đặt", "run": "Xuất"}
THU_TU = list(BUOC)


def ke(buoc, them=1):
    """Bước ngay sau (hoặc trước, them=-1), "" nếu đã ở đầu mút."""
    i = THU_TU.index(buoc) + them
    return THU_TU[i] if 0 <= i < len(THU_TU) else ""


class Trang(ttk.Frame):
    """Mỗi lúc hiện một trang. Dùng như Notebook nhưng không có hàng tab, vì đã có thanh bước."""
    def __init__(self, cha, doi):
        super().__init__(cha)
        self.dang, self.doi = None, doi

    def select(self, trang=None):
        if trang is None:
            return str(self.dang)
        if trang is not self.dang:
            if self.dang:
                self.dang.pack_forget()
            self.dang = trang
            trang.pack(fill="both", expand=True)
            self.doi()


class ThanhBuoc(tk.Canvas):
    """Năm mũi tên nối nhau, bấm vào bước nào thì mở bước đó. xong / loi: tập các bước đã qua / đang thiếu gì đó."""
    CAO, MUI = 58, 15

    def __init__(self, cha, bam):
        super().__init__(cha, height=px(self.CAO), highlightthickness=0, cursor="hand2", **({"bg": GD.NEN} if GD.WIN else {}))
        self.bam, self.dang, self.xong, self.loi, self.phu, self.re, self._cu = bam, "video", set(), set(), {}, "", None
        self.chu, self.nho = tkfont.Font(self, family="Segoe UI", size=12, weight="bold"), tkfont.Font(self, family="Segoe UI", size=9)
        self.bind("<Configure>", lambda e: self.ve())
        self.bind("<ButtonRelease-1>", lambda e: 0 <= e.y < self.winfo_height() and self.bam(self.o(e.x)))
        self.bind("<Motion>", lambda e: self._ren(self.o(e.x)))
        self.bind("<Leave>", lambda e: self._ren(""))

    def o(self, x):
        return THU_TU[max(0, min(len(THU_TU) - 1, int(x * len(THU_TU) / max(1, self.winfo_width()))))]

    def _ren(self, buoc):
        if buoc != self.re:
            self.re = buoc
            self.ve()

    def dat(self, dang, xong, loi, phu):
        self.dang, self.xong, self.loi, self.phu = dang, set(xong), set(loi), dict(phu)
        self.ve()

    def mau(self, b):
        """(nền, viền, chữ, chữ nhỏ, nền ô số, chữ trong ô số)"""
        if b == self.dang:
            return GD.XANH, GD.XANH, "#ffffff", "#e3f5ea", "#ffffff", GD.XANH_CHU
        nen, vien = (GD.XANH_NHAT, "#9fd3b6") if b in self.xong else (GD.TRANG, GD.VIEN)
        if b == self.re:
            nen = "#c4e7d3" if b in self.xong else "#e9f3ee"
        if b in self.loi:
            return nen, vien, GD.CHU, GD.DO, GD.DO, "#ffffff"
        return (nen, vien, GD.XANH_CHU, GD.XANH_CHU, GD.XANH, "#ffffff") if b in self.xong else (nen, vien, GD.CHU, GD.MO, "#e3e8ed", GD.MO)

    def ve(self):
        w, h = self.winfo_width(), self.winfo_height()
        nay = (w, h, self.dang, sorted(self.xong), sorted(self.loi), self.phu, self.re)
        if w < 50 or nay == self._cu:                              # chưa hiện, hoặc không có gì đổi
            return
        self._cu = nay
        s, n, m = 3, len(THU_TU), px(self.MUI)
        nen = self.winfo_rgb(self.cget("bg"))
        im = Image.new("RGB", (w * s, h * s), tuple(v >> 8 for v in nen))
        d, H = ImageDraw.Draw(im), h * s - 1
        khe, moi = px(5) * s, (w - m) * s / n
        for i, b in enumerate(THU_TU):
            a, z, mui = i * moi, (i + 1) * moi - khe, m * s
            hinh = [(a, 0), (z, 0), (z + mui, H / 2), (z, H), (a, H)] + ([(a + mui, H / 2)] if i else [])
            nen, vien = self.mau(b)[:2]
            d.polygon(hinh, fill=nen)
            d.line(hinh + hinh[:2], fill=vien, width=round(1.2 * GD.K * s), joint="curve")
        self._anh = ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS), master=self)
        self.delete("all")
        self.create_image(0, 0, image=self._anh, anchor="nw")
        for i, b in enumerate(THU_TU):
            _, _, chu, nho, o_nen, o_chu = self.mau(b)
            ten, phu, r = BUOC[b], self.phu.get(b, ""), px(11)
            giua = (i * moi + (px(self.MUI) * s if i else 0) + (i + 1) * moi - khe + px(self.MUI) * s * .6) / 2 / s
            cho = moi / s - px(self.MUI) * 2 - px(8)
            while phu and self.nho.measure(phu) > cho and len(phu) > 4:
                phu = phu[:-2].rstrip(" ,·…") + "…"
            x, y = giua - (self.chu.measure(ten) + 2 * r + px(7)) / 2, h * (.34 if phu else .5)
            self.create_oval(x, y - r, x + 2 * r, y + r, fill=o_nen, outline=o_nen)
            self.create_text(x + r, y, text="!" if b in self.loi and b != self.dang else "✓" if b in self.xong and b != self.dang else str(i + 1), fill=o_chu, font=("Segoe UI", 10, "bold"))
            self.create_text(x + 2 * r + px(7), y, text=ten, fill=chu, font=self.chu, anchor="w")
            if phu:
                self.create_text(giua, h * .76, text=phu, fill=nho, font=self.nho)
