"""Thử app như người dùng bấm: thêm video, bốc chữ, sửa 1 video, xuất, trộn, lưu và mở lại. Dữ liệu để ở thư mục tạm."""
import glob, os, shutil, subprocess, sys, tempfile, time; import faulthandler; faulthandler.dump_traceback_later(100, exit=True)      # kẹt quá 100 giây thì in ra đang đứng ở đâu
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool"))
import app as A, engine as E, mixer as M
E.DEFAULT_CFG.update(seg_mid_on=False, seg_end_on=False, seg_all_on=False, hook_on=False, popup_pos="Sát đáy"); E.bo_san = lambda *a: []             # thử các phần có từ trước: tắt món mới của bản 1.9, món mới có bộ thử riêng
from PIL import Image, ImageDraw
D = tempfile.mkdtemp(prefix="thu_gd_"); A.STATE = os.path.join(D, "project.json"); A.DEFAULT_OUT = os.path.join(D, "xuat"); dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


for i, (c, s, x) in enumerate((("testsrc2", "360x640", ""), ("smptebars", "360x640", ""), ("testsrc", "641x361", ""), ("mandelbrot", "360x640", "")), 1):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"{c}=s={s}:r=25", "-f", "lavfi", "-i", "sine=f=330", "-t", "6", "-pix_fmt", "yuv444p" if i == 3 else "yuv420p",
                    *(["-an"] if i == 2 else []), "-c:v", "libx264", f"{D}/v{i}.mp4"], check=True)
for n, mau in (("p1", (200, 30, 40, 230)), ("p2", (20, 110, 80, 230))):
    im = Image.new("RGBA", (1080, 800), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle([60, 100, 1020, 760], 40, fill=mau); im.save(f"{D}/{n}.png")
Image.new("RGBA", (600, 300), (250, 200, 0, 255)).save(f"{D}/logo.png")
hop, loi = [], []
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
kt("lúc trống có lời nhắc, mở ở bước 1, đủ 5 bước đúng thứ tự", w.lbl_empty.winfo_manager() == "place" and list(w.tabs) == ["video", "content", "popup", "set", "run"] and w.buoc == "video")
A.filedialog.askopenfilenames = lambda *a, **k: sorted(glob.glob(D + "/v*.mp4"))[:3]; w.add_files()
A.filedialog.askopenfilenames = lambda *a, **k: sorted(glob.glob(D + "/p*.png")); w.add_popup()
kt("thêm 3 video, 2 popup", len(w.rows) == 3 and len(w.pops) == 2 and not w.lbl_empty.winfo_manager())
w.list_texts["title"].insert("1.0", "Tiêu đề một\nTiêu đề hai\nTiêu đề ba"); w.list_texts["desc"].insert("1.0", "Mô tả chung"); w.assign(False); w.update()
kt("bốc chữ và popup cho cả 3", len({r["segs"]["start"]["title"] for r in w.rows}) == 3 and all(r["segs"]["start"]["popup"] for r in w.rows))
def nut_phan():
    """Ở từng bước đang thấy những nút Đầu / Giữa / Cuối nào."""
    ra = {}
    for k in w.tabs: w.sang(k); cho(w, lambda: False, .25); ra[k] = "".join(s[0] for _, f, nut in w.phan for s, b in nut.items() if b.winfo_viewable())
    return ra
w.sv["td_cach"].set("tay"); w.update(); hien = nut_phan(); kt("chỉ chèn popup ở một phần thì không hiện nút Đầu/Giữa/Cuối cho rối", not any(hien.values()), str(hien))
w.tree.selection_set("1"); w.update(); w.open_row(); w.update()
w.t_title.delete("1.0", "end"); w.t_title.insert("1.0", "Chữ sửa tay"); w.update()
kt("sửa chữ riêng 1 video ngay ở bước Kịch bản, video khác không đổi", w.buoc == "content" and w.fr_dong.winfo_ismapped() and w.rows[1]["segs"]["start"]["title"] == "Chữ sửa tay" and w.rows[0]["segs"]["start"]["title"] != "Chữ sửa tay")
w.tree.selection_set("2"); w.update(); kt("bấm video khác thì khung kịch bản đổi theo", "v3" in w.lbl_row.cget("text") and w.t_title.get("1.0", "end").strip() == w.rows[2]["segs"]["start"]["title"])
cho(w, lambda: "v3" in str(w.tree.item("2")) and w.photo and not w._pending and not w.preview_job, 8)
kt("xem trước hiện khung hình thật", (D + "/v3.mp4").replace("\\", "/") in {k[0].replace("\\", "/") for k, v in w.frames.items() if v is not None} and w.lbl_pv.cget("text") == "Xem trước")
w.sv["logo_file"].set(D + "/logo.png"); w.sv["seg_end_on"].set(True); w.doi_phan(); hien = nut_phan(); kt("chèn ở hai phần thì bước Kịch bản và Popup có nút chọn phần, đúng hai phần đó", hien == {"video": "", "content": "sese", "popup": "se", "set": "", "run": ""}, str(hien)); w.sang("content"); w.cur_seg.set("end"); w.on_seg_change()
A.filedialog.askopenfilenames = lambda *a, **k: [D + "/p1.png"]; w.add_popup(); w.assign(False); w.sv["gpu"].set(False)
w.sv["voice_on"].set(True); w.tree.selection_set("1"); w.update(); w.t_voice.insert("1.0", "Chỉ còn 99k thôi."); w.update()
w.nb.select(w.tabs["run"]); w.update(); kt("dòng nhắc trước khi xuất đúng", all(x in w.lbl_sum.cget("text") for x in ("3 video", "đầu, cuối", "có logo", "có giọng đọc")), w.lbl_sum.cget("text"))
t = time.time(); w.run(False); kt("xuất xong", cho(w, lambda: not w.running, 90), f"{time.time() - t:.1f}s"); st = [r["status"] for r in w.rows]; kt("cả 3 video đều OK", all(s.startswith("OK") for s in st), " | ".join(st)[:300])
f = sorted(glob.glob(D + "/xuat/*.mp4")); kt("video ra đúng độ dài, cỡ chẵn, không sót file tạm", len(f) == 3 and all(abs(E.probe(x)[2] - 6) < .15 for x in f) and E.probe(f[2])[:2] == (640, 360) and len(os.listdir(D + "/xuat")) <= 4, str(os.listdir(D + "/xuat")))
a, b, g = (E.frame_at(f[0], t).convert("RGB") for t in (1.5, 3.0, 5.0)); px = lambda im: im.getpixel((180, 600)); kt("popup hiện ở đầu và cuối, giữa thì không", px(a) != px(b) and max(px(a)[0], px(a)[1]) > 60, f"{px(a)} {px(b)} {px(g)}"); to = subprocess.run(["ffmpeg", "-hide_banner", "-i", f[1], "-af", "volumedetect", "-f", "null", "-"], capture_output=True).stderr.decode("utf-8", "ignore")
kt("video không tiếng vẫn được lồng giọng đọc", "max_volume" in to and float(to.split("max_volume:")[1].split("dB")[0]) > -20, to.split("max_volume:")[-1][:9]); kt("logo hiện suốt", all(im.getpixel((330, 25))[0] > 200 and im.getpixel((330, 25))[2] < 90 for im in (a, b, g)))
kt("dòng xong có màu, nhật ký có ghi", "done" in w.tree.item("0")["tags"] and "XONG" in w.log.get("1.0", "end"))
w.run(False); cho(w, lambda: not w.running, 30); kt("chạy lại thì bỏ qua video đã xuất", all(r["status"].startswith("bỏ qua") for r in w.rows))
w.tree.selection_set(()); w.open_mix(); [w.sv[k].set(v) for k, v in ()]; w.cfg.update(mix_from="table", mix_count=2, mix_len=6.0, mix_min=1.0, mix_max=2.0, mix_out=D + "/tron", mix_audio=True); w.run_mix()
kt("trộn xong", cho(w, lambda: not w.running, 60), w.lbl_mix.cget("text")[:120]); kt("2 video trộn vào bảng, được chọn sẵn, đúng 6 giây", len(w.rows) == 5 and w.sel_idx() == [3, 4] and all(abs(E.probe(w.rows[i]["video"])[2] - 6) < .1 for i in (3, 4)))
open(D + "/tron/hong.mp4", "wb").write(b"0" * 500); w.rows.append(w.new_row(D + "/tron/hong.mp4")); w.refresh_table(); w.run(False, [5]); cho(w, lambda: not w.running, 30); kt("file hỏng báo lỗi, bật nút chạy lại", w.rows[5]["status"].startswith("LỖI") and "err" in w.tree.item("5")["tags"] and w.failed_idx() == [5])
w.sv["voice_rate"].set("25"); w._save_state(); w.destroy(); w = cua_so(); w.update()
kt("mở lại còn nguyên dữ liệu", len(w.rows) == 6 and w.rows[1]["voice"] == "Chỉ còn 99k thôi." and w.cfg["voice_rate"] == 25 and w.cfg["logo_file"].endswith("logo.png")); w.destroy()
kt("không có lỗi giao diện, không hộp thoại lạ", not loi and not hop, str((loi, hop))[:300])
shutil.rmtree(D, ignore_errors=True); print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
