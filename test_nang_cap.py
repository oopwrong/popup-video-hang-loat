"""Thử nâng cấp từ bản 1.8: xuất thật bằng mã nguồn 1.8 (lấy từ git), rồi mở đúng dự án đó bằng bản này. Không đổi gì thì không bắt xuất lại, popup tự làm giữ nguyên, popup màu gắt đi kèm bản cũ thì đổi sang bộ mới và lấy lại được.
python test_nang_cap.py"""
import glob, os, shutil, subprocess, sys, tempfile, time, wave; import faulthandler; faulthandler.dump_traceback_later(160, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.stdout.reconfigure(encoding="utf-8"); CU, POPUP_CU = "c41e26c", os.path.join(os.path.dirname(GOC), "popup_trong", "01_xanh_ngoc_mo_dan.png")
GD, D = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("", tempfile.mkdtemp(prefix="thu_nc_").replace("\\", "/")); dem = [0, 0]


def kt(ten, dung, them=""):
    dem[0 if dung else 1] += 1; print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" else ""), flush=True)


if not GD:
    os.makedirs(D + "/cu"); goi = subprocess.run(["git", "-C", GOC, "archive", CU, "tool"], capture_output=True); open(D + "/cu.tar", "wb").write(goi.stdout); shutil.unpack_archive(D + "/cu.tar", D + "/cu", "tar")
    r = subprocess.run([sys.executable, __file__, "cu", D], capture_output=True); chu = r.stdout.decode("utf-8", "ignore"); print(chu.strip()); kt("bản 1.8 xuất xong các dự án mẫu", not r.returncode and "LỖI" not in chu, r.stderr.decode("utf-8", "ignore")[-300:] if r.returncode else "")
sys.path.insert(0, os.path.join(D, "cu", "tool") if GD else os.path.join(GOC, "tool"))
import numpy as np
from PIL import Image, ImageDraw
import app as A, engine as E, voice as V, viet_ai as AI
hop = []; A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
AI.CHO_CAT = D; V.CACHE = D + "/giong"


def giong(text, cfg, *a, **k):
    p = f"{D}/g{sum(map(ord, text))}.wav"
    with wave.open(p, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.sin(np.arange(96000) / 20) * 9000).astype("<i2").tobytes())
    return p, 2.0


V.synth = giong


def cho(w, dk, s=60):
    e = time.time() + s
    while time.time() < e and not dk(): w.update(); time.sleep(.01)
    return bool(dk())


def mo(ten):
    d = f"{D}/{ten}"; A.STATE = d + "/project.json"; A.DEFAULT_OUT = d + "/xuat"; os.makedirs(d, exist_ok=True); w = A.App(); w.geometry("1400x850+5000+40"); w.update(); return w


def dong(w): w.stop_flag = True; w.destroy()


def pop(w, *f, seg="start"): w.cur_seg.set(seg); A.filedialog.askopenfilenames = lambda *a, **k: list(f); w.add_popup()


MOT, NHIEU = ["Câu một liền mạch, có chấm.", "Câu hai nè.", ""], ["Dòng đầu không chấm\nDòng sau không chấm", "Có chấm.\nDòng sau.", "Một dòng\n\nHai dòng\n"]


def coso(w, loi=MOT, *f):
    pop(w, *(f or (D + "/p1.png", D + "/p2.png")))
    for i, r in enumerate(w.rows): r["voice"] = loi[i]; r["segs"]["start"].update(title=f"Tiêu đề {i}", desc="Mô tả")


def ba_phan(w):
    coso(w)
    for s in ("mid", "end"): w.sv[f"seg_{s}_on"].set(True); pop(w, D + "/p2.png", seg=s); [r["segs"][s].update(title="Giữa cuối") for r in w.rows]


def nhieu_thu(w): coso(w); [w.sv[k].set(v) for k, v in dict(zoom_on=True, logo_file=D + "/logo.png", tocdo_on=True, wm_on=True, wm_file=D + "/logo.png", popup_pos="Tự do", popup_scale="120").items()]
def bieu_tuong(w): coso(w); w.sv["stk_dir"].set(D + "/hinh"); w.sv["stk_on"].set(True)


DS = {"mot": coso, "nhieu": lambda w: coso(w, NHIEU), "ba": ba_phan, "thu": nhieu_thu, "hinh": bieu_tuong, **({"gat": lambda w: coso(w, MOT, POPUP_CU)} if os.path.isfile(POPUP_CU) else {})}
if GD:
    os.makedirs(D + "/goc"); os.makedirs(D + "/hinh")
    for i in range(3): subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=25:d=8", "-pix_fmt", "yuv420p", "-preset", "ultrafast", f"{D}/goc/v{i}.mp4"], check=True)
    for n, mau in (("p1", (200, 30, 40, 230)), ("p2", (20, 110, 80, 230))): im = Image.new("RGBA", (1080, 800), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle([60, 100, 1020, 760], 40, fill=mau); im.save(f"{D}/{n}.png")
    Image.new("RGBA", (300, 150), (250, 200, 0, 255)).save(D + "/logo.png"); [Image.new("RGBA", (90, 90), (250, 20 * i, 0, 255)).save(f"{D}/hinh/h{i}.png") for i in range(4)]
    for ten, f in DS.items(): w = mo(ten); w.them_video(sorted(glob.glob(D + "/goc/*.mp4"))); w.sv["gpu"].set(False); w.sv["voice_on"].set(True); f(w); w.gan_popup(); w.refresh_table(); w.update(); w.run(False); cho(w, lambda: not w.running); w._save_state(); print("  1.8:", ten, [r["status"] or "LỖI: chưa xuất" for r in w.rows], hop[-1:]); dong(w)
    sys.exit()

import buoc_popup as BP
TAT = {"seg_mid_on": False, "seg_end_on": False, "seg_all_on": False, "hook_on": False}
for ten, noi in (("mot", "lời đọc một dòng"), ("nhieu", "lời đọc nhiều dòng thiếu dấu chấm"), ("ba", "popup đầu, giữa, cuối"), ("thu", "logo, watermark, phóng hình, đổi tốc độ, vị trí tự do")):
    w = mo(ten); bang = [w.tree.set(str(i), "status") for i in range(3)]; chua, doi = w.phan_loai(); kt(f"{noi}: mở bản mới không bắt xuất lại video nào", not chua and not doi and bang == ["đã xuất"] * 3, f"{chua} {doi} {bang}")
    tat = {k: w.cfg[k] for k in TAT}; dung = dict(TAT, **({"seg_mid_on": True, "seg_end_on": True} if ten == "ba" else {})); kt("   popup tự làm, chữ và cách đặt giữ nguyên; popup và hook mới tắt sẵn", tat == dung and [os.path.basename(p["file"]) for p in w.popups["start"]] == ["p1.png", "p2.png"] and w.cfg["popup_pos"] == ("Tự do" if ten == "thu" else "Sát đáy") and not w.cfg.get("popup_cu") and all(os.path.basename(r["segs"]["start"]["popup"])[:1] == "p" and r["segs"]["start"]["title"] for r in w.rows), str(tat))
    if ten == "nhieu":
        w.run(False); cho(w, lambda: not w.running); kt("   bấm xuất thì bỏ qua cả ba", all(r["status"].startswith("bỏ qua") for r in w.rows), str([r["status"] for r in w.rows]))
        w.rows[0]["voice"] = w.rows[0]["voice"].replace("đầu", "đổi"); chua, _ = w.phan_loai(); kt("   sửa lời của một video: đúng video đó phải xuất lại", chua == [0], str(chua)); w.run(False); cho(w, lambda: not w.running)
        w.rows[0]["voice"] = w.rows[0]["voice"].replace("\n", " "); chua, _ = w.phan_loai(); kt("   xuất bằng bản mới rồi thì thêm bớt xuống dòng cũng tính là đổi, vì giọng ngắt khác đi", chua == [0], str(chua))
    dong(w)
w = mo("hinh"); chua, _ = w.phan_loai(); kt("biểu tượng nhỏ vẽ lại: hình người dùng tự đưa vẫn dùng, cỡ và độ mờ theo kiểu mới, video cũ báo cần xuất lại", chua == [0, 1, 2] and w.cfg["stk_bo"] == "Ảnh của tôi" and w.cfg["stk_dir"] == D + "/hinh" and w.cfg["stk_opacity"] == 65, f"{chua} {w.cfg['stk_bo']}"); dong(w)
if "gat" in DS:
    w = mo("gat"); bang = [w.tree.set(str(i), "status") for i in range(3)]; kt("dự án cũ đổi sang bộ popup mới: vừa mở lên bảng đã ghi «cần xuất lại»", bang == ["cần xuất lại"] * 3 and w.tinh_trang("video", None)[2]["run"] == "0/3 đã xuất", str(bang))
    chua, _ = w.phan_loai(); kt("popup màu gắt đi kèm bản cũ: đổi sang bộ mới cho cả bốn phần, video cũ báo cần xuất lại, có nút lấy lại", chua == [0, 1, 2] and all(p.get("san") for s in E.SEGS for p in w.popups[s]) and all(w.cfg[k] for k in TAT) and w.cfg["popup_pos"] == E.TU_CAN and bool(w.cfg.get("popup_cu")))
    kt("   chữ của người dùng còn nguyên", [r["segs"]["start"]["title"] for r in w.rows] == ["Tiêu đề 0", "Tiêu đề 1", "Tiêu đề 2"]); w._save_state(); dong(w)
    w = mo("gat"); w.sang("popup"); w.update(); kt("   đóng mở lại vẫn còn nút lấy lại", bool(w.cfg.get("popup_cu")) and w.fr_moi.winfo_manager() != ""); w.lay_lai_cu(); w.update(); chua, _ = w.phan_loai()
    kt("   lấy lại bộ cũ: y như 1.8, không video nào phải xuất lại", not chua and {k: w.cfg[k] for k in TAT} == TAT and w.cfg["popup_pos"] == "Sát đáy" and [p["file"] for p in w.popups["start"]] == [POPUP_CU.replace("\\", "/")] or [chua, {k: w.cfg[k] for k in TAT}, w.cfg["popup_pos"], [p["file"] for p in w.popups["start"]]] == [[], TAT, "Sát đáy", [POPUP_CU]], f"{chua} {w.cfg['popup_pos']} {[p['file'] for p in w.popups['start']]} { {k: w.cfg[k] for k in TAT} }")
    w._save_state(); dong(w); w = mo("gat"); chua, _ = w.phan_loai(); kt("   mở lại lần nữa thì không tự đổi sang bộ mới nữa", not chua and not w.cfg.get("popup_cu"), str(chua)); dong(w)
kt("không có hộp thoại lạ", not hop, str(hop)[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: {dem[0]} đạt, {dem[1]} hỏng"); sys.exit(bool(dem[1]))
