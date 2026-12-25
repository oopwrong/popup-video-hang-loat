"""Thử đọc nhiều câu cùng lúc trên một bộ giọng và đọc sẵn ở dưới nền: câu nào ra đúng giọng của câu đó, không lẫn, dừng được, đổi ý thì bỏ.
python test_doc_san.py [phần: 1 đọc cùng lúc bằng giọng thật, 2 hàng chờ đọc sẵn (giọng giả), 3 trong app (giọng giả)]"""
import glob, os, shutil, subprocess, sys, tempfile, threading, time; import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import adam as AD, engine as E, voice as V, nhan_nha as NN, doc_san as DS
PHAN = sys.argv[1] if len(sys.argv) > 1 else "123"
D = tempfile.mkdtemp(prefix="thu_ds_").replace("\\", "/"); V.CACHE = D + "/giong"; dem = [0, 0]


def kt(ten, dung, them=""):
    dem[0 if dung else 1] += 1; print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" else ""), flush=True)


def cho(dk, s=20):
    e = time.time() + s
    while time.time() < e and not dk(): time.sleep(.01)
    return bool(dk())


CFG = dict(E.DEFAULT_CFG, voice_on=True, voice_engine="adam", voice_rate=0)
if "1" in PHAN:
    CAU = ["Túi xách da mềm, đựng vừa laptop.", "Nồi chiên này nướng gà giòn rụm.", "Áo khoác gió nhẹ, đi mưa không ướt.", "Bao lì xì mở ra là cảnh Tết."]
    ra, luc, that = {}, [], AD._muon
    def doc(c): ra[c] = V.synth(c, dict(CFG, voice_style=E.VOICE_STYLE[1]))
    t = time.time(); ls = [threading.Thread(target=doc, args=(c,)) for c in CAU]; [x.start() for x in ls]
    while any(x.is_alive() for x in ls): luc.append(AD._so_doc); time.sleep(.02)
    t = time.time() - t; giay = sum(d for _, d in ra.values()); kt(f"4 câu đọc cùng lúc, nhiều nhất {AD.CUNG_LUC} câu một lượt, xong thì trả hết", len(ra) == 4 and max(luc) == AD.CUNG_LUC and AD._so_doc == 0, f"{giay:.1f} giây tiếng mất {t:.1f} giây")
    import wave
    def nghe(c):
        with wave.open(ra[c][0]) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        return " ".join(w for w, _ in NN.moc_chu(x))
    def giong(a, b): a, b = ([NN._am(w) for w in NN._chu(x)] for x in (a, b)); return sum(w in b for w in a) / len(a)
    nghe_ra = {c: nghe(c) for c in CAU}; bang = {c: {k: round(giong(k, nghe_ra[c]), 2) for k in CAU} for c in CAU}
    kt("nghe lại: file nào đúng lời của câu đó, không lẫn sang câu khác", all(max(bang[c], key=bang[c].get) == c and bang[c][c] >= .7 for c in CAU), str([bang[c][c] for c in CAU]) + " " + str(list(nghe_ra.values())))
    kt("đang đọc dở thì không nhả bộ giọng khỏi RAM", not (AD.__dict__.__setitem__("_so_doc", 1), V._dung_cuoi.__setitem__(0, time.time() - 999), V.nha_ram())[-1] and AD._eng is not None); AD._so_doc = 0
    kt("để không lâu thì nhả", V.nha_ram() and AD._eng is None)

# ---------------------------------------------------------------- giọng giả: mỗi câu mất một lúc, ghi lại ai đọc gì
dang, dinh, nhat, khoa, CHAM = [0], [0], [], threading.Lock(), [.15]
def save_gia(text, path, stop=None, stopped=RuntimeError, giong=None, kieu=None):
    with khoa: dang[0] += 1; dinh[0] = max(dinh[0], dang[0]); nhat.append(text)
    try:
        for _ in range(int(CHAM[0] / .01)):
            if stop and stop(): raise stopped()
            time.sleep(.01)
        if "hỏng" in text: raise AD.AdamError("thử lỗi")
        n = 24000 + 2400 * (sum(map(ord, text)) % 20); import wave                # mỗi câu một độ dài riêng, để biết file nào của câu nào
        with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.sin(np.arange(n) / 20) * 9000).astype("<i2").tobytes())
    finally:
        with khoa: dang[0] -= 1
def lam_moi(): nhat.clear(); dinh[0] = 0
if set("23") & set(PHAN): AD.save = save_gia; AD.folder = lambda g=None: D
if "2" in PHAN:
    bao = []; ds = DS.DocSan(lambda: bao.append(1)); rows = [{"voice": f"Câu số {i} nè."} for i in range(8)] + [{"voice": "Câu số 1 nè."}, {"voice": ""}]
    can = V.chua_doc(rows, CFG); kt("câu trùng, câu trống không tính", len(can) == 8 and list(can.values())[0] == "Câu số 0 nè.")
    ds.dat(can, CFG, 2); ds.dat(can, CFG, 2); kt("đọc hết, tối đa 2 câu cùng lúc, không câu nào đọc hai lần", cho(lambda: len(bao) == 8 and not ds.so) and dinh[0] == 2 and sorted(nhat) == sorted(can.values()), f"{dinh} {len(nhat)}")
    kt("đọc rồi thì không còn trong danh sách cần đọc, đổi tốc độ đọc cũng không phải đọc lại", not V.chua_doc(rows, CFG) and not V.chua_doc(rows, dict(CFG, voice_rate=20)))
    lam_moi(); CHAM[0] = 3; can = V.chua_doc([{"voice": "Câu dài một."}, {"voice": "Câu dài hai."}, {"voice": "Câu dài ba."}], CFG); ds.dat(can, CFG, 2); cho(lambda: dang[0] == 2); t = time.time(); ds.nghi(); ok = cho(lambda: not ds.so and not dang[0], 3)
    kt("không cần nữa thì bỏ ngay giữa chừng, không để lại file dở", ok and time.time() - t < 1 and len(V.chua_doc([{"voice": "Câu dài một."}], CFG)) == 1 and not [f for f in os.listdir(V.CACHE) if not f.endswith(".wav")], f"{time.time() - t:.2f}s {len(nhat)}")
    CHAM[0] = .6; lam_moi(); a, b, c = ({"voice": f"Đổi ý {k}."} for k in "abc"); ds.dat(V.chua_doc([a, b], CFG), CFG, 1); cho(lambda: dang[0]); ds.dat(V.chua_doc([c, a], CFG), CFG, 1); kt("đổi danh sách giữa chừng: câu đang đọc còn cần thì đọc nốt, câu bỏ thì không đọc", cho(lambda: not ds.so) and nhat == ["Đổi ý a.", "Đổi ý c."], str(nhat))
    CHAM[0] = .1; lam_moi(); rows = [{"voice": "Câu hỏng."}, {"voice": "Câu lành."}]; ds.dat(V.chua_doc(rows, CFG), CFG, 1); cho(lambda: not ds.so); ds.dat(V.chua_doc(rows, CFG), CFG, 1); cho(lambda: not ds.so); kt("câu lỗi thì bỏ qua, không đọc đi đọc lại, câu sau vẫn đọc", nhat == ["Câu hỏng.", "Câu lành."], str(nhat))
    CHAM[0] = .05; lam_moi(); rows = [{"voice": f"Loạn {i}."} for i in range(30)]; import random; random.seed(3)
    for _ in range(60): ds.dat(V.chua_doc(random.sample(rows, 12), CFG), CFG, random.choice((1, 2, 3))); time.sleep(.01)
    ds.dat(V.chua_doc(rows, CFG), CFG, 3); ok = cho(lambda: not ds.so); d = [round(V.duration(V._cache_file(r["voice"], CFG)[0]), 4) == round((24000 + 2400 * (sum(map(ord, r["voice"])) % 20)) / 48000 , 4) for r in rows]
    kt("đổi danh sách liên tục 60 lần: vẫn đủ 30 câu, câu nào đúng file câu đó, không kẹt luồng", ok and not V.chua_doc(rows, CFG) and dinh[0] <= 3 and not ds.dang, f"đúng {sum(d)}/30, cùng lúc {dinh[0]}")
if "3" in PHAN:
    import app as A, buoc_popup as BP, viet_ai as AI
    A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = D; hop, loi = [], []; A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
    os.makedirs(D + "/goc"); [subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=180x320:r=25:d=4", "-pix_fmt", "yuv420p", "-preset", "ultrafast", f"{D}/goc/v{i}.mp4"], check=True) for i in range(5)]
    w = A.App(); w.geometry("1400x850+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); w.sv["gpu"].set(False)
    def doi(dk, s=20):
        e = time.time() + s
        while time.time() < e and not dk(): w.update(); time.sleep(.01)
        return bool(dk())
    w.them_video(sorted(glob.glob(D + "/goc/*.mp4"))); w.sv["td_cach"].set("tay"); w.sv["voice_on"].set(True); w.sv["stk_on"].set(False)
    for i, r in enumerate(w.rows): r["voice"] = f"Lời đọc của video {i}."; r["segs"]["start"].update(title=f"Tiêu đề {i}")
    w.gan_popup(); w.refresh_table(); lam_moi(); w.sang("content"); doi(lambda: False, 2.2); kt("còn ở bước Kịch bản thì chưa đọc gì", not nhat)
    w.sang("popup"); kt("sang bước Popup: tự đọc sẵn hết ở dưới nền", doi(lambda: len(nhat) == 5 and not w.doc_san.so) and dinh[0] <= max(1, AD.CUNG_LUC - 1) and not w.running, f"{sorted(nhat)} {dinh}")
    lam_moi(); w.rows[2]["voice"] = "Lời mới."; w.da_sua(w.rows[2]); w.sang("run"); kt("sửa lời một video: chỉ đọc lại đúng câu đó, bước Xuất có ghi còn mấy video", "còn 1 video" in w.lbl_sum.cget("text") and doi(lambda: nhat == ["Lời mới."] and not w.doc_san.so), w.lbl_sum.cget("text")[-90:]); doi(lambda: False, .4); kt("đọc xong thì câu nhắc tự mất", "đọc sẵn" not in w.lbl_sum.cget("text"))
    lam_moi(); t = time.time(); w.run(False); doi(lambda: not w.running, 60); kt("xuất: lấy giọng đã đọc sẵn, không đọc lại câu nào", not nhat and all(r["status"].startswith("OK") for r in w.rows), f"{time.time() - t:.1f}s {[r['status'] for r in w.rows]}")
    # lời đọc ngắn hơn hình: cuối video im tiếng thì phải nhắc trước khi xuất
    chu = lambda: (w.ve_luong(), w.update(), w.lbl_sum.cget("text"))[-1]; w.meta.clear(); w.sang("run"); dai = [4 - V.measured(r["voice"], w.cfg) for r in w.rows]; im = [round(x) for x in dai if x >= A.IM_LAU]
    kt("lời đọc ngắn hơn hình: bước Xuất nhắc mấy video, im mấy giây", 0 < len(im) <= 5 and doi(lambda: f"{len(im)} video im tiếng {min(im)}" in chu(), 8), chu()[-150:])
    w.rows[0]["khop"] = True; a = w.im_cuoi(w.rows[0]); w.rows[0].pop("khop"); w.sv["nhac_on"].set(True); b = "im tiếng" in chu(); w.sv["nhac_on"].set(False); w.sv["voice_goc"].set(E.TIENG_GOC[2]); c = "im tiếng" in chu(); w.sv["voice_goc"].set(E.TIENG_GOC[0]); w.sv["voice_on"].set(False); d = "im tiếng" in chu(); w.sv["voice_on"].set(True)
    kt("video đã cắt theo lời đọc, có nhạc nền, giữ tiếng gốc hay không đọc thì không nhắc", a <= E.VOICE_DUOI + .05 and not (b or c or d) and "im tiếng" in chu(), f"{a:.2f} {b} {c} {d}")
    w.sang("content"); w.chon_dong(0) if hasattr(w, "chon_dong") else (w.tree.selection_set("0"), w.on_select()); w.update_voice_info(); kt("cửa sổ sửa kịch bản cũng nhắc", not hasattr(w, "lbl_vinfo") or w.im_cuoi(w.rows[0]) < A.IM_LAU or "không có tiếng" in w.lbl_vinfo.cget("text"), w.lbl_vinfo.cget("text")[-110:] if hasattr(w, "lbl_vinfo") else "")
    lam_moi(); CHAM[0] = .5; w.sang("content")
    for i, r in enumerate(w.rows): r["voice"] = f"Lần hai, video {i}."; w.da_sua(r)
    w.refresh_table(); t = time.time(); w.run(False); doi(lambda: not w.running, 60); kt("chưa kịp đọc sẵn mà bấm xuất: vừa đọc vừa dựng, mỗi câu đọc một lần", sorted(nhat) == [f"Lần hai, video {i}." for i in range(5)] and all(r["status"].startswith("OK") for r in w.rows) and dinh[0] <= AD.CUNG_LUC, f"{time.time() - t:.1f}s, cùng lúc {dinh[0]}, {len(nhat)} lần")
    def dung_tieng(i): d = E.probe(f"{D}/xuat/v{i}.mp4"); return d
    lam_moi(); CHAM[0] = 5
    for i, r in enumerate(w.rows): r["voice"] = f"Lần ba, video {i}."; w.da_sua(r)
    w.refresh_table(); w.run(False); doi(lambda: dang[0] >= 1, 5); t = time.time(); w.stop_run(); kt("bấm Dừng lúc đang đọc: dừng ngay", doi(lambda: not w.running, 5) and time.time() - t < 2.5 and not dang[0], f"{time.time() - t:.1f}s"); n = len(nhat); w.sang("content"); doi(lambda: False, 2.2); kt("dừng rồi thì không tự đọc tiếp ở bước Kịch bản", len(nhat) == n and not dang[0])
    CHAM[0] = .1; w.sang("run"); doi(lambda: not w.doc_san.so and not V.chua_doc(w.rows, w.cfg)); lam_moi(); w.sv["voice_engine"].set("edge"); [r.update(voice=r["voice"] + " Nha.") for r in w.rows]; w.ve_luong(); doi(lambda: False, 2.2); kt("giọng qua mạng thì không tự gửi chữ đi trước khi bấm xuất", not nhat and not w.doc_san.can)
    w._on_close(); kt("không có lỗi giao diện, không hộp thoại lạ", not loi and not hop, str((loi, hop))[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: {dem[0]} đạt, {dem[1]} hỏng"); sys.exit(bool(dem[1]))
