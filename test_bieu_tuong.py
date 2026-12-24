"""Thử biểu tượng nhỏ và logo chìm: xem trước, xuất thật, né popup, nối tiếp, ảnh hỏng. Dữ liệu để ở thư mục tạm. python test_bieu_tuong.py [ảnh chụp giao diện.png]"""
import copy, glob, os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import app as A, engine as E, stickers as S
from PIL import Image, ImageDraw
D = tempfile.mkdtemp(prefix="thu_bt_"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


for i, g in ((1, 10), (2, 5)):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=gray:s=720x1280:r=25:d={g}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f"{D}/v{i}.mp4"], check=True)
os.makedirs(D + "/bt"); os.makedirs(D + "/trong")
for n, c, h in (("tim", (255, 0, 80), 300), ("sao", (255, 220, 0), 300), ("mui", (0, 200, 255), 150)):
    im = Image.new("RGBA", (300, h), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse([5, 5, 295, h - 5], fill=c + (255,)); im.save(f"{D}/bt/{n}.png")
Image.new("RGBA", (1080, 700), (90, 30, 160, 255)).save(D + "/p.png"); Image.new("RGBA", (600, 200), (255, 255, 255, 255)).save(D + "/logo.png")
hop, loi = [], []
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
w = A.App(); w.geometry("1500x900+40+20" if len(sys.argv) > 1 else "1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1]))


def cho(dk, s=40):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


w.rows = [w.new_row(D + "/v1.mp4"), w.new_row(D + "/v1.mp4"), w.new_row(D + "/v2.mp4")]
p = E.new_popup_cfg(D + "/p.png"); w.popups["start"] = [p]
for r in w.rows: r["segs"]["start"].update(popup=p["file"], title="Thử")
w.refresh_table(False); w.sv["gpu"].set(False)
pm = {s: {} for s in E.SEGS}; pm["start"] = {p["file"]: p}
cu = A.job_sig(w.rows[0], ["start"], pm, w.cfg); bo = {k: v for k, v in w.cfg.items() if not k.startswith("stk_")}; bo["stk_on"] = False
kt("tắt biểu tượng: đổi cài đặt của nó không bắt xuất lại", cu == A.job_sig(w.rows[0], ["start"], pm, bo))
w.sv["stk_on"].set(True); w.sv["stk_dir"].set(D + "/trong"); w.run(False); kt("thư mục trống thì nhắc, không chạy", hop and not w.running, hop and hop[-1][0]); hop.clear()
w.sv["stk_dir"].set(f'"{D}/bt"'); w.sv["logo_file"].set(D + "/logo.png"); w.sv["logo_opacity"].set("8")
kt("dán đường dẫn có ngoặc kép vẫn nhận", len(S.files(w.cfg)) == 3)
w.nb.select(w.tabs["set"]); w.tree.selection_set("0"); cho(lambda: w.photo and w.frames and not w._pending and not w.preview_job, 10); cho(lambda: False, .5)
if len(sys.argv) > 1:
    from PIL import ImageGrab
    w.attributes("-topmost", True); next(c for c in w.tabs["set"].winfo_children()).cv.yview_moveto(1); cho(lambda: False, .8)
    x, y = w.winfo_rootx(), w.winfo_rooty(); ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(sys.argv[1]); w.attributes("-topmost", False)


def ke(r, dur):
    s, e = E.seg_window(w.cfg, "start", dur)
    return w.stickers_of(r, w.cfg, 720, 1280, dur, [(p, s, e)])


def xuat():
    w.run(False); cho(lambda: not w.running); st = [r["status"] for r in w.rows]
    return all(s.startswith("OK") for s in st), " | ".join(st)


def soi(lien):
    """So từng biểu tượng trong kế hoạch với hình thật trong file đã xuất."""
    ra = {r["ma"]: k for k, r in ((n, v) for n, v in A.Exported(D + "/xuat").d.items())}
    sai, de, trong = [], 0, []
    for r, dur in zip(w.rows, (10, 10, 5)):
        f, ds = f"{D}/xuat/{ra[r['ma']]}", ke(r, dur); pr, lr = E.popup_rect(p, 720, 1280, w.cfg), E.logo_rect(w.cfg, 720, 1280); s, e = E.seg_window(w.cfg, "start", dur)
        for im, a, b, x, y in ds:
            c = (im.width // 2, im.height // 2); hinh = E.frame_at(f, (a + b) / 2); co = hinh.getpixel((x + c[0], y + c[1])); muon = im.getpixel(c)
            if max(abs(co[i] - muon[i]) for i in range(3)) > 12: sai.append((round(a, 1), muon[:3], co[:3]))
            k = (x, y, *im.size); de += S._hit(k, lr) + (S._hit(k, pr) if a < e and b > s else 0)
        if lien: trong += [q for q, (_, a, b, *_) in zip([0] + [d[2] for d in ds], ds) if abs(a - q) > .01] + ([ds[-1][2]] if abs(ds[-1][2] - dur) > .01 else [])
        if abs(E.probe(f)[2] - dur) > .15: sai.append("sai độ dài")
    return sai, de, trong


kt("xuất 3 video", *xuat()); sai, de, _ = soi(False)
kt("mọi biểu tượng hiện đúng chỗ, đúng lúc", not sai, str(sai)[:200]); kt("không đè popup đang hiện, không đè logo", de == 0)
x = [[d[1:] for d in ke(r, 10)] for r in w.rows[:2]]; kt("hai dòng cùng một video vẫn khác nhau, tính lại vẫn y như cũ", x[0] != x[1] and x[0] == [d[1:] for d in ke(w.rows[0], 10)] and len(x[0]) == 5)
f = E.frame_at(sorted(glob.glob(D + "/xuat/*.mp4"))[0], 9.9); lr = E.logo_rect(w.cfg, 720, 1280); a, b = f.getpixel((lr[0] + 40, lr[1] + 15))[0], f.getpixel((lr[0] - 15, lr[1] + 15))[0]; kt("logo 8% hiện mờ tới cuối video", 4 <= a - b <= 18, f"sáng hơn nền {a - b}")
w.run(False); cho(lambda: not w.running); kt("chạy lại thì bỏ qua", all(r["status"].startswith("bỏ qua") for r in w.rows))
w.sv["stk_seed"].set("2"); w.sv["stk_lien"].set(True); kt("đổi chỗ + nối tiếp: tự xuất lại", *xuat()); sai, de, trong = soi(True)
kt("nối tiếp: phủ kín từ giây 0 tới hết, đúng chỗ", not sai and not trong and [len(ke(r, d)) for r, d in zip(w.rows, (10, 10, 5))] == [7, 7, 3], str((sai, trong))[:200]); kt("nối tiếp: vẫn né popup, logo", de == 0)
ok = []
for lien, n, d, pct, dur in ((0, 0, 1, 14, 10), (0, 999, 3, 30, 10), (0, 1, 99, 100, 4), (1, 5, .5, 14, 300), (0, 5, 1.5, 14, .5), (1, 5, 1.5, 14, .5)):
    c = dict(copy.deepcopy(w.cfg), stk_lien=bool(lien), stk_count=n, stk_dur=d, stk_pct=pct); q = S.plan("k", c, 720, 1280, dur)
    ok.append(len(q) <= S.TOI_DA and all(0 <= a < b <= dur + .001 and x >= 0 and y >= 0 and x + i.width <= 720 and y + i.height <= 1280 for i, a, b, x, y in q))
kt("số lượng 0, quá nhiều, quá to, video rất ngắn hoặc dài đều ổn", all(ok), str(ok))
for s in ("mid", "end"): w.sv[f"seg_{s}_on"].set(False)
hop.clear(); open(D + "/bt/hong.png", "w").write("x"); w.run(False); kt("ảnh hỏng thì báo tên file, không chạy", not w.running and hop and "hong.png" in hop[-1][1])
w.nb.select(w.tabs["run"]); w.update(); kt("dòng nhắc trước khi xuất có ghi biểu tượng", "có biểu tượng" in w.lbl_sum.cget("text"))
w._save_state(); w.destroy(); kt("không có lỗi giao diện", not loi, str(loi)[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
