"""Thử AI viết nhiều video cùng lúc bằng nhiều key Gemini miễn phí: không video nào nhận nhầm bài của video khác, key hỏng hay hết lượt thì key khác làm tiếp, hết lượt cả thì tự hẹn giờ viết tiếp.
Gemini là máy chủ giả: nó nhìn màu trong hình để biết đang viết cho video nào, nên hình, đề bài hay câu trả lời mà lẫn là lộ ra ngay. python test_song_song.py [1: từng lượt viết, 2: trong app, 3: hỗn loạn]"""
import base64, collections, io, json, os, random, re, shutil, subprocess, sys, tempfile, threading, time, wave; import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
import app as A, engine as E, voice as V, cau_hook as H, viet_ai as AI, tu_dong as TD
PHAN = sys.argv[1] if len(sys.argv) > 1 else "123"
D = tempfile.mkdtemp(prefix="thu_ss_").replace("\\", "/"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = V.CACHE = D; AI.TU_CHAM = False; AI.NGHI, TD.NGHI_DOT = .05, (.4, .4, .4); dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" and (not dung or len(str(them)) < 110) else ""), flush=True)


def synth(text, cfg, stop=None):                                    # giọng giả, 6 giây
    f = V._cache_file(text, cfg)[0]
    if not os.path.isfile(f):
        t = f"{f}.{threading.get_ident()}"
        with wave.open(t, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(np.random.default_rng(1).normal(0, 5000, 24000 * 6).astype(np.int16).tobytes())
        os.replace(t, f)
    return f, 6.0


V.synth = synth
MAU = {"đỏ": (220, 30, 30), "cam": (250, 140, 20), "vàng": (240, 230, 40), "lá": (30, 170, 40), "lam": (30, 60, 220), "tím": (130, 30, 170), "hồng": (250, 150, 200), "nâu": (120, 70, 30), "xám": (128, 128, 128), "đen": (10, 10, 10)}
TEN = list(MAU); VIDEO = [f"{D}/v{i}.mp4" for i in range(10)]
for p in [subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=#%02x%02x%02x:s=360x640:r=25:d=8" % c, "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f]) for f, c in zip(VIDEO, MAU.values())]: p.wait()
SP = "Áo thun cotton, giá 79k, vải mát"; KEY = [f"AIza-key-so-{i}" for i in range(1, 6)]; FREE = next(m for m in AI.MODELS if AI.MODELS[m][0] == "gemini_free")
Q = "You exceeded your current quota.\n* Quota exceeded for metric: generate_content_free_tier_requests, limit: %s"
LOI = {"sai": (400, "INVALID_ARGUMENT", "API key not valid.", [{"reason": "API_KEY_INVALID"}]), "ban": (503, "UNAVAILABLE", "The model is overloaded.", []), "tra_phi": (429, "RESOURCE_EXHAUSTED", Q % 0, []),
       "het_ngay": (429, "RESOURCE_EXHAUSTED", Q % 20, [{"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}, {"retryDelay": "34s"}]), "phut": (429, "RESOURCE_EXHAUSTED", Q % 5, [{"violations": [{"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]}, {"retryDelay": "0s"}])}


class CHE:                                                          # máy chủ giả đang ở tình trạng nào
    khoa = threading.Lock()
    @classmethod
    def moi(c, **k):
        c.tre, c.luot, c.phut, c.sai, c.ban, c.trao, c.lap, c.ngau = (.02, .12), {}, {}, set(), 0, set(), False, 0     # luot: key -> còn mấy lượt trong ngày; phut: key -> (mấy lượt, trong mấy giây); trao: video bị trả nhầm bài lần đầu
        c.goi, c.lan, c.dang, c.nhieu, c.dang_key, c.nhieu_key, c.xau = [], collections.Counter(), 0, 0, collections.Counter(), collections.Counter(), []
        for a, b in k.items(): setattr(c, a, b)


def bai(n, ma, o, thu, lap):
    """Bài đúng của video n: chữ nào cũng có tên màu của video đó."""
    m = TEN[n % 10]; ra = {"ma_video": ma, "tu_soi": [], "hinh": [], "nhap": ["a", "b", "c"], "chon": "a"}
    for k, dai in o.items():
        if k == "voice":
            t = ("Áo này mặc cả ngày có nóng không?" if lap and thu == 1 else f"Áo màu {m} {('mặc cả ngày có nóng không', 'giặt máy có nhão không', 'đi học có hợp không', 'size nào thì vừa')[n // 10]}?") + f" Vải cotton mát, màu {m} dễ phối đồ. Giá 79k thôi."
            while len(t) + 24 < dai: t += f" Màu {m} mặc rất êm."
            ra[k] = t + " Bấm giỏ hàng nha."
        elif "title" in k: ra[k] = {"start": f"Áo {m} chỉ 79k", "mid": f"Vải mát, màu {m}"}.get(k.split("_")[0], f"Màu {m} dễ mặc, 79k")[:dai]
        else: ra[k] = "Bấm giỏ hàng nha" if k == "end_desc" else f"Vải mát, màu {m}, giá 79k"[:dai]
    return ra


class May(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def tra(self, code, d): b = json.dumps(d).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def loi(self, ten): c, st, msg, ct = LOI[ten]; self.tra(c, {"error": {"code": c, "message": msg, "status": st, "details": ct}})

    def do_POST(self):
        q, key, luc = json.loads(self.rfile.read(int(self.headers["Content-Length"]))), self.headers["x-goog-api-key"], time.time()
        thu = q["generationConfig"]["maxOutputTokens"] < 100
        with CHE.khoa:
            CHE.dang += 1; CHE.dang_key[key] += 1; CHE.nhieu = max(CHE.nhieu, CHE.dang); CHE.nhieu_key[key] = max(CHE.nhieu_key[key], CHE.dang_key[key])
            cho = None
            if key in CHE.sai or not key.startswith("AIza"): cho = "sai"
            elif "helium" not in self.path: cho = "tra_phi"
            elif CHE.luot.get(key, 9e9) <= 0: cho = "het_ngay"
            elif CHE.ban > 0: CHE.ban -= 1; cho = "ban"
            elif CHE.ngau and random.random() < CHE.ngau: cho = "ban"
            elif key in CHE.phut and sum(g[0] == key and g[2] is None and luc - g[1] < CHE.phut[key][1] for g in CHE.goi) >= CHE.phut[key][0]: cho = "phut"
            CHE.goi.append((key, luc, cho, thu))
            if cho is None and key in CHE.luot: CHE.luot[key] -= 1
        try:
            if not cho: time.sleep(random.uniform(*CHE.tre))
            if cho: return self.loi(cho)
            if thu: return self.tra(200, {"candidates": [{"content": {"role": "model"}, "finishReason": "MAX_TOKENS"}], "usageMetadata": {}})
            self.viet(q)
        finally:
            with CHE.khoa: CHE.dang -= 1; CHE.dang_key[key] -= 1

    def viet(self, q):
        cd = q["contents"]; dau = cd[0]["parts"]; de = dau[-1]["text"]; mau = set()
        for p in dau[:-1]:
            c = np.asarray(Image.open(io.BytesIO(base64.b64decode(p["inlineData"]["data"]))).convert("RGB"), float).mean((0, 1)); mau.add(min(range(10), key=lambda i: np.abs(c - MAU[TEN[i]]).sum()))
        n = int(re.search(r"clip số (\d+)", de).group(1)); ma = re.search(r"ma_video: .*: (\S+)", de).group(1); o = {k: int(d) for k, d in re.findall(r"^- (\w+): .*(?:khoảng|tối đa) (\d+) ký tự", de, re.M)}
        with CHE.khoa:
            CHE.lan[n] += 1; thu = CHE.lan[n]
            if mau != {n % 10}: CHE.xau.append(f"hình màu {[TEN[x] for x in mau]} đi với đề bài của video {n}")
            for x in cd[1::2]:
                if TEN[n % 10] not in json.dumps(x, ensure_ascii=False): CHE.xau.append(f"video {n} bị gắn bài cũ của video khác")
        ra = bai((n + 1) % 10, "V99-AAAAA", o, thu, False) if n in CHE.trao and thu == 1 else bai(n, ma, o, thu, CHE.lap); chu = json.dumps(ra, ensure_ascii=False)
        self.tra(200, {"candidates": [{"content": {"parts": [{"text": chu, "thoughtSignature": "eA=="}], "role": "model"}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 5000, "candidatesTokenCount": 1000}})


may = ThreadingHTTPServer(("127.0.0.1", 0), May); may.handle_error = lambda *a: None; may.daemon_threads = True; threading.Thread(target=may.serve_forever, daemon=True).start(); AI.API_GEMINI = f"http://127.0.0.1:{may.server_port}"
dung_mau = lambda n, chu: f"màu {TEN[n % 10]}" in chu and not any(f"màu {m}" in chu for m in TEN if m != TEN[n % 10])

if "1" in PHAN or "3" in PHAN:
    KHUNG = {f: AI.khung_hinh(f, 8) for f in VIDEO}; AI.khung_hinh = lambda f, *a: KHUNG[f]        # hình thật của từng video, cắt sẵn một lần
    cfg = dict(E.DEFAULT_CFG, voice_on=True, td_model=FREE); pops = {s: TD.khung_mac_dinh() for s in ("start", "end")}
    def chay(n_video, keys, stop=lambda: False, model=FREE):
        """Viết cho n_video video, trả về (Viet, {video: bài}, {video: lỗi}, số giây)."""
        ra, loi, tin, kh = {}, {}, [], threading.Lock(); chay.ra = ra
        def gui(*m):
            with kh:
                tin.append(m)
                if m[0] == "viet": (ra if m[2] else loi).__setitem__(m[1], m[2] or (m[3], m[4])); xong.append(m[1])
        xong = []; viec = [{"ma": f"r{i}", "video": VIDEO[i % 10], "chu": f"clip số {i}", "pops": pops} for i in range(n_video)]
        v = TD.Viet(dict(cfg, td_model=model), "\n".join(keys), {"sp": SP, "tu": "", "mau": ""}, viec, [], stop, gui); t0 = time.time(); v.chay(); v.tin, v.xong = tin, xong; return v, ra, loi, time.time() - t0
    def dung_het(ra, n): return sorted(ra) == list(range(n)) and all(dung_mau(i, ra[i]["voice"]) and TEN[i % 10] in ra[i]["segs"]["start"]["title"] + ra[i]["segs"]["end"]["title"] for i in ra) and not CHE.xau
if "1" in PHAN:
    CHE.moi(tre=(.25, .35))
    cu, TD.CUNG_LUC, TD.NHIEU_KEY = (TD.CUNG_LUC, TD.NHIEU_KEY), 1, 1; _, ra, _, t1 = chay(10, KEY[:1]); (TD.CUNG_LUC, TD.NHIEU_KEY) = cu; kt("viết lần lượt từng video: đúng hết", dung_het(ra, 10) and CHE.nhieu == 1, f"{t1:.1f} giây")
    CHE.moi(tre=(.25, .35)); v, ra, loi, t5 = chay(10, KEY); kt("5 key, 10 video: 5 video chạy cùng lúc, mỗi key một video, bài nào về đúng video đó", dung_het(ra, 10) and CHE.nhieu == 5 and max(CHE.nhieu_key.values()) == 1 and len(CHE.nhieu_key) == 5, f"{t5:.1f} giây, nhiều nhất {CHE.nhieu} lượt cùng lúc")
    kt("nhanh hơn hẳn viết lần lượt", t5 < t1 / 3, f"nhanh gấp {t1 / t5:.1f}"); kt("mỗi video được báo xong đúng một lần", sorted(v.xong) == list(range(10)), str(v.xong))
    CHE.moi(tre=(.25, .35)); v, ra, loi, t3 = chay(9, KEY[:1]); kt("chỉ có 1 key vẫn viết 3 video cùng lúc", dung_het(ra, 9) and CHE.nhieu == 3 and t3 < t1 * .75, f"{t3:.1f} giây")
    CHE.moi(lap=True, tre=(.1, .12)); v, ra, loi, _ = chay(10, KEY); kt("5 video viết cùng lúc cùng nghĩ ra một câu mở đầu: chỉ một video được giữ, các video kia viết câu khác", dung_het(ra, 10) and len({H.goc(H.cau_dau(x["voice"])) for x in ra.values()}) == 10)
    CHE.moi(trao=set(range(10))); v, ra, loi, _ = chay(10, KEY); kt("máy chủ trả nhầm bài của video khác: app không nhận, hỏi lại", dung_het(ra, 10) and all(CHE.lan[i] == 2 for i in range(10)), str(dict(CHE.lan)))
    CHE.moi(luot={k: 1 for k in KEY}); v, ra, loi, _ = chay(9, KEY); kt("mọi key đều hết lượt trong ngày: giữ bài đã viết, các video còn lại đợi lượt mới", len(ra) == 5 and all(dung_mau(i, ra[i]["voice"]) for i in ra) and len(loi) == 4 and all(l[1] and "trong ngày" in l[0] for l in loi.values()) and v.mo_lai > time.time() and len(CHE.goi) <= 5 + 9, f"{len(ra)} {loi} {len(CHE.goi)}")
    kt("báo riêng từng key hết lượt", sorted(m[1] for m in v.tin if m[0] == "keyhong") == KEY and all(m[3] for m in v.tin if m[0] == "keyhong"))
    CHE.moi(sai=set(KEY)); v, ra, loi, _ = chay(6, KEY); kt("mọi key đều sai: dừng luôn, không gọi lại hoài", not ra and len(CHE.goi) <= 15 and all(not l[1] and "không đúng" in l[0] for l in loi.values()), f"{len(CHE.goi)} {loi}")
    CHE.moi(phut={KEY[0]: (4, .9)}); v, ra, loi, t = chay(12, KEY[:1]); q = [g for g in CHE.goi if g[2] == "phut"]; kt("một key chạm giới hạn mỗi phút: các video cùng đợi rồi viết tiếp, không gọi dồn", dung_het(ra, 12) and 0 < len(q) <= 9, f"{t:.1f} giây, bị nhắc {len(q)} lần")
    CHE.moi(ban=5 * 5 + 5); v, ra, loi, t = chay(5, KEY); doi = [m[2] for m in v.tin if m[0] == "tam" and "app tự viết lại" in m[2]]; kt("máy chủ bận một lúc lâu: app nghỉ rồi tự viết lại, không phải bấm", dung_het(ra, 5) and len(doi) >= 5 and doi[0].startswith("máy chủ Gemini đang bận, "), f"{t:.1f} giây, {doi[:1]}")
    CHE.moi(ban=10 ** 6); v, ra, loi, t = chay(5, KEY); kt("máy chủ hỏng hẳn: thử lại mấy đợt rồi báo lỗi, không treo", not ra and len(loi) == 5 and all("đang bận" in l[0] for l in loi.values()) and len(CHE.goi) == 5 * 5 + 5 * 3, f"{len(CHE.goi)} lượt, {t:.1f} giây")
    CHE.moi(tre=(.2, .3)); moc = []; v, ra, loi, t = chay(10, KEY, lambda: bool(chay.ra) and bool(moc or moc.append(time.time()) or moc)); t = time.time() - moc[0]; kt("bấm Dừng: bài đã xong vẫn giữ, mỗi video báo đúng một lần, dừng nhanh", 0 < len(ra) < 10 and len(ra) + len(loi) == 10 and all(l == ("", False) for l in loi.values()) and t < 1.5 and all(dung_mau(i, x["voice"]) for i, x in ra.items()), f"{len(ra)} xong, {t:.1f} giây")

if "3" in PHAN:
    sai = []
    for hat in range(5):                                            # hỗn loạn: máy chủ bận ngẫu nhiên, key sai, key hết lượt giữa chừng, trả nhầm bài, câu mở đầu giống nhau
        random.seed(hat); CHE.moi(tre=(0, .06), ngau=.15, sai={KEY[1]}, luot={KEY[2]: hat + 1}, trao=set(random.sample(range(40), 8)), lap=True); v, ra, loi, _ = chay(40, KEY)
        hook = [H.goc(H.cau_dau(x["voice"])) for x in ra.values()]
        if not dung_het(ra, 40) or len(set(hook)) < 38 or set(v.hong) != {KEY[1], KEY[2]} or sum(g[0] == KEY[1] for g in CHE.goi) > 5: sai.append((hat, len(ra), loi, CHE.xau[:2], 40 - len(set(hook)), list(v.hong), sum(g[0] == KEY[1] for g in CHE.goi)))
    kt("5 lần x 40 video với đủ thứ trục trặc: 200 bài đều về đúng video", not sai, str(sai)[:500])

if "2" in PHAN:
    hop, hoi, loi = [], [], []
    for t in ("showinfo", "showwarning", "showerror"): setattr(A.messagebox, t, lambda *a, **k: hop.append(a[:2]))
    for t in ("askyesno", "askokcancel"): setattr(A.messagebox, t, lambda *a, **k: hoi.append(a[1]) or True)
    def mo(): global o; w = A.App(); w.geometry("1400x860+5000+0"); w.report_callback_exception = lambda *a: (loi.append(repr(a[1])), sys.__excepthook__(*a)); w.update(); o = w.o_ai; return w
    def cho(dk, s=40):
        e = time.time() + s
        while time.time() < e:
            w.update(); time.sleep(.005)
            if dk(): return True
        return False
    doi = lambda s=40: (cho(lambda: not w.running and w.q.empty(), s), cho(lambda: False, .15))[0]
    nhac = lambda: (w.ve_luong(), w.lbl_prog.cget("text"))[1]; ds_key = lambda: [c.cget("text") for c in o.fr_ds.winfo_children() if c.winfo_class() == "TLabel"]
    def bang(n): w.rows = [w.new_row(VIDEO[i % 10]) for i in range(n)]; [r.update(goc={"link": "", "dau": "", "chu": f"clip số {i}"}) for i, r in enumerate(w.rows)]; w.refresh_table(False); w.update()
    dung_dong = lambda r: dung_mau(so(r), r["voice"]) and TEN[so(r) % 10] in r["segs"]["start"]["title"]; so = lambda r: int(r["goc"]["chu"].split()[-1])
    w = mo(); w.sv["gpu"].set(False); w.sv["voice_on"].set(True); w.sv["td_cach"].set("ai"); w.sv["td_model"].set(FREE); bang(10); w.sang("content"); o.t["td_sp"].insert("1.0", SP); w.update(); CHE.moi(sai={"AIza-key-sai"})
    # ---- dán key
    trong = o.lbl_key.cget("text"); o.o_key.set(f"{KEY[0]}\n{KEY[1]}, AIza-key-sai {KEY[0]}"); o.btn_key.invoke(); cho(lambda: not o._dang_thu, 10); w.update()
    kt("dán nhiều key một lượt: key đúng thì lưu, key sai nói rõ key nào, key trùng bỏ bớt", AI.cac_key(o.keys["gemini_free"]) == KEY[:2] == AI.cac_key(AI.doc_key("gemini_free")) and "2 key dùng được" in o.lbl_key.cget("text") and "…-sai" in o.lbl_key.cget("text") and "không đúng" in o.lbl_key.cget("text"), o.lbl_key.cget("text"))
    kt("chưa có key thì nói cách dán nhiều key và cách Google tính giới hạn", "nhiều key" in trong and "theo project" in trong, trong); kt("file cất key không lộ key", not any(k in open(D + "/gemini_free.json").read() for k in KEY)); kt("mỗi key một dòng, có tình trạng", len(ds_key()) == 4 and ds_key()[1] == "dùng được" and o.fr_ds.winfo_ismapped() and not o.btn_xoa.winfo_ismapped(), str(ds_key()))
    o.mo_key(); o.o_key.set(" ".join(KEY + ["AIza-key-so-6"])); CHE.luot = {KEY[3]: 0}; o.thu_key(); cho(lambda: not o._dang_thu, 10); w.update(); kt("thêm key: giữ key cũ, nhiều nhất 5, key hôm nay hết lượt vẫn lưu", AI.cac_key(o.keys["gemini_free"]) == KEY and "bỏ bớt 1 key" in o.lbl_key.cget("text") and "trong ngày" in ds_key()[7] and not o.btn_doi.winfo_ismapped(), f"{o.lbl_key.cget('text')} {ds_key()}")
    [c for c in o.fr_ds.winfo_children() if c.winfo_class() == "TButton"][1].invoke(); w.update(); kt("xoá đúng key đã chọn, có hỏi trước", AI.cac_key(o.keys["gemini_free"]) == [KEY[0], *KEY[2:]] == AI.cac_key(AI.doc_key("gemini_free")) and KEY[1][-4:] in hoi[-1] and o.btn_doi.winfo_ismapped(), str(hoi)); AI.luu_key("gemini_free", "\n".join(KEY)); o.keys["gemini_free"] = "\n".join(KEY); o.hien_key()
    # ---- viết 10 video cùng lúc, đảo và xoá dòng ngay lúc đang viết
    CHE.moi(tre=(.3, 3), trao={2, 5}, lap=True); w.btn_tiep.invoke(); chu = w.lbl_prog.cget("text"); cho(lambda: o.kq["ok"] >= 3, 20); bo = next(r for r in w.rows if not r["voice"]); w.rows = [r for r in reversed(w.rows) if r is not bo]; random.shuffle(w.rows); w.refresh_table(False); doi()
    kt("đang viết mà đảo thứ tự, xoá dòng: bài nào vẫn về đúng video đó", len(w.rows) == 9 and all(map(dung_dong, w.rows)) and not CHE.xau, str([(so(r), r["voice"][:40]) for r in w.rows if not dung_dong(r)])); kt("thanh dưới nói đang viết mấy video cùng lúc", "5 video cùng lúc" in chu, chu)
    kt("lưu xuống máy cũng đúng từng dòng", all(map(dung_dong, json.load(open(A.STATE, encoding="utf-8"))["rows"]))); kt("câu mở đầu của các video khác nhau", len({H.goc(H.cau_dau(r["voice"])) for r in w.rows}) == 9)
    # ---- hết lượt cả 5 key: hẹn giờ, đổi nội dung lô khác, tới giờ tự viết tiếp đúng nội dung cũ
    bang(8); CHE.moi(luot={k: 1 for k in KEY}); w.sang("content"); w.ve_luong(); w.btn_tiep.invoke(); doi(); con = [r for r in w.rows if not r["voice"]]; tt = [w.tinh_trang_dong(r) for r in con]
    kt("hết lượt trong ngày: giữ 5 bài, 3 video đợi, hẹn giờ rõ ràng, không báo đỏ", len(con) == 3 and o.hen and len(o.con_hen()) == 3 and "app tự viết tiếp 3 video" in w.cau["content"][0] and w.cau["content"][1] != A.GD.DO and all("đợi lượt miễn phí mới" in x for x in tt) and o.fr_hen.winfo_ismapped(), f"{len(con)} {w.cau.get('content')} {tt}")
    kt("dòng key ghi đang hết lượt", all("trong ngày" in x for x in ds_key()[1::2]), str(ds_key()[1::2])); gio = o.hen["luc"]; w._save_state(); w.stop_flag = True; w.destroy(); w = mo(); w.sang("content"); w.update(); kt("đóng app mở lại trước giờ hẹn: vẫn còn hẹn", o.hen and o.hen["luc"] == gio and len(o.con_hen()) == 3 and "tự viết tiếp 3 video" in (o.ve(), o.lbl_hen.cget("text"))[1], str(o.hen))
    o.t["td_sp"].delete("1.0", "end"); o.t["td_sp"].insert("1.0", "Quần jean giá 199k"); w.update(); CHE.moi(); de = []; that = AI.viet; AI.viet = lambda *a, **k: (de.append(a[4]["sp"]), that(*a, **k))[1]; o.hen["luc"] = time.time() - 1; o._xem_hen(); chay_lai = w.running; doi()
    kt("tới giờ thì tự viết tiếp, không cần bấm, đúng nội dung của lô cũ", chay_lai and all(map(dung_dong, w.rows)) and set(de) == {SP} and o.hen is None and w.cfg["td_hen"] is None and w.cfg["td_sp"].strip() == "Quần jean giá 199k", f"{chay_lai} {set(de)}"); AI.viet = that
    bang(6); CHE.moi(luot={k: 0 for k in KEY}); w.ve_luong(); w.btn_tiep.invoke(); doi(); a = o.hen["luc"]; o.hen["luc"] = 0; o._xem_hen(); doi(); b = o.hen["luc"] - time.time(); o.hen["luc"] = 0; o._xem_hen(); doi(); o.hen["luc"] = 0; o._xem_hen(); doi(); c = o.hen["luc"]
    kt("tới giờ mà Google chưa trả lượt: một tiếng sau thử lại, hai lần không được thì đợi hôm sau", 0 < b <= 3600 and abs(c - a) < 5 or b < 3600 and c >= a, f"{b:.0f} giây, {c - a:.0f}"); next(x for x in o.fr_hen.winfo_children() if x.winfo_class() == "TButton").invoke(); w.update(); kt("bấm «Không đợi nữa» thì bỏ hẹn", o.hen is None and not o.fr_hen.winfo_ismapped() and not json.load(open(A.STATE, encoding="utf-8"))["cfg"]["td_hen"])
    # ---- Dừng giữa chừng rồi viết tiếp
    o.t["td_sp"].delete("1.0", "end"); o.t["td_sp"].insert("1.0", SP); bang(10); CHE.moi(tre=(.3, .5)); w.ve_luong(); w.btn_tiep.invoke(); cho(lambda: o.kq["ok"] >= 2, 20); w.btn_stop.invoke(); doi(); n = sum(bool(r["voice"]) for r in w.rows); kt("Dừng: bài đã xong còn nguyên, đúng dòng", 2 <= n < 10 and all(dung_dong(r) for r in w.rows if r["voice"]), str(n))
    CHE.moi(); w.ve_luong(); nut = w.btn_tiep.cget("text"); w.btn_tiep.invoke(); doi(); kt("bấm viết tiếp thì chỉ viết các video còn thiếu", str(10 - n) in nut and sum(CHE.lan.values()) == 10 - n and all(map(dung_dong, w.rows)), nut)
    kt("không có lỗi giao diện, không hộp thoại lạ", not loi and not hop, str(loi[:2]) + str(hop[:2])); w.stop_flag = True; w.destroy()

shutil.rmtree(D, ignore_errors=True)
print(f"\nTỔNG: {dat} đạt, {hong} hỏng"); sys.exit(bool(hong))
