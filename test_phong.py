"""Thử phóng to / thu nhỏ hình video: hình xuất ra khớp xem trước, đúng cỡ, đúng tỉ lệ. python test_phong.py [thư mục lưu ảnh chụp]"""
import os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(170, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import app as A, engine as E, phong as P
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
from PIL import Image, ImageChops, ImageStat
D = tempfile.mkdtemp(prefix="thu_ph_"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; ANH = sys.argv[1] if len(sys.argv) > 1 else ""; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


def ff(*a): subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)
def lech(a, b): return round(sum(ImageStat.Stat(ImageChops.difference(a.convert("RGB"), b.convert("RGB"))).mean) / 3, 2)
def sar(p): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=sample_aspect_ratio", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().strip(",")


for n, s in (("doc", "720x1280"), ("ngang", "1280x720"), ("le", "641x361")):
    ff("-f", "lavfi", "-i", f"testsrc2=s={s}:r=25:d=3", "-f", "lavfi", "-i", "sine=f=330:d=3", "-vf", "format=yuv444p" if n == "le" else "format=yuv420p", "-c:v", "libx264", "-crf", "12", "-preset", "ultrafast", f"{D}/{n}.mp4")
ff("-display_rotation", "90", "-i", D + "/ngang.mp4", "-c", "copy", D + "/xoay.mp4")
c0, kq = dict(E.DEFAULT_CFG, zoom_on=True), []
for n in ("doc", "ngang", "le", "xoay"):
    v = f"{D}/{n}.mp4"; vw, vh, dur = E.probe(v); goc = E.frame_at(v, 1.5)
    for p, nen in ((5, 0), (10, 0), (60, 0), (-10, 0), (-10, 1), (-40, 0)):
        c = dict(c0, zoom_pct=p, zoom_nen=P.NEN[nen]); o = f"{D}/o.mp4"; E.render(v, o, [], None, dur, .3, False, cfg=c, khung=(vw, vh))
        ra = E.frame_at(o, 1.5); cho = P.anh(goc, c).crop((0, 0, *ra.size)); kq.append((lech(ra, cho), n, p, nen, ra.size == (vw // 2 * 2, vh // 2 * 2), sar(o), round(lech(ra, goc.crop((0, 0, *ra.size))), 1)))
kt("24 kiểu (dọc, ngang, cỡ lẻ, video xoay; phóng, thu): xuất ra khớp xem trước", all(k[0] < 6 for k in kq), str(sorted(kq, reverse=True)[:3]))
kt("cỡ khung giữ nguyên, tỉ lệ điểm ảnh 1:1", all(k[4] and k[5] in ("1:1", "N/A") for k in kq), str([k for k in kq if not k[4] or k[5] not in ("1:1", "N/A")][:4]))
kt("hình có thật sự được phóng / thu", all(k[6] > 8 and k[6] > 2 * k[0] for k in kq), str(min(k[6] for k in kq)))
hop, loi = [], []
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
Image.new("RGBA", (1080, 500), (90, 30, 160, 255)).save(D + "/p.png"); Image.new("RGBA", (600, 200), (255, 255, 255, 255)).save(D + "/logo.png")
w = A.App(); w.geometry("1500x980+40+0" if ANH else "1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1]))


def cho(dk, s=40):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


w.rows = [w.new_row(D + "/doc.mp4")]; p = E.new_popup_cfg(D + "/p.png"); w.popups["start"] = [p]; w.rows[0]["segs"]["start"].update(popup=p["file"], title="Thử"); w.refresh_table(False); w.sv["gpu"].set(False)
w.sv["logo_file"].set(D + "/logo.png"); w.sv["seg_start_dur"].set("1"); pm = {"start": {p["file"]: p}}; dau = lambda: A.job_sig(w.rows[0], ["start"], pm, w.cfg)
bo = {k: v for k, v in w.cfg.items() if not k.startswith("zoom_")}; cu = A.job_sig(w.rows[0], ["start"], pm, dict(bo, zoom_on=False)); a = dau(); w.sv["zoom_on"].set(True); b = dau(); w.sv["zoom_pct"].set("0")
kt("tắt hoặc để 0% thì không bắt xuất lại, bật thì có", cu == a == dau() != b); w.sv["zoom_on"].set(False); w.sv["zoom_pct"].set("8")
w.zoom_them(1); kt("nút + tự bật và tăng 1%", w.cfg["zoom_on"] and w.cfg["zoom_pct"] == 9); w.sv["zoom_pct"].set("-50"); w.zoom_them(-1); kt("không cho thu quá mức", w.cfg["zoom_pct"] == -50); w.sv["zoom_pct"].set("8")
w.nb.select(w.tabs["set"]); w.tree.selection_set("0"); cho(lambda: w.photo and w.frames and not w._pending and not w.preview_job, 10); cho(lambda: False, .5)
if ANH:
    from PIL import ImageGrab
    w.attributes("-topmost", True); cho(lambda: False, .8); x, y = w.winfo_rootx(), w.winfo_rooty(); ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(ANH + "/ph_ui.png"); w.attributes("-topmost", False)
w.refresh_popup_list(); w.chon_popup(0); w.nb.select(w.tabs["popup"]); cho(lambda: w.geo and w.geo["base"], 8); w.nb.select(w.tabs["set"]); w.update(); w.sv["zoom_pct"].set("40"); w.nb.select(w.tabs["popup"]); cho(lambda: False, .5)
kt("khung chỉnh popup vẽ lại theo mức phóng mới", w.geo["base"] is not None and lech(w.geo["base"], P.anh(E.frame_at(D + "/doc.mp4", .5), w.cfg)) < 1, str(w._zoom_nho[0])); w.sv["zoom_pct"].set("8")
w.run(False); cho(lambda: not w.running); kt("xuất trong app cùng popup và logo", w.rows[0]["status"].startswith("OK"), w.rows[0]["status"])
f, g = D + "/xuat/doc.mp4", dict(w.cfg); im = E.frame_at(f, 2.5); nen = P.anh(E.frame_at(D + "/doc.mp4", 2.5), g); nen.alpha_composite(E.compose_logo(g, 720, 1280)); kt("logo không bị phóng theo, hình đúng", lech(im, nen) < 6, str(lech(im, nen)))
k = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", f], capture_output=True, text=True).stdout; kt("còn tiếng, đủ độ dài", "audio" in k and abs(E.probe(f)[2] - 3) < .15)
w.nb.select(w.tabs["run"]); w.update(); kt("dòng nhắc trước khi xuất có ghi", "phóng to 8%" in w.lbl_sum.cget("text")); w._save_state(); w.destroy(); kt("không có lỗi giao diện", not loi and not hop, str((loi, hop))[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
