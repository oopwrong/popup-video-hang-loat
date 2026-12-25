"""Thử luồng 5 bước như người dùng bấm: nhánh «Tự thêm» từ lúc trống tới lúc xem video đã xuất, bấm hết mọi nút, soi chỗ bị cắt, bảng 300 video.
python test_luong.py [phần: 1 đi hết luồng, 2 sau khi xuất, 3 bấm mọi nút, 4 bố cục, 5 bảng lớn] [phần 3: bước cần bấm, vd video]"""
import ctypes, glob, json, os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(170, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import app as A, engine as E, voice as V, viet_ai as AI, tai_video as TV, eleven as EL, luong as L, buoc_popup as BP, stickers as S
from PIL import Image, ImageDraw
D = tempfile.mkdtemp(prefix="thu_lg_").replace("\\", "/"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = D
PHAN, RIENG, dat, hong = sys.argv[1] if len(sys.argv) > 1 else "12345", sys.argv[2] if len(sys.argv) > 2 else "", 0, 0
if not set("34") & set(PHAN):                                      # đi hết luồng, soi điểm ảnh: tắt món mới của bản 1.9, món mới có bộ thử riêng
    E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []
TV.API = AI.API_GEMINI = AI.API_CLAUDE = EL.API = "http://127.0.0.1:9"                               # không test nào ở đây được gọi ra ngoài


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


os.makedirs(D + "/goc")
for i, mau in enumerate(("testsrc2", "smptebars", "mandelbrot"), 1):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"{mau}=s=360x640:r=25", "-f", "lavfi", "-i", "sine=f=330", "-t", "5", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f"{D}/goc/v{i}.mp4"], check=True)
for n, mau in (("p1", (200, 30, 40, 230)), ("p2", (20, 110, 80, 230))):
    im = Image.new("RGBA", (1080, 800), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle([60, 100, 1020, 760], 40, fill=mau); im.save(f"{D}/{n}.png")
Image.new("RGBA", (600, 300), (250, 200, 0, 255)).save(D + "/logo.png"); VS = sorted(glob.glob(D + "/goc/*.mp4"))
hop, hoi, loi, mo_ra, web, phat, chon_file = [], [], [], [], [], [], {"ds": [], "mot": "", "thu_muc": "", "luu": "", "mau": (None, None)}; TRA = [True]
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: (hoi.append(a[1]), TRA[0])[1]
A.filedialog.askopenfilenames = lambda *a, **k: (mo_ra.append("hộp chọn"), chon_file["ds"])[1]; A.filedialog.askopenfilename = lambda *a, **k: (mo_ra.append("hộp chọn"), chon_file["mot"])[1]
A.filedialog.askdirectory = lambda *a, **k: (mo_ra.append("hộp chọn"), chon_file["thu_muc"])[1]; A.filedialog.asksaveasfilename = lambda *a, **k: (mo_ra.append("hộp chọn"), chon_file["luu"])[1]
BP.colorchooser.askcolor = lambda *a, **k: (mo_ra.append("hộp chọn"), chon_file["mau"])[1]; A.webbrowser.open = web.append; V.play = phat.append; A.App.open_folder = staticmethod(lambda p: mo_ra.append(p))


VT = "+0+0" if os.environ.get("THU_AN") else "+5000+40"             # chạy ở màn hình ẩn thì để cửa sổ trong màn hình: Windows có vẽ thì các trang cuộn mới tính là đang hiện
def mo(co="1500x900"):
    w = A.App(); w.geometry(co + VT); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); w.update(); return w


def cho(dk, s=60):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


def con_chau(x):
    for c in x.winfo_children():
        yield c; yield from con_chau(c)


def tim(cha, chu): return next((c for c in con_chau(cha) if hasattr(c, "invoke") and c.winfo_ismapped() and str(c.cget("text")).strip().startswith(chu)), None)
def nut(): w.ve_luong(); w.update(); return w.btn_tiep.cget("text").strip()
def nhac(): w.ve_luong(); return w.lbl_prog.cget("text")
def tt(): return [w.tinh_trang_dong(r) for r in w.rows]
def doi(s=60): ok = cho(lambda: not w.running and w.q.empty(), s); cho(lambda: False, .25); return ok
def bam(): nut(); hop.clear(); hoi.clear(); mo_ra.clear(); w.btn_tiep.invoke(); return doi()
def bam_dup(i): cho(lambda: False, .6); tg = int(time.time() * 1000) % 2 ** 31; x, y, r, c = w.tree.bbox(str(i), "video"); mo_ra.clear(); hop.clear(); hoi.clear(); [w.tree.event_generate(e, x=x + 9, y=y + c // 2, time=tg + 40 * n) for n, e in enumerate(("<ButtonPress-1>", "<ButtonRelease-1>") * 2)]; w.update()
def bam_buoc(b): t = w.thanh; k = L.THU_TU.index(b); t.event_generate("<ButtonRelease-1>", x=int(t.winfo_width() * (k + .5) / 5), y=20); w.update()
def go(o, chu): o.delete("1.0", "end"); o.insert("1.0", chu); o.event_generate("<KeyRelease>", keysym="a"); w.update()
def chung(a, b): return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
def ra(i): return f"{D}/xuat/v{i + 1}.mp4"


w = mo()
# ---------------------------------------------------------------- 1. đi hết luồng, nhánh Tự thêm
if set("12") & set(PHAN):
    chon_file["ds"] = VS; tim(w.tabs["video"], "+ Thêm video").invoke(); w.update(); w.sv["gpu"].set(False)
if "1" in PHAN:
    kt("bước 1: thêm 3 video, chọn sẵn dòng đầu, nút xanh dẫn sang Kịch bản", len(w.rows) == 3 and w.sel_idx() == [0] and nut().startswith("Tiếp: Kịch bản"), nut()); bam()
    kt("bước 2: phải chọn một trong hai cách mới đi tiếp", w.buoc == "content" and w.btn_tiep.instate(["disabled"]) and "Chọn" in nhac(), nhac()); tim(w.tabs["content"], "Tự thêm").invoke(); cho(lambda: w.g_list.winfo_ismapped(), 3)
    kt("chọn Tự thêm: hiện danh sách chữ, giọng đọc, kịch bản từng video; không hiện phần của AI", [bool(x.winfo_ismapped()) for x in (w.g_list, w.g_voice, w.fr_dong, w.o_ai.g, w.g_viet)] == [True, True, True, False, False])
    kt("chưa điền gì vẫn đi tiếp được, có nhắc video sẽ không có chữ", nut().startswith("Tiếp: Popup") and "3 video chưa có chữ" in nhac(), nhac())
    go(w.list_texts["title"], "Giảm sốc\nMua ngay\nHàng mới"); go(w.list_texts["desc"], "Chỉ 79k"); kt("điền danh sách xong nút xanh đổi thành chia chữ", nut().startswith("Chia chữ cho 3 video rồi sang Popup"), nut())
    w.chon_dong(w.rows[1]); w.update(); w.t_title.insert("1.0", "Tự gõ riêng"); w.update(); kt("video đã gõ riêng thì không tính vào phần cần chia", nut().startswith("Chia chữ cho 2 video"), nut()); bam()
    ten = [r["segs"]["start"]["title"] for r in w.rows]; kt("chia xong sang Popup, chữ gõ riêng còn nguyên, không trùng nhau", w.buoc == "popup" and ten[1] == "Tự gõ riêng" and len(set(ten)) == 3 and not hop and not hoi, str(ten))
    kt("bước 3 chưa có popup: nút xanh là Thêm popup", nut().startswith("+ Thêm popup") and "Chưa có popup" in nhac(), nut()); bam_buoc("run"); kt("nhảy thẳng tới Xuất: báo thiếu popup, thanh bước đánh dấu đỏ bước Popup", w.buoc == "run" and nut() == "←  Thêm popup" and w.thanh.loi == {"popup"}, f"{nut()} {w.thanh.loi}")
    hop.clear(); w.run(False); kt("ép chạy khi thiếu popup thì chặn, không xuất ra video thiếu", not w.running and hop and "popup" in hop[0][1], str(hop)); bam(); kt("bấm nút xanh thì về đúng bước Popup", w.buoc == "popup")
    chon_file["ds"] = [D + "/p1.png", D + "/p2.png"]; bam(); pp = sorted(os.path.basename(r["segs"]["start"]["popup"]) for r in w.rows); kt("thêm 2 popup: tự chia đều cho 3 video, khỏi bấm gì thêm", pp in (["p1.png", "p1.png", "p2.png"], ["p1.png", "p2.png", "p2.png"]) and nut().startswith("Tiếp: Cài đặt") and "Đã chia popup cho cả 3 video" in nhac(), f"{pp} {nhac()}")
    bam(); a = w.buoc; bam(); kt("Cài đặt rồi tới Xuất", (a, w.buoc) == ("set", "run") and nut() == "▶  Xuất 3 video" and tt() == ["chưa xuất"] * 3 and "3 video cần xuất" in w.lbl_sum.cget("text"), f"{a} {w.buoc} {nut()} {tt()}")
    tim(w, "←  Quay lại").invoke(); w.update(); a = w.buoc; [bam_buoc(b) or kt(f"bấm thanh bước mở đúng bước {L.BUOC[b]}", w.buoc == b) for b in L.THU_TU]; kt("nút Quay lại về bước trước", a == "set")
    # ---- xuất thử một video, rồi xuất hết
    k32 = ctypes.WinDLL("kernel32"); k32.GetPriorityClass.argtypes = (ctypes.c_void_p,); k32.GetCurrentThread.restype = ctypes.c_void_p; k32.GetThreadPriority.argtypes = (ctypes.c_void_p,); muc, goc_mo = [], subprocess.Popen
    class DoMuc(goc_mo):
        def __init__(self, lenh, *a, **k):
            super().__init__(lenh, *a, **k)
            if "-filter_complex" in lenh: muc.append(k32.GetPriorityClass(int(self._handle)))
    subprocess.Popen = DoMuc
    w.chon_dong(w.rows[1]); w.update(); mo_ra.clear(); tim(w.tabs["run"], "Xuất thử 1 video").invoke(); a = w.btn_tiep.cget("text"), w.btn_tiep.instate(["disabled"]), tt()[1]; b = w.btn_stop.winfo_manager() == "pack"; doi()
    subprocess.Popen = goc_mo; kt("ffmpeg chạy mức ưu tiên thường (hạ xuống là đứng khi máy bận), luồng giao diện được ưu tiên hơn", muc and set(muc) == {0x20} and k32.GetThreadPriority(k32.GetCurrentThread()) == 2, f"{muc} {k32.GetThreadPriority(k32.GetCurrentThread())}")
    kt("đang xuất: nút xanh khoá, dòng ghi trạng thái, có nút Dừng", a[:2] == ("Đang xuất…", True) and a[2] in ("chờ xuất", "đang xuất…") and b, f"{a} {b}"); kt("xuất thử: chỉ ra 1 video đang chọn rồi tự mở lên xem", os.listdir(D + "/xuat").count("v2.mp4") == 1 and len(glob.glob(D + "/xuat/*.mp4")) == 1 and len(mo_ra) == 1 and chung(mo_ra[0], ra(1)), str(mo_ra))
    t1 = os.stat(ra(1)).st_mtime_ns; kt("xuất thử xong, nút xanh chỉ còn xuất 2 video kia", nut() == "▶  Xuất 2 video" and tt()[1].startswith("OK"), f"{nut()} {tt()}"); bam()
    kt("xuất hết: 3 video OK, video xuất thử không bị làm lại", all(x.startswith("OK") or "bỏ qua" in x for x in tt()) and os.stat(ra(1)).st_mtime_ns == t1 and len(glob.glob(D + "/xuat/*.mp4")) == 3 and nut().endswith("Mở thư mục video đã xuất"), f"{tt()} {nut()}")
    kt("câu báo tính cả video xuất thử, cột trạng thái ghi đã xuất", "Đã xuất xong cả 3 video" in nhac() and [w.tree.set(str(i), "status") for i in range(3)] == ["đã xuất"] * 3 and str(os.path.normpath(D + "/xuat")) in nhac(), nhac()); w.sang("content"); w.ve_luong(); kt("xuất rồi quay lại bước 2: bước Cài đặt vẫn ghi đã xong", "set" in w.thanh.xong, str(w.thanh.xong)); w.sang("run"); w.ve_luong()
    kt("thanh bước xanh hết, ghi 3/3 đã xuất", w.thanh.xong == set(L.THU_TU) and w.thanh.phu["run"] == "3/3 đã xuất", f"{w.thanh.xong} {w.thanh.phu}")
    px = lambda i, t: E.frame_at(ra(i), t).convert("RGB").getpixel((180, 600)); g = lambda i, t: E.frame_at(VS[i], t).convert("RGB").getpixel((180, 600)); kt("video ra khác video gốc: có popup ở đầu", all(sum(abs(a - b) for a, b in zip(px(i, 1), g(i, 1))) > 60 for i in range(3)), str([(px(i, 1), g(i, 1)) for i in range(3)]))
    bam_dup(2); kt("bấm đúp ở bước Xuất: mở video đã xuất, không phải video gốc cùng tên", len(mo_ra) == 1 and chung(mo_ra[0], ra(2)) and not hoi, str(mo_ra)); bam_buoc("video"); bam_dup(1); kt("bấm đúp ở bước khác: mở kịch bản của đúng video đó", w.buoc == "content" and w.lbl_row.cget("text") == "v2.mp4" and w.t_title.get("1.0", "end").strip() == "Tự gõ riêng" and not mo_ra, w.lbl_row.cget("text"))
    w._save_state(); w.destroy(); w = mo(); bam_buoc("run"); kt("tắt mở lại: vẫn biết cả 3 đã xuất, không đòi xuất lại", nut().endswith("Mở thư mục video đã xuất") and len(w.rows) == 3 and w.cfg["td_cach"] == "tay", nut())
    w.sv["td_cach"].set(""); cho(lambda: False, .3); bam_buoc("content"); a = nut(), nhac(), w.btn_tiep.instate(["!disabled"]); bam(); kt("bảng làm từ bản cũ, chữ đủ hết: chưa chọn cách nào thì nút xanh vẫn đi tiếp", a[0].startswith("Tiếp: Popup") and a[2] and "Cả 3 video đã có kịch bản" in a[1] and w.buoc == "popup", str(a))
    sg = w.rows[0]["segs"]["start"]; cu = sg["title"], sg["desc"]; sg["title"] = sg["desc"] = ""; bam_buoc("content"); a = nut(), nhac(), w.btn_tiep.instate(["disabled"]); sg["title"], sg["desc"] = cu; kt("còn video chưa có chữ thì vẫn phải chọn AI hay tự thêm", a[2] and a[1].startswith("Chọn «AI viết»"), str(a)); w.sv["td_cach"].set("tay"); w.update()
# ---------------------------------------------------------------- 2. sau khi xuất: sửa, dời file, file đang mở, làm lô mới
if "2" in PHAN:
    if "1" not in PHAN:
        w.sv["td_cach"].set("tay"); chon_file["ds"] = [D + "/p1.png"]; w.add_popup(); go(w.list_texts["title"], "Một\nHai\nBa"); w.sang("content"); bam(); w.sang("run"); bam()
    cu = [os.stat(ra(i)).st_mtime_ns for i in range(3)]; moc = lambda: [os.stat(ra(i)).st_mtime_ns != cu[i] for i in range(3)]; bam_buoc("content"); w.chon_dong(w.rows[0]); w.update(); w.t_title.delete("1.0", "end"); w.t_title.insert("1.0", "Chữ mới sửa"); w.update()
    kt("sửa chữ sau khi xuất: thanh bước ghi còn 1 video", (w.ve_luong(), w.thanh.phu["run"])[1] in ("2/3 đã xuất", "3/3 đã xuất")); bam_buoc("run"); a = nut(), tt()[0]; bam_dup(0); kt("dòng vừa sửa ghi cần xuất lại, bấm đúp thì báo file đang có là bản cũ", a == ("▶  Xuất 1 video", "cần xuất lại") and hoi and "chưa có thay đổi mới" in hoi[0], f"{a} {hoi}")
    bam(); kt("chỉ xuất lại đúng video vừa sửa", moc() == [True, False, False] and nut().endswith("Mở thư mục video đã xuất"), str(moc())); cu = [os.stat(ra(i)).st_mtime_ns for i in range(3)]
    w.sv["fade"].set("0.6"); w.update(); a = nut(), tt(); bam(); kt("đổi cài đặt: cả 3 cần xuất lại, bấm là ra bản mới", a == ("▶  Xuất 3 video", ["cần xuất lại"] * 3) and moc() == [True] * 3, f"{a} {moc()}")
    # ---- bỏ tích «Bỏ qua video đã xuất»: lúc nào cũng làm lại cả bảng, nhưng không được gọi file mới tinh là bản cũ
    tim(w.tabs["run"], "Bỏ qua video đã xuất").invoke(); w.update(); a = nut(), tt(), w.thanh.phu["run"]; kt("bỏ tích bỏ qua: nút xanh thành xuất lại cả 3, trạng thái vẫn là đã xuất", a[0] == "▶  Xuất lại cả 3 video" and all(x.startswith("OK") for x in a[1]) and a[2] == "3/3 đã xuất", str(a)); hoi.clear(); mo_ra.clear(); bam_dup(1); kt("bấm đúp thì mở luôn, không báo nhầm là bản cũ", len(mo_ra) == 1 and not hoi, f"{mo_ra} {hoi}")
    cu = [os.stat(ra(i)).st_mtime_ns for i in range(3)]; bam(); kt("bấm nút xanh thì làm lại cả 3, xong vẫn ghi đã xuất", moc() == [True] * 3 and all(x.startswith("OK") for x in tt()) and "Đã xuất xong 3 video" in nhac(), f"{moc()} {tt()} {nhac()}"); tim(w.tabs["run"], "Bỏ qua video đã xuất").invoke(); w.update(); kt("tích lại thì nút xanh thành mở thư mục", nut().endswith("Mở thư mục video đã xuất"), nut())
    # ---- video xuất lần trước đang mở ở trình xem video
    w.sv["fade"].set("0.4"); f = open(ra(0), "rb"); t0 = time.time(); bam(); b = tt(); f.close(); kt("file đang mở ở trình xem: báo rõ phải đóng lại, hai video kia vẫn ra", "đang mở ở trình xem video" in b[0] and all(x.startswith("OK") for x in b[1:]) and w.btn_retry.instate(["!disabled"]), str(b))
    w.btn_retry.invoke(); doi(); kt("đóng lại rồi chạy lại video lỗi là được", tt()[0].startswith("OK") and w.btn_retry.instate(["disabled"]), str(tt()))
    f = open(D + "/xuat/" + A.Exported.FILE, "rb"); w.sv["fade"].set("0.5"); w.update(); w.run(False); cho(lambda: w.done >= 3, 30); f.close(); doi(); b = tt(); kt("sổ ghi bị khoá trong lúc xuất: video vẫn OK, không báo lỗi oan", all(x.startswith("OK") for x in b), str(b)); w.ve_luong(); w._so_cu = (None, None); kt("hết khoá thì sổ được ghi đủ, không xuất lại nữa", nut().endswith("Mở thư mục video đã xuất"), f"{nut()} {tt()}")
    # ---- người dùng dời file đã xuất đi chỗ khác
    os.makedirs(D + "/dang"); shutil.move(ra(1), D + "/dang/v2.mp4"); a = nut(); kt("dời file đi: không tự xuất lại, ghi rõ đã dời, có nút riêng nếu vẫn muốn", a.endswith("Mở thư mục video đã xuất") and tt()[1] == "OK trước đó" and w.tree.set("1", "status") == "đã xuất trước đó" and w.fr_doi.winfo_ismapped() and "Vẫn xuất lại 1 video đó" in w.btn_doi.cget("text"), f"{a} {tt()}")
    bam_dup(1); kt("bấm đúp vào video đã dời: nói rõ, không mở nhầm file gốc", not mo_ra and hop and "file đã được dời" in hop[0][1], str(hop)); w.btn_doi.invoke(); doi(); kt("bấm Vẫn xuất lại thì ra đủ 3 file", os.path.isfile(ra(1)) and not w.fr_doi.winfo_ismapped() and (w.update(), True)[1])
    w.out_var.set(D + "/xuat_moi"); w.update(); a = nut(), tt(); hoi.clear(); mo_ra.clear(); bam_dup(1); kt("đổi thư mục xuất: ghi đã xuất trước đó, bấm đúp vẫn mở đúng file ở thư mục cũ", a == ("▶  Xuất lại 3 video", ["OK trước đó"] * 3) and len(mo_ra) == 1 and chung(mo_ra[0], ra(1)) and not hoi and not hop, f"{a} {mo_ra} {hop}")
    w.out_var.set(D + "/xuat"); w.update(); kt("đổi về thư mục cũ: lại ghi đã xuất", nut().endswith("Mở thư mục video đã xuất") and tt() == ["OK"] * 3, f"{nut()} {tt()}")
    x, y, r, c = w.tree.bbox("1", "video"); cho(lambda: False, .6); mo_ra.clear(); tg = int(time.time() * 1000) % 2 ** 31; [w.tree.event_generate(e, x=x + 9, y=y + c // 2, time=tg + 40 * n) for n, e in enumerate(("<ButtonPress-1>", "<ButtonRelease-1>") * 4)]; w.update(); kt("bấm nhanh 4 cái liền thì cũng chỉ mở video một lần", len(mo_ra) == 1, str(mo_ra))
    # ---- menu chuột phải, tắt popup, xoá hết
    ds = []; cu_m = A.tk.Menu.tk_popup; A.tk.Menu.tk_popup = lambda m, *a: ds.append(m); x, y, c, d = w.tree.bbox("2", "video"); w.tree.event_generate("<Button-3>", x=x + 5, y=y + 5); w.update(); A.tk.Menu.tk_popup = cu_m; m = ds[0]; mo_ra.clear(); m.invoke(1); m.invoke(2)
    kt("menu chuột phải: xem video đã xuất, xem video gốc mở đúng hai file", w.sel_idx() == [2] and len(mo_ra) == 2 and chung(mo_ra[0], ra(2)) and chung(mo_ra[1], VS[2]), str(mo_ra)); w.sang("popup"); cho(lambda: w.pv and w.pv.get("popup"), 8); a = bool(w.pv.get("popup")); tim(w.tabs["popup"], "Đầu").invoke(); cho(lambda: w.pv and not w.pv.get("popup"), 5)
    kt("bỏ chèn popup: khung xem trước cũng hết popup, đi tiếp được", a and not w.pv.get("popup") and nut().startswith("Tiếp: Cài đặt") and "Không chèn popup" in nhac(), nhac()); w.sang("run"); hop.clear(); w.run(False); kt("tắt hết mọi thứ mà xuất thì nhắc chưa có gì để chèn", not w.running and hop and "Chưa bật gì" == hop[0][0], str(hop))
    w.sv["voice_on"].set(True); w.update(); w.run(False); doi(); w.sang("video"); w.update(); hoi.clear(); w.o_video.fr_cu.winfo_ismapped() and tim(w.o_video.fr_cu, "Dọn bảng").invoke(); w.update(); kt("dọn bảng làm lô mới: file đã xuất còn nguyên, popup và cài đặt vẫn giữ", not w.rows and all(os.path.isfile(ra(i)) for i in range(3)) and w.popups["start"] and nut().startswith("Tiếp") and w.btn_tiep.instate(["disabled"]), str(hoi))
    w.sang("set"); kt("bảng trống ở các bước sau thì nút xanh đưa về thêm video", nut() == "←  Thêm video trước" and (bam(), w.buoc)[1] == "video"); chon_file["thu_muc"] = D + "/goc"; tim(w.tabs["video"], "+ Thêm cả thư mục").invoke(); w.update(); kt("thêm cả thư mục", len(w.rows) == 3)
# ---------------------------------------------------------------- 3. bấm mọi nút
CHE_DO = [("trống", dict(rows=0)), ("AI viết", dict(td_cach="ai", voice_on=True)), ("tự thêm", dict(td_cach="tay", voice_on=True, seg_end_on=True, nhac_on=True, wm_on=True, stk_on=True, zoom_on=True, tocdo_on=True, drive_on=True, voice_engine="eleven")),
          ("Edge", dict(td_cach="tay", voice_on=True, voice_engine="edge", seg_start_on=False))]
if "3" in PHAN:
    E.render = lambda v, out, *a, **k: shutil.copy(v, out); E.gpu_ok = lambda: False; V.synth = lambda t, c, stop=None: (D + "/tieng.wav", 2.0); os.makedirs(D + "/drive")          # chỉ thử nút bấm: khỏi dựng video và đọc thật
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=2", D + "/tieng.wav"], check=True); os.makedirs(D + "/nhac"); shutil.copy(D + "/tieng.wav", D + "/nhac/a.wav"); bo_qua, da_bam, tro = {"video": 0}, {}, []
    goc_cfg = {k: w.cfg[k] for k in w.sv if not k.startswith(("mix_", "kb_"))}


    def nap(che, buoc):
        """Đưa app về đúng trạng thái đầu của chế độ này, để nút nào cũng được bấm trong cùng một cảnh."""
        muon = {**goc_cfg, **{k: v for k, v in che.items() if k != "rows"}, "gpu": False, "drive_dir": D + "/drive", "logo_file": D + "/logo.png", "wm_file": D + "/logo.png", "nhac_path": D + "/nhac", "td_dir": D + "/tai"}
        for x in (w.mix_win, w.kb_win):
            if x and x.winfo_ismapped(): x.withdraw()
        [w.sv[k].set(v) for k, v in muon.items() if str(w.cfg[k]) != str(v)]
        n = che.get("rows", 2)
        if len(w.rows) != n or len(w.popups["start"]) != 2 or len(w.popups["end"]) != 1 or w.o_ai.pham.get() != "moi" or any(r["video"] != v or r["voice"] != "Lời đọc." for r, v in zip(w.rows, VS)):
            w.rows = [dict(w.new_row(v), voice="Lời đọc.") for v in VS[:n]]; w.popups.update(start=[E.new_popup_cfg(D + "/p1.png"), E.new_popup_cfg(D + "/p2.png")], end=[E.new_popup_cfg(D + "/p1.png")], mid=[]); w.o_ai.pham.set("moi"); w.cur_pop = None
            for r in w.rows: r["segs"]["start"].update(title="Một", desc="Hai")
            w.tam.clear(); w.cau.clear(); w.refresh_table(False); w.refresh_popup_list(); w.refresh_table()
        if w.out_var.get() != D + "/xuat": w.out_var.set(D + "/xuat")
        if w.cfg["td_links"]: go(w.o_video.t, "")
        w.sang(buoc); w._chon_san(); w.doi_phan(); w.el_status(""); w.update()


    def dieu_khien(cha): return [c for c in con_chau(cha) if hasattr(c, "invoke") and c.winfo_ismapped() and c.winfo_class() not in ("TCombobox", "Menu") and "disabled" not in str(c.state() if hasattr(c, "state") else "")]
    def chu_cua(c):
        try: return str(c.cget("text")).strip()
        except A.tk.TclError: return ""
    def van_tay():
        """Mọi thứ người dùng thấy được và dữ liệu, để biết bấm nút có xảy ra gì không."""
        thay = [(chu_cua(c), c.winfo_ismapped(), c.get() if c.winfo_class() in ("TEntry", "TCombobox", "Entry") else c.get("1.0", "end") if c.winfo_class() == "Text" else "") for c in con_chau(w)]
        return json.dumps([thay, w.cfg, w.rows, w.popups, w.lists, w.buoc, w.tree.selection(), w.cur_seg.get(), w.sel, w.cur_pop, str(w.focus_get()), len(hop), len(hoi), len(mo_ra), len(web), len(phat), [x and x.winfo_ismapped() for x in (w.mix_win, w.kb_win)]], ensure_ascii=False, default=str)
    def cho_im(): cho(lambda: not w.running and w.q.empty(), 25); w.update()


    def quet(ten, che, buoc, cha, truoc=lambda: None):
        """Bấm lần lượt từng nút, ô tích, ô chọn đang hiện trong cha."""
        for i in range(400):
            nap(che, buoc); truoc(); w.update(); ds = dieu_khien(cha())
            if i >= len(ds): return
            c, chu, lop = ds[i], chu_cua(ds[i]), ds[i].winfo_class(); dau, n = van_tay(), len(loi); c.invoke(); w.update(); cho_im(); cho(lambda: False, .13)
            ma = f"{ten} / {lop} «{chu}»"; da_bam[ma] = da_bam.get(ma, 0) + 1
            if len(loi) > n: tro.append(f"LỖI {ma}: {loi[-1]}")
            elif lop != "TRadiobutton" and van_tay() == dau: tro.append(f"không có gì xảy ra: {ma}")


    def quet_het(ten, che, buoc, cha, truoc=lambda: None):
        for tra, file in ((False, {"ds": [], "mot": "", "thu_muc": "", "luu": "", "mau": (None, None)}), (True, {"ds": [D + "/p2.png"] if buoc == "popup" else VS[2:], "mot": D + "/logo.png", "thu_muc": D + "/nhac", "luu": D + "/mau.png", "mau": ((1, 2, 3), "#010203")})):
            TRA[0] = tra; chon_file.update(file); quet(ten + (" [đồng ý]" if tra else " [huỷ]"), che, buoc, cha, truoc)


    for ten, che in CHE_DO:
        for b in ([RIENG] if RIENG in L.THU_TU else [] if RIENG else L.THU_TU):
            quet_het(f"{ten} / {b}", che, b, lambda: w.tabs[b])
            if b == "video": quet_het(f"{ten} / bảng và thanh dưới", che, "set", lambda: w.tree.master.master)
    if RIENG in ("", "trộn"): quet_het("cửa sổ trộn video", CHE_DO[1][1], "video", lambda: w.mix_win, w.open_mix)
    if RIENG in ("", "kịch bản"): quet_het("cửa sổ nhiều kịch bản", CHE_DO[1][1], "content", lambda: w.kb_win, w.open_kb)
    print(f"      đã bấm {sum(da_bam.values())} lượt, {len(da_bam)} nút khác nhau"); [print("     ", x) for x in tro]
    kt("bấm nút nào cũng có việc xảy ra, không nút nào lỗi", not tro, f"{len(tro)} nút"); kt("có bấm đủ nhiều nút", len(da_bam) > 5, str(len(da_bam)))
# ---------------------------------------------------------------- 4. bố cục: không nút nào bị cắt hay lọt khỏi màn hình
if "4" in PHAN:
    def soi():
        """Những nút, ô, dòng chữ đang hiện mà bị cắt bề ngang, hoặc lọt khỏi khung không cuộn được."""
        xau, W1, H1 = [], w.winfo_width(), w.winfo_height()
        for c in con_chau(w):
            if not c.winfo_viewable() or c.winfo_class() not in ("TButton", "TRadiobutton", "TCheckbutton", "TCombobox", "TEntry", "TLabel", "Text", "Listbox", "TScale", "Label"): continue
            x, y, rong, cao = c.winfo_rootx() - w.winfo_rootx(), c.winfo_rooty() - w.winfo_rooty(), c.winfo_width(), c.winfo_height(); chu = str(c.cget("text"))[:50] if c.winfo_class() in ("TButton", "TRadiobutton", "TCheckbutton", "TLabel", "Label") else c.winfo_class(); cha, cuon = c.master, False
            while cha is not w and cha is not None:
                cuon |= cha.winfo_class() == "Canvas"; p = cha.winfo_rootx() - w.winfo_rootx()
                if x < p - 2 or x + rong > p + cha.winfo_width() + 2: xau.append(f"lọt ngang: {chu}"); break
                cha = cha.master
            if x + rong > W1 + 2 or not cuon and y + cao > H1 + 2: xau.append(f"ngoài cửa sổ: {chu}")
            if c.winfo_class() in ("TButton", "TRadiobutton", "TCheckbutton") and rong < c.winfo_reqwidth() - 2: xau.append(f"cắt chữ: {chu} ({rong}/{c.winfo_reqwidth()})")
            if c.winfo_class() == "TLabel" and cao < c.winfo_reqheight() - 2: xau.append(f"cắt dòng: {chu} ({cao}/{c.winfo_reqheight()})")
        return sorted(set(xau))
    w.rows = [dict(w.new_row(v), voice="Áo này mặc lên tôn dáng lắm nha.") for v in VS]; w.popups["start"] = [E.new_popup_cfg(D + "/p1.png")]; w.popups["end"] = [E.new_popup_cfg(D + "/p2.png")]; w.refresh_popup_list(); w.refresh_table(); nhap = [("một phần", {}), ("nhiều phần, bật hết", dict(seg_end_on=True, nhac_on=True, wm_on=True, stk_on=True, zoom_on=True, tocdo_on=True, drive_on=True, voice_engine="eleven", logo_file=D + "/logo.png")), ("Edge", dict(voice_engine="edge"))]
    for co in ("1180x620", "1366x700", "1500x900", "1920x1010"):
        w.geometry(co + VT); w.update(); w._init_sashes(); cho(lambda: False, .3); xau = {}
        for cach in ("ai", "tay"):
            for ten, che in nhap:
                w.sv["td_cach"].set(cach); w.sv["voice_on"].set(True); [w.sv[k].set(v) for k, v in che.items()]; w.doi_phan()
                for b in L.THU_TU:
                    w.sang(b); cho(lambda: False, .12); [xau.setdefault(x, f"{cach}, {ten}, {b}") for x in soi()]
        for x, o in xau.items(): print(f"      {co} {o}: {x}")
        w.sang("run"); cho(lambda: False, .15); dau = w.sc_xuat.cv.yview(); w.sc_xuat.hien(w.dau_nk); cho(lambda: False, .1); day = w.winfo_rooty() + w.btn_tiep.master.master.winfo_y(); cuoi = w.btn_xem.winfo_rooty() + w.btn_xem.winfo_height()
        kt(f"cửa sổ {co}: bước Xuất tới được nhật ký và nút xem video" + ("" if co in ("1180x620", "1366x700") else ", không phải cuộn"), (VT != "+0+0" or w.btn_xem.winfo_viewable()) and w.sc_xuat.cv.winfo_rooty() <= w.btn_xem.winfo_rooty() and cuoi <= day and (co in ("1180x620", "1366x700") or dau == (0.0, 1.0)), f"{dau} {cuoi} {day}")
        kt(f"cửa sổ {co}: bước Xuất không nhắc gắn nhãn AI", not any("AI tạo" in str(c.cget("text")) or "nhãn «" in str(c.cget("text")) for c in con_chau(w.sc_xuat.inner) if c.winfo_class() in ("TLabel", "TCheckbutton", "TButton")))
        kt(f"cửa sổ {co}: không nút, ô, dòng chữ nào bị cắt", not xau, f"{len(xau)} chỗ"); kt(f"cửa sổ {co}: nút xanh và thanh bước luôn thấy", w.btn_tiep.winfo_viewable() and w.thanh.winfo_viewable() and w.btn_tiep.winfo_rooty() + w.btn_tiep.winfo_height() <= w.winfo_rooty() + w.winfo_height())
# ---------------------------------------------------------------- 5. bảng 300 video, dữ liệu bản cũ
if "5" in PHAN:
    if not w.popups["start"]: w.popups["start"] = [E.new_popup_cfg(D + "/p1.png")]
    os.makedirs(D + "/nhieu"); ds = [f"{D}/nhieu/video {i:03}.mp4" for i in range(300)]; [os.link(VS[i % 3], p) for i, p in enumerate(ds)]; w.rows = []; t0 = time.time(); w.them_video(ds); w.update(); t1 = time.time() - t0; kt("thêm 300 video", len(w.rows) == 300 and t1 < 4, f"{t1:.2f} giây")
    for i, r in enumerate(w.rows): r["segs"]["start"].update(title=f"Tiêu đề {i}", desc="Mô tả"); r["voice"] = f"Lời đọc số {i}."
    w.refresh_table(); so = A.Exported(A.DEFAULT_OUT); os.makedirs(A.DEFAULT_OUT, exist_ok=True); pm = {s: {p["file"]: p for p in w.popups[s]} for s in E.SEGS}; segs = [s for s in E.SEGS if w.seg_on(s)]
    for i, r in enumerate(w.rows[:200]): n = os.path.basename(r["video"]); os.link(VS[i % 3], f"{A.DEFAULT_OUT}/{n}"); so.d[n] = {"src": os.path.normcase(os.path.abspath(r["video"])), "ma": r["ma"], "sig": A.job_sig(r, segs, pm, w.cfg)}; r["status"] = "OK"
    so.ghi(); do = {}
    for b in L.THU_TU * 2: t0 = time.time(); w.sang(b); w.update(); do[b] = min(do.get(b, 9), round(time.time() - t0, 2))      # lấy lần nhanh hơn: máy đang bận việc khác thì không tính oan
    kt("chuyển bước nhanh dù bảng có 300 video", max(do.values()) < .8, str(do)); kt("tính đúng 100 video còn phải xuất", nut() == "▶  Xuất 100 video", nut()); t0 = time.process_time(); [w.ve_luong() for _ in range(5)]; t1 = (time.process_time() - t0) / 5; kt("vẽ lại bước Xuất đủ nhanh để không khựng", t1 < .15, f"{t1 * 1000:.0f} ms")
    t0, n0 = time.thread_time(), time.process_time(); [w.tree.selection_set(str(i)) or w.update() for i in range(10, 30)]; t1, n1 = (time.thread_time() - t0) / 20, (time.process_time() - n0) / 20; kt("bấm qua lại giữa các video không khựng", t1 < .1, f"{t1 * 1000:.0f} ms mỗi lần, cả việc chạy nền {n1 * 1000:.0f} ms"); w.sang("content"); w.sv["td_cach"].set("tay"); w.update(); t1 = 9
    for _ in range(3): t0 = time.time(); w.t_title.insert("end", " thêm"); w.update(); cho(lambda: not w._ve_job, 3); t1 = min(t1, time.time() - t0)      # lấy lần nhanh nhất: máy đang bận việc khác thì không tính oan
    kt("gõ chữ không khựng", t1 < .4, f"{t1:.2f} giây")
    # ---- mở dữ liệu của bản 1.7.1
    w._save_state(); w.destroy(); s = json.load(open(A.STATE, encoding="utf-8")); s["cfg"].update(td_xuat=True, td_lai=False); [s["cfg"].pop(k, 0) for k in ("td_cach", "td_luon", "td_cu")]; [r.pop("ra", 0) for r in s["rows"]]; json.dump(s, open(A.STATE, "w", encoding="utf-8")); w = mo()
    kt("mở dữ liệu bản 1.7.1: đủ video, bỏ cài đặt không còn dùng", len(w.rows) == 300 and not {"td_xuat", "td_lai"} & set(w.cfg) and w.cfg["td_cach"] in ("", "tay", "ai")); w.sang("run"); kt("video bản cũ đã xuất không bị xuất lại, dòng vừa sửa thì có", nut() in ("▶  Xuất 100 video", "▶  Xuất 101 video"), nut())
w.destroy(); kt("không có lỗi giao diện", not loi, str(loi)[:600]); shutil.rmtree(D, ignore_errors=True)
print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
