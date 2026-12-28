"""Thử câu hook: tách và soi câu mở đầu, AI viết hook, giọng nhấn hook, chữ hook nổi trên hình rồi mới tới popup. python test_hook.py [1|2|3]   (2 cần bộ giọng và bộ dò chữ)"""
import glob, json, os, shutil, subprocess, sys, tempfile, time, wave; import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
import app as A, engine as E, voice as V, cau_hook as H, can_hinh as C, viet_ai as AI, tu_dong as TD, nhan_nha as NN
PHAN = sys.argv[1] if len(sys.argv) > 1 else "123"
D = tempfile.mkdtemp(prefix="thu_hook_").replace("\\", "/"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = V.CACHE = D; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" and (not dung or len(str(them)) < 90) else ""), flush=True)


def video(ten, dai, mau="gray", s="720x1280"):
    f = f"{D}/{ten}.mp4"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color={mau}:s={s}:r=25:d={dai}", "-f", "lavfi", "-i", f"sine=f=300:d={dai}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", f], check=True); return f


BAI = "Bao lì xì mở ra có cả mâm bánh chưng? Kéo nhẹ một cái là đầu lân nhô ra. Giá 79k thôi, bấm giỏ hàng nha."
if "1" in PHAN:
    thu = {BAI: "Bao lì xì mở ra có cả mâm bánh chưng?", "Khoan đã! Tết này lì xì kiểu gì cho vui? Xem nhé.": "Khoan đã! Tết này lì xì kiểu gì cho vui?", "Giá chỉ 79.000đ mà được cả bộ. Xem đi.": "Giá chỉ 79.000đ mà được cả bộ.",
           "Bao lì xì mở ra có bánh chưng\nKéo nhẹ một cái": "Bao lì xì mở ra có bánh chưng", "Vải *mềm* và mát lắm nha… Thử xem": "Vải mềm và mát lắm nha…", "  không có dấu câu nào hết trơn ": "không có dấu câu nào hết trơn", "": "", "Mặc 1.5 mét vải á?! Thật.": "Mặc 1.5 mét vải á?!"}
    kt("tách đúng câu mở đầu, không cắt giữa số tiền", all(H.cau_dau(a) == b for a, b in thu.items()), str([(H.cau_dau(a), b) for a, b in thu.items() if H.cau_dau(a) != b]))
    t = "\n  Khoan đã! Vải này mát ghê.  Tiếp nè."; a, b = H.khoang(t); kt("khoảng tô vàng khớp đúng chữ đang gõ", t[a:b] == "Khoan đã! Vải này mát ghê.", t[a:b])
    kt("xuống dòng không chấm câu: giọng đọc vẫn ngắt, hook vẫn là dòng đầu", V.clean("Vải này mát ghê luôn 😍\nMặc cả ngày, vẫn dễ chịu,\nnhẹ người.\n\nThử đi") == "Vải này mát ghê luôn. Mặc cả ngày, vẫn dễ chịu, nhẹ người. Thử đi", V.clean("Vải này mát ghê luôn 😍\nMặc cả ngày, vẫn dễ chịu,\nnhẹ người.\n\nThử đi"))
    dai = "Hôm trước mình đi chợ Tết với mẹ thấy người ta bán rất nhiều loại bao lì xì khác nhau mà chẳng ưng cái nào hết. Rồi."
    kt("hook quá dài thì không hiện chữ, có vế đầu gọn thì hiện vế đầu", H.chu_hien(dai) == "" and H.chu_hien("Ai hay nằm lướt điện thoại xem bộ này nhé, " + dai) == "Ai hay nằm lướt điện thoại xem bộ này nhé" and H.chu_hien(BAI)[-1] == "?" and H.chu_hien("Vải mềm lắm nha. Thử.") == "Vải mềm lắm nha")
    vua = "Ủa sao bao lì xì nhỏ xíu mà mở ra có cả mâm cỗ Tết thế này. Xem nha."; kt("câu tới 17 chữ vẫn hiện trọn, thêm một chữ thì thôi", H.chu_hien(vua) == "Ủa sao bao lì xì nhỏ xíu mà mở ra có cả mâm cỗ Tết thế này" and H.chu_hien(vua.replace("Ủa", "Ủa mà")) == "", H.chu_hien(vua))
    xau = ["Chào cả nhà, hôm nay mình có bộ này.", "Xin chào mọi người nha.", "Hôm nay mình giới thiệu bao lì xì.", "Đây là mẫu bao lì xì mới nhất nhà mình.", "Mình xin giới thiệu bộ đồ này.", dai]
    tot = [BAI, "Đừng vội mua áo mới cho Tết này.", "79k mà được cả bộ?", "Hôm nay áo chỉ còn 79k thôi á?", "Chào Tết bằng bộ này thì sao?"[5:], "Ai bảo lì xì chỉ để đựng tiền?"]
    kt("bắt được lời chào, mở đầu nhạt, câu dài; câu tốt cho qua", all(map(H.xau, xau)) and not any(map(H.xau, tot)), str([x for x in xau if not H.xau(x)] + [(x, H.xau(x)) for x in tot if H.xau(x)]))
    kt("hook trùng video khác thì báo, khác thì thôi", "trùng" in H.xau(BAI, ["bao lì xì mở ra có cả MÂM bánh chưng! Khác đoạn sau."]) and not H.xau(BAI, ["Kéo nhẹ một cái là đầu lân nhô ra."]) and H.xau("", ["x"]) == "")

    # giờ hiện
    cfg = dict(E.DEFAULT_CFG, voice_on=True, voice_engine="nu"); f = V._cache_file(BAI, cfg)[0]; sr = 24000; x = (np.random.default_rng(1).normal(0, 6000, sr * 9)).astype(np.int16)
    for a, b in ((2.40, 2.80), (5.2, 5.6), (7.0, 7.15)): x[int(a * sr):int(b * sr)] = 0
    uoc = H.lich(BAI, cfg, 20)
    with wave.open(f, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.tobytes())
    that = H.lich(BAI, cfg, 20); kt("chưa có giọng thì ước tính, có giọng thì tắt đúng chỗ nghỉ sau câu đầu", uoc and abs(uoc[2] - 2.4) < 1.2 and that[1] == 0 and abs(that[2] - 2.55) < .03, str((uoc, that)))
    kt("đọc trễ thì hook hiện theo giọng", H.lich(BAI, dict(cfg, voice_at=1.0), 20)[1:] == (0.9, round(that[2] + 1.0, 2)), str(H.lich(BAI, dict(cfg, voice_at=1.0), 20)))
    kt("tắt hook, không đọc, không có lời, video quá ngắn: không hiện", not any((H.lich(BAI, dict(cfg, hook_on=False), 20), H.lich(BAI, dict(cfg, voice_on=False), 20), H.lich("", cfg, 20), H.lich(dai, cfg, 20), H.lich(BAI, cfg, .8))) and H.lich(BAI, cfg, 2)[2] <= 2)
    sai = []
    for dur in (1.5, 2.5, 3.5, 5, 6.5, 8, 10, 15, 30, 60):
        for h in (0, 1.2, 2.5, 4.4):
            for ss in (("start",), ("start", "mid", "end"), ("mid", "end"), ("end",), ("start", "mid", "end", "all")):
                q = E.cac_doan(cfg, ss, dur, min(h, dur)); m = sorted(v for s, v in q.items() if s != "all")
                if any(a < min(h, dur) - 1e-6 for a, b in m) or any(b > dur + 1e-6 or b < a for a, b in m) or any(x[1] > y[0] for x, y in zip(m, m[1:])): sai.append((dur, h, ss, q))
    kt("popup nào cũng đợi hook tắt mới lên, không chồng nhau, không lố video", not sai, str(sai[:2]))

    # hình
    sai, co = [], []
    for k in H.MAU:
        nen, _, mau, nhan = H.MAU[k]; tp = [C.tuong_phan(c, np.array([[v / 255 for v in nen]])) for c in (mau, nhan)]; co.append(min(tp))
        if tp[0] < 7 or tp[1] < 4: sai.append((k, [round(float(v), 1) for v in tp]))
    kt("11 kiểu màu, chữ và số giá đều dễ đọc", len(H.MAU) == 11 and {p["kieu"] for p in E.bo_san("start")} == set(H.MAU) and not sai, str(sai))
    sai = []
    for vw, vh in ((720, 1280), (1080, 1920), (1080, 1080), (1920, 1080), (540, 960)):
        for c in (*tot, vua, "Có ai mê mấy món đồ nhỏ xinh mà giá chỉ có 79k giống mình không nè", "Những chiếc quần ống rộng không nhăn nhúng thường chiếm chỗ trong tủ", "Bộ đồ này có gì mà ai cũng hỏi mua, giá chỉ 1.290.000đ?"):
            im, b = H.ve(H.chu_hien(c), "03", vw, vh); w, h = im.width - 2 * b, im.height - 2 * b; tag = (.1 * vw, .1 * vh, .4 * vw, .2 * vh); lx, ly = C.cho_chu(np.zeros((2, 192, 108), np.float32), vw, vh, w, h, (tag,))
            if not E.trong_vung((lx, ly, w, h), vw, vh) or C._de((lx, ly, lx + w, ly + h), (tag,)) or h > (.2 if vh > vw else .27) * vh or w > .7 * min(vw, vh): sai.append((vw, vh, c, lx, ly, w, h))
    kt("hook nằm trọn trong vùng an toàn TikTok, né nhãn giá, không to quá", not sai, str(sai[:2]))
    v = video("v", 5); im, b = H.ve("Thử câu hook nhé", "02", 720, 1280); im.save(D + "/h.png"); E.render(v, D + "/r.mp4", [(D + "/h.png", 0, 2.0, 100, 300, 0, 0, (0, .25))], None, 5, .4, False)
    hinh = lambda t: np.asarray(E.frame_at(D + "/r.mp4", t).convert("RGB"), float)[300:300 + im.height, 100:100 + im.width]; ro = lambda t: float(np.abs(hinh(t) - hinh(4)).mean()); r = [ro(t) for t in (0, .5, 1.9, 2.1)]
    kt("hook hiện rõ ngay từ khung hình đầu tiên, tắt dần rồi hết hẳn", r[0] > .97 * r[1] > 5 and 2 < r[2] < .8 * r[1] and r[3] < 1.5, str([round(x, 1) for x in r]))

    # AI
    hoi = []; AI.khung_hinh = lambda *a: ["AAAA"]
    def gia_lap(tra):
        def goi(key, ma, than, stop=None, cho=180, thu=3, bao=None, mien_phi=False): hoi.append(than); d = tra[min(len(hoi), len(tra)) - 1]; return {"candidates": [{"content": {"role": "model", "parts": [{"text": json.dumps(d, ensure_ascii=False)}]}, "finishReason": "STOP"}]}
        AI._gemini = goi
    bai = lambda v: {"nhap": ["a", "b", "c"], "chon": "a", "voice": v, "tu_soi": [], "hinh": []}; cu = ["Kéo nhẹ là đầu lân nhô ra liền."]; o = TD.can_viet(cfg, {}, 8, None, 0, lambda loai, chu: H.goc(chu) in map(H.goc, cu))
    viet = lambda *tra: (hoi.clear(), gia_lap(tra), AI.viet("AIza-x", next(m for m in AI.MODELS if AI.MODELS[m][0] == "gemini"), v, 8, {"sp": "Bao lì xì giá 79k", "tu": "", "mau": "", "chu_thich": ""}, o, lambda ra: [], ["Tiêu đề cũ"], "Hướng", None, None, AI.KIEU_HOOK[2], cu)[0])[2]
    ra = viet(bai(BAI)); de, he, kh = hoi[0]["contents"][0]["parts"][-1]["text"], hoi[0]["systemInstruction"]["parts"][0]["text"], hoi[0]["generationConfig"]["responseFormat"]["text"]["schema"]
    kt("dặn AI cách viết hook, kiểu hook riêng của video, hook đã dùng; nháp ba bài, chọn, rồi mới viết lời đọc", all(x in he for x in ("câu hook", "3 giây đầu", "Không chào hỏi")) and AI.KIEU_HOOK[2] in de and cu[0] in de and list(kh["properties"])[:3] == ["nhap", "chon", "voice"] and set(kh["required"]) == set(kh["properties"]) and list(ra) == ["voice"])
    kt("hook đạt thì viết một lần là xong", len(hoi) == 1); ra = viet(bai("Chào cả nhà, đây là bao lì xì 79k nha. Bấm giỏ hàng nha."), bai(BAI)); kt("AI mở đầu bằng lời chào thì phải viết lại", len(hoi) == 2 and "lướt mất" in hoi[1]["contents"][2]["parts"][0]["text"] and ra["voice"] == BAI)
    ra = viet(bai(cu[0] + " Bấm giỏ hàng nha."), bai(BAI)); kt("AI dùng lại hook của video khác thì phải viết lại", len(hoi) == 2 and "trùng" in hoi[1]["contents"][2]["parts"][0]["text"]); o = {"start_title": ("tiêu đề", 32, None)}
    viet({"start_title": "Bao lì xì 3D", "tu_soi": [], "hinh": []}); kt("không đọc voice thì không bắt AI nháp hook", "nhap" not in str(hoi[0]["generationConfig"]) and "Kiểu câu mở đầu" not in str(hoi[0]["contents"]))
    xin = [q for k in AI.KIEU_HOOK for q in AI.re.findall("«(.+?)»", k)]; kt("ví dụ hook dạy AI đều sạch quy định và đạt chuẩn", len(xin) == len(AI.KIEU_HOOK) == 9 and not any(AI.CS.soi(q, "79k", True) for q in xin) and not any(map(H.xau, xin)), str([(q, H.xau(q), AI.CS.soi(q, "79k", True)) for q in xin if H.xau(q) or AI.CS.soi(q, "79k", True)]))

if "2" in PHAN:                                                     # giọng thật
    import adam
    cfg = dict(E.DEFAULT_CFG, voice_on=True, voice_engine="nu", voice_style=E.VOICE_STYLE[0]); bai = "Bao lì xì mở ra có bánh chưng? Kéo nhẹ một cái là đầu lân nhô ra. Bên trong có ngăn đựng tiền rất gọn."
    from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps
    import difflib; W = NN.tim_cum(normalize_to_chunks_v3_with_gaps(adam.sua_chu(bai), max_chars=256)[0])[0]; n = len(H.cau_dau(bai).split())                       # mỗi lần đọc một khác, nên so trên cùng một lần đọc
    x = np.asarray(adam.synth(bai, None, RuntimeError, "nu"), np.float32); y = NN.ap(x, bai); SR = NN.SR
    def do(q):
        nghe = NN.moc_chu(q); j = NN.khop(W, nghe, len(q) / SR)[n]; F = NN._f0(q); f = lambda a, b: float(np.median((z := F[int(a * 100):int(b * 100)])[z > 0])); to = lambda a, b: float(20 * np.log10(np.sqrt((v := q[int(a * SR):int(b * SR)])[np.abs(v) > .01].__pow__(2).mean())))
        return j, f(0, j - .2), f(j, 99), to(0, j - .2), to(j, 99), [NN._am(w) for w, _ in nghe]
    a, b = do(x), do(y); cao, cao2 = 12 * np.log2(b[1] / a[1]), 12 * np.log2(b[2] / a[2])
    kt("đọc kiểu bán hàng: câu hook cao hơn, to hơn; phần sau giữ nguyên", .4 < cao < 2.5 and b[3] - a[3] > .7 and abs(cao2) < .4 and abs(b[4] - a[4]) < .6, f"hook +{cao:.1f} nửa cung, +{b[3] - a[3]:.1f} dB, sau {cao2:+.1f} và {b[4] - a[4]:+.1f} dB")
    kt("hook đọc xong ngừng thêm một nhịp, không rè, vẫn nghe rõ chữ", b[0] - a[0] > .04 and abs(y).max() <= .9 and difflib.SequenceMatcher(None, a[5], b[5]).ratio() > .85, f"câu sau bắt đầu từ {a[0]:.2f} → {b[0]:.2f}s")
    f, d = V.synth(bai, cfg); e = H.het(bai, H.chu_hien(bai), cfg); q = np.frombuffer(wave.open(f, "rb").readframes(10 ** 9), np.int16).astype(np.float32) / 32768; sr = wave.open(f, "rb").getframerate(); q = q if sr == SR else np.interp(np.arange(0, len(q) / sr, 1 / SR), np.arange(len(q)) / sr, q).astype(np.float32)
    j = NN.khop(W, NN.moc_chu(q), d)[n]; kt("chữ hook tắt đúng lúc: sau khi đọc xong câu đầu, trước khi vào câu sau", j - .9 < e < j, f"tắt ở {e + .15:.2f}s, câu sau từ {j:.2f}s")
    z = np.asarray(adam.synth("Bao lì xì này mở ra có bánh chưng rất đẹp.", None, RuntimeError, "nu"), np.float32); kt("bài chỉ có một câu thì để nguyên", np.array_equal(NN.ap(z, "Bao lì xì này mở ra có bánh chưng rất đẹp."), z))

if "3" in PHAN:                                                     # trong app
    hop = []
    for t in ("showinfo", "showwarning", "showerror"): setattr(A.messagebox, t, lambda *a, **k: hop.append(a))
    for t in ("askyesno", "askokcancel"): setattr(A.messagebox, t, lambda *a, **k: True)
    loi = []; A.tk.Tk.report_callback_exception = lambda self, *a: (loi.append(a), sys.__excepthook__(*a))
    dai = {}
    def synth(text, cfg, stop=None):                                # giọng giả: câu đầu đọc 2 giây rồi nghỉ, cả bài 6 giây
        f = V._cache_file(text, cfg)[0]
        if not os.path.isfile(f):
            x = np.random.default_rng(1).normal(0, 5000, 24000 * 6).astype(np.int16); x[48000:57600] = 0
            with wave.open(f, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(x.tobytes())
        return f, 6.0
    V.synth = synth; vs = [video("a", 10), video("b", 10, "0x4060a0", "1080x1920"), video("c", 7)]
    w = A.App(); w.geometry("1400x860+0+0"); w.deiconify(); w.update()
    def cho(dk, lau=60):
        t = time.time()
        while time.time() - t < lau:
            w.update(); time.sleep(.01)
            if dk(): return True
        return False
    ranh = lambda: not w._pending and not w.preview_job
    w.sv["voice_on"].set(True); w.sv["gpu"].set(False); w.sv["fade"].set("0"); w.rows = [w.new_row(v) for v in vs]; w.refresh_table(False); w.gan_popup() if hasattr(w, "gan_popup") else None
    for r, c in zip(w.rows, (BAI, "Khoan đã! Vải này mặc mát cỡ nào? Thử là biết. Giá 79k nha.", "Chào cả nhà, hôm nay mình giới thiệu bao lì xì mới về rất nhiều mẫu cho mọi người chọn lựa thoải mái. Giá 79k.")):
        r["voice"] = c; r["segs"]["start"].update(title="Chỉ 79k", desc="Mở ra có bánh chưng"); r["segs"]["all"]["title"] = "Giá 79k"; r["segs"]["mid"]["title"] = "Giấy dày, in rõ"; r["segs"]["end"].update(title="Chỉ 79k", desc="Bấm giỏ hàng nha")
    w.sv["td_cach"].set("tay"); w.sang("content"); w.tree.selection_set("0"); cho(ranh, 15); cho(lambda: False, .4)
    to = lambda: "".join(w.t_voice.get(a, b) for a, b in zip(w.t_voice.tag_ranges("hook")[::2], w.t_voice.tag_ranges("hook")[1::2]))
    kt("bước Kịch bản: tô vàng đúng câu hook, xem trước hiện câu hook", to() == H.cau_dau(BAI) and "câu hook" in w.lbl_pv.cget("text") and "10 chữ" in w.lbl_hook.cget("text") and "tốt" in w.lbl_hook.cget("text"), str((to(), w.lbl_pv.cget("text"), w.lbl_hook.cget("text"))))
    a1 = np.asarray(A.ImageTk.getimage(w.photo).convert("RGB"), float); w.dat_xem_hook(False); cho(ranh, 5); cho(lambda: False, .3); kt("bấm vào ô tiêu đề thì xem popup", w.lbl_pv.cget("text") == "Xem trước" and w.pv["popup"])
    w.t_voice.delete("1.0", "end"); w.t_voice.insert("1.0", "Chào cả nhà nha. Xem bao lì xì này."); cho(lambda: False, .3); kt("gõ tới đâu nhắc tới đó", "lướt mất" in w.lbl_hook.cget("text") and to() == "Chào cả nhà nha.", w.lbl_hook.cget("text")); w.t_voice.delete("1.0", "end"); w.t_voice.insert("1.0", BAI); cho(lambda: False, .3)
    w.tree.selection_set("2"); cho(lambda: False, .5); kt("hook quá dài thì nói rõ là không hiện lên hình", "không hiện lên hình" in w.lbl_hook.cget("text"), w.lbl_hook.cget("text"))
    ss, pm = list(E.SEGS), {s: {p["file"]: p for p in w.popups[s]} for s in E.SEGS}; sig = lambda r, **k: A.job_sig(r, ss, pm, dict(w.cfg, **k))
    kt("bật tắt hook thì xuất lại đúng video bị ảnh hưởng", sig(w.rows[0]) != sig(w.rows[0], hook_on=False) and sig(w.rows[2]) == sig(w.rows[2], hook_on=False) and sig(w.rows[0], voice_on=False) == sig(w.rows[0], voice_on=False, hook_on=False))
    kt("dòng tả video có nhắc câu hook", "câu hook" in w.mo_ta())
    w.sang("run"); cho(lambda: False, .3); co = lambda: "1 video có câu mở đầu dài quá" in w.lbl_sum.cget("text"); a = co(); w.sv["hook_on"].set(False); cho(lambda: False, .6); b = co(); w.sv["hook_on"].set(True); cho(lambda: False, .6); kt("bước Xuất nói rõ mấy video không hiện được câu hook", a and not b and co(), str((a, b, w.lbl_sum.cget("text"))))
    w.run(False); cho(lambda: not w.running, 80); st = [r["status"] for r in w.rows]; kt("xuất 3 video", all(s.startswith("OK") for s in st), " | ".join(st))
    ra = {r["ma"]: f"{D}/xuat/{k}" for k, r in A.Exported(D + "/xuat").d.items()}; nen = {0: (126, 126, 126), 1: (62, 95, 160), 2: (126, 126, 126)}; sai = []
    for i, r in enumerate(w.rows):
        w.tree.selection_set(str(i)); cho(lambda: False, .3); cho(ranh, 15); f = ra[r["ma"]]; vw, vh, dur = E.probe(f); hk = w.hook_cua(r, dur); xep = w.xep_dong(r); kieu = w.kieu_hook(r, lambda s, q: w.pop_by_path(q, s))
        if (hk is None) != (i == 2): sai.append((i, "hook", hk)); continue
        def co(t, o):                                               # ở giây t trong khung o có vẽ gì không
            x, y, a, b = [int(q) for q in o]; k = np.asarray(E.frame_at(f, t).convert("RGB"), float)[y:y + b, x:x + a]; return float(np.abs(k - np.median(np.asarray(E.frame_at(f, t).convert("RGB"), float).reshape(-1, 3), 0)).max(2).__gt__(18).mean())
        ps = C.khung_thay(*xep["start"][:2], vw, vh); lech = []
        if hk:
            cho_ = C.dat_hook(C.nen_hook(r["video"], hk[1], w.row_toc(r, E.probe(r["video"])[2]), w.cfg, vw, vh), hk, kieu, xep, w.cfg, vw, vh)[3]
            if not co(0, cho_) > .5: sai.append((i, "khung đầu chưa có hook", co(0, cho_)))
            if not co(hk[2] - .5, cho_) > .5: sai.append((i, "hook tắt sớm"))
            if xep["start"][2] < hk[2]: sai.append((i, "popup lên trước khi hook tắt", xep["start"][2:], hk))
            if C._de((cho_[0], cho_[1], cho_[0] + cho_[2], cho_[1] + cho_[3]), C.ne(xep, w.cfg, vw, vh)): sai.append((i, "hook đè nhãn giá"))
            if co(hk[2] / 2, (ps[0], ps[1], ps[2], ps[3])) > .97: sai.append((i, "popup lên cùng lúc với hook"))
        if not co((xep["start"][2] + xep["start"][3]) / 2, ps) > .6: sai.append((i, "không thấy popup đầu", ps))
    kt("video xuất ra: hook có từ khung đầu, tắt rồi popup đầu mới lên, không đè nhãn giá; hook quá dài thì vào thẳng popup", not sai, str(sai)[:400])
    json.dump({"rows": [{"video": vs[0], "voice": BAI, "segs": {"start": {"title": "x"}}}], "cfg": {"voice_on": True}, "popups": {"start": [E.new_popup_cfg(D + "/h2.png") if E.make_guide_png(D + "/h2.png") is None else 0]}}, open(D + "/cu.json", "w", encoding="utf-8"), ensure_ascii=False)
    w.stop_flag = True; w.destroy(); A.STATE = D + "/cu.json"; w = A.App(); w.update(); kt("dự án làm từ bản cũ có popup riêng: hook tắt sẵn, video đã xuất không bị đổi", w.cfg["hook_on"] is False and not w.cfg["seg_mid_on"], str(w.cfg["hook_on"])); w.destroy()
    kt("không có lỗi giao diện", not loi and not hop, str(loi[:1]) + str(hop[:2]))

if os.environ.get("GIU"): shutil.copytree(D, os.environ["GIU"], dirs_exist_ok=True)
shutil.rmtree(D, ignore_errors=True)
print(f"\nTỔNG: {dat} đạt, {hong} hỏng"); sys.exit(bool(hong))
