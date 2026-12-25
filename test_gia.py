"""Thử phần đọc giá: nhãn giá hiện suốt video phải đúng giá bán người dùng đưa, số nào không phải giá bán thì không được lên nhãn.
python test_gia.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool")); sys.stdout.reconfigure(encoding="utf-8")
import tu_dong as TD, viet_ai as AI
dem = [0, 0]


def kt(ten, dung, them=""):
    dem[0 if dung else 1] += 1
    if not dung: print(f"HỎNG  {ten}  ({them})", flush=True)


GIA = [  # (người dùng gõ, nhãn giá phải hiện)
    ("Giá 79k", "Giá 79k"), ("giá: 79k", "Giá 79k"), ("Bao Lì Xi 3D Tết 2027, Giá 79k", "Giá 79k"), ("Túi xách 199.000đ", "Giá 199k"), ("Áo thun 149,000 đồng", "Giá 149k"), ("Chỉ 99K", "Giá 99k"), ("giá chỉ 1.290.000đ", "Giá 1.290.000đ"),
    ("giá 1tr2", "Giá 1.200.000đ"), ("giá 1 triệu 2", "Giá 1.200.000đ"), ("giá 2tr", "Giá 2.000.000đ"), ("Giá 79", ""), ("sale còn 199k, giá gốc 350k", "Giá 199k"), ("giá gốc 350k còn 199k", "Giá 199k"), ("350k giảm còn 199k", "Giá 199k"),
    ("giảm 20k", ""), ("giảm 20% còn 99k", "Giá 99k"), ("voucher 50k", ""), ("Giá 299k, voucher 30k", "Giá 299k"), ("tặng quà trị giá 100k", ""), ("Giá 159k tặng kèm móc khoá trị giá 30k", "Giá 159k"), ("freeship đơn từ 99k", ""), ("Giá 45k, freeship đơn từ 0đ", "Giá 45k"),
    ("mua từ 200k được freeship", ""), ("phí ship 15k", ""), ("ship 20k", ""), ("đặt cọc 50k", ""), ("hoàn 10k", ""), ("1000 xu", ""), ("giá 250k size M, 270k size L", "Giá từ 250k"), ("Combo 2 cái giá 150k, 1 cái giá 85k", "Giá từ 85k"),
    ("giá bảy mươi chín nghìn", "Giá 79k"), ("chỉ một trăm chín mươi chín ka", "Giá 199k"), ("giá hai trăm rưỡi", ""), ("giá thị trường 500k, shop bán 320k", "Giá 320k"), ("thay vì 300k chỉ còn 180k", "Giá 180k"), ("rẻ hơn 50k so với ngoài tiệm", ""), ("tiết kiệm 100k", ""),
    ("Quay 4k siêu nét", ""), ("giá 890k quay 4k", "Giá 890k"), ("các bạn 2k7", ""), ("pin 5000mah", ""), ("nặng 500g, giá 65k", "Giá 65k"), ("hơn 10k lượt bán", ""), ("đã bán 5000 chiếc", ""), ("giá từ 99k tới 250k", "Giá từ 99k"), ("dưới 100k", ""),
    ("giá sale 129k", "Giá 129k"), ("Giá chỉ còn 55k thôi", "Giá 55k"), ("bán 35k 1 cái", "Giá 35k"), ("mã giảm 15k", ""), ("nhập mã TET20 giảm 20k, giá 120k", "Giá 120k"), ("mã sp 12000", ""), ("Bộ đồ ngủ lụa 225k freeship", "Giá 225k"), ("", ""), ("không có giá", ""),
    ("sđt 0901234567", ""), ("bảo hành 12 tháng", ""), ("giá 79k/cái", "Giá 79k"), ("giá 79k 1 hộp 10 cái", "Giá 79k"), ("giá 79 nghìn", "Giá 79k"), ("79k", "Giá 79k"), ("Giá: 1.250.000 VNĐ", "Giá 1.250.000đ"),
    ("giá 1 triệu rưỡi", "Giá 1.500.000đ"), ("giá 1tr rưỡi", "Giá 1.500.000đ"), ("giá một triệu rưỡi", "Giá 1.500.000đ"), ("giá hai triệu rưỡi thôi", "Giá 2.500.000đ"), ("giá hai trăm rưỡi ka", "Giá 250k"), ("chỉ trăm rưỡi nghìn", "Giá 150k"), ("giá một triệu hai trăm nghìn", "Giá 1.200.000đ"),
    ("giá 1tr5", "Giá 1.500.000đ"), ("giá 1.5 triệu", "Giá 1.500.000đ"), ("đẹp gấp rưỡi, giá 99k", "Giá 99k")]
for chu, muon in GIA:
    ra = TD.nhan_gia(AI.gia(chu)); kt(f"«{chu}»", ra == muon, f"ra «{ra}», phải là «{muon}»")
DOC = {"bảy mươi chín": 79, "hai trăm lẻ năm": 205, "trăm tư": 140, "hai chín chín": 299, "một trăm chín mươi chín": 199, "mười lăm": 15, "hai mươi mốt": 21, "ba trăm": 300, "bốn trăm rưỡi": 450, "chín chín": 99, "một trăm linh chín": 109, "sáu mươi": 60, "năm trăm năm mươi": 550}
for chu, so in DOC.items(): kt(f"đọc «{chu}»", AI._doc_so(chu) == so, f"ra {AI._doc_so(chu)}, phải là {so}")
kt("giá nói bằng chữ khớp giá ghi bằng số", AI.co_gia("chỉ bảy mươi chín ka thôi", AI.gia("Giá 79k")) and AI.co_gia("còn 79.000đ", AI.gia("Giá 79k")) and not AI.co_gia("chỉ 97k", AI.gia("Giá 79k")))
kt("«một triệu rưỡi» khớp giá ghi 1tr5", not AI.bia("Chỉ một triệu rưỡi thôi", "Giá 1tr5") and AI.co_gia("một triệu rưỡi", AI.gia("giá 1.500.000đ")))
kt("số không có trong thông tin người dùng đưa thì bắt được", AI.bia("Chỉ 59k, bảo hành 24 tháng", "Giá 79k") and not AI.bia("Chỉ 79k thôi", "Giá 79k") and not AI.bia("Chỉ bảy mươi chín nghìn", "Giá 79.000đ"), AI.bia("Chỉ 59k, bảo hành 24 tháng", "Giá 79k"))
# ---- chữ gợi ý cho thẻ giữa, cuối, suốt video, lấy từ chính chữ của dòng
import chinh_sach as CS, engine as E
def dong(voice="", tieu_de="", mo_ta="", **san):
    r = {"voice": voice, "segs": {s: dict.fromkeys(("popup", "title", "desc", "date", "source"), "") for s in E.SEGS}}
    r["segs"]["start"].update(title=tieu_de, desc=mo_ta); [r["segs"][s].update(title=t) for s, t in san.items()]; return r
LI_XI = "Bao lì xì mở ra có cả mâm bánh chưng? Kéo nhẹ một cái là đầu lân nhô ra, bên trong còn ngăn đựng tiền rất xinh. Giá 79k thôi, bấm giỏ hàng xem mẫu nha."
for ten, r, muon in (("lấy ý ngắn trong mô tả", dong("", "Áo thun 99k", "Vải mềm, mặc mát cả ngày, dễ phối đồ"), "Mặc mát cả ngày"),
                     ("bỏ vế mở đầu bằng «Không còn là…», mô tả không có ý gọn thì lấy trong lời đọc", dong(LI_XI, "Bao lì xì 3D 79k", "Không còn là phong bao đơn điệu, mẫu lì xì đỏ lấp lánh này gây thích thú với các chi tiết lật mở mùng Tết"), "Kéo nhẹ một cái là đầu lân nhô ra"),
                     ("không lấy câu hook, câu chào, câu nói chuyện", dong("Áo này mặc đi làm được không? Chào cả nhà. Shop mình có ship nha. Vải thun co giãn bốn chiều.", "Áo thun"), "Vải thun co giãn bốn chiều"),
                     ("không có ý nào gọn thì để trống", dong("Mua ngay đi nha. Giá 79k thôi.", "Áo thun 79k", "Giá chỉ 79k"), None)):
    ra = TD.goi_y(r, ["mid"]).get("mid", {}).get("title"); kt(f"thẻ giữa: {ten}", ra == muon, f"ra «{ra}», phải là «{muon}»")
g = TD.goi_y(dong(LI_XI, "Bao lì xì 3D 79k"), list(E.SEGS[1:])); kt("nhãn suốt video lấy đúng giá, thẻ cuối nhắc lại tiêu đề ngắn rồi mời bấm giỏ hàng", g["all"]["title"] == "Giá 79k" and g["end"] == {"title": "Bao lì xì 3D 79k", "desc": "Bấm giỏ hàng để xem thêm"}, str(g))
g = TD.goi_y(dong(LI_XI, "Bao lì xì 3D Tết 2027 thiết kế mở ra bất ngờ chỉ với 79k"), list(E.SEGS[1:])); kt("tiêu đề dài thì thẻ cuối chỉ mời bấm giỏ hàng", g["end"] == {"title": "Bấm giỏ hàng để xem"}, str(g))
g = TD.goi_y(dong(LI_XI, "Bao lì xì 3D 79k", mid="Tự gõ", all="Giá tự gõ"), list(E.SEGS[1:])); kt("phần đã có chữ thì không đụng tới", set(g) == {"end"}, str(g))
kt("chữ gợi ý không vướng quy định TikTok", not any(CS.soi(t) for r in (dong(LI_XI, "Bao lì xì 3D 79k"), dong(LI_XI, "x" * 60)) for q in TD.goi_y(r, list(E.SEGS[1:])).values() for t in q.values()))
print(f"TỔNG: {dem[0]} đạt, {dem[1]} hỏng"); sys.exit(bool(dem[1]))
