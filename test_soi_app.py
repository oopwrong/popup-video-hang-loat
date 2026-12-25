"""Thử phần soi quy định TikTok Shop trong app: tô chữ, liệt kê, nút dẫn tới chỗ sai, giữ video lại không xuất. python test_soi_app.py [1: luật nối vào app, 2: bước Kịch bản, 3: xuất]"""
import json, os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import app as A, engine as E, bang_soi as SO, chinh_sach as CS, viet_ai as AI, voice as V, giao_dien as GD
PHAN = sys.argv[1] if len(sys.argv) > 1 else "123"
D = tempfile.mkdtemp(prefix="thu_soi_").replace("\\", "/"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = V.CACHE = D; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if str(them) and (not dung or len(str(them)) < 110) else ""), flush=True)


def dong(voice="", tin=None, hinh=(), **o):
    r = {"video": D + "/a.mp4", "ma": os.urandom(4).hex(), "status": "", "voice": voice, "segs": {s: dict.fromkeys(("popup", *E.KINDS), "") for s in E.SEGS}}
    for k, v in o.items(): s, q = k.split("_"); r["segs"][s][q] = v
    return {**r, **({"goc": {"tin": tin}} if tin else {}), **({"hinh": list(hinh)} if hinh else {})}


if "1" in PHAN:
    bat = dict(E.DEFAULT_CFG, voice_on=True, seg_start_on=True, seg_mid_on=True, seg_end_on=True, seg_all_on=True); gon = lambda cfg, r: [("/".join(dict.fromkeys(o)), x.ma, x.muc) for o, x in SO.soi_dong(cfg, r)]
    r = dong("Kem này trị mụn hay lắm nha.", start_title="Rẻ nhất chợ", mid_desc="Inbox shop nha", end_title="Hàng chính hãng", all_title="79k", start_source="Shopee")
    kt("soi đủ lời đọc, tiêu đề, mô tả, nguồn của mọi phần", {x[0] for x in gon(bat, r)} == {"voice", "start/title", "mid/desc", "end/title", "start/source"}, gon(bat, r))
    kt("phần không chèn popup, lời không đọc thì không soi", {x[0] for x in gon(dict(bat, voice_on=False, seg_mid_on=False, seg_start_on=False), r)} == {"end/title"}, gon(dict(bat, voice_on=False, seg_mid_on=False, seg_start_on=False), r))
    kt("người bán có ghi trong thông tin thì được nói, không ghi thì nhắc", not gon(bat, dong("Áo này hàng chính hãng nha.", tin="Áo thun chính hãng, giá 79k")) and gon(bat, dong("Áo này hàng chính hãng nha.", tin="Áo thun, giá 79k")) == [("voice", "hang", CS.XEM)])
    muc = lambda h: SO.loi_hinh(h).muc
    kt("cảnh hở hang, vén áo, số điện thoại, trẻ em mặc hở trong hình: giữ video lại", all(muc(h) == CS.CAM for h in ("Số điện thoại 0909 ở góc phải", "cảnh vén áo lộ bụng", "người mẫu kéo áo lên hở eo", "Quay sát ngực", "bé gái mặc đồ bơi", "mã QR ở cuối video", "logo Shopee góc trái", "người mẫu đang hút thuốc")) and gon(bat, dong(hinh=["cảnh vén áo lộ bụng"])) == [("hinh", "hinh", CS.CAM)])
    kt("dấu kênh khác, chữ lạ trong hình: chỉ nhắc, nói đúng lý do", all(muc(h) == CS.XEM for h in ("id tiktok kenhkhac_01", "chữ tenshop trên cửa", "em bé đứng cạnh mẹ", "giá 99k in trên hình", "logo lạ trên ngực áo", "người mẫu vén tóc", "cởi áo khoác ngoài", "chữ TENSHOP in trước ngực áo")) and "không nguyên bản" in SO.loi_hinh("id tiktok kenhkhac_01").vi_sao and "người lớn" in SO.loi_hinh("em bé đứng cạnh mẹ").vi_sao)
    lech = lambda **k: [x.cum for o, x in SO.soi_dong(bat, dong(**k)) if x.ma == "lech"]
    ca = [(dict(voice="Áo này 79k thôi nha.", start_title="Áo chỉ 69k"), ["69k"]), (dict(voice="Áo này 79k thôi nha.", start_title="Áo chỉ 79K", all_title="79.000đ"), []), (dict(voice="Hôm trước 149k, nay còn 79k.", start_title="149k còn 79k", all_title="79k"), []),
          (dict(voice="Áo này mặc mát lắm.", start_title="Áo chỉ 79k", all_title="Chỉ 89k"), ["89k"]), (dict(voice="Áo này bảy mươi chín nghìn thôi.", start_title="Chỉ 79k"), []), (dict(voice="Áo này 79k nha.", start_title="Combo 2 áo giá 149k", tin="Áo 79k, combo 2 áo 149k"), []),
          (dict(start_title="Áo giá 79k"), []), (dict(voice="Mua 2 cái tặng 1.", start_title="Vải mát, size M L XL"), [])]
    kt("giá trên hình khác giá trong lời đọc thì nhắc, giá có trong thông tin thì thôi", all(lech(**k) == v for k, v in ca), [(k, lech(**k)) for k, v in ca if lech(**k) != v])
    kt("tìm đúng chỗ để tô: có biểu tượng cảm xúc, chữ hoa, xuống dòng, không tô nhầm chữ dài hơn", SO.vi_tri("Đẹp 😍 rẻ NHẤT nha, Rẻ\nnhất", "rẻ nhất") == [(6, 13), (19, 26)] and SO.vi_tri("số 15 và số 1", "số 1") == [(9, 13)] and SO.vi_tri("abc", "") == [], SO.vi_tri("Đẹp 😍 rẻ NHẤT nha, Rẻ\nnhất", "rẻ nhất"))
    ne = {t: [x.cum for x in CS.soi(t) if x.ma == "ne"] for t in ("Qua z.a.l.o nha", "Kem tr1 mụn", "vào sh0pee xem", "Áo này xinh lắm")}
    kt("viết lách thì nêu đúng chữ người dùng gõ", ne == {"Qua z.a.l.o nha": ["z.a.l.o"], "Kem tr1 mụn": ["tr1 mụn"], "vào sh0pee xem": ["sh0pee"], "Áo này xinh lắm": []}, ne)

if set("23") & set(PHAN):
    HOI, TRA, loi = [], [True], []
    for f in ("showinfo", "showwarning", "showerror"): setattr(A.messagebox, f, lambda *a, f=f, **k: HOI.append((f, *a)))
    A.messagebox.askyesno = lambda *a, **k: (HOI.append(("hoi", *a, k.get("default", ""))), TRA[0])[1]
    def video(ten, dai=3, mau="gray"):
        f = f"{D}/{ten}.mp4"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color={mau}:s=360x640:r=25:d={dai}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", f], check=True); return f
    VD = [video(f"v{i}", mau=m) for i, m in enumerate(("gray", "teal", "olive", "navy"))]
    w = A.App(); w.geometry("1500x860+0+0"); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); s = w.soi
    def cho(dk=lambda: False, lau=20):
        t = time.time()
        while time.time() - t < lau and not dk(): w.update(); time.sleep(.01)
        return dk()
    def ve(): cho(lau=.25)
    def go(t, chu): t.delete("1.0", "end"); t.insert("1.0", chu); ve()
    def to(t, m): r = t.tag_ranges(m); return [t.get(r[i], r[i + 1]) for i in range(0, len(r), 2)]
    def nut(ds): return [x for f in ds.winfo_children() for x in f.winfo_children() if x.winfo_class() == "TButton"]
    def chu(ds): return [x.cget("text") for f in ds.winfo_children() for x in f.winfo_children() if x.winfo_class() == "TLabel"]
    def tt(i): return w.tree.set(str(i), "#3") if False else w.tree.item(str(i))["values"][2]
    w.cfg.update(voice_on=False); [w.sv[k].set(v) for k, v in dict(td_cach="tay", voice_on=True, voice_engine="nu", stk_on=False, hook_on=False, gpu=False).items()]
    w.them_video(VD); SACH = ("Áo này mặc cả ngày vẫn mát nha.", "Áo thun mát", "Bấm giỏ hàng để xem")
    def nap(i, voice=SACH[0], title=SACH[1], desc=SACH[2]): r = w.rows[i]; r["voice"] = voice; r["segs"]["start"].update(title=title, desc=desc)
    for i in range(4): nap(i)
    w.dien_giup(); w.refresh_table(); w.sang("content"); w.chon_dong(w.rows[0]); ve()

if "2" in PHAN:
    kt("chữ sạch: báo xanh, không có dòng nào phải sửa", "chưa thấy chỗ nào vướng" in s.lbl.cget("text") and s.dem() == s.dem(CS.XEM) == 0 and not chu(w.ds_doc) + chu(w.ds_chu) and w.btn_tiep.cget("text").startswith("Tiếp: Popup"), (s.lbl.cget("text"), w.btn_tiep.cget("text"), chu(w.ds_chu)))
    go(w.t_voice, "Kem này trị mụn 😍 hay lắm. Rẻ nhất chợ luôn nha, hàng chính hãng.")
    kt("gõ lời đọc: chỗ bị cấm tô đỏ, chỗ cần xem lại tô cam, câu hook vẫn tô vàng", to(w.t_voice, CS.CAM) == ["trị mụn", "Rẻ nhất"] and to(w.t_voice, CS.XEM) == ["chính hãng"] and to(w.t_voice, "hook") and w.t_voice.tag_names("1.10")[-1] == CS.CAM, (to(w.t_voice, CS.CAM), to(w.t_voice, CS.XEM), w.t_voice.tag_names("1.10")))
    kt("nói rõ vì sao và sửa thế nào, ngay dưới ô đang gõ", len(chu(w.ds_doc)) == 3 and all("Cách sửa:" in x for x in chu(w.ds_doc)) and chu(w.ds_doc)[0].startswith("Bị cấm: «trị mụn» ở lời đọc") and "Xem lại: «chính hãng»" in chu(w.ds_doc)[2] and not chu(w.ds_chu), chu(w.ds_doc))
    kt("bảng, thanh bước, nút xanh cùng báo", tt(0) == "có từ bị cấm" and w.tree.tag_has(CS.CAM) == ("0",) and w.btn_tiep.cget("text") == "Sửa 1 video vướng quy định" and "TikTok cấm" in w.lbl_prog.cget("text") and "1 video vướng" in str(w.tinh_trang("content", None)[2]["content"]) and "content" in w.tinh_trang("content", None)[1], (tt(0), w.btn_tiep.cget("text"), w.lbl_prog.cget("text")))
    for k in ("start", "end"): w.rows[3]["segs"][k]["title"] = "Trị mụn"
    w.sv["seg_end_on"].set(True); w.doi_phan(); w.chon_dong(w.rows[3]); ve(); kt("một cụm nằm ở nhiều ô thì gộp một dòng", len(chu(w.ds_chu)) == 1 and "ở tiêu đề đầu video, tiêu đề cuối video" in chu(w.ds_chu)[0] and "1 chỗ bị cấm" in s.lbl.cget("text"), (chu(w.ds_chu), s.lbl.cget("text")))
    w.rows[3]["segs"]["end"]["title"] = ""; nap(3); w.sv["seg_end_on"].set(False); w.doi_phan(); w.chon_dong(w.rows[0]); ve()
    con = w.ds_doc.winfo_children()[1]; go(w.t_voice, w.t_voice.get("1.0", "end-1c") + " Thêm chữ thường."); kt("gõ thêm chữ thường thì danh sách không dựng lại, không nháy", con.winfo_exists() and w.ds_doc.winfo_children()[1] is con)
    # nút xanh dẫn tới đúng video, đúng phần, đúng chỗ
    w.sv["seg_end_on"].set(True); w.doi_phan(); ve(); nap(2); w.rows[2]["segs"]["end"].update(title="Tốt nhất thị trường"); w.rows[0]["voice"] = SACH[0]; w.refresh_table(); w.cur_seg.set("start"); w.on_seg_change(); w.chon_dong(w.rows[1]); w.sang("content"); ve(); w.btn_tiep.invoke(); ve()
    kt("bấm nút xanh: tới đúng video, đúng phần Cuối video, con trỏ ngay chỗ sai", w.sel_idx() == [2] and w.cur_seg.get() == "end" and w.focus_get() is w.t_title and to(w.t_title, CS.CAM) and w.t_title.compare("insert", ">", "1.0"), (w.sel_idx(), w.cur_seg.get(), str(w.focus_get()), to(w.t_title, CS.CAM)))
    go(w.t_title, "Vải mềm, dễ giặt"); kt("sửa xong thì hết đỏ, nút xanh đi tiếp", s.dem() == 0 and w.btn_tiep.cget("text").startswith("Tiếp: Popup") and not to(w.t_title, CS.CAM), (s.dem(), w.btn_tiep.cget("text")))
    w.cur_seg.set("start"); w.on_seg_change()
    # cho dùng
    for i in (0, 1): w.rows[i]["voice"] = "Áo này hàng chính hãng nha. Mặc mát lắm."
    w.refresh_table(); w.chon_dong(w.rows[0]); ve(); a = (tt(0), tt(1), w.lbl_prog.cget("text")); HOI.clear(); nut(w.ds_doc)[0].invoke(); ve()
    kt("«Vẫn dùng» với chữ cần xem lại: không hỏi, áp dụng cho mọi video, không nhắc nữa", a[:2] == ("cần xem lại chữ",) * 2 and "cần xem lại" in a[2] and not HOI and s.dem(CS.XEM) == 0 and not chu(w.ds_doc) and "Bạn đã cho dùng «chính hãng»" in s.lbl.cget("text") and tt(1) == "", (a, HOI, s.lbl.cget("text"), tt(1)))
    s.btn_lai.invoke(); ve(); kt("«Soi lại» thì nhắc trở lại", s.dem(CS.XEM) == 2 and not w.cfg["soi_bo"] and not s.btn_lai.winfo_ismapped())
    go(w.t_voice, "Áo này rẻ nhất chợ."); TRA[0] = False; HOI.clear(); nut(w.ds_doc)[0].invoke(); ve(); b = s.dem(); c = HOI[:]; TRA[0] = True; nut(w.ds_doc)[0].invoke(); ve()
    kt("«Vẫn dùng» với từ bị cấm: phải hỏi, chọn sẵn là Không; đồng ý mới cho qua", b == 1 and c and c[0][-1] == "no" and "gỡ video" in c[0][2] and s.dem() == 0 and tt(0) == "", (b, c, s.dem()))
    w._save_state(); kt("lưu lại lựa chọn cho lần mở sau", json.load(open(A.STATE, encoding="utf-8"))["cfg"]["soi_bo"] == ["nhat|rẻ nhất"], w.cfg["soi_bo"])
    # danh sách chữ dán sẵn
    t = w.list_texts["title"]; go(t, "Áo xinh 😍 chỉ 79k\nInbox shop nha\nGiảm cân nhanh 5kg\nVải mát"); t.event_generate("<KeyRelease>"); w._count_list("title"); ve()
    kt("danh sách dán sẵn: tô từng dòng có từ bị cấm, đếm số dòng", len(to(t, CS.CAM)) >= 2 and to(t, CS.CAM)[0] == "Inbox" and "4 dòng, 2 dòng có từ bị cấm" in w.list_lbls["title"].cget("text"), (to(t, CS.CAM), w.list_lbls["title"].cget("text")))
    # hình: cho qua ở video nào thì chỉ tính cho video đó
    for i in (0, 1): nap(i); w.rows[i]["hinh"] = ["cảnh vén áo lộ bụng"]
    w.refresh_table(); w.chon_dong(w.rows[0]); ve(); a = s.dem(), chu(s.ds_hinh); TRA[0] = False; HOI.clear(); nut(s.ds_hinh)[0].invoke(); ve(); b = s.dem(), HOI[:]; TRA[0] = True; nut(s.ds_hinh)[0].invoke(); ve()
    kt("cảnh bị cấm trong hình: giữ video, nói rõ vì sao", a[0] == 2 and len(a[1]) == 1 and a[1][0].startswith("Bị cấm: Trong hình: cảnh vén áo lộ bụng") and "cắt bỏ đoạn đó" in a[1][0], a)
    kt("«Vẫn dùng» với cảnh bị cấm: phải hỏi, chỉ cho qua đúng video đó", b[0] == 2 and "riêng video này" in b[1][0][2] and b[1][0][-1] == "no" and s.dem() == 1 and tt(0) == "" and tt(1) == "có từ bị cấm" and w.cfg["soi_bo"][-1].endswith("|" + w.rows[0]["ma"]), (b, s.dem(), tt(0), tt(1), w.cfg["soi_bo"]))
    s.btn_lai.invoke(); ve(); kt("«Soi lại» với hình thì giữ lại như cũ", s.dem() == 2, s.dem()); w.cfg["soi_bo"] = ["hinh|cảnh vén áo lộ bụng"]; w.refresh_table(); kt("dự án cũ từng cho qua hình cho cả bảng thì nay hỏi lại", s.dem() == 2, s.dem()); w.cfg["soi_bo"] = []
    for i in (0, 1): del w.rows[i]["hinh"]
    # bảng dài
    w.rows = [w.new_row(VD[0]) for _ in range(400)]
    for i, r in enumerate(w.rows): r["voice"] = f"Áo mẫu {i} này mặc mát lắm nha, vải mềm, dễ giặt, phối quần nào cũng hợp. " * 3 + ("Trị mụn hay lắm." if i % 100 == 7 else ""); r["segs"]["start"]["title"] = f"Áo mẫu {i} dễ mặc"
    t0 = time.time(); w.refresh_table(False); t1 = time.time() - t0; cho(lambda: not w._flag_job and s.dem() == 4, 25); kt("bảng 400 video: cửa sổ không đứng, soi xong thì đánh dấu đủ", t1 < 1.2 and s.dem() == 4 and tt(7) == "có từ bị cấm", (round(t1, 2), s.dem()))
    t0 = time.time(); w.refresh_table(False); kt("lần sau thì nhanh vì đã soi rồi", time.time() - t0 < .8, round(time.time() - t0, 2))
    w.cfg["soi_bo"] = ["hang|chính hãng"]; w.bo_dong(w.rows); kt("dọn bảng làm lô mới thì soi lại từ đầu", w.cfg["soi_bo"] == [])

if "3" in PHAN:
    w.sv["voice_on"].set(False); w.doi_phan(); ra = lambda: sorted(f for f in os.listdir(D + "/xuat") if f.endswith(".mp4")) if os.path.isdir(D + "/xuat") else []
    nap(0, title="Rẻ nhất chợ"); nap(1, title="Áo chính hãng 79k"); w.refresh_table(); w.sang("run"); ve()
    kt("bước Xuất nói rõ: bao nhiêu video bị giữ, nút chỉ xuất phần còn lại", w.btn_tiep.cget("text") == "▶  Xuất 3 video" and "1 video có từ TikTok cấm" in w.lbl_prog.cget("text") and "1 video có từ TikTok cấm" in s.lbl_x.cget("text") and "1 video có chữ cần xem lại" in s.lbl_x.cget("text"), (w.btn_tiep.cget("text"), w.lbl_prog.cget("text"), s.lbl_x.cget("text")))
    TRA[0] = False; HOI.clear(); w.btn_tiep.invoke(); ve(); kt("chữ cần xem lại thì hỏi; chọn Không: chưa xuất, đưa tới đúng video đó", len(HOI) == 1 and "«chính hãng» (1 video)" in HOI[0][2] and not w.running and not ra() and w.buoc == "content" and w.sel_idx() == [1], (HOI, ra(), w.buoc, w.sel_idx()))
    TRA[0] = True; HOI.clear(); w.sang("run"); ve(); w.btn_tiep.invoke(); cho(lambda: not w.running, 60); ve()
    kt("chọn Có: xuất 3 video, giữ lại đúng video có từ cấm", len(HOI) == 1 and ra() == ["v1.mp4", "v2.mp4", "v3.mp4"] and w.rows[0]["status"] == "" and tt(0) == "có từ bị cấm" and "1 video giữ lại" in w.cau["run"][0] and w.btn_tiep.cget("text") == "Sửa 1 video vướng quy định", (HOI, ra(), tt(0), w.cau["run"], w.btn_tiep.cget("text")))
    log = w.log.get("1.0", "end"); kt("nhật ký ghi rõ video nào bị giữ vì chữ gì", "v0.mp4: giữ lại" in log and "«Rẻ nhất» (tiêu đề đầu video)" in log, log[:300])
    w.chon_dong(w.rows[0]); HOI.clear(); w.btn_thu_1.invoke(); ve(); a = HOI[:], ra(), w.buoc; w.sang("run"); HOI.clear(); w.btn_sel.invoke(); ve()
    kt("«Xuất thử», «Chỉ xuất video đang chọn» cũng không cho xuất, báo lý do", a[0] and a[0][0][0] == "showwarning" and "«Rẻ nhất»" in a[0][0][2] and len(a[1]) == 3 and a[2] == "content" and HOI and not w.running, (a, HOI))
    go(w.t_title, "Áo chỉ 79k"); w.sang("run"); ve(); b = w.btn_tiep.cget("text"); HOI.clear(); w.btn_tiep.invoke(); cho(lambda: not w.running, 60); ve()
    kt("sửa xong thì xuất nốt, không hỏi lại chữ đã đồng ý", b == "▶  Xuất 1 video" and not HOI and len(ra()) == 4 and "cả 4 video" in w.cau["run"][0] and w.btn_tiep.cget("text").startswith("📂"), (b, HOI, ra(), w.cau["run"], w.btn_tiep.cget("text")))
    # đã xuất rồi mới thấy từ bị cấm (dự án của bản cũ)
    w.rows[2]["segs"]["start"]["title"] = "Tốt nhất"; w.cfg["soi_bo"].append("nhat|tốt nhất"); w.refresh_table(); w.run(False, [2]); cho(lambda: not w.running, 60); w.cfg["soi_bo"].remove("nhat|tốt nhất"); w.cau.clear(); w.refresh_table(); ve()
    kt("video đã xuất mà có từ bị cấm: vẫn nhắc trước khi đăng", tt(2) == "đã xuất · có từ bị cấm" and "done" not in w.row_tags(w.rows[2]) and "1 video đã xuất có từ TikTok cấm" in w.lbl_prog.cget("text") and w.btn_tiep.cget("text") == "Sửa 1 video vướng quy định", (tt(2), w.lbl_prog.cget("text"), w.btn_tiep.cget("text"))); w.rows[2]["segs"]["start"]["title"] = "Áo thun mát"
    # hình đáng ngại: hỏi riêng, không gộp chung với chữ
    shutil.rmtree(D + "/xuat"); w.cfg["soi_bo"] = []; [(r.update(status=""), nap(i)) for i, r in enumerate(w.rows)]; nap(0, title="Áo chính hãng 79k"); w.rows[1]["hinh"], w.rows[2]["hinh"], w.rows[3]["hinh"] = ["id tiktok kenhkhac_01"], ["id tiktok kenhkhac_01"], ["cảnh vén áo lộ bụng"]
    w.refresh_table(); w.sang("run"); ve(); HOI.clear(); w.btn_tiep.invoke(); cho(lambda: not w.running, 60); ve(); hoi = [x for x in HOI if x[0] == "hoi"]
    kt("chữ hỏi một câu, hình hỏi một câu riêng có tên từng video, chọn sẵn là No", len(hoi) == 2 and "«chính hãng»" in hoi[0][2] and "kenhkhac" not in hoi[0][2] and "v1.mp4: id tiktok kenhkhac_01" in hoi[1][2] and "v2.mp4" in hoi[1][2] and hoi[1][-1] == "no", hoi)
    kt("video có cảnh vén áo thì không xuất, dù đã bấm Yes cho các video kia", ra() == ["v0.mp4", "v1.mp4", "v2.mp4"] and sum(k.startswith("hinh|") for k in w.cfg["soi_bo"]) == 2, (ra(), w.cfg["soi_bo"])); [r.pop("hinh", None) for r in w.rows]
    # chạy một mạch
    shutil.rmtree(D + "/xuat"); w.cfg["soi_bo"] = []; [r.update(status="") for r in w.rows]; nap(0, title="Trị mụn"); nap(1, title="Hàng chính hãng"); w.refresh_table(); HOI.clear(); w.xuat_mot_mach(w.rows); cho(lambda: not w.running, 60); ve(); log = w.log.get("1.0", "end")
    kt("chạy một mạch: không hỏi, giữ video có từ cấm, ghi chữ nên xem lại vào nhật ký", not HOI and ra() == ["v1.mp4", "v2.mp4", "v3.mp4"] and "Nên xem lại trước khi đăng: «chính hãng» (1 video)" in log, (HOI, ra(), log[-300:]))
    for i in range(4): nap(i, title="Vô địch thiên hạ")
    w.refresh_table(); HOI.clear(); w.xuat_mot_mach(w.rows); ve(); kt("chạy một mạch mà video nào cũng có từ cấm: không xuất gì, nói rõ ở thanh dưới", not HOI and not w.running and "Cả 4 video có từ TikTok cấm" in w.lbl_prog.cget("text") and w.btn_tiep.cget("text") == "Sửa 4 video vướng quy định", (HOI, w.lbl_prog.cget("text"), w.btn_tiep.cget("text")))
if set("23") & set(PHAN):
    kt("không có lỗi giao diện", not loi, loi); w.stop_flag = True; w.destroy()
shutil.rmtree(D, ignore_errors=True); print(f"\nTỔNG: {dat} đạt, {hong} hỏng"); sys.exit(bool(hong))
