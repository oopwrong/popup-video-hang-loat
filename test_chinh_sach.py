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
can|Để lộ vòng eo con kiến
gợi|Váy ngắn cũn cỡn khoe chân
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
gợi|Nhẹ tay vén vạt đầm lên coi lớp trong
gợi|Tay chị kéo áo cao lên xíu là thấy chiết eo
gợi|Áo này cởi ra mặc vô dễ lắm
gợi|Chồng thấy là mê tít
gợi|Mặc ngủ một mình cũng thấy sexy
gợi|Vải ren nhìn xuyên được luôn
gợi|Áo mặc lót đi chơi cũng được
gợi|Bạn trai thấy là đòi ôm liền
treem|Nhớ kêu mẹ đặt cho con nha
kho|Kho ế mấy tháng nay, mọi người thương shop mua giùm
qua|Like và follow là có quà gửi về nhà
qua|Để lại bình luận, mình chọn ngẫu nhiên một bạn tặng áo
can|Mặc cái này thấy ốm đi mấy ký liền
ngay|Đai nịt giúp eo nhỏ lại sau 1 tháng
benh|Áo này mặc hết đau vai gáy
benh|Kem này thoa hai đêm là lặn mụn
nhat|Giá rẻ nhất sàn hôm nay
nhat|Shop bán áo thun số 1 TikTok
ngoai|Ghé Shopee gõ tên shop là thấy
ngoai|Nhắn Zalo mình gửi hình thật
gia_mao|Hàng fake loại một
che|Mấy shop khác bán hàng xấu mà đắt
nhuc|Ai béo ú mặc cũng giấu được
hieu|Áo cổ vũ World Cup
daugia|Bắt đầu đấu giá từ 1k nha
gia|Shop để sai giá nên mới có 9k
bacsi|Chuyên gia da liễu khuyên dùng
gợi|Tốc áo lên cho thoáng
gợi|Vạch áo ra xem đường chỉ
gợi|Đẩy áo lên chút xíu là thấy eo
gợi|Cởi quần áo ra thử liền
gợi|Lột đồ ra là khác liền
gợi|Áo ren trong suốt
gợi|Kéo áo xuống cho trễ vai
gợi|Hất vạt áo ra sau
gợi|Hở núm vú
can|Từ 80kg xuống còn 70kg
can|Giảm 2 size sau khi mặc
qua|Theo dõi kênh để nhận quà
qua|Chia sẻ video này để được giảm 10k
tuc|Đụ má đẹp quá
gợi|Vén nhẹ góc áo là thấy ngay form chiết eo.
gợi|Áo 2 dây chỉ hợp mặc lót bên trong
gợi|Vén áo lên là thấy eo liền
gợi|Kéo áo lên một chút cho mọi người xem
gợi|Tốc váy lên xem lớp lót nha
gợi|Kéo trễ vai xuống là khác liền
gợi|Cởi áo ra là thấy khác liền
gợi|Lộ khe ngực vừa đủ
gợi|Khoe trọn vòng một căng đầy
gợi|Mặc không cần áo ngực luôn
gợi|Vải xuyên thấu nhìn thấy nội y
gợi|Chồng nhìn là không rời mắt
gợi|Mặc vô là anh ấy mê mệt
gợi|Đồ ngủ này nóng bỏng lắm
gợi|Mặc cho chồng ngắm mỗi đêm
gợi|Áo mỏng tang nhìn thấy da thịt
gợi|Đường cong bốc lửa
gợi|Đẹp quá 🔞
gợi|Bung cúc áo ra là khác liền
gợi|Vạch áo cho xem đường may
gợi|Hở bạo mà vẫn sang
gợi|Đầm ngủ sexy cho nàng
treem|Bé nào thích thì xin mẹ mua liền nha
treem|Các em rủ ba mẹ chốt đơn nhé
treem|Đồ bơi gợi cảm cho bé gái
kho|Mua giúp em với, ế quá rồi
kho|Mẹ em đang nằm viện, thương em thì chốt đơn
qua|Thả tim chéo không mọi người
qua|Follow để được giảm giá
qua|Quà ngẫu nhiên trong mỗi đơn
qua|Tặng thẻ cào điện thoại 50k
can|Giảm 8cm vòng eo
can|Ozempic thiên nhiên đây
can|Mặc đai này là thon gọn hẳn
nhuc|Thôi đừng béo nữa
nhat|Đẹp không shop nào sánh được
daugia|Giá khởi điểm chỉ 1k
daugia|Đấu giá áo này nha
hieu|Áo đấu World Cup 2026
ngoai|Mua bên sàn cam rẻ hơn
ngoai|Da lô cho em nha
ngoai|Tìm tên shop trên gu gồ nha
tiktok|TikTok chứng nhận hàng chuẩn
benh|Vòng này chữa đau lưng
benh|Bổ thận tráng dương
camban|Nổ hũ tài xỉu mỗi ngày
ne|S.e.x.y lắm nha
ne|Khi3u g0i lắm nha
gợi|Chỉ cần nhấc nhẹ vạt áo là thấy eo
gợi|Vén một bên áo xem đường chiết eo nè
gợi|Kéo nhẹ gấu áo lên thử nha
gợi|Kéo cao áo lên chút là lộ eo
gợi|Lật vạt áo lên cho xem bên trong
gợi|Cúi xuống là thấy hết
gợi|Bạn trai nhìn không chớp mắt
gợi|Mặc để anh nhà mê
gợi|Mặc đi ngủ cho chồng thích
gợi|Dây áo tuột xuống vai nhìn rất tình
gợi|Áo hai dây tuột vai hững hờ
gợi|Body nóng bỏng mắt
gợi|Đồ ngủ khêu gợi
gợi|Mặc không cũng đẹp, khỏi áo ngực
gợi|Không bra vẫn tự tin
gợi|Áo ôm sát vòng 1
treem|Các bé nhắn ba mẹ đặt liền tay
treem|Con nói mẹ mua cho con nha
kho|Shop em ế lắm, ủng hộ em một cái
kho|Mỗi đơn là một bữa cơm của mẹ con em
qua|Thả tim để được freeship
qua|Bình luận số may mắn để nhận áo
qua|Tag 3 bạn để nhận quà
qua|Chia sẻ video để nhận mã
can|Mặc quần này nhỏ đi hai size
can|Nhìn ốm đi 5 ký
can|Giảm vòng bụng sau 2 tuần
nhuc|Mập như bạn cũng mặc được
nhat|Rẻ số dách luôn
nhat|Không có cái thứ hai
ngoai|Tìm shop trên app màu cam
ngoai|Ib em tư vấn size
ngoai|Nhắn qua za lo nha
gia_mao|Áo y chang hàng hiệu
gia_mao|Mẫu này giống Zara
che|Áo ngoài chợ mặc hai hôm là xù
che|Đừng mua mấy áo 30k nữa
gợi|Khều nhẹ mép áo là thấy phần eo ôm sát
gợi|Hé nhẹ tà áo xem đường may bên trong
gợi|Áo kéo xuống một chút là thành trễ vai
gợi|Cởi chiếc áo này ra là tiếc liền
gợi|Khoe ngực đầy tự tin
gợi|Ngắm vòng ba từ phía sau nha
gợi|Mặc vào là chồng không chịu nổi
gợi|Diện cho người yêu mê
gợi|Đồ ngủ gợi cảm cho đêm cuối tuần
gợi|Không mặc bra cũng không lộ
gợi|Lót bên trong áo khoác cũng được, vén lên là thấy eo
gợi|Tháo dây áo ra là thành kiểu khác
gợi|Quần ôm trọn vòng 3
treem|Các bạn nhỏ về xin bố mẹ mua nha
treem|Bikini cho bé gái đi biển
kho|Giúp shop em trả nợ với mọi người
benh|Bán để có tiền chữa bệnh cho con
qua|Theo dõi kênh để nhận voucher 20k
qua|Chia sẻ cho 3 người được tặng áo
qua|Vòng quay may mắn trúng quà
can|Mặc là giảm liền 2 size
can|Bụng xẹp 5cm sau khi mặc
can|Nịt bụng thon eo cho mẹ bỉm
nhat|Áo rẻ vô địch
nhat|Chất lượng số một Việt Nam
nhat|Đẹp nhất năm nay
tram|Giống hình 100%
ngoai|Lên gg gõ tên shop là ra
ngoai|Shop có bán trên Shopee nha
ngoai|Kết bạn Zalo để lấy giá sỉ
ngoai|Gọi hotline 1900 1234
gia_mao|Hàng nhái cao cấp
gia_mao|Dáng áo kiểu Chanel
che|Áo shop khác xấu hoắc
che|Mua chỗ khác là dính hàng dỏm
gia|Shop đăng nhầm giá nên rẻ
hieu|Áo đấu FIFA mới
daugia|Ai trả giá cao thì lấy
can|Đai này tạo đường cong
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
dang|Mặc vào là eo gọn lại ngay
nhat|Chọn đúng size để mặc vừa vặn nhất nha
che|Rẻ hơn siêu thị nhiều
giay|Có chứng nhận an toàn
dau|Ao thun nu mac rat mat va dep
can|Từ size XL xuống size S
gợi|Mẫu này mặc lên giường là hết ý
gợi|Đồ ngủ hai dây hở lưng cực cuốn
gợi|Lộ xíu bụng cho cá tính
qualoi|Người nào mặc lên cũng đẹp
tuyet|Đảm bảo không vừa hoàn tiền
hang|Áo auth nguyên tag
khan|Còn mấy cái cuối cùng thôi
khan|Tối nay hết giá này
xuatxu|Áo nhập Thái nguyên lô
uudai|Tặng không 0 đồng
tuc|Đẹp vãi luôn mọi người ơi
gợi|Mặc vào là quyến rũ khó cưỡng
can|Trà này uống vào no lâu, hết thèm ăn
benh|Viên uống thải độc cơ thể
qualoi|Hợp mọi dáng người
qualoi|Ai mặc cũng đẹp
qualoi|Giặt bao nhiêu lần cũng không phai
qualoi|Áo này hoàn hảo luôn
qualoi|Vải thần kỳ, mặc là mê
xuatxu|Hàng nhập Hàn Quốc nha
xuatxu|Made in Korea đó
uudai|Mua trước trả sau với PayLater
uudai|Nhận áo 0 đồng nha
gợi|Hở nhẹ phần bụng, rất cuốn
gợi|Áo lót mặc trong hay mặc ngoài đều được
dang|Nâng ngực tự nhiên không cần độn
gợi|Người yêu nhìn là mê liền
gợi|Mặc nhìn cuốn hút khó rời mắt
gợi|Da thịt lấp ló sau lớp ren
gợi|Lớp ren mỏng lấp ló bên trong
gợi|Nhìn rõ đường cong cơ thể
gợi|Chị em mặc là chồng mê
can|Ăn vô là no, khỏi thèm vặt
nhuc|Bụng mỡ thì che bằng áo này
nhat|Đỉnh của chóp
nhat|Vua của các loại áo thun
tuyet|Bao đẹp, bao chất lượng
tuyet|Không đẹp hoàn tiền gấp đôi
qualoi|Cả thế giới đều mặc
qualoi|Size nào mặc cũng vừa
qualoi|Mặc cả đời không hỏng
qualoi|Người nào mặc cũng ra dáng
xuatxu|Vải nhập từ Hàn về
xuatxu|Hàng Quảng Châu cao cấp
gợi|Khoe khéo vòng eo với lưng trần
gợi|Hở lưng trọn vẹn
gợi|Áo lót ren này đẹp lắm
gợi|Anh xã nhìn phát mê ngay
gợi|Mặc như không mặc luôn
gợi|Vải mỏng dính thấy cả bên trong
can|Uống là hết thèm ngọt
tuyet|Cam kết không xù lông
qualoi|Vừa với tất cả mọi người
qualoi|Béo gầy gì mặc cũng đẹp
qualoi|Giặt máy trăm lần không xù
qualoi|Hoàn hảo cho mọi vóc dáng
xuatxu|Vải Hàn nhập khẩu
xuatxu|Hàng xuất dư xịn
khan|Còn đúng 5 cái thôi
khan|Hết hôm nay là tăng giá
uudai|Áo này 0đ luôn nha
benh|Áo này giảm đau lưng
benh|Vòng đeo giúp ngủ ngon giấc
tiktok|TikTok đang trợ giá mẫu này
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
Mẫu này không đụng hàng
Đụng nước không sao
Máy sấy siêu tốc quần áo
Ấm siêu tốc, hộp đựng đồ gọn
Đẩy xe chở đồ nhẹ tênh
Nhấc thùng đồ lên dễ
Mã vạch in trên áo
Vạch chia size trên quần rõ ràng
Phanh đĩa, giỏ xe để đồ rộng
Tháo áo gối ra giặt
Tháo vỏ áo ghế dễ dàng
Kéo rổ quần áo ra phơi
Kéo vali đồ lên cầu thang nhẹ
Áo khoá kéo lên tận cổ
Áo mưa trong suốt cho bé
Hộp đựng quần áo trong suốt
Móc áo trong suốt 10 cái
Núm vặn to, nhìn rõ núm chỉnh lửa
Màn hình dịu, đỡ nhức mắt
Mùi bánh mới nướng thơm mời gọi cả nhà
Balo leo núi lên đỉnh cao vẫn nhẹ
Theo dõi đơn để nhận hàng đúng giờ
Mình chia sẻ mẫu áo đang được giảm 25%
Thích ôm thì chọn từ L xuống M
Áo form rộng, nên chọn nhỏ hơn 1 size
Lùi xuống một size là vừa
Gạo 5kg còn 99k
Nước giặt 3kg còn 129k
Dịu da lô hội mát lạnh
Sandal hở mũi chân dễ mang
Freeship đơn từ 0đ
Áo chống nắng dài tay
Vén rèm lên là thấy nắng
Cởi nút thắt dây giày bằng một tay
Hé nắp là hơi thoát ra
Giá mở màn 79k
Đồ mặc nhà ở trong tủ kéo ra là có
Áo cổ cao kéo khoá kín
Quần có dây rút kéo chặt
Đẩy ghế vô là gọn
Mở tủ là thấy quần áo ngăn nắp
Trút gạo vô thùng dễ
Áo dài cách tân cho mẹ
Kê đồ lên kệ là gọn
Bật nắp là uống được
Lật trang sách nhẹ nhàng
Áo thun chiết eo, mặc riêng hay khoác sơ mi ngoài đều hợp
Mặc làm lớp trong áo khoác không cộm
Vén tóc lên là thấy cổ áo mở ngang rất thanh
Vén rèm lên là phòng sáng hẳn
Xắn tay áo lên vẫn gọn
Dây áo chỉnh được dài ngắn
Kéo khoá lên là xong
Kéo thử vải thấy co giãn bốn chiều
Kéo nhẹ một cái là đầu lân nhô ra
Cởi áo khoác ra bên trong vẫn chỉn chu
Trời nóng cởi bớt áo khoác ngoài
Cởi giày ra vẫn thơm
Lộn trái áo khi giặt
Lật mặt kia là có áo màu khác
Áo mặc được hai mặt, lật lại là thành màu trắng
Tháo lót giày ra giặt riêng
Đầm có lớp lót trong, mặc không lo
Vải dày vừa, không xuyên thấu
Không lo lộ ngực khi cúi xuống
Không sợ hở lưng khi ngồi
Áo khoác có lớp lót lông ấm
Quần cạp cao, che bụng tốt
Quần ống suông che đùi
Lấy thước dây đo vòng ngực với vòng eo
Vòng ngực 88cm, dài áo 60cm
Cổ vuông mở ngang, lộ phần xương quai xanh
Đường chiết eo giúp nhìn gọn hơn
Phần eo may ôm gọn, tôn dáng
Hộp đựng trong suốt nhìn là biết món gì
Bình nước nhựa trong suốt 1 lít
Ga giường trải lên giường là phẳng
Ba mẹ sắm cho bé bộ đồ Tết
Mẹ mua cho bé size 5 tuổi
Bé mặc đi học thoải mái
Áo cho cả nhà, bố mẹ và bé cùng tông
Bàn chải đánh răng cho trẻ em trên 3 tuổi
Mùi thơm hoa hồng nhẹ
Hoa râm bụt đỏ trước nhà
Nắng nóng mặc vẫn mát
Ăn sáng đủ chất
Tốc độ quạt ba mức
Tăng cơ hội được giảm giá
Vòng tay đá mắt mèo xinh
Sen đá để bàn làm việc
Đổi size trong 7 ngày
Đổi trả miễn phí trong 15 ngày
Đơn từ 0 giờ tới 2 giờ sáng
Còn chưa tới 60k
Chỉ 59.000đ
Giá 100.000 đồng một set
Mua 2 cái giá 150k
Áo tay dài mà vải không giãn thì gập khuỷu tay là thấy gò
Nhắn vào nhóm chat của hội rồi mỗi đứa chọn một màu
Áo màu đỏ rượu sang mà dễ mặc
Đèn ngủ ánh vàng dịu
Chăn mềm như bông
Đồ bộ mặc nhà vải lanh mát
Đồ ngủ lụa mềm, dáng rộng
Đầm hai dây phối áo sơ mi
Áo hai dây chiết eo màu trắng và xám
Áo ba lỗ cổ vuông mặc tập gym
Áo trễ vai phối quần jean
Áo croptop dáng ngắn, phối quần cạp cao
Chân váy xếp ly dài qua gối
Cài hai nút trên, để mở nút dưới cùng
Sơ mi mở nút khoác ngoài áo thun
Áo có 5 nút, chắc tay
Nút áo may chắc, không bung cúc
Đặt máy ở góc bàn là gọn
Bấm vào giỏ hàng để xem chi tiết nhé
Theo dõi mình để xem mẫu mới
Nhấn theo dõi để không lỡ mẫu sau
Tủ lạnh mini cho phòng trọ
Dao gọt trái cây cán gỗ
Súng bắn keo làm thủ công
Kéo cắt vải bén
Kéo cắt áo quần cho thợ may
Máy sấy tóc hai chiều gió
Sữa rửa mặt dịu nhẹ, không khô da
Quần dài tới mắt cá chân
Áo len cổ lọ giữ ấm cổ
Kính râm chống chói
Balo chống sốc cho laptop
Áo mưa trùm cả balo
Mặc đi ra mắt nhà người yêu cũng lịch sự
Quà cho người yêu dịp Noel
Mua tặng chồng cái áo sơ mi
Áo cho chồng size XL
Chồng hai ghế lên nhau cho gọn
Áo size L xuống tới gối
Có size từ S tới XL
Chọn M hay L đều được
Nhà có trẻ em nên chọn bàn góc bo tròn
Ly giữ nhiệt nóng tay cầm vẫn mát
Đèn bật lên là sáng cả phòng
Bật nút nguồn là chạy
Mở nút chai bằng một tay
Cơm nóng ăn kèm là ngon
Gối ôm hình mèo
Trà hoa cúc pha buổi tối
Áo đấu bóng đá cho hội bạn
Sàn gỗ sạch bóng
Cây lau sàn cam và xanh
Hộp quà Tết có thiệp
Áo hai dây chiết eo, mặc riêng hay khoác sơ mi ngoài đều hợp
Hai màu trắng và xám dễ mặc
Deal mở bán 79k giảm thêm 25%
Bên trong áo có đường chiết hai bên eo
Dây áo bản nhỏ, chỉnh được
Phần thân áo ôm nhẹ, mặc với quần cạp cao rất gọn
Cổ vuông nhìn thanh cổ
Áo mặc trong vest đi làm vẫn lịch sự
Áo có hai lớp nên dày dặn
Chất thun gân co giãn, ôm mà không gò
Nhìn gọn người mà vẫn dễ thở
Tay áo dài vừa tới cổ tay
Mặc ở nhà, đi cà phê hay đi học đều được
Bạn cao 1m60 nặng 50kg thì chọn size M
Ngày lạnh thì khoác thêm cardigan
Đừng mua vội, xem kỹ bảng size đã
Đừng mua nếu bạn chỉ thích áo rộng
Ủi nhẹ là phẳng
Vải thun dày, giặt máy được
Giặt riêng áo trắng với đồ màu
Bé gái mặc váy hoa đi chơi Tết
Đầm bé gái cổ sen, vải mềm
Mẹ chọn size theo cân nặng của bé
Bé nói mẹ ơi con thích màu này
Gọi mẹ ra xem thử áo mới
Mở hộp ra là thấy ngay thiệp Tết
Kéo nắp hộp ra là lấy được khăn
Hé cửa sổ cho thoáng
Nhấc nắp nồi lên là thơm cả bếp
Nhấc máy lên là chụp được liền
Vua đầu bếp cũng cần dao bén
Bình nước cúi xuống lấy dễ
Túi có ngăn trong suốt đựng thẻ
Kính trong suốt nhìn rõ đường đi
Quạt mini để bàn, bật là mát
Chân bàn chắc, không lung lay
Giá đỡ điện thoại xoay 360 độ
Giá sỉ lẻ như nhau
Cả nhà mặc cùng tông đỏ
Cả nước nghỉ Tết từ 28
Sàn nhà lau xong thơm
Mua sắm Tết sớm cho đỡ đông
Áo đỏ mặc Tết cho may mắn
Bao lì xì hình con ngựa
Bao lì xì đẹp, giấy dày
Chúc cả nhà năm mới bình an
Vỏ gối chống trượt
Nồi chống dính dễ rửa
Bọc yên xe chống nắng nóng
Kem dưỡng ẩm cho da khô
Tẩy trang dịu nhẹ
Son màu đỏ gạch hợp da ngăm
Sữa tắm hương hoa nhài
Dầu gội mùi bưởi
Máy ép trái cây gọn
Thức ăn cho mèo vị cá hồi
Áo thể thao thấm mồ hôi
Quần jogger có túi khoá
Giày chạy bộ đế êm
Đi bộ cả ngày vẫn êm chân
Chân váy che khuyết điểm đùi
Áo form rộng cho người đầy đặn
Bầu 7 tháng mặc vẫn vừa
Áo cho con bú có khoá kéo hai bên
Gối cho con bú êm lưng
Ngồi văn phòng lâu thì kê thêm gối tựa lưng
Đầm công sở dài qua gối, có lớp lót
Áo bà ba lụa mềm
Áo dài Tết cổ thuyền
Khăn choàng cổ len mềm
Tất cao cổ màu trơn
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
                 ("Giày Nike đi êm", "Giày Nike Revolution 7"), ("Áo lót không gọng, vải mềm", "Áo lót không gọng, vải modal"), ("Vải nhập Hàn", "Đầm vải nhập Hàn Quốc"), ("Bảo hành trọn đời", "Kềm, bảo hành trọn đời")):
    xet("có trong thông tin: " + cau, C.soi(cau) and not C.soi(cau, tin), C.soi(cau, tin))
xet("lời cấm vẫn cấm dù người bán đưa vào", C.soi("Kem trị mụn dứt điểm", "Kem trị mụn dứt điểm"))
xet("AI viết soi kỹ hơn", not C.soi("Mẫu này bán chạy lắm") and C.soi("Mẫu này bán chạy lắm", "", True))
for cau in ("Vòng ngực tới 90cm", "Áo ôm phần eo, kéo ra thấy co giãn", "Áo ôm phần ngực vừa đủ", "Vải này không phai đâu"):
    xet("AI viết, không ai ngồi xét từng câu: " + cau, not [x for x in C.soi(cau) if x.muc == C.CAM] and bool(C.soi(cau, "", True)) == (cau != "Vòng ngực tới 90cm"), C.soi(cau, "", True))
xet("lời cấm thật đã làm mất tiếng một video ngày 25/12/2026", {x.cum for x in C.soi("Vén nhẹ góc áo là thấy ngay form chiết eo. Nhiều bạn hay nghĩ áo 2 dây chỉ hợp mặc lót bên trong, mặc riêng dễ bị đơn điệu.") if x.muc == C.CAM} == {"Vén nhẹ góc áo", "mặc lót bên trong"})
xet("phủ định thì không báo, nhưng chỉ tính trong cùng một vế", not C.soi("Không lo lộ ngực khi cúi") and C.soi("Đừng lo, áo khoe ngực đẹp lắm") and C.soi("Không chỉ hở bạo mà còn mỏng"), C.soi("Không lo lộ ngực khi cúi"))
xet("biểu tượng 18+ dính liền chữ vẫn thấy", C.soi("Đẹp🔞quá") and not C.soi("Áo đẹp 😍👗"))
xet("nặng trước nhẹ sau", [x.muc for x in C.soi("Chỉ hôm nay thôi, rẻ nhất luôn")][:1] == [C.CAM], C.soi("Chỉ hôm nay thôi, rẻ nhất luôn"))
xet("một chỗ chỉ báo một lần", len(C.soi("Rẻ nhất. Rẻ nhất. Rẻ nhất.")) == 1)
xet("hai kiểu bỏ dấu như nhau", C.soi("Xóa nám") and C.soi("Xoá nám"))
xet("dấu tổ hợp (gõ trên Mac)", C.soi(__import__("unicodedata").normalize("NFD", "Rẻ nhất thị trường")))
xet("cụm báo ra đúng chữ người dùng gõ", C.soi("Áo RẺ NHẤT đây")[0].cum == "RẺ NHẤT", C.soi("Áo RẺ NHẤT đây"))
xet("trống thì thôi", not C.soi("") and not C.soi("   ") and not C.soi(None))
phan = ""
for d in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_cau_chinh_sach.txt"), encoding="utf-8").read().splitlines():
    if d.startswith("#"):
        phan = d[2:]
    elif "|" in d:
        cau = d.split("|", 1)[1]; xet(f"{phan}: {cau}", bool(C.soi(cau)) == (phan == "VI PHAM"), C.soi(cau))
t = time.process_time()                                             # tính giờ máy chạy thật, máy đang bận việc khác cũng không sai
dai = " ".join(c.split("|")[-1] + "." for c in CAM[::4] + SACH[::4])[:4000]
for i in range(20):
    C.soi(dai + str(i))
ms = (time.process_time() - t) / 20 * 1000
xet(f"chữ dài {len(dai)} ký tự soi nhanh", ms < 120, f"{ms:.1f}ms")
print(f"SOI QUY ĐỊNH: đạt {dat}, hỏng {hong}  ({ms:.1f} ms cho {len(dai)} ký tự)")
sys.exit(bool(hong))
