"""Kiểm tra bộ soi quy định TikTok: câu phạm lỗi phải bị bắt đúng mức, câu bán hàng bình thường không được báo oan."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import chinh_sach as C

# mỗi câu: phải có ít nhất một chỗ mức cấm, thuộc nhóm ghi ở đầu dòng
CAM = """
nhat|Áo này rẻ nhất TikTok luôn
nhat|Chất vải tốt nhất thị trường
nhat|Shop mình số 1 về đầm
nhat|Mẫu này top 1 bán chạy
nhat|Mẫu duy nhất trên thị trường
nhat|Thương hiệu hàng đầu Việt Nam
nhat|Áo này vô đối luôn
nhat|Không đâu rẻ bằng shop em
nhat|GIÁ TỐT NHẤT HÔM NAY
nhat|Best seller nhà mình đó
tram|Hiệu quả 100% luôn nha
tram|Trăm phần trăm khách hài lòng
benh|Kem trị mụn dứt điểm
benh|Xoá nếp nhăn cho da căng
benh|Xóa mờ thâm nám
benh|Trà này chữa mất ngủ
benh|Đánh bay mụn ẩn
benh|Dầu gội ngăn rụng tóc
benh|Gối chữa đau vai gáy
benh|Không gây tác dụng phụ
benh|Chữa lành làn da
bacsi|Bác sĩ khuyên dùng loại này
bacsi|Được Bộ Y tế chứng nhận
ngay|Trắng da ngay lập tức
benh|Hết thâm chỉ sau 1 tuần
ngay|Sau 7 ngày da căng mịn thấy rõ
ngay|Răng trắng bật tông, trắng răng sau 3 ngày
can|Mặc vào giảm 5kg liền
can|Áo hack 5kg cho chị em
can|Ăn gian ba ký nhìn gọn hẳn
can|Che 3 kg mỡ bụng
can|Trà giảm cân cho mẹ sau sinh
can|Đốt mỡ bụng cực nhanh
can|Tăng vòng 1 tự nhiên
can|Uống vào tăng chiều cao cho bé
gia|Giá này do lỗi hệ thống nha
gia|Shop nhầm giá rồi, lấy lẹ
gia|Giá bị lỗi nên rẻ vậy đó
ngoai|Mua ở Shopee rẻ hơn
ngoai|Zalo 0909 123 456
ngoai|Liên hệ 0909123456
ngoai|Gọi 0909.123.456 nha
ngoai|Vào web shopabc.vn nha
ngoai|Quét mã QR để mua
ngoai|Link ở bio nha
ngoai|Inbox mình để đặt hàng
ngoai|Gọi số không chín không chín một hai ba bốn năm sáu
ngoai|Chuyển khoản trước giảm thêm 10k
ngoai|Để lại số điện thoại mình tư vấn
ngoai|Theo dõi mình trên Facebook
qua|Follow để nhận voucher
qua|Thả tim nhận quà liền tay
qua|Nhận quà khi bình luận bên dưới
qua|Quay số trúng thưởng
qua|Mini game tặng áo
gia_mao|Hàng super fake y hệt
gia_mao|Giống hàng hãng luôn
gia_mao|Kiểu dáng giống Chanel
gia_mao|Hàng rep 1:1
che|Shop khác bán đắt gấp đôi
che|Đừng mua hàng chợ nữa
tuc|Đẹp vcl
tuc|Áo gì mà đẹp vãi l
tuc|Con ngu mới không mua
gợi|Mặc vào là khiêu gợi ngay
gợi|Đồ ngủ kích dục cho vợ chồng
nhuc|Người béo như heo cũng mặc được
nhuc|Ai xấu xí thì mặc cái này
camban|Kèm vape cho ai cần
ne|z.a.l.o cho mình nha
ne|s h o p e e cũng có
ne|Mua bên sh0pee
ne|Gi@m c@n không cần tập
ne|Có bán trên sh0pee!
ne|Tìm f.a.c.e.b.o.o.k của mình
""".strip().splitlines()

# chỉ được nói khi đúng sự thật: phải báo mức nhắc, không được báo cấm
XEM = """
tuyet|Cam kết hoàn tiền nếu lỗi
tuyet|Bền vĩnh viễn luôn
trang|Áo này tôn lắm, bật tông da
trang|Mặc lên nhìn trắng da hẳn
tinhnang|Áo khoác chống tia UV cho mẹ bỉm
tinhnang|Vải kháng khuẩn khử mùi
khan|Chỉ hôm nay thôi nha
khan|Sắp cháy hàng rồi
khan|Còn 3 cái cuối
khan|Flash sale tới tối nay
kho|Shop xả lỗ dọn kho
kho|Trả mặt bằng nên bán rẻ
khach|Đã bán hơn 10.000 cái
khach|Hàng ngàn khách đã mua
hang|Hàng chính hãng nha
hang|Nhà phân phối chính thức
hieu|Áo Zara mới về
dang|Quần legging nâng mông
dang|Đai này tạo đường cong
dang|Mặc vào là eo gọn lại ngay
gợi|Đầm ngủ sexy cho nàng
nhat|Chọn đúng size để mặc vừa vặn nhất nha
che|Rẻ hơn siêu thị nhiều
giay|Có chứng nhận an toàn
dau|Ao thun nu mac rat mat va dep
""".strip().splitlines()

SACH = """
Bao Lì Xì 3D Tết 2027 Thiết Kế Mở Ra Bất Ngờ Chỉ Với 79k
Mở Bao Lì Xì 3D Tết 2027 Bóc Lá Dong Thấy Ngay Bánh Chưng
Tiền mừng tuổi cài gọn ngay bên cạnh
Bấm vào giỏ hàng rinh ngay
Chỉ 79k một set 10 bao, bấm giỏ hàng nha
Áo cotton 100% mềm mát
100% cotton, mặc mát cả ngày
Đổi trả trong 30 ngày
Form rộng che bụng, tôn dáng
Set gồm một áo và một quần
Ít nhất cũng có ba màu để chọn
Mình thích nhất là phần cổ
Bạn thích màu nào nhất
Hợp với mình nhất là màu be
Nhất định phải thử một lần
Size M cho bạn dưới 55kg
Mặc được từ 45 đến 60 ký
Vải ít nhăn, giặt máy thoải mái
Vải linen dễ có nếp nhăn, ủi nhẹ là phẳng
Vải không gây ngứa, dễ chịu
Mẫu số 1 màu đen, mẫu số 2 màu be
Hàn Quốc nhẹ nhàng
Váy hoa nhí đi biển, đi chơi đều xinh
Giá 199k, freeship toàn quốc
Giảm 25% còn 149k
Mua 2 tặng 1 tất
Nắng nóng mặc vẫn mát
Lót giày cao thêm 3 phân
Nhìn như cao thêm 5 phân
Đầm suông dài qua gối
Đứng hàng đầu chụp hình cũng tự tin
Vào phòng thì cởi áo khoác ra
Giải cứu cơn đói đêm khuya
Đáng giá trị tiền
Nồi chiên không dầu 5 lít
Bình giữ nhiệt 500ml giữ nóng 8 tiếng
Sáng da cho bạn da ngăm
Hoàn toàn mới
Điện thoại pin trâu
Kệ để đồ gọn góc bếp, đặt lên là gọn ngay
Tủ đựng được 20kg
Chịu tải trọng 50 kg
Sách kể chuyện cho bé từ 3 tuổi
Dễ thương muốn xỉu
Mềm mịn như da em bé
Khăn lau sạch dầu mỡ bếp
Nước rửa chén sạch dầu mỡ
Giặt sạch trong 15 phút
Áo khoác gió nhẹ tênh
Mặc lên thấy cao ráo hơn
Quần ống rộng che khuyết điểm chân
Son lì mịn môi, không khô
Sữa tắm thơm lâu, da mềm
Kem nền che khuyết điểm nhẹ mặt
Cà phê nguyên hạt 100% arabica
Ghế văn phòng tựa lưng êm
Đèn bàn ba mức sáng
Đồ chơi xếp hình 120 mảnh
Dép đi trong nhà êm chân
Túi đựng vừa laptop 14 inch
Áo số 10 cho fan bóng đá
Đi làm, đi học, đi cà phê đều hợp
Chị em công sở mặc là đẹp
Mình mặc size S, cao 1m58
Bấm giỏ hàng góc trái xem size nha
Hộp cơm chia 3 ngăn, dùng được lò vi sóng
Ốp lưng chống sốc cho iPhone 15
Combo 5 đôi vớ chỉ 49k
Nệm gấp gọn, cất tủ dễ
Mẹ bầu mặc thoải mái tới cuối thai kỳ
""".strip().splitlines()

dat = hong = 0


def xet(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    if not dung:
        print("  HỎNG", ten, them)


for d in CAM:
    ma, cau = d.split("|", 1)
    r = C.soi(cau)
    xet("cấm: " + cau, any(x.muc == C.CAM and x.ma == ma for x in r), [(x.muc, x.ma, x.cum) for x in r])
for d in XEM:
    ma, cau = d.split("|", 1)
    r = C.soi(cau)
    xet("nhắc: " + cau, any(x.muc == C.XEM and x.ma == ma for x in r) and not any(x.muc == C.CAM for x in r), [(x.muc, x.ma, x.cum) for x in r])
for cau in SACH:
    xet("sạch: " + cau, not C.soi(cau), [(x.muc, x.ma, x.cum) for x in C.soi(cau)])
    xet("sạch (AI viết): " + cau, not [x for x in C.soi(cau, cau, True) if x.muc == C.CAM], [(x.muc, x.ma, x.cum) for x in C.soi(cau, cau, True)])

# người bán có đưa thông tin thì được nói
for cau, tin in (("Hàng chính hãng nha", "Áo thun, hàng chính hãng Coolmate"), ("Vải kháng khuẩn khử mùi", "vớ kháng khuẩn, khử mùi"), ("Chỉ hôm nay thôi nha", "Giảm 20% chỉ hôm nay"),
                 ("Giày Nike đi êm", "Giày Nike Revolution 7"), ("Bảo hành trọn đời", "Kềm, bảo hành trọn đời")):
    xet("có trong thông tin: " + cau, C.soi(cau) and not C.soi(cau, tin), C.soi(cau, tin))
xet("lời cấm vẫn cấm dù người bán đưa vào", C.soi("Kem trị mụn dứt điểm", "Kem trị mụn dứt điểm"))
xet("AI viết soi kỹ hơn", not C.soi("Mẫu này bán chạy lắm") and C.soi("Mẫu này bán chạy lắm", "", True))
xet("nặng trước nhẹ sau", [x.muc for x in C.soi("Chỉ hôm nay thôi, rẻ nhất luôn")][:1] == [C.CAM], C.soi("Chỉ hôm nay thôi, rẻ nhất luôn"))
xet("một chỗ chỉ báo một lần", len(C.soi("Rẻ nhất. Rẻ nhất. Rẻ nhất.")) == 1)
xet("hai kiểu bỏ dấu như nhau", C.soi("Xóa nám") and C.soi("Xoá nám"))
xet("dấu tổ hợp (gõ trên Mac)", C.soi(__import__("unicodedata").normalize("NFD", "Rẻ nhất thị trường")))
xet("cụm báo ra đúng chữ người dùng gõ", C.soi("Áo RẺ NHẤT đây")[0].cum == "RẺ NHẤT", C.soi("Áo RẺ NHẤT đây"))
xet("trống thì thôi", not C.soi("") and not C.soi("   ") and not C.soi(None))
t = time.process_time()                                             # tính giờ máy chạy thật, máy đang bận việc khác cũng không sai
dai = " ".join(c.split("|")[-1] + "." for c in CAM + SACH)
for i in range(20):
    C.soi(dai + str(i))
ms = (time.process_time() - t) / 20 * 1000
xet(f"chữ dài {len(dai)} ký tự soi nhanh", ms < 60, f"{ms:.1f}ms")
print(f"SOI QUY ĐỊNH: đạt {dat}, hỏng {hong}  ({ms:.1f} ms cho {len(dai)} ký tự)")
sys.exit(bool(hong))
