"""Bộ giao diện cho Windows: cỡ chữ, màu, nút bo góc. Chỉ đổi cách hiện, không đụng cách app chạy (Mac giữ giao diện gốc)."""
import ctypes, os, sys
from tkinter import ttk, font as tkfont
from PIL import Image, ImageDraw, ImageTk

WIN = sys.platform == "win32"
NEN, TRANG, VIEN = "#f4f6f8", "#ffffff", "#c9d1d9"
CHU, MO, XANH_CHU, DO = "#1c2733", "#55616e", "#067a43", "#b91c1c"
XANH, XANH_DAM, XANH_NHAT = "#0a8f4f", "#08733f", "#d5efe1"
K = 1.0                                                             # độ phóng màn hình (1.25 = 125%)


def px(n):
    return max(1, round(n * K))


def net():
    """Gọi trước khi tạo cửa sổ: báo Windows đừng phóng ảnh app lên, chữ mới nét trên màn hình 125% / 150%."""
    global K
    if WIN:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            K = max(1.0, float(os.environ.get("POPUP_DPI") or ctypes.windll.user32.GetDpiForSystem()) / 96)
        except (OSError, AttributeError, ValueError):
            K = 1.0


def uu_tien():
    """Cho luồng giao diện được chạy trước các luồng dựng video, để lúc máy xuất hết sức bấm nút vẫn ăn ngay.
    Đừng hạ mức ưu tiên của ffmpeg thay cho cách này: máy đang bận việc khác thì ffmpeg gần như đứng hẳn."""
    if WIN:
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentThread.restype, k.SetThreadPriority.argtypes = ctypes.c_void_p, (ctypes.c_void_p, ctypes.c_int)
        k.SetThreadPriority(k.GetCurrentThread(), 2)


def _bo(w, h, r, nen, vien=None, day=1.0):
    """Hình chữ nhật bo góc, vẽ to gấp 4 rồi thu nhỏ cho mịn."""
    s = 4
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * s - 1, h * s - 1], r * s, fill=nen, outline=vien, width=round(day * s) if vien else 0)
    return im.resize((w, h), Image.LANCZOS)


def _dau(bat, tron, nen, vien, mau="#ffffff"):
    """Ô tích / nút tròn, chừa khoảng trống bên phải để không dính chữ."""
    s, n = 4, px(17)
    im = Image.new("RGBA", ((n + px(7)) * s, n * s), (0, 0, 0, 0))
    d, a = ImageDraw.Draw(im), n * s - 1
    if tron:
        d.ellipse([0, 0, a, a], fill=nen, outline=vien, width=round(1.4 * K * s))
        if bat:
            q = a * 0.29
            d.ellipse([q, q, a - q, a - q], fill=mau)
    else:
        d.rounded_rectangle([0, 0, a, a], 4 * K * s, fill=nen, outline=vien, width=round(1.4 * K * s))
        if bat:
            d.line([(a * .24, a * .52), (a * .43, a * .71), (a * .77, a * .31)], fill=mau, width=round(2.1 * K * s), joint="curve")
    return im.resize((n + px(7), n), Image.LANCZOS)


def _mui_ten(mau):
    s, n = 4, px(11)
    im = Image.new("RGBA", ((n + px(8)) * s, n * s), (0, 0, 0, 0))
    a = n * s
    ImageDraw.Draw(im).line([(a * .14, a * .34), (a * .5, a * .7), (a * .86, a * .34)], fill=mau, width=round(1.6 * K * s), joint="curve")
    return im.resize((n + px(8), n), Image.LANCZOS)


def ap(root):
    """Áp giao diện cho cả app. Gọi ngay sau khi tạo cửa sổ, trước khi dựng các nút."""
    if not WIN:
        return
    if os.environ.get("POPUP_DPI"):
        root.tk.call("tk", "scaling", 96 * K / 72)                  # thử giao diện ở độ phóng khác
    st, kho = ttk.Style(root), []
    root._anh_giao_dien = kho                                       # giữ ảnh, nếu không Tk sẽ xoá mất
    st.theme_use("clam")
    for ten in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(ten).configure(family="Segoe UI", size=10)

    def anh(im, nen=NEN):
        """Trải lên nền đặc: Tk vẽ ảnh trong suốt rất chậm, mà nền app chỉ có một màu."""
        mat = Image.new("RGB", im.size, nen)
        mat.paste(im, (0, 0), im)
        kho.append(ImageTk.PhotoImage(mat, master=root))
        return kho[-1]

    def o(ten, goc, *trang_thai, vien=6, dem=2, nho=24, **kw):
        st.element_create(ten, "image", anh(goc), *[(*t[:-1], anh(t[-1])) for t in trang_thai], border=px(vien), padding=px(dem),
                          width=px(nho), height=px(nho), sticky="nswe", **kw)

    root.configure(bg=NEN)
    st.configure(".", background=NEN, foreground=CHU, bordercolor=VIEN, lightcolor=NEN, darkcolor=NEN, troughcolor="#e3e8ed",
                 focuscolor=XANH, selectbackground="#b7e0c9", selectforeground=CHU, insertcolor=CHU)
    st.map(".", foreground=[("disabled", "#98a2ad")])

    # nút thường, nút chính, nút chọn phần
    n, r = px(24), px(5)
    d, c = px(130), px(44)                                         # ảnh to sẵn, Tk khỏi phải lát nhiều miếng nhỏ
    o("G.nut", _bo(d, c, r, TRANG, VIEN, K), ("disabled", _bo(d, c, r, "#edf0f3", "#dde2e7", K)),
      ("pressed", _bo(d, c, r, "#dfe5ea", "#a9b4bf", K)), ("active", _bo(d, c, r, "#eef3f6", "#a9b4bf", K)))
    o("G.chinh", _bo(d, c, r, XANH), ("disabled", _bo(d, c, r, "#a9b8b0")), ("pressed", _bo(d, c, r, "#065c32")), ("active", _bo(d, c, r, XANH_DAM)))
    o("G.phan", _bo(d, c, r, TRANG, VIEN, K), ("selected", _bo(d, c, r, XANH)), ("active", _bo(d, c, r, "#e6f4ec", "#8cc7a7", K)))
    for ten, nen in (("TButton", "G.nut"), ("Chinh.TButton", "G.chinh")):
        st.layout(ten, [(nen, {"sticky": "nswe", "children": [("Button.focus", {"sticky": "nswe", "children": [
            ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})]})])
    st.configure("TButton", padding=(px(8), px(2)), anchor="center", width="")
    st.configure("Chinh.TButton", padding=(px(14), px(4)), foreground="white", font=("Segoe UI", 11, "bold"), focuscolor="#bfe8d0")
    st.map("Chinh.TButton", foreground=[("disabled", "#eef2f0")])
    st.layout("Phan.TRadiobutton", [("G.phan", {"sticky": "nswe", "children": [("Radiobutton.padding", {"sticky": "nswe", "children": [
        ("Radiobutton.label", {"sticky": "nswe"})]})]})])
    st.configure("Phan.TRadiobutton", padding=(px(14), px(4)), font=("Segoe UI", 10, "bold"))
    st.map("Phan.TRadiobutton", foreground=[("selected", "white")])

    # ô tích, nút tròn
    for ten, kieu, tron in (("G.tich", "TCheckbutton", False), ("G.tron", "TRadiobutton", True)):
        st.element_create(ten, "image", anh(_dau(False, tron, TRANG, "#8b97a3")),
                          ("selected", "disabled", anh(_dau(True, tron, "#a9b8b0", "#a9b8b0"))), ("disabled", anh(_dau(False, tron, "#edf0f3", "#cfd6dd"))),
                          ("selected", anh(_dau(True, tron, XANH, XANH))), ("active", anh(_dau(False, tron, "#e6f4ec", XANH))), sticky="")
        goc = kieu[1:]
        st.layout(kieu, [(goc + ".padding", {"sticky": "nswe", "children": [(ten, {"side": "left", "sticky": ""}), (goc + ".focus", {
            "side": "left", "sticky": "w", "children": [(goc + ".label", {"sticky": "nswe"})]})]})])
        st.configure(kieu, padding=(0, px(2)))
        st.map(kieu, background=[("active", NEN)])

    # ô nhập, ô chọn
    o("G.o", _bo(d, c, px(4), TRANG, VIEN, K), ("disabled", _bo(d, c, px(4), "#edf0f3", "#dde2e7", K)), ("focus", _bo(d, c, px(4), TRANG, XANH, 1.6 * K)),
      ("active", _bo(d, c, px(4), TRANG, "#94a1ad", K)), vien=5)
    st.element_create("G.muiten", "image", anh(_mui_ten("#46525e"), TRANG), ("disabled", anh(_mui_ten("#aab4bd"), "#edf0f3")), sticky="")
    st.layout("TEntry", [("G.o", {"sticky": "nswe", "children": [("Entry.padding", {"sticky": "nswe", "children": [("Entry.textarea", {"sticky": "nswe"})]})]})])
    st.layout("TCombobox", [("G.o", {"sticky": "nswe", "children": [("G.muiten", {"side": "right", "sticky": "ns"}), (
        "Combobox.padding", {"expand": "1", "sticky": "nswe", "children": [("Combobox.textarea", {"sticky": "nswe"})]})]})])
    st.configure("TEntry", padding=(px(4), px(2)))
    st.configure("TCombobox", padding=(px(4), px(2)))
    st.map("TCombobox", selectbackground=[("readonly", TRANG)], selectforeground=[("readonly", CHU)])

    # tab
    def tab(nen, vach):
        im = _bo(px(120), px(30), px(4), nen, None)
        if vach:
            ImageDraw.Draw(im).rectangle([0, px(27), px(120), px(30)], fill=XANH)
        return im
    o("G.tab", tab(NEN, False), ("selected", tab(TRANG, True)), ("active", tab("#e6ebef", False)), vien=5, nho=30)
    st.layout("TNotebook.Tab", [("G.tab", {"sticky": "nswe", "children": [("Notebook.padding", {"sticky": "nswe", "children": [("Notebook.label", {"sticky": ""})]})]})])
    st.configure("TNotebook", background=NEN, borderwidth=1, tabmargins=(0, 0, 0, 0))
    st.configure("TNotebook.Tab", padding=(px(9), px(4)), foreground=MO, font=("Segoe UI", 10, "bold"))
    st.map("TNotebook.Tab", foreground=[("selected", XANH_CHU), ("active", CHU)], padding=[("selected", (px(9), px(4)))], expand=[("selected", (0, 0, 0, 0))])

    # khung nhóm, bảng, thanh cuộn, thanh tiến độ, thanh kéo
    st.configure("TLabelframe", bordercolor=VIEN, lightcolor=NEN, darkcolor=NEN, relief="groove", borderwidth=1)
    st.configure("TLabelframe.Label", foreground=CHU, font=("Segoe UI", 10, "bold"))
    st.configure("Treeview", background=TRANG, fieldbackground=TRANG, foreground=CHU, rowheight=px(28), bordercolor=VIEN, lightcolor=TRANG, darkcolor=TRANG)
    st.map("Treeview", background=[("selected", "#bfe3cf")], foreground=[])  # không ép màu chữ, để dòng lỗi vẫn đỏ khi được chọn
    st.configure("Treeview.Heading", background="#e6ebef", foreground=CHU, relief="flat", padding=(px(6), px(5)), font=("Segoe UI", 10, "bold"))
    st.map("Treeview.Heading", background=[("active", "#dbe2e8")])
    for huong, w, h, cung in (("Vertical", 12, 34, "ns"), ("Horizontal", 34, 12, "we")):
        d1, c1 = (w, 400) if h > w else (400, h)                     # nội dung vừa khung thì ẩn thanh cuộn
        o(f"G{huong}.thumb", _thanh(d1, c1, "#b4bec8"), ("disabled", _thanh(d1, c1, NEN)), ("pressed", _thanh(d1, c1, "#7d8995")), ("active", _thanh(d1, c1, "#98a4b0")), vien=5, dem=0, nho=12)
        o(f"G{huong}.trough", Image.new("RGBA", (px(d1), px(c1)), NEN), vien=0, dem=0, nho=12)
        st.configure(f"{huong}.TScrollbar", background=NEN, troughcolor=NEN, bordercolor=NEN)
        st.layout(f"{huong}.TScrollbar", [(f"G{huong}.trough", {"sticky": cung, "children": [(f"G{huong}.thumb", {"expand": "1", "sticky": "nswe"})]})])
    st.configure("TProgressbar", background=XANH, bordercolor="#dbe2e8", lightcolor=XANH, darkcolor=XANH, troughcolor="#e3e8ed", thickness=px(12))
    st.element_create("GKeo.trough", "image", anh(_ranh()), border=(px(4), 0), padding=0, width=px(20), sticky="we")
    st.element_create("GKeo.slider", "image", anh(_nut_keo(XANH)), ("active", anh(_nut_keo(XANH_DAM))), sticky="")
    st.layout("Horizontal.TScale", [("GKeo.trough", {"sticky": "we", "children": [("GKeo.slider", {"side": "left", "sticky": ""})]})])
    st.configure("TSeparator", background=VIEN)

    # các ô kiểu cũ của Tk (Text, Listbox, Canvas, cửa sổ con)
    for ten, gt in (("*Text.relief", "flat"), ("*Text.background", TRANG), ("*Text.foreground", CHU), ("*Text.highlightThickness", px(1)), ("*Text.highlightBackground", VIEN),
                    ("*Text.highlightColor", XANH), ("*Text.padX", px(7)), ("*Text.padY", px(5)), ("*Text.selectBackground", "#b7e0c9"), ("*Text.selectForeground", CHU),
                    ("*Text.insertBackground", CHU), ("*Listbox.relief", "flat"), ("*Listbox.background", TRANG), ("*Listbox.foreground", CHU), ("*Listbox.highlightThickness", px(1)),
                    ("*Listbox.highlightBackground", VIEN), ("*Listbox.highlightColor", XANH), ("*Listbox.selectBackground", "#bfe3cf"), ("*Listbox.selectForeground", CHU),
                    ("*Listbox.activeStyle", "none"), ("*Canvas.background", NEN), ("*Toplevel.background", NEN)):
        root.option_add(ten, gt)


def _thanh(w, h, mau):
    im = Image.new("RGBA", (px(w), px(h)), (0, 0, 0, 0))
    a, b = (px(w) - px(4), px(h)) if h > w else (px(w), px(h) - px(4))
    im.paste(_bo(a, b, min(a, b) // 2, mau), (px(2), 0) if h > w else (0, px(2)))
    return im


def _ranh():
    im = Image.new("RGBA", (px(300), px(18)), (0, 0, 0, 0))
    im.paste(_bo(px(300), px(6), px(3), "#cfd7de"), (0, px(6)))
    return im


def _nut_keo(mau):
    im = _ranh().crop((px(50), 0, px(50) + px(18), px(18)))
    nut = _bo(px(18), px(18), px(9), mau, TRANG, 2 * K)
    im.paste(nut, (0, 0), nut)
    return im
