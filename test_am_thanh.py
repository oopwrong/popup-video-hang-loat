"""Thử tiếng gốc, voice, nhạc nền. Mỗi thứ là một tông riêng (gốc 300 Hz, voice 900 Hz, nhạc 2500/3500 Hz) để đo được từng thứ trong video xuất ra.
python test_am_thanh.py [1|2]   1: ghép tiếng; 2: bấm trên app"""
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)      # kẹt quá 100 giây thì in ra đang đứng ở đâu
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import numpy as np
import app as A, engine as E, voice as V
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
PHAN = sys.argv[1] if len(sys.argv) > 1 else "12"
D = tempfile.mkdtemp(prefix="thu_am_"); dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


def ff(*a): subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)
def sin(f, d, vol, out, *a): ff("-f", "lavfi", "-i", f"sine=f={f}:r=48000:d={d},volume={vol}dB", *a, out); return out


def do(path, a, b):
    """dB của từng tông trong khoảng giây a..b."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ss", str(a), "-t", str(b - a), "-af", "pan=mono|c0=c0", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(r, "f4"); s = np.abs(np.fft.rfft(x * np.hanning(len(x)))) / len(x) * 4; fr = np.fft.rfftfreq(len(x), 1 / 16000)
    return {f: round(float(20 * np.log10(np.sqrt((s[(fr > f - 40) & (fr < f + 40)] ** 2).sum()) + 1e-6)), 1) for f in (300, 900, 2500, 3500)}


def co_tieng(p): return "Audio:" in subprocess.run(["ffmpeg", "-hide_banner", "-i", p], capture_output=True).stderr.decode("utf8", "ignore")
def md5(p): return subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:a", "-c", "copy", "-f", "md5", "-"], capture_output=True).stdout


def video(ten, d, tieng=True):
    p = f"{D}/{ten}.mp4"; ff("-f", "lavfi", "-i", f"testsrc2=s=180x320:r=15:d={d}", *(["-f", "lavfi", "-i", f"sine=f=300:r=48000:d={d}"] if tieng else []), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", p); return p


v, cam = video("v", 12), video("cam", 6, False); giong = sin(900, 5, 0, D + "/giong.wav"); os.makedirs(D + "/nhac"); N = D + "/nhac/"
to, nho = sin(2500, 30, 10, N + "a to.mp3", "-ac", "2"), sin(3500, 4, -20, N + "b nho ngan.mp3")
ff("-f", "lavfi", "-i", "color=red:s=64x64:d=1", "-i", to, "-map", "1:a", "-map", "0:v", "-frames:v", "1", "-c:a", "copy", "-c:v", "mjpeg", "-disposition:v", "attached_pic", D + "/bia.mp3")
open(D + "/hong.mp3", "wb").write(b"khong phai nhac" * 50); open(N + "ghi chu.txt", "w").write("x"); T = E.TIENG_GOC


def xuat(ten, vid, dur, voices=(), nhac=None, cat=False, **c):
    o = f"{D}/{ten}.mp4"; E.render(vid, o, [], None, dur, .3, False, voices=voices, cfg=dict(E.DEFAULT_CFG, **c), cat=cat, nhac=nhac); return o


if "1" in PHAN:
    doc = [(giong, 0.0, 5.0)]; g0 = do(v, 1, 4)[300]
    o = xuat("a", v, 12, doc); a, b = do(o, 1, 4), do(o, 7, 11); kt("có voice: tiếng gốc tắt hẳn cả video, kể cả lúc đọc xong", a[300] < -70 and b[300] < -70 and a[900] > -30, f"{a} {b}")
    o = xuat("b", v, 12); kt("không voice, không nhạc: tiếng gốc giữ y nguyên từng byte", md5(o) == md5(v) != b"")
    o = xuat("c", v, 12, voice_goc=T[1]); kt("tắt ở mọi video: video không voice cũng mất tiếng gốc", not co_tieng(o) and abs(E.probe(o)[2] - 12) < .1)
    o = xuat("d", v, 12, doc, voice_goc=T[2]); a, b = do(o, 1, 4), do(o, 7, 11); kt("giữ tiếng gốc: còn 20% lúc đọc, đọc xong to lại như cũ", abs(b[300] - g0) < .5 and abs(a[300] - g0 + 14) < .7, f"gốc {g0}, đọc {a[300]}, xong {b[300]}")
    o = xuat("e", v, 12, doc, to); a, b, c = do(o, 1, 4), do(o, 7, 10), do(o, 11.6, 12); kt("nhạc: 20% lúc đọc, 60% lúc đọc xong, chênh đúng 9,5 dB", abs(b[2500] - a[2500] - 9.54) < .5 and a[300] < -70, f"{a[2500]} -> {b[2500]}")
    kt("nhạc nhỏ dần ở cuối", c[2500] < b[2500] - 8, str(c[2500])); chuan = a[2500]; kt("voice không bị nhạc làm nhỏ đi", abs(do(o, 1, 4)[900] - do(D + "/a.mp4", 1, 4)[900]) < .3)
    o = xuat("g", v, 12, doc, nho); a2, b2 = do(o, 1, 4), do(o, 7, 10); kt("bài thu nhỏ hơn 30 dB vẫn ra gần cùng độ to", abs(a2[3500] - chuan) < 4, f"{chuan} và {a2[3500]}"); kt("bài 4 giây tự lặp cho đủ 12 giây", b2[3500] > a2[3500] + 8, str(b2[3500]))
    o = xuat("h", v, 12, [(giong, 1.0, 5.0)], to, cat=False, nhac_doc=0, nhac_vang=100); a = do(o, 2, 5); kt("nhạc lúc đọc 0% thì im hẳn", a[2500] < -70, str(a[2500]))
    o = xuat("i", v, 5.5, doc, to, cat=True); a, b = do(o, 1, 3), do(o, 5.05, 5.45); kt("video cắt vừa voice: nhạc không vọt to ở nửa giây cuối", b[2500] < a[2500] and abs(E.probe(o)[2] - 5.5) < .1, f"{a[2500]} -> {b[2500]}")
    o = xuat("k", cam, 6, (), to); a = do(o, 1, 4); kt("video câm vẫn chèn được nhạc", a[2500] > -30, str(a[2500])); o = xuat("l", v, 12, (), to); a = do(o, 2, 8); kt("không voice mà có nhạc: tiếng gốc còn nguyên, nhạc chèn thêm", abs(a[300] - g0) < .5 and a[2500] > -30, str(a))
    o = xuat("m", cam, 6, doc, D + "/bia.mp3"); kt("mp3 có ảnh bìa không làm hỏng hình", E.probe(o)[:2] == (180, 320) and do(o, 1, 4)[2500] > -50)
    try: xuat("n", v, 12, doc, D + "/hong.mp3"); kt("file nhạc hỏng thì báo tên file", False)
    except ValueError as e: kt("file nhạc hỏng thì báo tên file, không để lại video dở", "hong.mp3" in str(e) and not glob.glob(D + "/n.mp4*"), str(e))
    kt("chỉ lấy file nhạc trong thư mục", [os.path.basename(x) for x in E.nhac_files(D + "/nhac")] == ["a to.mp3", "b nho ngan.mp3"] and E.nhac_files(to) == [to] and E.nhac_files("") == E.nhac_files("Z:/khong co") == [])
    t = time.time(); d = E.nghe_thu(giong, 5.0, to, D + "/nghe.wav", E.DEFAULT_CFG); a = do(D + "/nghe.wav", 1, 4); kt("nghe thử: đúng mức như video xuất", abs(a[2500] - chuan) < .5 and abs(V.duration(D + "/nghe.wav") - 5.5) < .05, f"{a[2500]}, {time.time() - t:.1f}s")
if "2" in PHAN:
    hop, loi = [], []; A.messagebox.showinfo = A.messagebox.showwarning = lambda *a, **k: hop.append(a[1]); A.messagebox.askyesno = lambda *a, **k: True
    A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; phat = []; V.play = phat.append; V.synth = lambda t, c, stop=None: (giong, 5.0)
    vs = [shutil.copy(v, f"{D}/video {i}.mp4") for i in range(4)]; seg = {"popup": "", "title": "GIẢM SỐC HÔM NAY", "desc": "Mô tả popup", "date": "", "source": ""}
    json.dump({"rows": [{"video": x, "status": "", "voice": "Lời đọc thử." if i < 3 else "", "segs": {"start": seg}} for i, x in enumerate(vs)], "cfg": {"voice_on": True, "voice_read": "Tiêu đề + mô tả popup", "voice_mute": False, "seg_start_on": True, "gpu": False}}, open(A.STATE, "w", encoding="utf8"))
    w = A.App(); w.geometry("1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); w.update()
    def cho(dk, s=60):
        e = time.time() + s
        while time.time() < e and not dk(): w.update(); time.sleep(.01)
        return dk()
    def chu(x):
        t = ""
        try: t = str(x.cget("text"))
        except Exception: pass
        return [t] + [s for c in x.winfo_children() for s in chu(c)]
    def chay(): w.run(False); cho(lambda: not w.running); return [r["status"] for r in w.rows]
    kt("mở dữ liệu bản cũ đang đặt đọc tiêu đề: giờ chỉ đọc kịch bản", V.text_of(w.rows[3], w.cfg) == "" and V.text_of(w.rows[0], w.cfg) == "Lời đọc thử." and "voice_read" not in w.cfg and w.cfg["voice_goc"] == T[0])
    ch = " | ".join(chu(w.tabs["content"]) + chu(w.tabs["set"])); kt("không còn ô đọc tiêu đề, có khối nhạc nền", "để trống nội dung" not in ch and "Chèn nhạc nền" in ch and "Âm lượng nhạc khi đang đọc" in ch)
    w.sv["seg_start_on"].set(False); s0 = chay(); o = [f"{D}/xuat/video {i}.mp4" for i in range(4)]; kt("xuất: video có lời thì tắt tiếng gốc, video không lời giữ nguyên", all(x.startswith("OK") for x in s0) and do(o[0], 6, 11)[300] < -70 and md5(o[3]) == md5(v), str(s0))
    w.sv["nhac_on"].set(True); w.update(); w.run(False); kt("bật nhạc mà chưa chọn bài thì nhắc", not w.running and "nhạc" in hop.pop())
    A.filedialog.askdirectory = lambda **k: D + "/nhac"; w._chon_nhac(A.filedialog.askdirectory()); cho(lambda: "Có 2 bài" in w.lbl_nhac.cget("text"), 3); kt("chọn thư mục thì báo số bài", "Có 2 bài" in w.lbl_nhac.cget("text"), w.lbl_nhac.cget("text"))
    s1 = chay(); b = [os.path.basename(r["nhac"]) for r in w.rows]; kt("4 video, 2 bài: chia đều mỗi bài 2 video, xuất lại hết", sorted(b) == ["a to.mp3"] * 2 + ["b nho ngan.mp3"] * 2 and all(x.startswith("OK") for x in s1), f"{b} {s1}")
    kt("đúng bài đã chia nằm trong video", all((do(o[i], 7, 10)[2500] > -40) == (b[i][0] == "a") and (do(o[i], 7, 10)[3500] > -40) == (b[i][0] == "b") for i in range(4)))
    kt("chạy lại thì bỏ qua hết, không đổi bài", all(x.startswith("bỏ qua") for x in chay()) and b == [os.path.basename(r["nhac"]) for r in w.rows]); w.sv["nhac_doc"].set("40"); w.update(); kt("đổi âm lượng nhạc thì tự xuất lại", all(x.startswith("OK") for x in chay()))
    w.sang("run"); cho(lambda: "có nhạc nền" in w.lbl_sum.cget("text"), 2); kt("bước Xuất nhắc có nhạc nền", "có nhạc nền" in w.lbl_sum.cget("text")); w.tree.selection_set("1"); w.update(); w.try_voice(True); cho(lambda: phat, 20)
    kt("nghe thử voice cùng nhạc của đúng video đó", phat and b[1] in w.lbl_nghe.cget("text") and do(phat[0], 1, 4)[2500 if b[1][0] == "a" else 3500] > -45, w.lbl_nghe.cget("text")); kt("nút nghe bật lại", w.btn_nhac.instate(["!disabled"]) and w.btn_voice.instate(["!disabled"]))
    def keo(x): return [x] * (x.winfo_class() == "TScale") + [s for c in x.winfo_children() for s in keo(c)]
    w.sang("set"); w.update(); th = (keo(w.tabs["content"]) + keo(w.tabs["set"]))[3]; bt = [r["nhac"].endswith("a to.mp3") for r in w.rows].index(True); muc = []
    for v in (40, 80, 200): th.set(v); w.update(); chay(); muc.append(do(o[bt], 1, 4)[2500])
    kt("kéo âm lượng nhạc 40, 80, 200%: video to lên đúng 6 và 8 dB", w.cfg["nhac_doc"] == 200 and abs(muc[1] - muc[0] - 6.02) < .4 and abs(muc[2] - muc[1] - 7.96) < 1, str(muc))
    n = len(phat); w._nghe_den = time.time() + 5; th.event_generate("<ButtonRelease-1>", x=5, y=5); cho(lambda: len(phat) > n, 10); kt("đang nghe thử mà kéo thì tự phát lại", len(phat) == n + 1); w._nghe_den = 0; th.event_generate("<ButtonRelease-1>", x=5, y=5); cho(lambda: False, .6); kt("không nghe thì kéo không tự phát", len(phat) == n + 1)
    w.open_kb(); k = w.kb_win; k.geometry("+5000+40"); w.update(); k.dem(); w.update(); tk2 = keo(k); kt("cửa sổ Kịch bản có thanh âm lượng nhạc, chạy chung", len(tk2) == 2 and tk2[1].winfo_manager() and k.fr_nhac[1].winfo_manager() == "grid" and (tk2[1].set(40), w.update(), float(th.get()))[2] == 40 == w.cfg["nhac_doc"])
    w.sv["nhac_on"].set(False); w.update(); cho(lambda: not k.fr_nhac[1].winfo_manager(), 3); kt("tắt nhạc thì thanh đó tự ẩn", not k.fr_nhac[1].winfo_manager()); kt("tắt nhạc thì xuất lại, video hết nhạc", all(x.startswith("OK") for x in chay()) and max(do(o[0], 7, 10).values()) < -70); w._save_state(); w.destroy()
    w = A.App(); w.geometry("1500x900+5000+40"); w.update(); kt("mở lại còn nhớ bài của từng video và cài đặt", [os.path.basename(r["nhac"]) for r in w.rows] == b and w.cfg["nhac_doc"] == 40 and w.cfg["nhac_path"].endswith("nhac")); w.destroy()
    kt("không có lỗi giao diện, không hộp thoại lạ", not loi and not hop, str((loi, hop))[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
