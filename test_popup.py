"""Thử bộ popup có sẵn và phần tự căn: nằm trọn vùng an toàn TikTok ở mọi cỡ video, chữ không tràn, không che quá nhiều, né người và sản phẩm, giờ hiện không chồng nhau,
kéo chỉnh cho riêng từng video, và video xuất ra giống hệt khung xem trước.
python test_popup.py [phần: 1 bộ popup, 2 giờ hiện, 3 tự căn, 4 kéo chỉnh trong app, 5 xuất ra giống xem trước]"""
import copy, glob, os, random, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(170, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image, ImageDraw
import can_hinh as C, engine as E
PHAN = sys.argv[1] if len(sys.argv) > 1 else "12345"; dem = [0, 0]; D = tempfile.mkdtemp(prefix="thu_pp_").replace("\\", "/")


def kt(ten, dung, them=""):
    dem[0 if dung else 1] += 1; print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" else ""), flush=True)


CHU = {"start": ({"title": "Bao lì xì 3D chỉ 79k", "desc": "Mở ra là cảnh Tết"}, {"title": "Đầm lụa hai dây dáng dài tôn eo chỉ 149k", "desc": "Vải mềm mát, có đệm ngực, mặc đi chơi hay ở nhà đều hợp"}),
       "mid": ({"title": "Giấy dày, in sắc nét", "desc": ""}, {"title": "Khoá kéo giấu sau lưng, tự kéo được", "desc": "Có đủ size từ S tới XXL"}),
       "end": ({"title": "Chỉ 79k một bộ", "desc": "Xem mẫu ở giỏ hàng"}, {"title": "Đủ 5 màu, nhiều size, giá 149k", "desc": "Bấm vào giỏ hàng góc trái để xem thêm mẫu"}),
       "all": ({"title": "Giá 79k", "desc": ""}, {"title": "Giá từ 1.290.000đ", "desc": "Đủ size S M L"})}
CO = [(1080, 1920), (720, 1280), (540, 960), (406, 720), (1080, 1350), (1080, 1080), (1920, 1080), (1280, 720)]
CFG = dict(E.DEFAULT_CFG)
if "1" in PHAN:
    ngoai, tran, to, doi, nho_chu, mo, n = [], [], [], [], [], [], 0
    for s in E.SEGS:
        for p in E.bo_san(s):
            goc = copy.deepcopy(p)
            for vw, vh in CO:
                for dai, chu in enumerate(CHU[s]):
                    n += 1; c = E.cfg_cua(CFG, s); rg = C.can(p, chu, None, c, vw, vh); q, c2 = E.bo_cuc(p, chu, c, rg); o = C.khung_thay(q, c2, vw, vh); ten = f"{p['san']} {vw}x{vh} {'dài' if dai else 'ngắn'}"
                    if not E.trong_vung(o, vw, vh): ngoai.append((ten, [round(v) for v in o]))
                    if E.khong_vua(p, chu): tran.append(ten)
                    for kd, (x, y, w, h) in E.khung_chu(q, chu, vw, vh, c2):
                        if x < o[0] - 2 or y < o[1] - 2 or x + w > o[0] + o[2] + 2 or y + h > o[1] + o[3] + 2: tran.append((ten, kd, "chữ thò khỏi thẻ"))
                        if vh == 1920 and h / max(1, len(E.layout(q["zones"][kd], chu[kd])[1])) < 34: nho_chu.append((ten, kd, round(h)))
                    if vh == 1920 and o[2] * o[3] / vw / vh > (.05 if s == "all" else .13 if not dai else .17): to.append((ten, round(o[2] * o[3] / vw / vh, 3)))
            if p != goc: doi.append(p["san"])
    kt("bộ có sẵn đủ 11 kiểu cho cả bốn phần, cùng kiểu thì cùng số", all(len({p["kieu"] for p in E.bo_san(s)}) == 11 for s in E.SEGS), str([len(E.bo_san(s)) for s in E.SEGS])); kt(f"{n} lần đặt: thẻ nằm trọn vùng an toàn TikTok ở mọi cỡ video", not ngoai, str(ngoai[:3]))
    kt("chữ không tràn khỏi thẻ, chữ dài vẫn vừa", not tran, str(tran[:4])); kt("không che nhiều: thẻ dưới 13% khung hình, chữ dài dưới 17%, nhãn suốt video dưới 5%", not to, str(sorted(to, key=lambda v: -v[1])[:4])); kt("chữ đủ to để đọc trên điện thoại", not nho_chu, str(nho_chu[:4])); kt("đặt xong thì popup trong kho còn nguyên, không bị đổi", not doi, str(doi[:3]))
    import colorsys
    gat, kho = [], []
    for s in E.SEGS:
        for p in E.bo_san(s):
            a = np.asarray(Image.open(p["file"]).convert("RGBA"), float); m = a[..., 3] > 200; mau = a[m][:, :3].mean(0) / 255 if m.any() else np.zeros(3); h, l, sa = colorsys.rgb_to_hls(*mau); ruc = (max(mau) - min(mau)) * (max(mau) > .5)
            if ruc > .42: gat.append((p["san"], round(ruc, 2)))
            for sang in (.03, .5, .97):                                                                    # nền video tối, vừa, sáng
                k = np.full((4, 192, 108, 3), sang, np.float32); chu = CHU[s][0]; rg = C.can(p, chu, k, E.cfg_cua(CFG, s), 1080, 1920); q, c2 = E.bo_cuc(p, chu, E.cfg_cua(CFG, s), rg)
                con = [kd for kd, d in C._mau(q, chu, k, c2, 1080, 1920).items() if "color" in d]
                if con: kho.append((p["san"], sang, con))
    def vet(p):                                                                                        # chênh màu gắt nhất giữa hai hàng điểm ảnh liền nhau ở chỗ thẻ bị ép lại, khi thẻ thấp nhất
        q, _ = E.bo_cuc(p, {"title": "Áo dài 359k", "desc": ""}, CFG); a = np.asarray(E.anh_popup(q), float); m = a[..., :3] * a[..., 3:] / 255 + 200 * (1 - a[..., 3:] / 255); (g0, g1), g = p["gian"][0], a.shape[1] // 2
        return float(np.abs(np.diff(np.median(m[g0 - 5:a.shape[0] - (Image.open(p["file"]).height - g1) + 5, g - 90:g + 90].mean(2), axis=1))).max())
    kt("thẻ co lại theo chữ mà mặt thẻ vẫn liền màu, không có vệt ngang", max(vet(p) - (p["kieu"] == "07") * 1.2 for p in E.bo_san("start")) < 1.3, "kiểu 07 có vân giấy " + str({p["san"][:2]: round(vet(p), 1) for p in E.bo_san("start")}))
    ngang = {(vw, vh): max((lambda o: o[2] * o[3] / vw / vh)(C.khung_thay(*E.bo_cuc(p, CHU["start"][0], CFG), vw, vh)) for p in E.bo_san("start")) for vw, vh in CO if vw > vh}; kt("video nằm ngang: thẻ cũng không che quá 12% khung hình", max(ngang.values()) < .12, str({k: round(v, 3) for k, v in ngang.items()}))
    lech = [(vw, vh, c) for vw, vh in CO for c in (50, 80, 100) for q in [E.bo_cuc(E.bo_san("start")[2], CHU["start"][0], CFG)[0]] if abs(E.co_tu_rong(q, E.khung_popup(q, E.co_popup(q), vw, vh, dict(CFG, popup_scale=c))[2], vw, vh) - c) > 1]; kt("kéo góc thẻ tới đâu thì cỡ lưu lại đúng tới đó, cả video ngang", not lech, str(lech[:4]))
    def nhan_xau(p, t):                                                                                # nhãn giá: lỗ xỏ dây phải tròn và thủng thật, mép trái ngang lỗ phải thẳng, dù chữ một dòng hay nhiều dòng
        q, _ = E.bo_cuc(p, {"title": t, "desc": ""}, CFG); a = np.asarray(E.anh_popup(q))[..., 3]; f, x, y = q["lo"]; y = round(y + (a.shape[0] - q["co"][1]) / 2); o = a[y:y + 28, x:x + 28] < 128; r, c = o.any(1).sum(), o.any(0).sum()
        mep = [int(np.argmax(h > 128)) for h in a[y + 6:y + 22]]; return [] if abs(int(r) - int(c)) <= 1 and 12 <= r <= 18 and max(mep) - min(mep) <= 1 else [(p["san"][:2], t, int(r), int(c), min(mep), max(mep))]
    xau = [x for p in E.bo_san("all") for t in ("Giá 79k", "Giá 1.290.000đ", "Trọn bộ hai món chỉ 1.290.000đ") for x in nhan_xau(p, t)]; kt("lỗ xỏ dây của nhãn giá luôn tròn, chữ dài mấy dòng cũng vậy", not xau, str(xau[:3]))
    kt("màu nền thẻ dịu, không thẻ nào chói", not gat, str(gat)); kt("chữ đọc rõ trên nền tối, nền vừa, nền sáng", not kho, str(kho[:4]))
if "2" in PHAN:
    random.seed(7); xau = []
    for _ in range(60000):
        dur, hook = random.choice((1, 2, 3, 4.5, 6, 8, 10, 15, 30, 61)) * random.uniform(.8, 1.2), random.choice((0, 0, .8, 1.5, 2.5, 3.4)); segs = [s for s in E.SEGS if random.random() < .8]; hook = min(hook, dur)
        c = dict(CFG, seg_start_dur=random.choice((2, 3, 4, 6)), seg_mid_dur=random.choice((2, 3, 5)), seg_end_dur=random.choice((2, 4, 6)), seg_start_at=random.choice((0, 0, 1)))
        d = E.cac_doan(c, segs, dur, hook); ds = sorted(v for s, v in d.items() if s != "all")
        if any(a[1] > b[0] + .002 for a, b in zip(ds, ds[1:])) or any(b - a < min(E.NGAN, dur) - .01 for a, b in ds if dur >= 4) or any(a < -.001 or b > dur + .002 for a, b in d.values()) or hook and dur > hook + 1.3 and any(a < hook - .002 for a, b in ds) or "all" in segs and d.get("all") != (0.0, round(dur, 3)): xau.append((round(dur, 2), hook, segs, d))
    kt("60.000 lịch ngẫu nhiên: popup không chồng nhau, không đè lúc câu hook đang hiện, hiện đủ lâu, không quá cuối video; nhãn giá có mặt từ đầu tới cuối", not xau, str(xau[:2]))
    d = E.cac_doan(CFG, list(E.SEGS), 20.0, 2.0); kt("video 20 giây đủ cả bốn phần, đúng thứ tự", list(sorted(d, key=lambda s: d[s])) in (["all", "start", "mid", "end"],) and len(d) == 4, str(d)); d = E.cac_doan(CFG, list(E.SEGS), 5.0, 2.0); kt("video 5 giây: bỏ bớt phần giữa chứ không dồn cục", "mid" not in d and "all" in d, str(d))


def phim(ten, loc, dai=6, co="360x640", nen="color=c=0x8a8f94"):
    f = f"{D}/{ten}.mp4"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"{nen}:s={co}:r=25:d={dai}", "-f", "lavfi", "-i", f"testsrc2=s=300x260:r=25:d={dai}", "-f", "lavfi", "-i", "sine=f=330", "-filter_complex", f"[0:v][1:v]overlay={loc}:shortest=1", "-t", str(dai), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-g", "60", f], check=True); return f


def can_(f, p, chu, a=0.0, b=3.0, cfg=CFG, **k): return C.can_video(f, a, b, 1, p, chu, cfg, 360, 640, **k)


if "3" in PHAN:
    duoi, tren, p, chu = phim("duoi", "x=30:y='330+20*sin(t*3)'"), phim("tren", "x=30:y='90+20*sin(t*3)'"), E.bo_san("start")[0], CHU["start"][0]; hd, ht = (can_(f, p, chu) for f in (duoi, tren))
    kt("sản phẩm ở nửa dưới thì popup lên trên, sản phẩm ở nửa trên thì popup xuống dưới", hd["pos"][1] < .3 < .42 < ht["pos"][1], f"{hd['pos']} {ht['pos']}"); kt("chỗ đặt gần như không che sản phẩm", hd["diem"] < .3 and ht["diem"] < .3, f"{hd['diem']} {ht['diem']}")
    g = E.bo_san("all")[0]; cg = E.cfg_cua(CFG, "all"); rg = can_(duoi, g, CHU["all"][0], 0, 6, cg); q, c2 = E.bo_cuc(g, CHU["all"][0], cg, rg); o = C.khung_thay(q, c2, 360, 640); kt("nhãn giá suốt video nằm sát mép, phía trên", o[1] < 200 and (o[0] < 60 or o[0] + o[2] > 260), str([round(v) for v in o]))
    def nguoi(y0, s, da, nen):                                                                         # khung hình có một người đứng: khuôn mặt rộng s, trán ở y0, tóc đen, áo trắng -> (4 khung hình, ô khuôn mặt)
        im = Image.new("RGB", (432, 768), nen); d = ImageDraw.Draw(im); x = 50 - s / 2; o = lambda *v: [t * 4 for t in v]; d.rounded_rectangle(o(x - .7 * s, y0 + 1.35 * s, x + 1.7 * s, 210), s * 2, fill=(236, 232, 224)); d.ellipse(o(x - .12 * s, y0 - .42 * s, x + 1.12 * s, y0 + 1.1 * s), fill=(32, 26, 24))
        d.rectangle(o(x + .3 * s, y0 + s, x + .7 * s, y0 + 1.5 * s), fill=da); d.ellipse(o(x, y0, x + s, y0 + 1.3 * s), fill=da); return np.repeat(np.asarray(im.resize((108, 192), Image.LANCZOS), np.float32)[None] / 255, 4, 0), (x, y0, x + s, y0 + 1.3 * s)
    sot, de, n = [], [], 0
    for s in (9, 13, 19, 27):
        for y0 in range(30, 96, 9):
            for da, nen in (((236, 196, 170), (150, 156, 164)), ((214, 168, 138), (205, 204, 200)), ((196, 146, 116), (70, 76, 84))):
                k, m = nguoi(y0, s, da, nen); n += 1; M = tuple(v * 10 for v in m); tim = C.mat(k)
                if not any(abs(x0 + x1 - m[0] - m[2]) < s and abs(a + b - m[1] - m[3]) < s for _, x0, a, x1, b, _ in tim): sot.append((s, y0))
                x, y = C.cho_chu(C.nen(k), 1080, 1920, 680, 210); a = C._de(M, ((x, y, x + 680, y + 210),)); rg = C.can(p, chu, k, CFG, 1080, 1920); x, y, w, h = C.khung_thay(*E.bo_cuc(p, chu, CFG, rg), 1080, 1920); b = C._de(M, ((x, y, x + w, y + h),))
                if max(a, b) > .02: de.append((s, y0, round(a, 2), round(b, 2)))
    kt(f"{n} hình có người: tìm ra khuôn mặt", len(sot) <= n * .03, f"sót {len(sot)} {sot[:4]}"); kt("câu hook và thẻ popup không đè lên khuôn mặt", not de, str(de[:5]))
    phang = [np.broadcast_to(np.array(c, np.float32) / 255, (4, 192, 108, 3)) * np.linspace(.75, 1, 192, dtype=np.float32)[None, :, None, None] for c in ((150, 156, 164), (190, 140, 100), (240, 236, 228), (40, 42, 46))]; kt("nền trơn, nền gỗ: không nhìn nhầm thành khuôn mặt", not any(C.mat(k) for k in phang))
    logo = (40, 84, 280, 190); rg = can_(duoi, p, chu, tranh=(logo,)); q, c2 = E.bo_cuc(p, chu, CFG, rg); x, y, w, h = C.khung_thay(q, c2, 360, 640); kt("có logo nằm sẵn ở chỗ đó thì né", C._de((x, y, x + w, y + h), (logo,)) < .02, str([round(v) for v in (x, y, w, h)]))
    t = time.time(); lan = can_(duoi, p, chu); kt("căn rồi thì nhớ, không xem lại hình", lan is can_(duoi, p, chu) and time.time() - t < .02)
    nhanh, day = C.khung(duoi, 0, 6, CFG, 360, 640, 1, C.SO_DAI), C._doc(duoi, 0, 6, C.SO_DAI, 108, 192); a, b = (C.ban_do(C._thuc(k)) for k in (nhanh, day)); kt("đọc nhanh bằng khung chính cho cùng một bản đồ với đọc đủ khung", abs(a - b).mean() < .06 and np.corrcoef(a.ravel(), b.ravel())[0, 1] > .93, f"{len(nhanh)} và {len(day)} khung, lệch {abs(a - b).mean():.3f}, giống {np.corrcoef(a.ravel(), b.ravel())[0, 1]:.3f}")
    ds = {s: (E.bo_san(s)[1], CHU[s][0], None) for s in E.SEGS}; doan = E.cac_doan(CFG, ds, 6.0, 1.5); lam = lambda: C.xep(ds, doan, CFG, 360, 640, lambda s, a, b, p, c, cf, rg, tr: C.can_video(tren, a, b, 1, p, c, cf, 360, 640, rg, tr)); mot = lam(); [k.clear() for k in (C._nho, C._nho_khung, C._nho_nen)]; C.doc_truoc(tren, C.doan_doc(ds, doan, CFG), 1, CFG, 360, 640, 0.0); hai = lam()
    kt("đọc hình mọi đoạn cùng lúc cho kết quả y như đọc lần lượt", {s: (v[1]["popup_fx"], v[1]["popup_fy"], v[1]["popup_scale"], v[2:]) for s, v in mot.items()} == {s: (v[1]["popup_fx"], v[1]["popup_fy"], v[1]["popup_scale"], v[2:]) for s, v in hai.items()}, str(list(hai)))
    kh = {s: C.khung_thay(v[0], v[1], 360, 640) for s, v in hai.items()}; al = kh.pop("all"); kt("không popup nào đè lên nhãn suốt video", all(C._de((x, y, x + w, y + h), ((al[0], al[1], al[0] + al[2], al[1] + al[3]),)) == 0 for x, y, w, h in kh.values()), str({s: [round(v) for v in o] for s, o in kh.items()}))
    hong = D + "/hong.mp4"; open(hong, "wb").write(b"khong phai video" * 99); rg = can_(hong, p, chu); kt("video không đọc được hình: vẫn đặt ở chỗ mặc định, không văng", bool(rg and rg["pos"]) and .1 < rg["pos"][1] < .7, str(rg and rg["pos"]))
    for ten, co in (("ngang", "640x360"), ("vuông", "480x480")): f = phim("n" + co, "x=20:y=20", 4, co); vw, vh = map(int, co.split("x")); rg = C.can_video(f, 0, 3, 1, p, chu, CFG, vw, vh); q, c2 = E.bo_cuc(p, chu, CFG, rg); kt(f"video {ten}: thẻ nằm trong vùng an toàn", E.trong_vung(C.khung_thay(q, c2, vw, vh), vw, vh), str(rg["pos"]))

if set("45") & set(PHAN):
    import app as A, adam as AD, buoc_popup as BP, viet_ai as AI, voice as V
    A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = D; V.CACHE = D + "/giong"; hop, loi, TRA = [], [], [True]; A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: (hop.append(a[:2]), TRA[0])[1]
    VS = [phim("v0", "x=30:y='330+20*sin(t*3)'", 12), phim("v1", "x=30:y='90+20*sin(t*3)'", 12, nen="color=c=0x22262b"), phim("v2", "x=40:y=200", 12, nen="color=c=0xf4f1ea")]
    w = A.App(); w.geometry("1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); w.sv["gpu"].set(False); w.sv["voice_on"].set(False); w.sv["stk_on"].set(False); w.update()
    def cho(dk, s=25):
        e = time.time() + s
        while time.time() < e and not dk(): w.update(); time.sleep(.01)
        return bool(dk())
    def yen(): cho(lambda: False, .15); return cho(lambda: not w.dang_can() and not w._pending and w.geo and w.geo["base"] is not None)
    w.them_video(VS); w.sv["td_cach"].set("tay")
    for i, r in enumerate(w.rows):
        for s in E.SEGS: r["segs"][s].update(title=CHU[s][0]["title"], desc=CHU[s][0]["desc"])
    w.gan_popup(); w.refresh_table(); w.sang("popup"); w.update(); yen()
    def thay(): g = w.geo; x, y, ww, h = g["thay"]; return x, y, ww, h, g["sc"]
    def chuot(ten, x, y): w.ed_canvas.event_generate(ten, x=round(x), y=round(y), state=256 if "Motion" in ten else 0); w.update()
    def keo(x0, y0, x1, y1): chuot("<ButtonPress-1>", x0, y0); [chuot("<B1-Motion>", x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * i / 6) for i in range(1, 7)]; chuot("<ButtonRelease-1>", x1, y1); yen()
    def rieng(i, s="start"): return (w.rows[i]["segs"][s].get("rieng") or {})
    def chon(i, s="start"): w.chon_dong(w.rows[i]); w.cur_seg.set(s); w.refresh_popup_list(); w.on_select(); w.update(); yen()
if "4" in PHAN:
    chon(0); kt("mở bước Popup: app tự căn cho từng video, mỗi video một chỗ", w.dang_tu_can() and not rieng(0) and (chon(1), w.cho_dang_dat())[1] != (chon(0), w.cho_dang_dat())[1], f"{w.cho_dang_dat()}")
    x, y, ww, h, sc = thay(); keo((x + ww / 2) * sc, (y + h * .5) * sc, (x + ww / 2) * sc, (y + h * .5) * sc + 90); moi = thay(); kt("kéo thẻ xuống: thẻ đi theo chuột, chỉ video này đổi", moi[1] > y + 60 and rieng(0).get("pos") and not rieng(1) and not rieng(2), f"{y:.0f} → {moi[1]:.0f} {rieng(0)}"); kt("đang tự đặt thì có nút để app căn lại", w.btn_rieng.winfo_ismapped() and "căn lại" in w.btn_rieng.cget("text"))
    x, y, ww, h, sc = thay(); keo((x + ww) * sc, (y + h) * sc, (x + ww * .8) * sc, (y + h * .8) * sc); nho = thay(); kt("kéo góc: thẻ nhỏ lại, giữ tỉ lệ, góc kia đứng yên", nho[2] < ww * .9 and abs(nho[2] / nho[3] - ww / h) < .05 and abs(nho[0] - x) < 6 and abs(nho[1] - y) < 6, f"{ww:.0f}x{h:.0f} → {nho[2]:.0f}x{nho[3]:.0f}")
    x, y, ww, h, sc = thay(); keo((x + ww / 2) * sc, (y + h / 2) * sc, (x + ww / 2) * sc, w.geo["vh"] * sc - 12); kt("kéo xuống chỗ TikTok che: báo đỏ và có nút đưa vào vùng an toàn", "ngoài vùng an toàn" in w.lbl_cach.cget("text") and w.btn_vung.winfo_ismapped()); w.btn_vung.invoke(); yen(); kt("bấm nút đó thì chữ vào lại vùng an toàn", not C.ngoai_vung(w.geo["pop"], w.geo["chu"], w.geo["cfg"], w.geo["vw"], w.geo["vh"]) and "ngoài vùng" not in w.lbl_cach.cget("text"))
    w.btn_rieng.invoke(); yen(); kt("bấm «Để app căn lại»: về chỗ app chọn", not rieng(0).get("pos") and w.dang_tu_can())
    w.sel = ("zone", "title"); w.ed_zone.set("title"); w.build_zone_panel(); w.v_cho.set("rieng") if hasattr(w, "v_cho") else None; cu = copy.deepcopy(w.pops[w.cur_pop]["zones"]["title"]); w.dat_mau([200, 30, 60]); w.co_chu_them(6); w.update(); yen(); a = rieng(0).get("doi", {}).get("title", {})
    kt("đổi màu, cỡ chữ tiêu đề cho riêng video đang chọn; popup trong kho và video khác không đổi", a.get("color") == [200, 30, 60] and a.get("max_size", 0) > 0 and w.pops[w.cur_pop]["zones"]["title"] == cu and not rieng(1) and not rieng(2), f"{a}")
    chon(1); kt("sang video khác thì thấy chữ của video đó, không dính màu vừa đổi", w.geo["pop"]["zones"]["title"]["color"] != [200, 30, 60]); chon(0); kt("quay lại vẫn còn màu đã đổi", w.geo["pop"]["zones"]["title"]["color"] == [200, 30, 60]); w.bo_chu_rieng(); yen(); kt("bỏ phần chỉnh riêng thì về như cũ", not rieng(0).get("doi") and w.geo["pop"]["zones"]["title"]["color"] != [200, 30, 60])
    chon(1, "all"); x, y, ww, h, sc = thay(); keo((x + ww / 2) * sc, (y + h / 2) * sc, (x + ww / 2) * sc, (y + h / 2) * sc + 60); kt("kéo nhãn giá suốt video: cũng chỉ video này đổi", rieng(1, "all").get("pos") and not rieng(0, "all") and not rieng(2, "all") and thay()[1] > y + 30, str(rieng(1, "all")))
    truoc = thay()[:4]; hop.clear(); w.dat_moi(); yen(); kt("«đặt mọi video giống video này»: nhãn ở mọi video nằm cùng một chỗ", w.cfg["all_pos"] == "Tự do" and not rieng(1, "all").get("pos") and max(abs(a - b) for a, b in zip(thay()[:4], truoc)) < 4 and (chon(2, "all"), max(abs(a - b) for a, b in zip(thay()[:2], truoc)) < 4)[1], str([round(v) for v in thay()[:4]])); kt("   popup đầu video không bị kéo theo", w.cfg["popup_pos"] == E.TU_CAN)
    w.v_cach.set("tu"); w.doi_cach(); yen(); kt("chọn lại tự căn thì nhãn về chỗ app chọn", w.cfg["all_pos"] == E.TU_CAN and w.dang_tu_can())
    chon(0); w.v_cach.set("chung"); w.doi_cach(); yen(); a = w.cho_dang_dat(); x, y, ww, h, sc = thay(); keo((x + ww / 2) * sc, (y + h / 2) * sc, (x + ww / 2) * sc, (y + h / 2) * sc + 40); b = w.cho_dang_dat(); r0 = rieng(0).get("pos"); chon(2); c = w.cho_dang_dat(); kt("«Giống nhau ở mọi video»: kéo là dời ở mọi video", not r0 and w.cfg["popup_pos"] == "Tự do" and b != a and max(abs(p - q) for p, q in zip(b, c)) < .004, f"{a} → {b}, video khác {c}, riêng {r0}, {w.cfg['popup_pos']}"); w.v_cach.set("tu"); w.doi_cach(); yen()
    w._save_state(); import json; st = json.load(open(A.STATE, encoding="utf-8")); kt("lưu lại rồi mở ra vẫn còn", len(st["rows"]) == 3 and st["cfg"]["popup_pos"] == E.TU_CAN)
if "5" in PHAN:
    chon(0); x, y, ww, h, sc = thay(); keo((x + ww / 2) * sc, (y + h / 2) * sc, (x + ww / 2) * sc + 14, (y + h / 2) * sc + 50); kho = copy.deepcopy(w.popups)                    # một video tự đặt chỗ, hai video để app căn
    ke = []
    for i, r in enumerate(w.rows):                                                                         # mở từng video như người dùng xem trước, rồi nhớ chỗ các popup đang nằm
        chon(i); [(w.xep_dong(r), cho(lambda: False, .1), cho(lambda: not w.dang_can())) for _ in range(6)]; ke.append({s: (copy.deepcopy(q), dict(c), a, b) for s, (q, c, a, b) in w.xep_dong(r).items()})
    w.sang("run"); w.run(False); cho(lambda: not w.running, 90); kt("xuất 3 video, mỗi video đủ 4 popup", [r["status"] for r in w.rows] == ["OK"] * 3 and all(len(k) == 4 for k in ke), f"{[r['status'] for r in w.rows]} {[list(k) for k in ke]}"); lech = []
    for i, (r, k) in enumerate(zip(w.rows, ke)):
        f = f"{D}/xuat/v{i}.mp4"
        for s, (q, c, a, b) in k.items():
            t = (a + b) / 2 if s != "all" else k["mid"][2] - .4; nen = E.frame_at(VS[i], t).convert("RGBA"); co = [z for z, v in k.items() if v[2] + .4 < t < v[3] - .4]
            for z in co: nen.alpha_composite(E.compose_popup(k[z][0], r["segs"][z], 360, 640, k[z][1]))
            x, y, ww, h = (round(v) for v in C.khung_thay(q, c, 360, 640)); hinh = (max(0, x), max(0, y), x + ww, y + h); d = np.abs(np.asarray(nen.convert("RGB").crop(hinh), float) - np.asarray(E.frame_at(f, t).convert("RGB").crop(hinh), float)).mean()
            if d > 9 or s not in co: lech.append((i, s, round(d, 1), co))
    kt("video xuất ra giống khung xem trước ở cả 12 popup: đúng chỗ, đúng cỡ, đúng chữ, đúng lúc", not lech, str(lech)); kt("xuất xong thì popup trong kho còn nguyên", w.popups == kho)
if set("45") & set(PHAN): w._on_close(); kt("không có lỗi giao diện", not loi, str(loi)[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: {dem[0]} đạt, {dem[1]} hỏng"); sys.exit(bool(dem[1]))
