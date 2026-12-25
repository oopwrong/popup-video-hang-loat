"""Thử biểu tượng nhỏ và logo chìm: thưa, mờ, trôi quanh viền, thỉnh thoảng một cái ở giữa, né popup và logo, khung xem trước khớp video xuất. python test_bieu_tuong.py [1|2]"""
import copy, glob, os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import app as A, engine as E, stickers as S
import numpy as np
from PIL import Image, ImageDraw
PHAN = sys.argv[1] if len(sys.argv) > 1 else "12"
D = tempfile.mkdtemp(prefix="thu_bt_").replace("\\", "/"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" else ""), flush=True)


os.makedirs(D + "/bt"); os.makedirs(D + "/trong")
for n, c, h in (("tim", (255, 0, 80), 300), ("sao", (255, 220, 0), 300), ("mui", (0, 200, 255), 150)):
    im = Image.new("RGBA", (300, h), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse([5, 5, 295, h - 5], fill=c + (255,)); im.save(f"{D}/bt/{n}.png")


def quet(h):
    """Khung bao cả quãng trôi của một biểu tượng."""
    dx, dy = h.vx * (h.b - h.a), h.vy * (h.b - h.a)
    return h.x + min(0, dx), h.y + min(0, dy), h.im.width + abs(dx), h.im.height + abs(dy)


def giua(h, vw, vh):
    """Là cái ở giữa video, không phải cái trôi quanh viền."""
    x, y, a, b = quet(h); m = 0.17 * min(vw, vh)
    return m < x + a / 2 < vw - m and m < y + b / 2 < vh - m


if "1" in PHAN:                                                     # chỉ tính toán, không cần mở app
    goc = dict(E.DEFAULT_CFG, stk_on=True)
    kt("có 5 bộ hình, bộ nào cũng đủ 6 hình trở lên và mở được", all(len(S.files(dict(goc, stk_bo=b))) >= 6 and all(A.doc_duoc_anh(f) for f in S.files(dict(goc, stk_bo=b))) for b in S.BO), [len(S.files(dict(goc, stk_bo=b))) for b in S.BO])
    kt("mặc định: mờ và nhỏ", 40 <= goc["stk_opacity"] <= 75 and 6 <= goc["stk_pct"] <= 11, (goc["stk_opacity"], goc["stk_pct"]))
    busy = [((60, 700, 500, 300), 0.0, 6.0), ((80, 180, 160, 50), 0.0, 99.0)]
    sai, dong, so = [], {}, {}
    for muc, (n, _) in S.DAY.items():
        for (vw, vh), dur in (((720, 1280), 30), ((1080, 1920), 15), ((1080, 1080), 20), ((1920, 1080), 12), ((720, 1280), 180), ((720, 1280), 3.2), ((720, 1280), 1.0), ((720, 1280), 0.3)):
            k = vw / 720; bs = [(tuple(v * k for v in r), a, b) for r, a, b in busy]
            for key in ("a", "b", "c"):
                ds = S.plan(key, dict(goc, stk_day=muc), vw, vh, dur, bs); so.setdefault((muc, dur), len(ds))
                for h in ds:
                    x, y, a, b = quet(h)
                    if x < -1 or y < -1 or x + a > vw + 1 or y + b > vh + 1: sai.append(("ra ngoài khung", muc, vw, vh, dur, x, y))
                    if any(S._hit((x + 1, y + 1, a - 2, b - 2), r) and h.a < e and s < h.b for r, s, e in bs): sai.append(("đè chỗ cần né", muc, dur))
                    if not 0 <= h.a < h.b <= dur + .01: sai.append(("sai giây", h.a, h.b, dur))
                for t in [dur * i / 80 for i in range(80)]:
                    c = [h for h in ds if h.a <= t < h.b]; g = sum(giua(h, vw, vh) for h in c); q = dong.setdefault(muc, [0, 0]); q[0], q[1] = max(q[0], len(c) - g), max(q[1], g)
                    if g > 1 or len(c) - g > n + 2: sai.append(("dày quá", muc, dur, len(c), g))
                if len(ds) > S.TOI_DA + 4: sai.append(("nhiều quá", len(ds)))
    kt("mọi cỡ video, dài ngắn: nằm gọn trong khung, né popup và nhãn, không dày, giữa video mỗi lúc nhiều nhất một cái", not sai, sai[:3] or dong)
    kt("thưa < vừa < nhiều", so["Thưa", 30] < so["Vừa", 30] < so["Nhiều", 30], so)
    ds = [h for key in "abcdef" for h in S.plan(key, goc, 720, 1280, 30)]; g = [h for h in ds if giua(h, 720, 1280)]
    kt("chủ yếu quanh viền, thỉnh thoảng mới có cái ở giữa", 0.08 < len(g) / len(ds) < 0.3, f"{len(g)}/{len(ds)}")
    kt("bỏ tích «ở giữa» thì chỉ còn quanh viền", not any(giua(h, 720, 1280) for h in S.plan("a", dict(goc, stk_giua=False), 720, 1280, 30)))
    kt("cái quanh viền có trôi, nhưng chậm", all(10 < abs(h.vx) + abs(h.vy) < 60 for h in ds if h not in g), {round(abs(h.vx) + abs(h.vy)) for h in ds if h not in g})
    bon = [0] * 4
    for h in ds:
        x, y = h.x + h.im.width / 2, h.y + h.im.height / 2
        if not giua(h, 720, 1280): bon[0 if y < 140 else 2 if y > 1140 else 3 if x < 360 else 1] += 1
    kt("rải đều cả bốn cạnh", min(bon) >= 0.08 * sum(bon), bon)
    kt("mỗi video một kiểu xếp, tính lại vẫn y như cũ", [h[1:] for h in S.plan("a", goc, 720, 1280, 30)] == [h[1:] for h in S.plan("a", goc, 720, 1280, 30)] != [h[1:] for h in S.plan("b", goc, 720, 1280, 30)])
    h = S.plan("a", goc, 720, 1280, 30)[0]
    kt("hiện dần, mờ dần", S.do_mo(h, h.a) == 0 == S.do_mo(h, h.b) and S.do_mo(h, h.a + S.MO / 2) == .5 and S.do_mo(h, (h.a + h.b) / 2) == 1 and S.do_mo(h, h.b + 9) == 0)
    cu = {"stk_on": True, "stk_dir": D + "/bt", "stk_pct": 14, "stk_opacity": 100, "stk_count": 5}
    kt("dự án bản cũ: ảnh riêng vẫn giữ, chỉ nhỏ và mờ lại", S.nang_cap(cu) == {"stk_bo": S.CUA_TOI, "stk_pct": goc["stk_pct"], "stk_opacity": goc["stk_opacity"]}, S.nang_cap(cu))
    kt("dự án bản mới, dự án chưa từng có biểu tượng: không đụng tới", S.nang_cap(dict(goc)) == {} == S.nang_cap({}))

if "2" in PHAN:
    for i, g in ((1, 10), (2, 5)):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=gray:s=720x1280:r=25:d={g}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f"{D}/v{i}.mp4"], check=True)
    Image.new("RGBA", (1080, 700), (90, 30, 160, 255)).save(D + "/p.png"); Image.new("RGBA", (600, 200), (255, 255, 255, 255)).save(D + "/logo.png")
    hop, loi = [], []
    A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: True
    w = A.App(); w.geometry("1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1]))

    def cho(dk, s=40):
        e = time.time() + s
        while time.time() < e:
            w.update(); time.sleep(.01)
            if dk(): return True
        return False
    for s in E.SEGS[1:]: w.sv[f"seg_{s}_on"].set(False)
    w.sv["popup_pos"].set("Sát đáy")
    w.rows = [w.new_row(D + "/v1.mp4"), w.new_row(D + "/v1.mp4"), w.new_row(D + "/v2.mp4")]
    p = E.new_popup_cfg(D + "/p.png"); w.popups["start"] = [p]
    for r in w.rows: r["segs"]["start"].update(popup=p["file"], title="Thử")
    w.refresh_table(False); w.sv["gpu"].set(False)
    pm = {s: {} for s in E.SEGS}; pm["start"] = {p["file"]: p}
    cu = A.job_sig(w.rows[0], ["start"], pm, w.cfg); bo = {k: v for k, v in w.cfg.items() if not k.startswith("stk_")}; bo["stk_on"] = False
    kt("tắt biểu tượng: đổi cài đặt của nó không bắt xuất lại", cu == A.job_sig(w.rows[0], ["start"], pm, bo))
    w.sv["stk_on"].set(True); w.sv["stk_bo"].set(S.CUA_TOI); w.sv["stk_dir"].set(D + "/trong"); w.run(False); kt("thư mục trống thì nhắc, không chạy", hop and not w.running, hop and hop[-1][0]); hop.clear()
    w.sv["stk_dir"].set(f'"{D}/bt"'); w.sv["logo_file"].set(D + "/logo.png"); w.sv["logo_opacity"].set("8")
    kt("dán đường dẫn có ngoặc kép vẫn nhận", len(S.files(w.cfg)) == 3)
    w.sv["stk_bo"].set("Tết"); cho(lambda: False, .2); kt("chọn bộ có sẵn: ẩn ô thư mục, hiện hàng hình nhỏ", not w.fr_stk.winfo_ismapped() and len(S.files(w.cfg)) == 8 and w.anh_stk.width() > 100)
    kt("bộ có sẵn: đổi thư mục riêng không bắt xuất lại", A.job_sig(w.rows[0], ["start"], pm, w.cfg) == A.job_sig(w.rows[0], ["start"], pm, dict(w.cfg, stk_dir="khac")))
    w.sv["stk_bo"].set(S.CUA_TOI); w.sv["stk_opacity"].set("100"); w.sv["stk_day"].set("Nhiều")
    w.nb.select(w.tabs["set"]); w.tree.selection_set("0"); cho(lambda: w.photo and w.frames and not w._pending and not w.preview_job, 10); cho(lambda: False, .3)
    kt("chọn ảnh của mình: hiện ô thư mục", w.fr_stk.winfo_manager() == "grid")

    def ke(r, dur):
        s, e = E.seg_window(w.cfg, "start", dur)
        return w.stickers_of(r, w.cfg, 720, 1280, dur, [(p, s, e)])

    def xuat():
        w.run(False); cho(lambda: not w.running); st = [r["status"] for r in w.rows]
        return all(s.startswith("OK") for s in st), " | ".join(st)

    def soi():
        """So từng biểu tượng trong kế hoạch với hình thật trong file đã xuất: lúc hiện rõ, và lúc đang hiện dần ở chỗ khác vì đã trôi."""
        ra = {r["ma"]: k for k, r in A.Exported(D + "/xuat").d.items()}; sai, de, dem = [], 0, 0
        for r, dur in zip(w.rows, (10, 10, 5)):
            f, ds = f"{D}/xuat/{ra[r['ma']]}", ke(r, dur); pr, lr = E.popup_rect(p, 720, 1280, w.cfg), E.logo_rect(w.cfg, 720, 1280); s, e = E.seg_window(w.cfg, "start", dur)
            for h in ds:
                de += S._hit(quet(h), lr) + (S._hit(quet(h), pr) if h.a < e and h.b > s else 0)
                for t in ((h.a + h.b) / 2, h.b - S.MO * .5, h.a + S.MO * 1.1):
                    if any(k is not h and k.a <= t <= k.b and S._hit(quet(k), quet(h)) for k in ds) or t > dur - .1: continue
                    x, y, m = round(h.x + h.vx * (t - h.a)), round(h.y + h.vy * (t - h.a)), S.do_mo(h, t); dem += 1
                    co = np.asarray(E.frame_at(f, t).convert("RGB"), float); nen = int(np.median(co))        # nền xám sau khi nén lệch vài mức, lấy đúng mức trong file
                    im = h.im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * m))); muon = Image.new("RGBA", im.size, (nen, nen, nen, 255)); muon.alpha_composite(im); muon = np.asarray(muon.convert("RGB"), float); H, W = muon.shape[:2]          # toạ độ chẵn + lệch nửa khung hình khi trôi: xê dịch tối đa 4 điểm ảnh
                    lech = min((abs(c - muon).mean() for a in range(-4, 5) for b in range(-4, 5) if (c := co[max(0, y + a):, max(0, x + b):][:H, :W]).shape == muon.shape), default=999); ro = abs(muon - nen).mean()
                    if lech > 1 + ro * (.25 if m == 1 else .5): sai.append((round(t, 1), round(m, 2), f"lệch {lech:.1f}", f"hình rõ {ro:.1f}"))
            if abs(E.probe(f)[2] - dur) > .15: sai.append("sai độ dài")
        return sai, de, dem
    kt("xuất 3 video", *xuat()); sai, de, dem = soi()
    kt("mọi biểu tượng hiện đúng chỗ, đúng lúc, trôi và mờ dần đúng như đã tính", not sai and dem > 40, str(sai)[:300] or f"soi {dem} điểm"); kt("không đè popup đang hiện, không đè logo", de == 0)
    f = E.frame_at(sorted(glob.glob(D + "/xuat/*.mp4"))[0], 9.9); lr = E.logo_rect(w.cfg, 720, 1280); a, b = f.getpixel((lr[0] + 40, lr[1] + 15))[0], f.getpixel((lr[0] - 15, lr[1] + 15))[0]; kt("logo 8% hiện mờ tới cuối video", 4 <= a - b <= 18, f"sáng hơn nền {a - b}")
    w.run(False); cho(lambda: not w.running); kt("chạy lại thì bỏ qua", all(r["status"].startswith("bỏ qua") for r in w.rows))
    w.sv["stk_seed"].set("2"); w.sv["stk_bo"].set("Lấp lánh"); w.sv["stk_opacity"].set("65"); kt("đổi chỗ, đổi bộ hình: tự xuất lại", *xuat()); sai, de, dem = soi(); kt("bộ có sẵn cũng hiện đúng chỗ, đúng độ mờ", not sai and not de, str(sai)[:300] or f"soi {dem} điểm")
    ok = []
    for muc, pct, mo, dur in (("Vừa", 0, 65, 10), ("Nhiều", 100, 100, 10), ("lạ", 9, 0, 4), ("Nhiều", 14, 65, 300), ("Vừa", 9, 65, .5), ("Thưa", 9, 65, .1)):
        c = dict(copy.deepcopy(w.cfg), stk_day=muc, stk_pct=pct, stk_opacity=mo); q = S.plan("k", c, 720, 1280, dur)
        ok.append(len(q) <= S.TOI_DA + 4 and all(0 <= h.a < h.b <= dur + .001 and h.x >= 0 and h.y >= 0 and h.x + h.im.width <= 720 and h.y + h.im.height <= 1280 for h in q))
    kt("cỡ 0, quá to, độ đậm 0, video rất ngắn hoặc dài đều ổn", all(ok), str(ok))
    hop.clear(); w.sv["stk_bo"].set(S.CUA_TOI); open(D + "/bt/hong.png", "w").write("x"); w.run(False); kt("ảnh hỏng thì báo tên file, không chạy", not w.running and hop and "hong.png" in hop[-1][1])
    w.nb.select(w.tabs["set"]); w.update(); kt("dòng nhắc trước khi xuất có ghi biểu tượng", "có biểu tượng" in w.mo_ta(), w.mo_ta())
    w._save_state(); w.destroy(); kt("không có lỗi giao diện", not loi, str(loi)[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
