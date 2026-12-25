"""Thử các lỗi đã sửa ở đợt rà soát 23-12-2026. python test_ra_soat.py [1|2]: 1 = xuất video, sổ ghi, kịch bản; 2 = giao diện. Đặt TOOL_DIR để thử bản code khác."""
import glob, os, shutil, subprocess, sys, tempfile, time, wave; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)      # kẹt quá 100 giây thì in ra đang đứng ở đâu
GOC = os.path.dirname(os.path.abspath(__file__)); TOOL = os.environ.get("TOOL_DIR") or os.path.join(GOC, "tool"); sys.path.insert(0, TOOL)
PHAN = sys.argv[1] if len(sys.argv) > 1 else "12"
D = tempfile.mkdtemp(prefix="thu_rs_"); dat = hong = 0


def kt(ten, f):
    """f trả True/False hoặc (True/False, ghi chú); văng lỗi là hỏng."""
    global dat, hong
    try:
        r = f(); r, them = r if isinstance(r, tuple) else (r, "")
    except Exception as e:
        r, them = False, f"{type(e).__name__}: {str(e)[:110]}"
    dat, hong = dat + bool(r), hong + (not r)
    print(("OK    " if r else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


def ff(*a): subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)
def video(ten, giay=4, tieng=None, *them): ff("-f", "lavfi", "-i", f"color=c=gray:s=360x640:r=25:d={giay}", *(["-f", "lavfi", "-i", f"sine=f=330:d={tieng}"] if tieng else []), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", *them, f"{D}/{ten}"); return f"{D}/{ten}"
def ma_tieng(p): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip()


if "1" in PHAN: os.environ["CUDA_VISIBLE_DEVICES"] = "-1"          # giả làm máy không có card NVIDIA
import app as A, engine as E, kich_ban as KB, voice as V
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
from PIL import Image
A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"
Image.new("RGBA", (1080, 700), (200, 0, 0, 255)).save(D + "/p.png"); Image.new("RGBA", (1080, 500), (0, 0, 200, 255)).save(D + "/p2.png"); Image.new("RGBA", (600, 300), (250, 200, 0, 255)).save(D + "/logo.png")

if "1" in PHAN:
    v, c = video("v.mp4", 4, 4), dict(E.DEFAULT_CFG)
    lop = f"{D}/lop.png"; Image.new("RGBA", (360, 640), (255, 0, 0, 255)).save(lop)
    def mau(p, t): im = E.frame_at(p, t).convert("RGB").getpixel((180, 320)); return im
    kt("máy không có NVIDIA vẫn xuất được dù để bật card đồ hoạ", lambda: (E.render(v, f"{D}/o1.mp4", [(lop, 0, 2)], None, 4, .3, True, cfg=c), os.path.isfile(f"{D}/o1.mp4"))[1])
    kt("«Mờ dần» = 0 thì popup hiện đủ ngay từ đầu", lambda: (E.render(v, f"{D}/o2.mp4", [(lop, 0, 2)], None, 4, 0, False, cfg=c), mau(f"{D}/o2.mp4", .1), mau(f"{D}/o2.mp4", 1.9), mau(f"{D}/o2.mp4", 3)) and (mau(f"{D}/o2.mp4", .1)[0] > 230 and mau(f"{D}/o2.mp4", 1.9)[0] > 230 and mau(f"{D}/o2.mp4", 3)[0] < 170, str(mau(f"{D}/o2.mp4", .1))))
    for ten, codec in (("pcm.mov", "pcm_s16le"), ("wma.mkv", "wmav2"), ("aac.mkv", "aac")):
        kt(f"tiếng gốc {codec} xuất ra mp4 thành aac", lambda: (E.render(video(ten, 2, 2, "-c:a", codec), f"{D}/{ten}.mp4", [], None, 2, .3, False, cfg=c), ma_tieng(f"{D}/{ten}.mp4"))[1] == "aac")
    kt("tiếng dài hơn hình thì tính theo hình", lambda: (abs(E.probe(video("dai.mp4", 2, 6))[2] - 2) < .1, f"{E.probe(D + '/dai.mp4')[2]:.2f}s"))
    open(D + "/hong.mp4", "wb").write(b"khong phai video" * 50)
    def loi(f):
        try: f()
        except Exception as e: return str(e)
    kt("video hỏng thì báo rõ", lambda: ("không đọc được video" in loi(lambda: E.probe(D + "/hong.mp4")), loi(lambda: E.probe(D + "/hong.mp4"))))
    kt("lỗi ffmpeg hiện lý do thật", lambda: (lambda s: ("Cannot load nvcuda" in s and "card đồ hoạ" in s, s))(E.loi_ffmpeg(b"[h264_nvenc @ 0000] Cannot load nvcuda.dll\n[out#0/mp4] Nothing was written into output file\n", True)))
    def mac_khong_card():                                          # Mac không mở được bộ mã hoá phần cứng: ở đây ffmpeg không có h264_videotoolbox (hoặc máy ảo Mac)
        cu, goc = (E.IS_MAC, list(E._gpu)), E._run_ffmpeg; lenh = []
        try:
            E.IS_MAC, E._gpu[:] = True, [None, 0.0]; E._run_ffmpeg = lambda c, stop: (lenh.append(c), goc(c, stop))[1]
            E.render(D + "/mac_vao.mp4", D + "/mac_ra.mp4", [], None, 2, 0, True, cfg=dict(E.DEFAULT_CFG)); return ("libx264" in lenh[-1] or E.gpu_ok()) and E.probe(D + "/mac_ra.mp4")[2] > 1.5, E.gpu_ok()
        finally:
            E.IS_MAC, E._gpu[:] = cu; E._run_ffmpeg = goc
    video("mac_vao.mp4", 2, 2); kt("Mac không có bộ mã hoá phần cứng thì tự xuất bằng CPU", mac_khong_card)
    kt("lỗi không kèm chữ vẫn có lý do", lambda: (all(len(E.loi_chu(x)) > 12 for x in (EOFError(), MemoryError(), TimeoutError(), KeyError())) and E.loi_chu(ValueError("chữ gốc")) == "chữ gốc", E.loi_chu(EOFError())))
    ds = [dict(E.DEFAULT_CFG, voice_on=True, voice_rate=r) for r in (0, 20)]; seg = {s: {"popup": "", "title": "", "desc": "", "date": "", "source": ""} for s in E.SEGS}; dong = lambda **k: dict({"video": v, "ma": "m1", "status": "", "voice": "", "segs": seg}, **k); pm = {s: {} for s in E.SEGS}
    kt("đổi tốc độ đọc không bắt xuất lại video không có lời", lambda: A.job_sig(dong(), [], pm, ds[0]) == A.job_sig(dong(), [], pm, ds[1]))
    kt("đổi tốc độ đọc thì video có lời phải xuất lại", lambda: A.job_sig(dong(voice="a b"), [], pm, ds[0]) != A.job_sig(dong(voice="a b"), [], pm, ds[1]))
    # ---- sổ ghi
    def so_ghi(ten): os.makedirs(f"{D}/{ten}", exist_ok=True); return A.Exported(f"{D}/{ten}")
    def xuat(b, rows, sig=lambda i: "s"): n = b.plan(rows, range(len(rows)), sig); [open(os.path.join(b.dir, n[i]), "w").close() or b.add(n[i], rows[i], sig(i)) for i in n]; return [n[i] for i in range(len(rows))]
    def xoa_dau(): b = so_ghi("a"); r = [dong(ma="m1"), dong(ma="m2")]; t = xuat(b, r); return (t == ["v.mp4", "v_2.mp4"] and b.plan(r[1:], [0], lambda i: "moi")[0] == "v_2.mp4", str(t))
    kt("xoá dòng đầu thì dòng còn lại không đè file của nó", xoa_dau)
    def them_lai(): b = so_ghi("b"); xuat(b, [dong(ma="m1")]); return b.plan([dong(ma="m9")], [0], lambda i: "moi")[0] == "v.mp4"
    kt("xoá video rồi thêm lại thì vẫn ghi vào file cũ của nó", them_lai)
    def kich(): b = so_ghi("c"); xuat(b, [dong(ma="k1", khop=True)]); m = b.plan([dong(ma="k2", khop=True)], [0], lambda i: "loi khac")[0]; return (m == "v_2.mp4", m)
    kt("kịch bản mới lấy trúng video cũ thì không đè video kịch bản trước", kich)
    def ban_cu(): b = so_ghi("d"); k = os.path.normcase(os.path.abspath(v)); b.d = {"v.mp4": {"src": k, "sig": "1"}, "v_2.mp4": {"src": k + "#2", "sig": "2"}}; n = b.plan([dong(ma="x"), dong(ma="y")], [0, 1], lambda i: "0"); return n == {0: "v.mp4", 1: "v_2.mp4"}
    kt("sổ của bản cũ vẫn nhận ra đúng file", ban_cu)
    def nguoi_ta(): b = so_ghi("e"); open(b.dir + "/v.mp4", "w").close(); return b.plan([dong()], [0], lambda i: "s")[0] == "v_2.mp4"
    kt("không đè file không do app xuất", nguoi_ta)
    def ten_dai(): b = so_ghi("f"); n = b.plan([dong(video=D + "/" + "chu thich " * 24 + ".mp4")], [0], lambda i: "s")[0]; return (len(os.path.abspath(os.path.join(b.dir, n + ".dangxuat"))) < 260 and n.endswith(".mp4"), len(n))
    kt("tên video quá dài được cắt cho vừa Windows", ten_dai)
    # ---- kịch bản
    kt("bài có đoạn ngoặc kép nhiều dòng vẫn tách đúng 2", lambda: (len(KB.tach('Kịch bản 1: Váy\n"Chị em ơi,\nváy này mát lắm."\n\nKịch bản 2: Túi\n"Túi này\nđẹp ghê."')) == 2 and len(KB.tach('"Chị em ơi,\nváy này mát."\n\nTúi này đẹp ghê.')) == 2, ""))
    kt("ô nhiều dòng chép từ Excel vẫn tách theo ô", lambda: (len(KB.tach('"Chị em ơi,\nváy này mát."\nTúi này đẹp ghê.\n"Máy sấy\nnày êm."')) == 3 and len(KB.tach('Kịch bản 1\t"Chị em ơi,\nváy này mát lắm nhé."\nKịch bản 2\t"Túi này\nđẹp ghê lắm luôn."')) == 2, ""))
    def cp(): t = "Kich ban 1: Vay\nAo nay dep lam.\nKich ban 2\nTui re"; raw = t.encode("cp1258") + b"\xea"; raw += b" " * (len(raw) % 2); open(D + "/a.txt", "wb").write(raw); return (len(KB.doc_file(D + "/a.txt")) == 2, KB.doc_file(D + "/a.txt")[:1])
    kt("file TXT mã cũ không bị đọc thành chữ rác", cp)
    open(D + "/b.txt", "w", encoding="utf-16").write("Một\n\nHai"); kt("file TXT kiểu Unicode của Notepad vẫn đọc được", lambda: len(KB.doc_file(D + "/b.txt")) == 2)

if "2" in PHAN:
    hop, loi_ui, dem = [], [], [0]; mb = A.messagebox; mb.showinfo = mb.showwarning = mb.showerror = lambda *a, **k: hop.append(a[:2]); mb.askyesno = lambda *a, **k: True
    vs = [video(f"v{i}.mp4", 3, 3) for i in range(3)]; E.FONT_DIR = D + "/fonts"; os.makedirs(E.FONT_DIR, exist_ok=True)
    def mo(): w = A.App(); w.geometry("1400x850+5000+40"); w.report_callback_exception = lambda *a: loi_ui.append(repr(a[1])); return w
    def cho(dk, s=25):
        e = time.time() + s
        while time.time() < e:
            w.update(); time.sleep(.01)
            if dk(): return True
        return False
    def nghi(s): cho(lambda: False, s)
    def chon(i): w.tree.selection_set(str(i)); w.update()
    def them_pop(*p): A.filedialog.askopenfilenames = lambda *a, **k: p; w.add_popup()
    w = mo(); A.filedialog.askopenfilenames = lambda *a, **k: vs; w.add_files(); w.cfg["gpu"] = False; w.cfg["out"] = D + "/xuat"
    them_pop(D + "/p.png"); them_pop(D + "/p2.png")
    kt("thêm trùng popup thì chỉ mở popup sẵn có", lambda: (them_pop(D + "/p.png"), len(w.pops) == 2 and w.cur_pop == 0)[1])
    def undo(o, a, b, doi): doi(0); o.delete("1.0", "end"); o.insert("1.0", a); nghi(.1); doi(1); o.focus_force(); [undo1(o) for _ in range(4)]; nghi(.1); return o.get("1.0", "end").strip()
    def undo1(o):
        try: o.edit_undo()
        except A.tk.TclError: pass
    def u1(): w.rows[1]["voice"] = "chữ của B"; w.sang("content"); r = undo(w.t_voice, "chữ của A", "", chon); return (r == "chữ của B" and w.rows[1]["voice"] == "chữ của B", r)
    kt("Ctrl+Z ở ô nội dung đọc không lôi chữ của video khác", u1)
    def u2(): doi = lambda i: (w.cur_seg.set(E.SEGS[i]), w.on_seg_change()); w.lists["mid"]["title"] = "GIỮA"; r = undo(w.list_texts["title"], "ĐẦU", "", doi); doi(0); return (r == "GIỮA", r)
    kt("Ctrl+Z ở danh sách không lôi chữ của phần khác", u2)
    def phay(): z = w.cvar("seg_start_dur"); z.set("2,5"); a = w.cfg["seg_start_dur"]; z.set("abc"); b = w.cfg["seg_start_dur"]; z.set("inf"); c = w.cfg["seg_start_dur"]; z.set("3.0"); return (a == b == c == 2.5, a)
    kt("gõ 2,5 được hiểu là 2.5; gõ bậy thì giữ số cũ", phay)
    def bang(): goc = w.on_select; w.tree.bind("<<TreeviewSelect>>", lambda e: (dem.__setitem__(0, dem[0] + 1), goc())); w.rows += [w.new_row(vs[0]) for _ in range(40)]; w.refresh_table(); w.tree.selection_set([str(i) for i in range(43)]); w.update(); dem[0] = 0; w.refresh_table(); w.update(); n = dem[0]; k = len(w.sel_idx()); del w.rows[3:]; w.refresh_table(False); w.update(); return (n <= 2 and k == 43, f"{n} lần vẽ, {k} dòng")
    kt("vẽ lại bảng khi chọn 43 dòng không vẽ màn hình 43 lần", bang)
    w.list_texts["title"].insert("1.0", "GIẢM SỐC\nMUA NGAY"); w._store_lists(); w.assign(False)
    def song(): n = len(loi_ui); w.q.put(("row", None, None)); w.q.put(("log", "còn sống")); cho(lambda: "còn sống" in w.log.get("1.0", "end"), 5); del loi_ui[n:]; return "còn sống" in w.log.get("1.0", "end")
    kt("một tin hỏng không làm đứng app", song)
    if "còn sống" not in w.log.get("1.0", "end"): w.after(1, w._poll)      # bản cũ: vòng nhận tin đã chết, gọi lại để thử tiếp
    def mat_popup():
        shutil.copy(D + "/p.png", D + "/tam.png"); them_pop(D + "/tam.png"); w.nb.select(w.tabs["popup"]); nghi(.3); os.remove(D + "/tam.png"); n = len(loi_ui); [chon(i) or nghi(.6) for i in (0, 1, 2)]; w.q.put(("log", "vẫn chạy")); ok = cho(lambda: "vẫn chạy" in w.log.get("1.0", "end"), 5); e = loi_ui[n:]; del loi_ui[n:]; return (ok and not e, str(e)[:90])
    kt("xoá file popup lúc app đang mở không làm đứng app", mat_popup)
    if w.pops[-1]["file"].endswith("tam.png"): w.pops.pop(); w.cur_pop = 0; w.refresh_popup_list()
    def doi_anh(): shutil.copy(D + "/p.png", D + "/d.png"); a = w._img(D + "/d.png").getpixel((5, 5)); shutil.copy(D + "/p2.png", D + "/d.png"); os.utime(D + "/d.png", (time.time() + 9,) * 2); return (a != w._img(D + "/d.png").getpixel((5, 5)), "")
    kt("lưu đè popup trong Photoshop thì khung chỉnh hiện hình mới", doi_anh)
    def chep_do(): p = D + "/chep.mp4"; open(p, "wb").write(b"x" * 900); w.rows.append(w.new_row(p)); w.refresh_table(); chon(3); cho(lambda: p in w.meta, 8); a = w.meta.get(p); shutil.copy(vs[0], p); chon(0); nghi(.2); chon(3); cho(lambda: w.meta.get(p), 8); r = w.meta.get(p); w.rows.pop(); w.refresh_table(False); return (a is None and bool(r), str(r))
    kt("video đang chép dở, chép xong bấm lại là đọc được", chep_do)
    # ---- chạy
    def chay(): w.run(False); return cho(lambda: not w.running, 60)
    def logo(): hop.clear(); w.cfg["logo_file"] = D + "/khong_co.png"; w.run(False); r = not w.running and any("logo" in str(h) for h in hop); cho(lambda: not w.running, 40); w.cfg["logo_file"] = ""; return (r, str(hop)[:80])
    kt("logo bị dời chỗ thì báo trước, không xuất thiếu logo", logo)
    def usb():
        hop.clear(); w.cfg["out"] = "Q:\\khong co\\xuat"; n = len(loi_ui)
        try: w.run(False)
        except OSError: return False, "văng lỗi, không báo gì"
        finally: w.cfg["out"] = D + "/xuat"
        return (not w.running and len(hop) == 1 and len(loi_ui) == n, str(hop)[:80])
    kt("thư mục xuất không mở được thì báo", usb)
    def tre(): w.cfg["seg_start_at"] = 20.0; chay(); w.cfg["seg_start_at"] = 0.0; return (all("LỖI" in r["status"] and "giây 20" in r["status"] for r in w.rows), w.rows[0]["status"])
    kt("popup bắt đầu sau khi hết video thì báo lỗi", tre)
    def dung(): w.stop_flag = False; w.rows[0]["status"] = "LỖI: cũ"; w.counts, w.done, w.total, w.t0 = dict(ok=0, skip=0, err=0, stop=0), 0, 1, time.time(); w.q.put(("row", w.rows[0], "đã dừng")); nghi(.4); return w.rows[0]["status"] == "LỖI: cũ"
    kt("bấm Dừng không xoá kết quả cũ của dòng chưa tới lượt", dung)
    kt("xuất thật 3 video", lambda: (chay() and all(r["status"].startswith("OK") for r in w.rows), str([r["status"] for r in w.rows])))
    kt("chạy lại thì bỏ qua cả 3", lambda: (chay() and all("bỏ qua" in r["status"] for r in w.rows), ""))
    def ghi_loi(): w.rows[1]["status"] = "LỖI: voice dài 15 giây"; w.update_row_view(1); chon(0); a = str(w.lbl_bad.cget("text")); chon(1); return ("voice dài" in str(w.lbl_bad.cget("text")) and "voice dài" not in a, "")
    kt("bấm vào dòng lỗi thì thấy đủ lý do", ghi_loi)
    def chuot():
        t = w.list_texts["title"]; ev = type("e", (), dict(widget=t, x_root=0, y_root=0)); cu = A.tk.Menu.tk_popup; A.tk.Menu.tk_popup = lambda *a, **k: None
        try: w._menu_chu(ev)
        finally: A.tk.Menu.tk_popup = cu
        return [w._m_chu.entrycget(i, "label") for i in range(4)] == ["Cắt", "Chép", "Dán", "Chọn hết"]
    kt("bấm chuột phải ở ô chữ có menu Cắt, Chép, Dán", chuot)
    def phong(): A.filedialog.askopenfilename = lambda *a, **k: "C:/Windows/Fonts/arialbd.ttf"; w.cur_pop = 0; w.sel = ("zone", "title"); w.build_zone_panel(); w.add_font(); E.fits(w.zone(), "a"); w.sel = ("zone", "desc"); w.build_zone_panel(); w.add_font(); return (os.listdir(E.FONT_DIR) == ["arialbd.ttf"] and w.zone()["font"] == "arialbd.ttf", str(os.listdir(E.FONT_DIR)))
    kt("chọn cùng một file font hai lần không lỗi", phong)
    def ram():
        import adam as AD; V._dung_cuoi[0] = time.time(); AD._eng = "x"; a = V.nha_ram(); V._dung_cuoi[0] = time.time() - 400; b = V.nha_ram(); return not a and b and AD._eng is None
    kt("giọng để không 5 phút thì nhả RAM, đang dùng thì giữ", ram)
    def luu(): w._save_state(); w.destroy(); return True
    luu(); open(D + "/p.png", "wb").write(b"hong")
    def mo_lai():
        global w; w = mo(); nghi(.8); r = len(w.rows) == 3 and len(w.pops) == 2 and all(x.get("ma") for x in w.rows); return r
    kt("file popup hỏng vẫn mở app lên được", mo_lai)
    kt("không có lỗi giao diện nào khác", lambda: (not loi_ui, str(loi_ui)[:200]))
    try: w.destroy()
    except Exception: pass
shutil.rmtree(D, ignore_errors=True); print(f"\nTỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
