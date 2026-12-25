"""Thử watermark: đủ số logo, hiện suốt video, nằm trọn trong khung. Dữ liệu ở thư mục tạm. python test_watermark.py [thư mục lưu ảnh chụp]"""
import copy, glob, os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import app as A, engine as E, watermark as W
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
from PIL import Image, ImageChops, ImageDraw
D = tempfile.mkdtemp(prefix="thu_wm_"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; ANH = sys.argv[1] if len(sys.argv) > 1 else ""; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


def dem(im):
    """Số cụm logo rời nhau trên ảnh trong suốt."""
    a = im.getchannel("A").resize((im.width // 8, im.height // 8)).point(lambda v: 255 if v > 3 else 0); n = 0
    while a.getbbox():
        b = a.crop((0, 0, *a.size)); x = next(i for i, v in enumerate(b.tobytes()) if v == 255); ImageDraw.floodfill(a, (x % a.width, x // a.width), 0); n += 1
    return n


for n, s in (("doc", "720x1280"), ("ngang", "1280x720")):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=gray:s={s}:r=25:d=6", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f"{D}/{n}.mp4"], check=True)
lg = Image.new("RGBA", (800, 400), (0, 0, 0, 0)); ImageDraw.Draw(lg).rounded_rectangle([100, 100, 700, 300], 50, fill=(255, 255, 255, 255)); ImageDraw.Draw(lg).text((400, 200), "LOGO", fill=(200, 0, 60, 255), anchor="mm", font=E.load_font("arialbd.ttf", 150)); lg.save(D + "/logo.png")
Image.new("RGBA", (1080, 600), (90, 30, 160, 255)).save(D + "/p.png")
c0 = dict(E.DEFAULT_CFG, wm_on=True, wm_file=D + "/logo.png"); ok = []
for vw, vh in ((720, 1280), (1280, 720), (1080, 1080)):
    for xep in W.XEP:
        for n in (1, 4, 5, 6): ok.append((dem(W.ve(dict(c0, wm_count=n, wm_xep=xep, wm_pct=24 if vh > vw else 18), vw, vh)) == n, vw, xep, n))
kt("đủ 1, 4, 5, 6 logo ở khung dọc, ngang, vuông; hai cách xếp", all(o[0] for o in ok), str([o for o in ok if not o[0]]))
def le(c, vw, vh): b = W.ve(c, vw, vh).getchannel("A").getbbox(); return b[0] >= vw * .02 and b[1] >= vh * .02 and b[2] <= vw * .98 and b[3] <= vh * .98
kt("nghiêng, phóng to cỡ nào cũng nằm trọn trong khung", all(le(dict(c0, wm_angle=a, wm_pct=q, wm_xep=x), *k) for a in (-45, 0, 30, 90, 200) for q in (5, 30, 100) for x in W.XEP for k in ((720, 1280), (1280, 720))))
kt("mặc định 5 cái không chồng lên nhau", dem(W.ve(c0, 720, 1280)) == 5 and dem(W.ve(dict(c0, wm_count=6), 720, 1280)) == 6)
hop, loi = [], []
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
w = A.App(); w.geometry("1500x900+40+20" if ANH else "1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1]))


def cho(dk, s=40):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


w.rows = [w.new_row(D + "/doc.mp4"), w.new_row(D + "/ngang.mp4")]; p = E.new_popup_cfg(D + "/p.png"); w.popups["start"] = [p]
for r in w.rows: r["segs"]["start"].update(popup=p["file"], title="Thử watermark")
w.refresh_table(False); w.sv["gpu"].set(False); pm = {"start": {p["file"]: p}}
bo = {k: v for k, v in w.cfg.items() if not k.startswith("wm_")}; bo["wm_on"] = False
kt("tắt watermark thì không bắt xuất lại video cũ", A.job_sig(w.rows[0], ["start"], pm, w.cfg) == A.job_sig(w.rows[0], ["start"], pm, bo))
w.sv["wm_on"].set(True); w.run(False); kt("chưa có logo thì nhắc", not w.running and hop and "watermark" in hop[-1][0]); hop.clear()
w.sv["logo_file"].set(D + "/logo.png"); kt("để trống thì dùng logo chính", W.file_cua(w.cfg).endswith("logo.png")); w.sv["logo_file"].set("")
w.sv["wm_file"].set(D + "/mat.png"); w.run(False); kt("mất file logo thì báo, không chạy", not w.running and hop and "mat.png" in hop[-1][1]); hop.clear()
w.sv["wm_file"].set(D + "/logo.png"); w.nb.select(w.tabs["set"]); w.tree.selection_set("0"); cho(lambda: w.photo and w.frames and not w._pending and not w.preview_job, 10); cho(lambda: False, .6)
if ANH:
    from PIL import ImageGrab
    w.attributes("-topmost", True); next(iter(w.tabs["set"].winfo_children())).cv.yview_moveto(0); cho(lambda: False, .8); x, y = w.winfo_rootx(), w.winfo_rooty(); ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(ANH + "/wm_ui.png"); w.attributes("-topmost", False)
w.run(False); cho(lambda: not w.running); st = [r["status"] for r in w.rows]; kt("xuất video dọc và ngang", all(s.startswith("OK") for s in st), " | ".join(st))
for ten, (vw, vh) in (("doc", (720, 1280)), ("ngang", (1280, 720))):
    m = W.ve(w.cfg, vw, vh); lech = []
    for t in (0.0, 1.5, 3.3, 4.5, 5.9):                            # 1,5 giây: đang có popup
        im = E.frame_at(f"{D}/xuat/{ten}.mp4", t).convert("RGB")
        if ANH and t in (1.5, 4.5): im.save(f"{ANH}/wm_{ten}_{t}.png")
        nen = Image.new("RGBA", (vw, vh), (128, 128, 128, 255)); nen.alpha_composite(E.compose_popup(p, w.rows[0]["segs"]["start"], vw, vh, w.cfg)) if t == 1.5 else None
        nen.alpha_composite(m); d = ImageChops.difference(im, nen.convert("RGB")).convert("L")
        if t == 0: d = d.crop((0, 0, vw, vh // 4))                 # popup đang hiện dần, chỉ so phần trên
        lech.append(round(sum(i * v for i, v in enumerate(d.histogram())) / (d.width * d.height), 2))
    kt(f"video {ten}: watermark có suốt từ đầu tới cuối, trên cả popup, đúng như xem trước", max(lech) < 3, f"độ lệch {lech}")
w.run(False); cho(lambda: not w.running); kt("chạy lại thì bỏ qua", all(r["status"].startswith("bỏ qua") for r in w.rows))
w.sv["wm_opacity"].set("40"); w.sv["logo_file"].set(D + "/logo.png"); w.run(False); cho(lambda: not w.running); kt("đổi độ đậm, thêm logo góc: tự xuất lại", all(r["status"].startswith("OK") for r in w.rows))
w.nb.select(w.tabs["run"]); w.update(); kt("dòng nhắc trước khi xuất có ghi watermark", "có watermark" in w.lbl_sum.cget("text"))
w._save_state(); w.destroy(); kt("không có lỗi giao diện, không hộp thoại lạ", not loi and not hop, str((loi, hop))[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
