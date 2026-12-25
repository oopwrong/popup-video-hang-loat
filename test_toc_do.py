"""Thử tốc độ video: độ dài, số khung mỗi giây, hình khớp tiếng, độ cao tiếng, popup, voice, kịch bản. python test_toc_do.py [thư mục lưu ảnh chụp]"""
import array, os, shutil, subprocess, sys, tempfile, time, wave; import faulthandler; faulthandler.dump_traceback_later(110, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import app as A, engine as E, voice as V, kich_ban as K, mixer as M
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageStat
D = tempfile.mkdtemp(prefix="thu_td_"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; ANH = sys.argv[1] if len(sys.argv) > 1 else ""; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


def ff(*a): subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)
def sang(im): return ImageStat.Stat(im.convert("L").crop((0, 0, im.width, im.height // 4))).mean[0]      # góc trên không có popup
def pro(p, x, luong="v:0"): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", luong, "-show_entries", "stream=" + x, "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().strip(",")


def tieng(p):
    """(giây bắt đầu, giây kết thúc, số Hz) của tiếng bíp to nhất trong file; None nếu không có tiếng."""
    a = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:a:0?", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout)
    to = [i for i, x in enumerate(a) if abs(x) > 1000]
    if not to: return None
    b, c = to[0], to[-1]; giua = a[b + (c - b) // 4: c - (c - b) // 4]
    return b / 16000, c / 16000, sum(1 for x, y in zip(giua, giua[1:]) if x < 0 <= y) / (len(giua) / 16000)


# hình sáng dần theo thời gian (biết ngay đang ở giây nào của video gốc), tiếng bíp 440 Hz từ giây 3 tới giây 4
BIP = "sine=f=440:r=44100:d=6,volume='4*between(t,3,4)':eval=frame"
def nguon(ten, fps, kenh, them=()): ff("-f", "lavfi", "-i", f"color=black:s=360x640:r={fps}:d=6,geq=lum='30+30*T':cb=128:cr=128", *(["-f", "lavfi", "-i", BIP, "-ac", str(kenh), "-c:a", "aac"] if kenh else []), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", *them, f"{D}/{ten}")
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda a: nguon(*a), (("n25.mp4", 25, 2), ("n2997.mp4", "30000/1001", 1), ("n60.mp4", 60, 2), ("cam.mp4", 30, 0), ("pcm.mov", 30, 2, ("-c:a", "pcm_s16le")))))
ff("-display_rotation", "90", "-i", D + "/n25.mp4", "-c", "copy", D + "/xoay.mp4")
ff("-i", D + "/n60.mp4", "-vf", "select='lt(t,3)*not(mod(n,2))+gte(t,3)*not(mod(n,3))'", "-fps_mode", "vfr", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "copy", D + "/lech_fps.mp4")      # quay điện thoại: số khung mỗi giây không đều


def mot(a):
    f, k, zoom = a; v = f"{D}/{f}"; c = dict(E.DEFAULT_CFG, tocdo_on=True, tocdo=k, zoom_on=zoom); vw, vh, dur = E.probe(v); o = f"{D}/ra_{f}_{k}.mp4"
    E.render(v, o, [], None, dur / k, .3, False, cfg=c, khung=(vw, vh), nhanh=E.toc(c)); w, h, d = E.probe(o); g = tieng(o)
    hinh = max(abs(sang(E.frame_at(o, t / k)) - sang(E.frame_at(v, t))) for t in (.5, 3, 5.5))
    return f, k, (w, h) == (vw, vh), abs(d - 6 / k), hinh, g, pro(o, "avg_frame_rate"), pro(v, "avg_frame_rate")


with ThreadPoolExecutor(4) as ex: kq = list(ex.map(mot, [(f, k, False) for f in ("n25.mp4", "n2997.mp4", "cam.mp4", "pcm.mov", "xoay.mp4") for k in (.8, 1.1, 2)] + [("n60.mp4", .5, True), ("n60.mp4", 1.25, True), ("lech_fps.mp4", 1.1, False), ("lech_fps.mp4", .8, False)]))
kt(f"{len(kq)} kiểu: đúng cỡ, dài đúng bằng gốc chia tốc độ", all(x[2] and x[3] < .08 for x in kq), str(max((x[3], x[0], x[1]) for x in kq)))
kt("hình đúng giây (lệch dưới 0,1 giây)", all(x[4] < 3 * max(1, x[1]) for x in kq), str(sorted(((round(x[4], 2), x[0], x[1]) for x in kq), reverse=True)[:3]))
co = [x for x in kq if x[0] != "cam.mp4"]
kt("tiếng nhanh chậm khớp hình", all(x[5] and abs(x[5][0] - 3 / x[1]) < .08 and abs(x[5][1] - 4 / x[1]) < .08 for x in co), str(max((round(max(abs(x[5][0] - 3 / x[1]), abs(x[5][1] - 4 / x[1])), 3), x[0], x[1]) for x in co if x[5])))
kt("tiếng không bị méo cao thấp (440 Hz)", all(abs(x[5][2] - 440) < 12 for x in co), str(sorted({round(x[5][2]) for x in co})))
kt("video câm vẫn câm, không lỗi", all(x[5] is None for x in kq if x[0] == "cam.mp4"))
kt("giữ số khung mỗi giây như gốc", all(abs(eval(x[6]) - eval(x[7])) < .6 for x in kq if x[0] != "lech_fps.mp4"), str({(x[6], x[7]) for x in kq}))
v = D + "/n25.mp4"; E.render(v, D + "/y.mp4", [], None, 6, .3, False, cfg=dict(E.DEFAULT_CFG), khung=(360, 640), nhanh=E.toc(dict(E.DEFAULT_CFG, tocdo=1.5)))
kt("tắt thì để nguyên, tiếng chép thẳng", abs(E.probe(D + "/y.mp4")[2] - 6) < .05 and pro(D + "/y.mp4", "sample_rate", "a:0") == "44100")

# ---- trong app: voice giả là tiếng bíp 880 Hz đúng số giây
GIAY = {"nam": 5, "hai": 2, "ba": 3, "bay": 7}; hop, loi = [], []


def synth(text, cfg, stop=None):
    d = GIAY[text.split()[0]]; p = f"{D}/v_{d}.wav"
    if not os.path.isfile(p): ff("-f", "lavfi", "-i", f"sine=f=880:r=48000:d={d},volume=4", p)
    return p, float(d)


V.synth, V.measured = synth, lambda t, cfg: float(GIAY[t.split()[0]]) if t.split()[0] in GIAY else None
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
Image.new("RGBA", (1080, 500), (255, 0, 0, 255)).save(D + "/p.png")
w = A.App(); w.geometry("1500x980+40+0" if ANH else "1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1]))


def cho(dk, s=40):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


p = E.new_popup_cfg(D + "/p.png"); w.popups["end"] = [p]; w.popups["start"] = [p]; w.rows = [w.new_row(v) for _ in range(4)]
for r in w.rows:
    for s in ("start", "end"): r["segs"][s].update(popup=p["file"], title="Thử")
w.rows[1]["voice"] = "hai giây"; w.rows[2].update(voice="hai giây", khop=True); w.rows[3]["voice"] = "bay giây"; w.rows += [dict(w.new_row(v), voice="nam giây", khop=k) for k in (True, False)]; [r["segs"][s].update(popup=p["file"], title="Thử") for r in w.rows[4:] for s in ("start", "end")]; w.refresh_table(False)
for k, x in dict(gpu=False, seg_end_on=True, seg_start_dur="1", seg_end_dur="1", fade="0", voice_on=True, voice_bg="100").items(): w.sv[k].set(x)
pm = {s: {p["file"]: p} for s in E.SEGS}; dau = lambda c=None: A.job_sig(w.rows[0], ["start"], pm, c or w.cfg); cu = dau({k: x for k, x in w.cfg.items() if k != "tocdo"} | {"tocdo_on": False}); a = dau(); w.sv["tocdo_on"].set(True); b = dau(); w.sv["tocdo"].set("1")
kt("tắt hoặc để 1x thì không bắt xuất lại, bật thì có", cu == a == dau() != b)
w.sv["tocdo_on"].set(False); w.sv["tocdo"].set("1,1"); w.toc_them(.05); kt("gõ dấu phẩy được, nút + tự bật và tăng 0.05", w.cfg["tocdo_on"] and abs(w.cfg["tocdo"] - 1.15) < 1e-9 and w.sv["tocdo"].get() == "1.15", w.sv["tocdo"].get())
w.sv["tocdo"].set("2"); w.toc_them(.05); x = w.cfg["tocdo"]; w.sv["tocdo"].set("9"); y = E.toc(w.cfg); w.sv["tocdo"].set("0"); kt("chỉ nhận từ 0.5 tới 2", (x, y, E.toc(w.cfg)) == (2, 2, .5), str((x, y, E.toc(w.cfg)))); w.sv["tocdo"].set("1.25"); w.update()
kt("có ghi ví dụ số giây", "24.0 giây" in w.lbl_toc.cget("text"), w.lbl_toc.cget("text"))
w.nb.select(w.tabs["set"]); w.cur_seg.set("end"); w.on_seg_change(); w.tree.selection_set("0"); cho(lambda: (v, 5.38) in w.frames and not w._pending and not w.preview_job, 8); kt("xem trước lấy đúng giây của video gốc", any(abs(t - (6 / 1.25 - .5) * 1.25) < .03 for _, t in w.frames), str(list(w.frames)))
if ANH:
    from PIL import ImageGrab
    w.attributes("-topmost", True); cho(lambda: False, .8); x, y = w.winfo_rootx(), w.winfo_rooty(); ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(ANH + "/td_ui.png"); w.attributes("-topmost", False)
w.sang("content"); w.tree.selection_set("3"); cho(lambda: "QUÁ DÀI" in w.lbl_vinfo.cget("text"), 5); kt("khung kịch bản tính theo video đã đổi tốc độ", "Video 6.0 giây ở tốc độ 1x (tự giảm từ 1.25x" in w.lbl_vinfo.cget("text") and "QUÁ DÀI" in w.lbl_vinfo.cget("text"), w.lbl_vinfo.cget("text").replace("\n", " / "))
w.tree.selection_set("4"); cho(lambda: "VỪA" in w.lbl_vinfo.cget("text"), 5); kt("voice gắn rồi mới bật tốc độ: tự giảm cho đủ chỗ đọc, báo VỪA", "ở tốc độ 1.09x (tự giảm từ 1.25x" in w.lbl_vinfo.cget("text") and "VỪA" in w.lbl_vinfo.cget("text"), w.lbl_vinfo.cget("text").replace("\n", " / "))
w.run(False); cho(lambda: not w.running); st = [r["status"] for r in w.rows]; f = [D + "/xuat/" + n for n in ("n25.mp4", "n25_2.mp4", "n25_3.mp4")]; kt("xuất trong app; voice dài quá thì báo rõ", all(s.startswith("OK") for s in st[:3]) and "không vừa video 6.0 giây" in st[3], str(st))
h = [D + f"/xuat/n25_{n}.mp4" for n in (5, 6)]; g = [tieng(x) for x in h]; kt("video thiếu chỗ đọc vẫn xuất được, đọc đủ 5 giây, đúng tốc độ thường, có ghi rõ", all("tốc độ 1.09x cho đủ chỗ đọc" in s for s in st[4:]) and all(abs(E.probe(x)[2] - 5.5) < .08 for x in h) and all(abs(y[1] - y[0] - 5) < .1 and abs(y[2] - 880) < 15 for y in g) and all(abs(sang(E.frame_at(x, 2.5)) - sang(E.frame_at(v, 2.5 * 1.09))) < 3 for x in h), str((st[4:], g)))
kt("độ dài: đổi tốc độ 4,8 giây; cắt theo voice 2,5 giây", [round(E.probe(x)[2], 1) for x in f] == [4.8, 4.8, 2.5], str([E.probe(x)[2] for x in f]))
do = lambda x, t: E.frame_at(x, t).convert("RGB").getpixel((180, 600)); kt("popup đầu, cuối hiện đúng 1 giây, sát đầu và sát cuối", [do(f[0], t)[0] > 200 for t in (.1, .9, 1.1, 3.7, 3.9, 4.7)] == [True, True, False, False, True, True] and do(f[2], 1.6)[0] > 200 > do(f[2], 1.3)[0], str([do(f[0], t)[0] for t in (.1, .9, 1.1, 3.7, 3.9, 4.7)]))
g = tieng(f[2]); kt("voice không bị nhanh theo video", abs(g[1] - g[0] - 2) < .1 and abs(g[2] - 880) < 15, str(g))
w.nb.select(w.tabs["run"]); w.update(); kt("dòng nhắc trước khi xuất có ghi", "tốc độ 1.25x" in w.lbl_sum.cget("text")); w._save_state(); w.destroy()

# ---- kịch bản: voice 3 giây cần video xuất ra 3,5 giây, ở tốc độ 1.5x là video gốc 5,25 giây
c = dict(E.DEFAULT_CFG, tocdo_on=True, tocdo=1.5, kb_min=1.0, kb_max=10.0, kb_du=2.0, voice_engine="edge", mix_yen=False, mix_min=1.0, mix_max=2.0, gpu=False)
lam = lambda c, nguon=(v,): K.lam(c, ["ba giây"], list(nguon), set(), D + "/tron", "x", lambda: False, lambda *a: tin.append(a)); tin = []; ra = lam(c)[0]; kt("kịch bản chọn video theo độ dài đã đổi tốc độ", [r[1] for r in ra] == [v] and any("(4.0s)" in str(t[2]) for t in tin), str(ra) + str(tin[-1:]))
kt("nhanh quá, video còn quá ngắn thì không gắn", lam(dict(c, tocdo=2.0))[0] == [])
c.update(tocdo=2.0, kb_ghep=True); ra = lam(c, (v, D + "/n60.mp4", D + "/n2997.mp4"))[0]; d = E.probe(ra[0][1])[2] if ra else 0; kt("video tự ghép đủ dài để tăng tốc xong vẫn vừa voice", abs(d / 2 - 3.5) < .08, f"{d:.2f}s")
kt("không có lỗi giao diện", not loi and not hop, str((loi, hop))[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
