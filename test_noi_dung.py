"""Thử nội dung hợp từng lúc, câu hook úp mở hay liệt kê bị bắt, cụm lành không báo oan, bài phải viết lại thì khỏi đọc thử. python test_noi_dung.py"""
import os, sys
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool")); sys.stdout.reconfigure(encoding="utf-8")
import cau_hook as H, chinh_sach as CS, dip as DIP, engine as E, tu_dong as TD, viet_ai as AI, voice as V
dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + ("" if dung else f"  ({them})"))


# ---- dịp theo ngày
co = {(2026, 12, 27): "chuẩn bị Tết", (2027, 1, 30): "sát Tết", (2027, 2, 6): "đầu năm mới", (2027, 2, 20): "đầu năm mới", (2027, 3, 5): "ngày 8/3", (2027, 3, 20): "", (2027, 6, 10): "mùa hè",
      (2027, 8, 10): "mùa tựu trường", (2027, 9, 10): "Trung thu", (2027, 10, 15): "ngày 20/10", (2027, 11, 5): "cuối thu", (2027, 12, 10): "Giáng sinh và tiệc cuối năm"}
sai = {k: (DIP.dip(date(*k))[0], v) for k, v in co.items() if DIP.dip(date(*k))[0] != v}; kt("đúng dịp ở 12 ngày mẫu", not sai, sai)
ngay = [date(2026, 1, 1) + timedelta(i) for i in range(365 * 10)]
kt("10 năm liền ngày nào cũng ra câu dặn, không lỗi", all(DIP.dan(True, n) and DIP.dan(False, n) for n in ngay))
xa = [n for n in ngay if "Tết" in DIP.dip(n)[0] and not any(-1 <= (date(y, *t) - n).days <= 45 for y, t in DIP.TET.items())]; kt("qua Tết rồi thì không còn dặn chuẩn bị Tết", not xa, xa[:3])
kt("nửa lô còn lại luôn dặn viết dùng quanh năm, kể cả sát Tết", "quanh năm" in DIP.dan(False, date(2027, 1, 30)) and "sát Tết" not in DIP.dan(False, date(2027, 1, 30)))
kt("lúc không có dịp thì cả lô viết dùng quanh năm", DIP.dan(True, date(2027, 3, 20)) == DIP.dan(False))
for lech in range(4):
    kt(f"trong lô 10 video, đúng một nửa theo dịp (lệch {lech})", sum((i + lech // 2) % 2 == 0 for i in range(10)) == 5)

# ---- câu hook
for c in ("Áo này giấu một thứ hay lắm.", "Có một điều ít ai để ý.", "Dừng lại chút nha."):
    kt("bắt câu úp mở: " + c, H.kho(c), H.kho(c))
for c in ("Đang nấu cơm mà shipper gọi cửa?", "89k mà được cả áo lẫn quần?", "Đi tiệc bạn chọn đen hay nâu?", "Nhìn là chân váy, bên trong có sẵn quần."):
    kt("câu hook tốt không bị bắt: " + c, not H.kho(c), H.kho(c))
for c in ("Khi sắp ra đường mà chưa biết phối gì.", "Khi váy đi làm đã xong mà thiếu áo khoác.", "Soi gần mặt len này nè.", "Lại gần xem hàng cúc gỗ trên nền len.", "Soi sát đường may túi sau nè."):
    kt("bắt câu cụt, chỉ bảo nhìn: " + c, H.kho(c), H.kho(c))
for c in ("Khi nào bạn cần áo khoác nhẹ?", "Khi trời trở lạnh, bạn khoác gì?", "Lại gần mới thấy hoa ẩn trong nền gấm."):
    kt("câu trọn nghĩa thì cho qua: " + c, not H.kho(c), H.kho(c))
kt("bắt câu chép nguyên ví dụ trong lời dặn", H.kho("Đang mặc đồ ngủ mà có người gọi cửa? Khoác áo choàng vào là xong."))
kt("AI tả lật váy thì phải viết lại, người bán tự gõ thì thôi", CS.soi("Lật chân váy này ra là thấy quần.", "", True) and not CS.soi("Lật chân váy treo trên móc."))
kt("bịa số đã bán, bịa khách khen: AI không được viết", all(any(x.ma in CS.NANG_AI or x.muc == CS.CAM for x in CS.soi(c, "", True)) for c in ("Đầm này bán được hơn năm mươi ngàn cái rồi", "Hôm qua chị Lan ở Cần Thơ nhắn khen", "Em mặc cái quần này suốt ba năm nay")))
vd = [x.split("«")[1].split("»")[0] for x in AI.KIEU_HOOK]; giu = set(H.vi_du); H.vi_du.clear(); loi = [(v, H.kho(v), [x.cum for x in CS.soi(v, "", True)]) for v in vd if H.kho(v) or CS.soi(v, "", True)]; H.vi_du |= giu
kt("ví dụ dạy AI không cái nào phạm chính luật của app", not loi, loi)

# ---- cụm lành và chỗ phạm đứng cạnh nhau
kt("«làm bộ gấu này» là hàng, không phải giấy tờ giả", not CS.soi("Viền ren nhỏ làm bộ gấu này xinh hẳn.", "", True))
kt("cụm lành không che lỗi thật ngay bên cạnh", any(x.muc == CS.CAM for x in CS.soi("Viền ren làm bộ đồ này xinh. Rẻ nhất thị trường.")))
kt("tem tự làm vẫn bị cấm", any(x.muc == CS.CAM for x in CS.soi("Tem tự làm thôi, dán vô như hàng hiệu")))

# ---- đọc thử giọng: chỉ đọc bài có cơ hội đạt
dem, giay = [], [9.0]; V.synth = lambda t, c, s=None: (dem.append(t), ("x", giay[0]))[1]; V.measured = lambda *a: None
cfg = dict(E.DEFAULT_CFG, voice_on=True, voice_engine="adam"); f, b = TD.soat(cfg, {}, 10, 10.5, lambda: False, lambda c: None), "Đồ ngủ hai món mặc ở nhà thoải mái, thun co giãn. "
kt("bài vừa độ dài: đọc thử thật rồi mới nhận", f({"voice": b * 3}) == [] and len(dem) == 1, dem)
giay[0] = 12.0; r = f({"voice": b * 3}); kt("đọc ra quá dài thì vẫn bắt sửa", r and "quá dài" in r[0] and len(dem) == 2, r); giay[0] = 9.0; dem.clear()
r = f({"voice": b * 9}); kt("dài hơn hẳn: bắt sửa ngay, không đọc", r and "quá dài" in r[0] and not dem, (r, dem))
r = f({"voice": b[:20]}); kt("ngắn hơn hẳn: bắt sửa ngay, không đọc", r and "quá ngắn" in r[0] and not dem, (r, dem))
kt("bài đã hỏng chỗ khác: bản nhanh không đọc mà vẫn soi độ dài", f.nhanh({"voice": b * 3}) == [] and f.nhanh({"voice": b * 9}) and not dem, dem)
d8 = DIP.dan(True, date(2027, 10, 15)); kt("gọi tên dịp 20/10 đúng lúc thì không phải số bịa", "20/10" in d8 and AI.bia("Quà 20/10 cho mẹ", "Giá 99k") and not AI.bia(AI.bo_ngay_dip("Quà 20/10 cho mẹ", d8), "Giá 99k"), d8)
kt("dịp khác hoặc số khác thì vẫn bắt", AI.bia(AI.bo_ngay_dip("Quà 8/3 cho mẹ, 59k", d8), "Giá 99k"))
import re
mau = re.findall(r"^\S.*?: «(.+)»$", AI.HE_THONG[AI.HE_THONG.index("Bài mẫu"):AI.HE_THONG.index("Điều phải giữ")], re.M)
xau = [(m[:30], H.xau(m), H.kho(m), [x.cum for x in CS.soi(m, "", True)]) for m in mau if H.xau(m) or H.kho(m) or CS.soi(m, "", True)]; kt("bài mẫu dạy AI phải tự qua được bộ kiểm của app", len(mau) >= 5 and not xau, xau)
kt("«thứ hai» là ngày trong tuần thì không phải liệt kê, «thứ hai là» thì bắt", not H.kho("Váy này mặc hoài. Thứ hai đi với quần tây.") and H.kho("Váy này có lót. Thứ hai là vải mềm."))
kt("«vải bắt sáng ngay trong phòng» không phải hứa trắng da, «da sáng ngay» thì chặn", not CS.soi("Gấm hoa chìm bắt sáng ngay trong phòng.", "", True) and CS.soi("Da sáng ngay lần đầu.", "", True))
kt("«gọn gàng cho 42-55kg» là size, «gọn đi 5kg», «giảm 3-5kg» là hứa giảm cân", not CS.soi("Mặc gọn gàng cho 42-55kg", "", True) and all(CS.soi(c, "", True) for c in ("nhìn gọn đi 5kg", "giảm 3-5kg", "gọn hẳn 3kg", "che bớt 3-5kg")))
kt("phản ứng tự dựng và tỉ lệ tự đặt thì bắt, câu thường thì không", all(CS.soi(c, "", True) for c in ("Chụp ảnh chung xong, ông bà hỏi mua ở đâu.", "Mười bàn tiệc chắc phải hết tám bàn là đầm xoè.", "Cả phòng xin link hoài.")) and not any(CS.soi(c, "", True) for c in ("Bạn hỏi mua ở đâu thì xem giỏ hàng nha.", "Bộ này có mười màu, tám màu còn hàng.", "Bốn ngày đi làm hai ngày mặc áo này.", "Mặc đi thăm ông bà, mua ở giỏ hàng nha.")))
print(f"\nTỔNG: {dat} đạt, {hong} hỏng"); sys.exit(bool(hong))
