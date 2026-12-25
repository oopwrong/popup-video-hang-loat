"""Thử cửa sổ Kịch bản và nút áp toạ độ như người dùng bấm. Giọng đọc được thay bằng tiếng bíp đúng số giây cho nhanh."""
import copy, glob, os, shutil, subprocess, sys, tempfile, threading, time, wave; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)      # kẹt quá 100 giây thì in ra đang đứng ở đâu
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import app as A, engine as E, voice as V, kich_ban as K, mixer as M
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
PHAN = sys.argv[1] if len(sys.argv) > 1 else "123"           # 1: áp toạ độ + chạy + xuất; 2: chạy lần hai, dừng, mở lại; 3: tốc độ đọc
for k in M.SIZES: M.SIZES[k] = tuple(v // 3 for v in M.SIZES[k])       # ghép cỡ nhỏ cho nhanh
from PIL import Image, ImageDraw
D = tempfile.mkdtemp(prefix="thu_kb_"); A.STATE = os.path.join(D, "project.json"); A.DEFAULT_OUT = os.path.join(D, "xuat"); dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


DAI = {"v08": 8, "v12": 12.6, "v16": 16.5, "v25": 25.8, "v40": 40}; N = os.path.join(D, "nguon"); os.makedirs(N)
ps = [subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=360x640:r=25,hue=h={i * 60}", "-f", "lavfi", "-i", f"sine=f={300 + i * 100}", "-t", str(d),
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f"{N}/{n}.mp4"]) for i, (n, d) in enumerate(DAI.items())]; [p.wait() for p in ps]
open(N + "/hong.mp4", "wb").write(b"0" * 300)
# tinh: chỉ là một tấm hình kèm nhạc; tay: người dùng đã tự nhập voice. Cả hai đều vừa hơn v12, nhưng không được lấy
im = Image.new("RGB", (360, 640), (200, 60, 90)); ImageDraw.Draw(im).ellipse([60, 200, 300, 440], fill=(20, 90, 200)); im.save(D + "/hinh.png")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-r", "25", "-i", D + "/hinh.png", "-f", "lavfi", "-i", "sine=f=500", "-t", "12.52", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", N + "/tinh.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", N + "/v12.mp4", "-t", "12.55", "-c:v", "libx264", "-preset", "ultrafast", N + "/tay.mp4"], check=True)
for n, w, h in (("p1", 1080, 800), ("p2", 1080, 900), ("p3", 2160, 1600), ("p4", 1080, 700)):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).rectangle([40, 60, w - 40, h - 40], fill=(180, 20, 40, 230)); im.save(f"{D}/{n}.png")
GIAY = {"mười hai": 12.0, "mười sáu": 15.8, "ba mươi": 30.0, "quá ngắn": 4.0, "hai lăm": 25.0, "bốn tư": 44.0}; goi = []


def giay(t): return next(d for k, d in GIAY.items() if k in t)


khoa = threading.Lock()                                       # V.synth thật cũng khoá: hai video cùng lời mà ghi chung một file thì có lúc đọc phải file rỗng


def synth(text, cfg, stop=None):
    p = os.path.join(D, "wav", "%08x.wav" % (hash((text, cfg["voice_rate"])) & 0xffffffff)); os.makedirs(D + "/wav", exist_ok=True); goi.append(text)
    if "hỏng" in text: raise V.VoiceError("giọng lỗi thử")
    d = giay(text) / (1 + cfg["voice_rate"] / 100)
    with khoa: os.path.isfile(p) or subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=880:r=48000", "-t", str(d), "-ac", "1", p], check=True); return p, V.duration(p)


V.synth = synth; V.measured = lambda t, c: giay(t) / (1 + c["voice_rate"] / 100) if t in goi and "hỏng" not in t else None
hop, loi = [], []
V.estimate = lambda t, c: (39 if "hỏng" in t else giay(t)) / (1 + c["voice_rate"] / 100)      # ước tính đúng bằng số giây giả
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True


def cua_so():
    w = A.App(); w.geometry("1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); return w


def cho(w, dk, s=60):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


w = cua_so(); w.update()
A.filedialog.askopenfilenames = lambda *a, **k: [f"{D}/p4.png"]
if "1" in PHAN:
    # ---- áp toạ độ cho mọi popup
    A.filedialog.askopenfilenames = lambda *a, **k: [f"{D}/p{i}.png" for i in (1, 2, 3)]; w.add_popup(); kt("popup khổ lạ thì app nhắc", "2160px" in hop.pop()[1]); w.cur_seg.set("end"); w.on_seg_change()
    A.filedialog.askopenfilenames = lambda *a, **k: [f"{D}/p4.png"]; w.add_popup(); w.cur_seg.set("start"); w.on_seg_change(); w.nb.select(w.tabs["popup"]); w.chon_popup(0); w.update()
    truoc = copy.deepcopy(w.popups); w.ed_zone.set("desc"); w.on_zone_radio(); w.update()
    for k, v in zip(range(4), (26, 1152, 907, 422)): w.zv[("box", k)].set(str(v))
    w.zv[("max_size", None)].set("47"); kt("chưa bấm thì popup khác giữ nguyên, chưa có nút hoàn tác", w.popups["start"][1] == truoc["start"][1] and not w.btn_ap_undo.winfo_manager())
    w.ap_tat_ca(); w.update(); B = lambda s, i, k="desc": w.popups[s][i]["zones"][k]
    kt("áp X, Y, Rộng, Cao cho mọi popup, cả phần Cuối", B("start", 1)["box"] == B("end", 0)["box"] == [26, 1152, 907, 422])
    kt("popup khổ gấp đôi thì toạ độ nhân đôi", B("start", 2)["box"] == [52, 2304, 1814, 844]); kt("cỡ chữ và khung khác không đổi", B("start", 1)["max_size"] == truoc["start"][1]["zones"]["desc"]["max_size"] != 47 and B("start", 1, "title") == truoc["start"][1]["zones"]["title"])
    kt("báo số popup, hiện nút hoàn tác", "3 popup khác" in w.lbl_ap.cget("text") and w.btn_ap_undo.winfo_manager() == "grid"); w.ap_hoan_tac(); w.update()
    kt("hoàn tác trả lại y như cũ, popup đang chỉnh giữ nguyên", w.popups["start"][1:] == truoc["start"][1:] and w.popups["end"] == truoc["end"] and B("start", 0)["box"][0] == 26 and not w.btn_ap_undo.winfo_manager())
    w.ap_chu.set(True); w.ed_zone.set("date"); w.on_zone_radio(); w.zv[("max_size", None)].set("30"); w.ap_tat_ca(); w.update()
    kt("tích thêm thì chép cả cỡ chữ, bật khung đang tắt", B("start", 1, "date")["max_size"] == 30 and B("start", 2, "date")["max_size"] == 60 and B("end", 0, "date")["enabled"] and "bật thêm" in w.lbl_ap.cget("text") and B("start", 1, "date")["color"] == truoc["start"][1]["zones"]["date"]["color"])
    w.zv[("box", 0)].set("70"); w.update(); kt("chỉnh tiếp thì nút hoàn tác tự ẩn", w._ap_undo is None and not w.btn_ap_undo.winfo_manager()); w.ap_chu.set(False)
w.sv["gpu"].set(False); w.cfg.update(mix_out=D + "/tron", mix_min=2.0, mix_max=3.0); w.sv["voice_goc"].set(E.TIENG_GOC[0]); w.open_kb(); k = w.kb_win; k.geometry("+5000+40"); w.update()
if "1" in PHAN:
    k.chay(); kt("bảng trống, chưa dán gì thì nhắc", hop and "kịch bản" in hop.pop()[1])
    k.t.insert("1.0", "Kịch bản mười hai giây."); w.update(); k.chay(); kt("bảng chưa có video thì nhắc thêm video", hop and "Bảng chưa có video" in hop.pop()[1])
    w.rows = [w.new_row(f"{N}/{n}.mp4") for n in ("v08", "v12", "tinh", "tay", "v16", "v25", "v40", "hong")]; w.rows[3]["voice"] = "Tự nhập mười hai giây."; w.refresh_table(); w.tree.selection_set("0"); w.update()
    kt("cửa sổ hiện đúng số video trong bảng", k.lbl_nguon.cget("text") == "8 video trong bảng, 1 đã có voice", k.lbl_nguon.cget("text")); k.t.delete("1.0", "end")
    k.t.insert("1.0", "Kịch bản mười hai giây.\n\nKịch bản mười sáu giây.\n\nKịch bản ba mươi giây.\n\nKịch bản quá ngắn.\n\nKịch bản hỏng.\n\nKịch bản hai lăm giây."); cho(w, lambda: len(k.tree.get_children()) == 6, 5)
    kt("đếm đúng 6 kịch bản", k.lbl_dem.cget("text").startswith("6 kịch bản"), k.lbl_dem.cget("text")); goi.clear(); kt("mặc định không ghép thêm video, ẩn ô lưu video ghép", not w.cfg["kb_ghep"] and not k.fr_ghep[0].winfo_manager()); k.chay(); cho(w, lambda: not w.running, 40); kq = [k.tree.item(i, "values")[3] for i in k.tree.get_children()]
    kt("8 video vẫn là 8 video: 3 cái có voice mới, kịch bản 30 giây không có video vừa thì bỏ", len(w.rows) == 8 and [bool(r.get("khop")) for r in w.rows] == [False, True, False, False, True, True, False, False] and kq[2].startswith("bỏ, không còn video dài") and k.tree.item("2", "tags")[0] == "bo" and "Bỏ 1 kịch bản" in k.lbl.cget("text") and not os.path.isdir(D + "/tron"), k.lbl.cget("text"))
    kt("không đọc kịch bản chắc chắn không vừa; cái quá ngắn và cái lỗi vẫn báo đỏ", not any("ba mươi" in x or "quá ngắn" in x for x in goi) and "BỎ QUA" in kq[3] and "giọng lỗi thử" in kq[4], str(goi)); k.go(); k.v["kb_ghep"].set("1"); cho(w, lambda: k.fr_ghep[0].winfo_manager() == "grid", 3)
    t = time.time(); k.chay(); w.update(); kt("đang chạy thì khoá nút", k.btn.instate(["disabled"]) and w.btn_tiep.instate(["disabled"]) and k.btn_dung.instate(["!disabled"]))
    kt("chạy xong", cho(w, lambda: not w.running, 70), f"{time.time() - t:.1f}s"); kq = [k.tree.item(i, "values")[3] for i in k.tree.get_children()]; ten = [os.path.basename(r["video"]) for r in w.rows]
    kt("12s, 15,8s, 25s lấy đúng video dài khớp; 30s thì tự ghép", [bool(r.get("khop")) for r in w.rows] == [False, True, False, False, True, True, False, False, True] and [w.rows[x]["voice"] for x in (1, 4, 5)] == ["Kịch bản mười hai giây.", "Kịch bản mười sáu giây.", "Kịch bản hai lăm giây."] and ten[8].startswith("kichban_") and len(ten) == 9, " | ".join(kq))
    kt("đang chọn 1 dòng vẫn ghép từ nhiều video, không dùng video hình đứng yên", "video mới, ghép" in kq[2] and int(kq[2].split(" đoạn từ ")[1].split()[0]) >= 4 and "tinh.mp4" in k.lbl.cget("text") and "tinh" not in " ".join(kq), k.lbl.cget("text"))
    kt("video tự nhập voice thì để yên, dòng không có voice vẫn còn trong bảng", w.rows[3]["voice"] == "Tự nhập mười hai giây." and not any(w.rows[x]["voice"] for x in (0, 2, 6, 7)) and [w.tree.set(str(x), "voice") for x in range(9)] == ["", "✓", "", "✓", "✓", "✓", "", "", "✓"])
    kt("mọi dòng đều được bốc popup sẵn", all(r["segs"]["start"]["popup"] for r in w.rows))
    kt("video ghép dài đúng voice + 0,5 giây", abs(E.probe(w.rows[8]["video"])[2] - 30.5) < .08, str(E.probe(w.rows[8]["video"])[2])); kt("cái quá ngắn và cái lỗi báo đỏ, không làm hỏng cái khác", "BỎ QUA" in kq[3] and "giọng lỗi thử" in kq[4] and k.tree.item("3", "tags")[0] == k.tree.item("4", "tags")[0] == "err" and "2 kịch bản" in k.lbl.cget("text"))
    kt("dòng có voice mới được chọn sẵn, bật voice", w.sel_idx() == [1, 4, 5, 8] and w.cfg["voice_on"])
    w.sv["seg_start_on"].set(False); w.sv["seg_end_on"].set(True); w.cur_seg.set("end"); w.on_seg_change(); w.sang("content"); w.tree.selection_set("1"); cho(w, lambda: "cắt còn" in w.lbl_vinfo.cget("text"), 8); kt("khung kịch bản báo sẽ cắt còn 12,5 giây, VỪA", "cắt còn 12.5 giây" in w.lbl_vinfo.cget("text") and "VỪA" in w.lbl_vinfo.cget("text"), w.lbl_vinfo.cget("text").replace("\n", " / "))
    w.run(False); cho(w, lambda: not w.running, 60); f = [os.path.join(D, "xuat", x) for x in ("v12.mp4", "v16.mp4", "v25.mp4")]; kt("Chạy TẤT CẢ: 8 video đều ra, có voice hay không; chỉ file hỏng báo lỗi", [r["status"][:2] for r in w.rows] == ["OK"] * 7 + ["LỖ", "OK"] and len(glob.glob(D + "/xuat/*.mp4")) == 8, " | ".join(r["status"] for r in w.rows)[:300])
    kt("video không có voice giữ nguyên độ dài và tiếng gốc", abs(E.probe(D + "/xuat/v40.mp4")[2] - 40) < .1 and abs(E.probe(D + "/xuat/tinh.mp4")[2] - 12.52) < .1 and bool(E.audio_kind(D + "/xuat/v40.mp4")))
    kt("video xuất dài đúng bằng voice + 0,5 giây", all(abs(E.probe(x)[2] - d) < .1 for x, d in zip(f, (12.5, 16.3, 25.5))), str([E.probe(x)[2] for x in f])); px = lambda t: E.frame_at(f[0], t).convert("RGB").getpixel((180, 560)); kt("popup cuối nằm sát cuối video đã cắt", sum(abs(a - b) for a, b in zip(px(11), px(8))) > 60, f"{px(8)} {px(11)}")
    am = subprocess.run(["ffmpeg", "-hide_banner", "-i", f[0], "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"], capture_output=True).stderr.decode("utf8", "ignore"); kt("tiếng đọc phủ hết video, chỉ im nửa giây cuối", am.count("silence_start") == 1 and 11.8 < float(am.split("silence_start: ")[1].split()[0]) < 12.2, am.split("silence_start: ")[-1][:8])
    w.run(False); cho(w, lambda: not w.running, 30); kt("chạy lại thì bỏ qua hết", all(r["status"].startswith("bỏ qua") for i, r in enumerate(w.rows) if i != 7))
    # gỡ voice rồi gắn kịch bản khác: bảng về như cũ, video đã xuất với voice cũ không bị đè
    cu = open(f[0], "rb").read(); vg = w.rows[8]["video"]; k.go(); w.update(); kt("gỡ voice: còn 8 dòng, voice tự nhập giữ nguyên, file ghép không bị xoá", len(w.rows) == 8 and [r["voice"] for r in w.rows if r["voice"]] == ["Tự nhập mười hai giây."] and not any(r.get("khop") for r in w.rows) and os.path.isfile(vg))
    k.t.delete("1.0", "end"); k.t.insert("1.0", "Đợt sau mười hai giây."); w.update(); k.chay(); cho(w, lambda: not w.running, 40); w.run(False, [1]); cho(w, lambda: not w.running, 40)
    kt("xuất đợt sau ra file khác, file đợt trước còn nguyên", w.rows[1]["voice"] == "Đợt sau mười hai giây." and w.rows[1]["status"].startswith("OK") and open(f[0], "rb").read() == cu and os.path.isfile(D + "/xuat/v12_2.mp4"), w.rows[1]["status"])
if "2" in PHAN:
    if PHAN == "2": w.cur_seg.set("end"); w.on_seg_change(); w.add_popup()                 # popup phần Cuối
    if 1:                                                         # bốn video đều đã có voice
        w.sv["seg_start_on"].set(False); w.sv["seg_end_on"].set(True); w.rows = [dict(w.new_row(f"{N}/{n}.mp4"), khop=True, voice="Kịch bản mười hai giây.") for n in ("v12", "v16", "v25", "v40")]; w.refresh_table()
    # lần hai: video đã dùng không được chọn lại; mỗi kịch bản 2 video; tự xuất
    k.t.delete("1.0", "end"); k.t.insert("1.0", "Lần hai mười hai giây."); k.v["kb_lan"].set("2"); k.v["kb_xuat"].set(True); k.v["kb_ghep"].set(True); k.chay(); cho(w, lambda: len(w.rows) == 6 and not w.running and w.rows[-1]["status"].startswith("OK"), 60)
    kt("lần hai: 2 video ghép khác nhau, tự bốc popup và xuất luôn", all(os.path.basename(r["video"]).startswith("kichban_") and r["status"].startswith("OK") and r["segs"]["end"]["popup"] for r in w.rows[4:]) and open(w.rows[4]["video"], "rb").read() != open(w.rows[5]["video"], "rb").read(), str([(os.path.basename(r["video"]), r["status"]) for r in w.rows[4:]]))
    k.v["kb_xuat"].set(False); k.v["kb_lan"].set("1"); k.v["kb_ghep"].set(False); k.chay(); cho(w, lambda: not w.running, 30); kt("bỏ ghép: video ghép lần trước ra khỏi bảng, file còn nguyên; hết video thì báo, không lấy trùng", len(w.rows) == 4 and len(glob.glob(D + "/tron/kichban_*.mp4")) == 2 and "không còn video" in k.tree.item("0", "values")[3] and "Video nào cũng đã có voice" in k.lbl.cget("text"), k.lbl.cget("text"))
    k.v["kb_ghep"].set(True); k.t.delete("1.0", "end"); k.t.insert("1.0", "Dừng bốn tư giây."); k.chay(); cho(w, lambda: "đọc xong" in str(k.tree.item("0", "values")), 20); w.stop_run(); kt("bấm Dừng thì dừng, không để file dở", cho(w, lambda: not w.running, 15) and len(w.rows) == 4 and "ĐÃ DỪNG" in k.lbl.cget("text") and not glob.glob(D + "/tron/*.dangxuat"))
    lam_that = K.lam; K.lam = lambda cfg, kb, *a: (a[-1](0, None, "bỏ, thử nhanh", "bo"), ([], 0, ""))[1]; k.v["kb_min"].set("9"); k.chay(); cho(w, lambda: not w.running, 5); cho(w, lambda: False, .6); K.lam = lam_that
    kt("vừa đổi cài đặt mà chạy xong ngay thì bảng kết quả không bị xoá", k.tree.item("0", "values")[3] == "bỏ, thử nhanh", str(k.tree.item("0", "values")[3])); k.v["kb_min"].set("10"); cho(w, lambda: False, .4)
    giu = w.rows; w.rows = [w.new_row(N + "/tinh.mp4")]; w.refresh_table(); k.chay(); cho(w, lambda: not w.running, 20); kt("chỉ có video hình đứng yên thì nói rõ, không ghép", "chỉ là hình đứng yên" in k.lbl.cget("text") and len(w.rows) == 1, k.lbl.cget("text")[:150]); w.rows = giu; w.refresh_table()
    w._save_state(); w.destroy(); w = cua_so(); w.update(); kt("mở lại còn nguyên kịch bản và dấu cắt theo voice", w.cfg["kb_text"].startswith("Dừng bốn tư") and all(r.get("khop") for r in w.rows) and len(w.rows) == 4); w.destroy()
if "3" in PHAN:
    # ---- tốc độ đọc: một thanh cho mọi video, kéo ở cửa sổ Kịch bản hay tab Voice đều như nhau
    if PHAN != "3": w = cua_so(); w.open_kb(); k = w.kb_win
    w.sv["seg_start_on"].set(False); w.sv["voice_on"].set(True); w.rows = [dict(w.new_row(f"{N}/{n}.mp4"), khop=True, voice=f"Kịch bản {t} giây.") for n, t in (("v12", "mười hai"), ("v16", "mười sáu"), ("v25", "hai lăm"))]; w.refresh_table(); w.update()
    def keo(x): return [x] * (x.winfo_class() == "TScale") + [s for c in x.winfo_children() for s in keo(c)]
    w.sv["voice_rate"].set("35"); w.update(); tk_kb, tk_v = [s for s in keo(k) if float(s.get()) == 35], [s for s in keo(w.tabs["content"]) if float(s.get()) == 35]; kt("mỗi chỗ có một thanh tốc độ", len(tk_kb) == len(tk_v) == 1, f"{len(tk_kb)}, {len(tk_v)}")
    tk_kb[0].set(25); w.update(); kt("kéo ở cửa sổ Kịch bản thì thanh ở bước 2 chạy theo", w.cfg["voice_rate"] == 25 and float(tk_v[0].get()) == 25, str(w.cfg["voice_rate"]))
    ba = keo(w.tabs["content"]) + keo(w.tabs["set"])[:3]; so = []
    for i, c in enumerate(ba): c.set(20 + i * 15); w.update(); so.append([x.cget("text") for x in c.master.winfo_children() if x.winfo_class() == "TLabel"][0])
    kt("số cạnh năm thanh kéo hiện đúng ngay, không chậm một nhịp", so == ["20%", "35%", "50%", "65%", "80%"] and [w.cfg[x] for x in ("voice_rate", "voice_volume", "voice_bg", "nhac_doc", "nhac_vang")] == [20, 35, 50, 65, 80], str(so))
    X = [os.path.join(D, "xuat", x) for x in ("v12.mp4", "v16.mp4", "v25.mp4")]
    def xuat(v): tk_v[0].set(v); w.update(); w.run(False); cho(w, lambda: not w.running, 60); return [r["status"] for r in w.rows]
    s1 = xuat(25); kt("nhanh 25%: cả 3 video đều nhanh lên, dài đúng voice mới + 0,5 giây", all(x.startswith("OK") for x in s1) and all(abs(E.probe(x)[2] - d / 1.25 - .5) < .1 for x, d in zip(X, (12, 15.8, 25))), str([E.probe(x)[2] for x in X]))
    kt("kéo ở bước 2 thì cửa sổ Kịch bản chạy theo", (tk_v[0].set(50), w.update(), float(tk_kb[0].get()))[2] == 50)
    s2 = xuat(0); kt("đổi về 0% thì xuất lại, không bỏ qua", all(x.startswith("OK") for x in s2) and all(abs(E.probe(x)[2] - d - .5) < .1 for x, d in zip(X, (12, 15.8, 25))), " | ".join(s2)[:150])
    s3 = xuat(-20); kt("chậm quá, voice dài hơn video thì báo rõ, không xuất hỏng", all("không vừa video" in x for x in s3), " | ".join(s3)[:200]); w.destroy()
kt("không có lỗi giao diện, không hộp thoại lạ", not loi and not hop, str((loi, hop))[:400]); shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
