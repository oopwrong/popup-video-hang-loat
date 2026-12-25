"""Soi lời đọc, tiêu đề, mô tả theo quy định của TikTok Shop cho video gắn giỏ hàng, kèm luật Quảng cáo của Việt Nam.
Chỉ soi được chữ. Giá có khớp giỏ hàng không, video có phải của mình không, sản phẩm có đúng như lời không thì người dùng phải tự chắc.

Nguồn, đọc ngày 25/12/2026, đều ở seller-vn.tiktok.com/university/essay?knowledge_id=…
  6440994519484176 giá gây hiểu lầm · 7416598017820417 sức khoẻ và làm đẹp · 7426787169011473 y tế · 6837791128323842 nội dung gây hiểu lầm
  6837787798587138 kéo khách ra ngoài · 6837791128880898 nội dung không nguyên bản · 6832782790018833 nội dung do AI tạo · 6837787798488834 không tương tác
  8064144491513601 hàng có thương hiệu · 8831988245645057 cập nhật (cân nặng, vóc dáng từ 7/7/2026; viết lách để né lọc từ 28/5/2026)
  Bản Singapore: 8243461522540290 nói quá · 8243461522491138 nói sai · 8150481751066369 tặng quà
  Luật Quảng cáo Điều 8 khoản 11 và Thông tư 12/2026/TT-BVHTTDL: «nhất», «duy nhất», «tốt nhất», «số một» phải có giấy tờ chứng minh."""
import functools, re, unicodedata
from collections import namedtuple

CAM, XEM = "cam", "xem"                                             # cấm: phải sửa mới xuất · xem: chỉ được nói khi đúng sự thật
Loi = namedtuple("Loi", "ma muc cum vi_sao sua")
Luat = namedtuple("Luat", "ma muc vi_sao sua mau tru tin ai")

_CU = "òa óa ỏa õa ọa òe óe ỏe õe ọe ùy úy ủy ũy ụy".split()
_MOI = "oà oá oả oã oạ oè oé oẻ oẽ oẹ uỳ uý uỷ uỹ uỵ".split()
_KIEU = {f(a): f(b) for a, b in zip(_CU, _MOI) for f in (str, str.upper, str.capitalize)}
_RE_KIEU = re.compile("|".join(_KIEU))


def chuan(t):
    """Đưa về một kiểu bỏ dấu (hòa -> hoà) để luật chỉ phải viết một lần. Số ký tự giữ nguyên."""
    return _RE_KIEU.sub(lambda m: _KIEU[m.group()], unicodedata.normalize("NFC", t or ""))


def _tu(*mau):
    """Mẫu tìm nguyên từ, không phân biệt hoa thường."""
    return re.compile(r"(?<!\w)(?:" + "|".join(chuan(m) for m in mau) + r")(?!\w)", re.I)


LUAT = []


def _them(ma, muc, vi_sao, sua, *mau, tru=None, tin=False, ai=False):
    """tru: gặp chữ này quanh chỗ vướng thì bỏ qua. tin: người bán có đưa thông tin đó thì được nói. ai: chỉ soi bài AI viết."""
    LUAT.append(Luat(ma, muc, vi_sao, sua, _tu(*mau), re.compile(chuan(tru), re.I) if tru else None, tin, ai))


_SO = r"(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|vài|mấy)"
_CHAT = r"cotton|lụa|linen|lanh|đũi|len|da (?:bò|thật|cừu|lộn)|polyester|poly|nylon|spandex|rayon|viscose|tencel|modal|tơ|sợi|thun|kaki|nỉ|silk|gỗ|inox|bạc|đồng|arabica|robusta"
_BENH = (r"mụn|sẹo|thâm|nám|tàn nhang|đốm (?:nâu|đen)|nếp nhăn|lão hoá|rạn(?: da)?|sần vỏ cam|gàu|hói|rụng tóc|hôi (?:nách|miệng|chân)|viêm|nấm|trĩ|dạ dày|xương khớp|"
         r"đau (?:lưng|vai|gáy|cổ|khớp|đầu|bụng|nhức|mỏi)|mất ngủ|tiểu đường|huyết áp|ung thư|tim mạch|mỡ máu|dị ứng|mẩn ngứa|cảm cúm|viêm xoang|táo bón|trào ngược|béo phì|bệnh|tê bì|gút|thoái hoá|thoát vị")
_GIUA = r"(?:\s+(?!(?:không|gây|cho|bị|dễ|sợ|tránh|lo|cần|phải)(?!\w))\w+){0,2}"
_NHO = r"(?:kg|ký|kí|cân|ki\s?lô)"
_NGAY = (r"(?:sau|trong|mất|cần)\s+(?:vòng\s+|khoảng\s+|đúng\s+)?" + _SO + r"\s*(?:(?:-|đến|tới)\s*\d+\s*)?(?:giây|phút|giờ|tiếng|ngày|đêm|tuần|tháng|lần|hộp|lọ|tuýp|liệu trình)|"
         r"qua một đêm|ngay lập tức|tức thì|lập tức|ngay lần đầu|cấp tốc|thần tốc|siêu tốc")
_THAN = (r"mụn|sẹo|thâm|nám|tàn nhang|nếp nhăn|rạn da|rụng tóc|tóc (?:dài|mọc|dày)|trắng (?:da|răng|bật|lên)|sáng da|da (?:sáng|trắng|mịn|căng|đẹp|hồng)|giảm (?:cân|mỡ|béo)|\d+\s*" + _NHO +
         r"|vòng (?:1|2|3|một|hai|ba|eo)|bụng (?:phẳng|xẹp|nhỏ)|eo (?:thon|nhỏ|con kiến)|thon gọn|mỡ|cao thêm|hết (?:đau|mỏi)|khỏi hẳn|ngủ ngon")
_THUONG_HIEU = (r"dior|chanel|gucci|louis vuitton|lv|herm[eè]s|prada|versace|burberry|balenciaga|fendi|celine|ysl|saint laurent|valentino|miu miu|bottega|loewe|michael kors|mlb|adidas|nike|"
                r"puma|lacoste|ralph lauren|zara|uniqlo|h&m|supreme|off-white|moncler|the north face|levi'?s|calvin klein|charles (?:&|and) keith|pandora|rolex|cartier|shein")
_SAN = (r"zalo|facebook|phây\s?búc|fb|messenger|instagram|insta|telegram|shopee|sô\s?pi|lazada|la\s?da\s?đa|tiki|sendo|amazon|youtube|threads|whatsapp|viber|wechat|website|trang web|web")

# ---- so sánh nhất, tuyệt đối
_KHEN = (r"tốt|rẻ|đẹp|xịn|bền|chất|êm|mát|hời|hot|thấp|cao|mới|nhẹ|ngon|xinh|sang|mịn|mềm|dày|chuẩn|đỉnh|hiệu quả|chất lượng|uy tín|bán chạy|nổi tiếng|nổi bật|an toàn|hoàn hảo|tuyệt vời|ưu đãi|lớn|mạnh|"
         r"nhanh|sạch|tiện|tiện lợi|thông minh|đáng mua|đáng tiền|phổ biến|được yêu thích|ấm|thoáng|tươi|xịn xò|hấp dẫn|đa năng|tiết kiệm|sâu|sốc|khủng")
_them("nhat", CAM, "từ so sánh nhất, luật Quảng cáo và TikTok đều cấm khi không có giấy tờ chứng minh", "bỏ từ này, nói điểm có thật: giá, chất liệu, kiểu dáng",
      rf"(?:{_KHEN})\s+nhất(?!\s+(?:định|thiết|là|quán|trí|thời|loạt)(?!\w))", r"duy\s+nhất", r"nhất\s+(?:thị trường|việt nam|tiktok|hiện nay|hệ mặt trời|quả đất|trần đời|cái chợ|sàn)",
      tru=r"(?:sai lầm|nỗi (?:lo|sợ)|vấn đề|rắc rối) lớn nhất|(?:một|1) (?:\w+ ){1,3}duy nhất|(?:rửa|giặt|chọn|mặc) (?:\w+ ){0,3}(?:mềm|sạch|mát|nhanh|tốt) nhất (?:khi|thì)|giá (?:thấp|cao) nhất (?:và|đến|là)")
_them("nhat", CAM, "từ so sánh nhất, luật Quảng cáo và TikTok đều cấm khi không có giấy tờ chứng minh", "bỏ từ này, nói điểm có thật: giá, chất liệu, kiểu dáng",
      r"top\s*(?:1|one|đầu)", r"no\.?\s?1", r"number\s?one", r"hàng đầu(?!\s+tiên)", r"đứng đầu", r"dẫn đầu", r"đầu bảng", r"có một không hai", r"vô đối", r"vô địch", r"không (?:có )?đối thủ",
      r"không (?:đâu|nơi nào|chỗ nào|shop nào|bên nào) (?:bằng|rẻ|có|sánh)", r"(?:rẻ|đẹp|tốt|xịn) chưa từng (?:có|thấy)", r"không thể (?:rẻ|đẹp|tốt) hơn",
      tru=r"(?:đứng|ngồi|xếp|ở|ghế|ngay) (?:ở )?hàng đầu")
_them("nhat", CAM, "từ so sánh nhất, luật Quảng cáo và TikTok đều cấm khi không có giấy tờ chứng minh", "bỏ từ này, nói điểm có thật: giá, chất liệu, kiểu dáng",
      r"số\s?(?:1|một)(?!\s*(?:\d|[.,]\d))", tru=r"(?:size|cỡ|mẫu|màu|lý do|cách|bước|lưu ý|điều|tip|mẹo|áo|quần|váy|set|món|combo|phần|tập|kiểu|bộ|chiếc|cái|loại|trang|dây|nấc|mức)\s+số\s?(?:1|một)|số một (?:ít|vài|cái|chiếc)")
_them("nhat", CAM, "nói bán chạy hàng đầu mà không có số liệu thì bị tính là nói quá", "bỏ từ này", r"best\s?-?seller", r"top\s+(?:bán chạy|sale|seller|trending)")
_them("nhat", XEM, "chữ «nhất» hay bị lọc tự động khi đi cùng lời quảng cáo", "nói cách khác, ví dụ «rất», «hợp», «dễ»",
      r"(?!(?:ít|thống|đồng|hợp|thứ|nhiều|gần|thích|ưng|mê|sợ|lo|ngại|ghét|cần|khoái|nào|mình|bạn|ý|em|chị|nàng|này|mẹ|đó|là)\s)\w+\s+nhất(?!\s+(?:định|thiết|là|quán|trí|thời|loạt)(?!\w))")
_them("tram", CAM, "«100%» là lời cam kết tuyệt đối", "bỏ «100%», hoặc chỉ dùng cho thành phần có in trên nhãn, ví dụ «100% cotton»",
      rf"(?:100\s?%|trăm phần trăm)(?!\s*(?:là\s+|vải\s+|chất\s+)?(?:{_CHAT}|tự nhiên|nguyên chất|hữu cơ|organic|thiên nhiên))", tru=rf"(?:{_CHAT})\s+(?:100\s?%|trăm phần trăm)")
_them("tram", XEM, "«100%» chỉ được dùng khi nhãn sản phẩm có in", "nhãn không in thì bỏ «100%»", r"(?:100\s?%|trăm phần trăm)\s*(?:là\s+)?(?:tự nhiên|nguyên chất|hữu cơ|organic|thiên nhiên)", tin=True)
_them("tuyet", XEM, "lời hứa tuyệt đối, không làm đúng thì bị tính là gây hiểu lầm", "bỏ lời hứa, tả thẳng sản phẩm",
      r"cam kết", r"cam đoan", r"đảm bảo", r"bảo đảm", r"tuyệt đối", r"vĩnh viễn", r"trọn đời", r"suốt đời", r"mãi mãi", r"chắc chắn (?:hiệu quả|đẹp|thành công|hết|khỏi|giảm|trắng)",
      r"hoàn toàn (?:hết|khỏi|sạch|an toàn|tự nhiên|miễn phí)", tin=True)

# ---- sức khoẻ, làm đẹp, vóc dáng
_them("benh", CAM, "nói chữa, trị, ngăn bệnh hay khuyết điểm trên người, TikTok cấm", "bỏ câu này, chỉ tả sản phẩm và cảm giác khi dùng",
      rf"(?:chữa(?: lành| khỏi| trị| dứt)?|điều trị|đặc trị|(?<!giá )(?<!quản )(?<!chính )trị|khỏi(?: hẳn)?|dứt điểm|loại bỏ|đánh bay|xoá(?: sổ| tan| sạch| bỏ| mờ)?|thổi bay|quét sạch|tiêu diệt|diệt|"
      rf"ngăn(?: ngừa| chặn)?|phòng (?:ngừa|chống)|hết(?: sạch)?|sạch|tan|tẩy|xua tan|triệt|đẩy lùi){_GIUA}\s+(?:{_BENH})",
      r"chữa (?:lành|khỏi|dứt|bách bệnh)", r"dứt điểm", r"đặc trị", r"điều trị", r"thần dược", r"thuốc tiên", r"không (?:có |gây )?tác dụng phụ", r"an toàn tuyệt đối",
      tru=r"nếp nhăn (?:trên |của |ở )?(?:vải|quần|áo|đồ|váy)|(?:ủi|là) (?:\w+ ){0,3}nếp nhăn")
_them("benh", XEM, "nói tốt cho sức khoẻ, làn da thì phải có giấy tờ chứng minh", "đổi thành cảm giác khi dùng, không nhắc bệnh", rf"(?:giảm|cải thiện|hỗ trợ|ngừa|làm mờ|mờ){_GIUA}\s+(?:{_BENH})")
_them("bacsi", CAM, "mượn tiếng bác sĩ, chuyên gia, cơ quan nhà nước", "bỏ câu này", r"(?:bác s[iĩỹ]|dược sĩ|chuyên gia|da liễu|bộ y tế|fda|bệnh viện)(?:\s+\w+){0,3}\s+(?:khuyên|khuyến (?:nghị|cáo|khích)|chứng nhận|công nhận|kiểm chứng|kiểm nghiệm|tin dùng|cấp phép|phê duyệt)", tin=True)
_them("giay", XEM, "nhắc giấy chứng nhận, giải thưởng thì phải có thật", "không có giấy thì bỏ", r"(?:có |đạt )?(?:giấy )?chứng nhận", r"chứng chỉ", r"giải thưởng", r"đạt chuẩn", r"iso", r"gmp", tin=True)
_them("trang", XEM, "nói làm trắng da thuộc nhóm TikTok soi kỹ", "đổi thành «tôn da», «sáng da»", r"trắng bật tông", r"bật tông", r"(?:làm|giúp|hack|dưỡng|nâng)\s+(?:da\s+)?trắng", r"trắng\s+(?:da|răng)",
      r"da\s+trắng\s+(?:lên|sáng|bật|hồng|mịn|bóc)")
_them("ngay", CAM, "hứa hiệu quả trên người trong một thời gian nhất định, TikTok cấm", "bỏ mốc thời gian, bỏ lời hứa", rf"(?:{_NGAY})[^.!?\n]{{0,40}}?(?<!\w)(?:{_THAN})", rf"(?:{_THAN})(?!\w)[^.!?\n]{{0,25}}?(?<!\w)(?:{_NGAY})",
      tru=r"(?:khô|phơi|giặt|ủi|là)\s+(?:\w+\s+)?(?:sau|trong)")
_GIAM = r"(?:giảm|đốt|tan|tiêu|đánh tan|xẹp)\s+(?:cân(?! đối)|mỡ(?! (?:máu|bếp|thừa trên))|béo)"
_them("can", CAM, "nói quần áo hay sản phẩm làm giảm cân, đổi vóc dáng, TikTok cấm từ 7/7/2026", "đổi thành «tôn dáng», «che bụng», «nhìn gọn hơn»",
      rf"(?:giúp|hỗ trợ|trà|viên|thuốc|đai|kem|gen|quần|áo|uống|ăn|mặc|dùng|xài)\s+(?:\w+\s+){{0,3}}{_GIAM}", rf"{_GIAM}\s+(?:\w+\s+)?(?:nhanh|hiệu quả|cấp tốc|an toàn|thần tốc|tự nhiên|ngay|liền|bụng|đùi|\d+)",
      rf"(?:giảm|bớt|sụt|hack|ăn gian|gầy|ốm|trốn|gọn|nhẹ|bay|giấu|che)\s+(?:\w+\s+){{0,3}}{_SO}\s*(?:-\s*\d+\s*)?{_NHO}",
      r"tăng vòng (?:1|3|một|ba)", r"nở (?:ngực|mông)", r"to (?:ngực|mông)", r"tăng cân", r"tăng chiều cao", tru=r"trọng lượng|cân nặng của|hàng nặng|máy giặt|xách")
_them("can", XEM, "chuyện giảm cân TikTok soi rất kỹ", "bỏ, chỉ tả dáng áo", _GIAM, r"thuốc giảm", tru=r"dầu mỡ|vết mỡ")
_them("dang", XEM, "nói đồ mặc làm đổi vóc dáng thì dễ bị tính là nói quá", "đổi thành «tôn dáng», «che khuyết điểm»",
      r"tạo (?:đường cong|vòng eo|eo)", r"(?:nâng|đôn) (?:ngực|mông)", r"(?:eo|bụng|đùi|người|dáng|bắp tay|hông|vòng \w+)\s+(?:\w+\s+)?(?:thon|gọn|nhỏ|xẹp)(?:\s+\w+)?\s+(?:ngay|tức thì|lập tức|liền)",
      r"(?:thon|gọn|ốm|gầy)\s+(?:người|dáng|eo|bụng|đùi)\s+(?:ngay|tức thì|lập tức|liền)", r"siết (?:eo|mỡ)", r"ép (?:mỡ|bụng)", r"hack (?:tuổi|cân)", r"cao thêm \d+",
      tru=r"giày|dép|đế|guốc|lót|gót|(?:nhìn|trông|cảm giác)(?: \w+)? (?:như )?cao thêm")
_them("tinhnang", XEM, "công dụng như chống nắng, kháng khuẩn phải có trên nhãn", "nhãn không ghi thì bỏ", r"kháng khuẩn", r"diệt khuẩn", r"chống (?:tia )?uv", r"chống tia cực tím", r"upf\s?\d*", r"khử mùi", r"chống nước", tin=True)

# ---- giá, khan hiếm, bịa chuyện
_them("gia", CAM, "bịa lý do giá rẻ, TikTok nêu đích danh là vi phạm", "nói đúng giá, đúng lý do giảm", r"lỗi\s+(?:hệ thống|giá|định giá)", r"(?:nhầm|sai|lộn)\s+giá", r"giá\s+(?:bị\s+)?(?:lỗi|nhầm)", r"giảm\s+ngoài ý muốn", r"bug giá")
_them("khan", XEM, "hối thúc, báo sắp hết thì phải đúng sự thật", "bỏ, hoặc chỉ nói khi thật sự sắp hết",
      r"(?:sắp|gần)\s+(?:cháy|hết)\s+hàng", r"cháy hàng", rf"chỉ còn\s+(?:đúng\s+)?{_SO}\s*(?:cái|chiếc|bộ|set|suất|đôi|sản phẩm|mẫu|hộp)", rf"còn\s+{_SO}\s+(?:cái|chiếc|bộ|suất|đôi)\s+cuối",
      r"số lượng (?:có hạn|giới hạn)", r"(?:chỉ|duy nhất)\s+(?:trong\s+)?hôm nay", r"hôm nay (?:thôi|là hết)", r"mai (?:là\s+)?(?:hết|tăng giá|về giá)", r"cơ hội cuối", r"(?:suất|slot) cuối", r"nhanh (?:tay )?kẻo (?:hết|lỡ)", r"flash\s?sale", tin=True)
_them("kho", XEM, "kể khó khăn để bán hàng mà không đúng thì bị tính là lừa người mua", "bỏ, nói thẳng sản phẩm", r"phá sản", r"vỡ nợ", r"cứu (?:shop|em|mình) với", r"giải cứu (?:shop|em|mình|kho|hàng|xưởng|nông sản)", r"xả lỗ", r"bán lỗ", r"cắt lỗ", r"lỗ vốn",
      r"đóng cửa (?:tiệm|shop|kho)", r"dẹp tiệm", r"giải nghệ", r"trả mặt bằng", tin=True)
_them("uudai", XEM, "ưu đãi không có trong thông tin sản phẩm", "bỏ, hoặc chỉ nói ưu đãi được đưa",
      r"giờ vàng", r"giá (?:sập sàn|huỷ diệt|xưởng|sỉ|tận xưởng|tại xưởng)", r"tại xưởng", r"voucher", r"mã giảm(?: giá)?", r"cod", r"đồng kiểm", r"kiểm tra hàng (?:trước|thoải mái)", tin=True, ai=True)
_them("khach", XEM, "lời khen của khách, số đã bán phải có thật", "bỏ câu này", rf"đã bán(?: được)?(?: hơn)? \d[\d.,]*", r"(?:hàng (?:ngàn|nghìn|trăm|triệu|vạn)|\d[\d.,]*k?\+?) (?:khách|người|chị em|lượt|đơn)(?: \w+)? (?:mua|chốt|tin dùng|đặt|khen|yêu thích)",
      r"hàng (?:ngàn|nghìn|trăm|triệu|vạn) (?:khách|đơn|người|chị em)", tin=True)
_them("khach", XEM, "AI tự bịa trải nghiệm hoặc lời khen", "bỏ câu này", rf"(?:mình|em|tớ|tôi) (?:đã |từng )?(?:dùng|mặc|xài|mua|đi) (?:\w+ ){{0,3}}{_SO} (?:ngày|tuần|tháng|năm|lần)", r"(?:khách|ai)(?: \w+)? cũng (?:khen|mê|mua lại|hỏi)", r"(?:review|đánh giá) (?:5|năm) sao",
      r"(?:được|khách) (?:khen|yêu thích)", r"bán chạy", r"hot trend", r"đang hot", tin=True, ai=True)

# ---- kéo khách ra ngoài, tặng quà
_them("ngoai", CAM, "nhắc nền tảng khác, TikTok tính là kéo khách ra ngoài", "bỏ, chỉ mời bấm vào giỏ hàng", _SAN)
_them("ngoai", CAM, "có cách liên hệ hoặc đường dẫn ra ngoài TikTok Shop", "bỏ, chỉ mời bấm vào giỏ hàng",
      r"https?://\S+", r"www\.\S+", r"[\w-]+\.(?:com|vn|net|shop|store|me|link|info|asia)(?:/\S*)?", r"[\w.+-]+@[\w-]+\.\w+", r"(?:\+?84|0)(?:[\s.\-]?\d){8,10}",
      r"(?:(?:không|một|hai|ba|bốn|năm|sáu|bảy|tám|chín)[\s,]+){8,}(?:không|một|hai|ba|bốn|năm|sáu|bảy|tám|chín)", r"(?:quét\s+)?(?:mã\s+)?qr(?:\s+code)?", r"link (?:ở|trong|dưới|tại|trên)\s+(?:bio|tiểu sử|trang cá nhân|mô tả|bình luận|cmt|comment)",
      r"(?:link )?bio", r"inbox", r"ib", r"hotline", r"(?:để lại|gọi|cho xin|qua|nhắn|liên hệ) (?:\w+ ){0,2}(?:số điện thoại|sđt)", r"(?:số điện thoại|sđt)\s*(?:[:\d]|của|shop|mình|em|là)", r"chuyển khoản", r"số tài khoản", r"stk", r"momo", r"(?:cmt|comment|bình luận)\b[^.!?\n]{0,20}(?:đặt hàng|để mua|chốt đơn|gửi link|nhận link)")
_them("ngoai", XEM, "mời mua ở cửa hàng ngoài, dễ bị tính là giao dịch ngoài giỏ hàng", "đổi thành «bấm vào giỏ hàng»", r"ghé (?:shop|cửa hàng|tiệm|store)", r"địa chỉ (?:shop|cửa hàng|tiệm)\s*(?:[:\d]|ở|tại|là|mình|em)", r"đến (?:shop|cửa hàng|tiệm)", r"số điện thoại", r"sđt",
      r"đặt cọc", r"mua ở ngoài", r"kết bạn")
_them("ngoai", XEM, "lời mời phải dẫn về giỏ hàng", "đổi thành «bấm vào giỏ hàng»", r"nhắn (?:tin )?(?:cho )?(?:shop|mình|em)", ai=True)
_them("qua", CAM, "đổi quà lấy theo dõi, thả tim, bình luận, TikTok cấm", "bỏ câu này", r"(?:follow|theo dõi|like|thả tim|share|chia sẻ|bình luận|comment|cmt)\b[^.!?\n]{0,35}?(?:nhận|tặng|trúng|được|mở|lấy)\s+(?:ngay\s+)?(?:quà|voucher|mã|tiền|thưởng|free|miễn phí|deal|ưu đãi)",
      r"(?:nhận|tặng|lấy|mở)\s+(?:quà|voucher|mã|tiền|thưởng|deal|ưu đãi)\b[^.!?\n]{0,25}?(?:khi|cho ai|chỉ cần)\s+(?:\w+\s+)?(?:follow|theo dõi|like|thả tim|share|chia sẻ|bình luận|comment|cmt)")
_them("qua", CAM, "trò chơi may rủi, tặng tiền, TikTok cấm trong video", "bỏ câu này", r"quay số", r"bốc thăm", r"rút thăm", r"trúng (?:thưởng|quà|giải)", r"vòng quay(?: may mắn)?", r"give\s?away", r"mini\s?game", r"(?:tặng|phát|nhận) tiền (?:mặt|miễn phí|thưởng)", r"nhận thưởng")

# ---- hãng, hàng giả, chê người khác
_them("hang", XEM, "chỉ shop Mall hoặc được hãng uỷ quyền mới được nói", "không phải thì bỏ", r"chính hãng", r"authentic", r"(?:hàng\s+)?auth", r"uỷ quyền", r"flagship", r"mall", r"đại lý (?:cấp|chính thức|độc quyền)", r"nhà phân phối (?:chính thức|độc quyền)", r"(?:hàng )?độc quyền", tin=True)
_them("gia_mao", CAM, "từ ngữ hàng giả, hàng nhái", "bỏ, tả kiểu dáng của chính sản phẩm", r"super\s?fake", r"fake", r"replica", r"rep\s*1\s?[:\-]\s?1", r"hàng\s+(?:nhái|giả|rep|dựng)", r"like\s+auth", r"dupe", r"giống\s+(?:y\s+|hệt\s+|y hệt\s+)?(?:hàng\s+)?(?:hãng|auth)", tru=r"(?:không|chẳng|tránh)\s+(?:phải\s+)?(?:hàng\s+)?(?:fake|giả|nhái)")
_them("gia_mao", CAM, "mượn tên hãng khác để bán", "bỏ tên hãng, tả kiểu dáng", rf"(?:kiểu|giống|style|form|dáng|phong cách|mẫu|cảm hứng(?: từ)?)\s+(?:của\s+)?(?:{_THUONG_HIEU})")
_them("hieu", XEM, "nhắc tên hãng khác khi chưa được phép", "bỏ tên hãng nếu shop không bán chính hãng đó", _THUONG_HIEU, tin=True)
_them("che", CAM, "chê shop khác, hàng khác", "bỏ, chỉ nói về sản phẩm của mình", r"(?:shop|bên|chỗ|hãng|nơi|hàng|tiệm|sàn)\s+(?:khác|kia)\b[^.!?\n]{0,30}?(?:đắt|mắc|dỏm|lừa|kém|tệ|rởm|giả|chặt|chém|hét|xấu|không bằng|thua|đểu)", r"hàng chợ", r"đừng mua (?:ở|của|hàng|bên)", r"chặt chém",
      r"(?:đắt|kém|xấu|dỏm|đểu)\s+(?:như\s+)?(?:shop|bên|chỗ|hàng|hãng)\s+(?:khác|kia)")
_them("che", XEM, "so với nơi khác thì phải có bằng chứng", "bỏ phần so sánh", r"(?:rẻ|tốt|đẹp|xịn|hơn)\s+hơn\s+(?:shop|bên|chỗ|hãng|nơi|hàng|tiệm|sàn|ngoài|siêu thị|thị trường|trung tâm)", r"hơn (?:hẳn )?(?:shop|bên|chỗ|hãng|hàng) (?:khác|kia)")

# ---- lời lẽ, hàng cấm
_them("tuc", CAM, "lời tục, xúc phạm", "bỏ", r"đụ\w*", r"địt", r"đéo", r"cặc", r"lồn", r"buồi", r"đĩ", r"điếm", r"vcl", r"vkl", r"vãi (?:lồn|l|cứt|đái)", r"clm", r"cmm", r"đ[ck]?m", r"dcm", r"dkm", r"clgt", r"mẹ mày", r"bố mày", r"khốn nạn",
      r"mất dạy", r"chó má", r"đồ (?:chó|ngu|đần)", r"(?:thằng|con) (?:ngu|đần|chó|điên|óc chó)", r"ngu (?:ngốc|dốt|như)", r"fuck\w*", r"shit", r"bitch", r"mọi rợ", r"tàu khựa", r"tạp chủng", r"thiểu năng")
_them("tuc", XEM, "tiếng lóng dễ bị coi là thô tục", "đổi từ lịch sự hơn", r"vãi(?: \w+)?", r"đếch", r"vl", r"wtf", r"bà nội nó", r"mẹ nó", tru=r"rơi vãi|vung vãi|gieo vãi|vãi ra|bà vãi")
_them("gợi", CAM, "lời gợi dục", "bỏ, tả chất vải, kiểu dáng", r"khiêu dâm", r"kích dục", r"gợi dục", r"khiêu gợi", r"kích thích (?:ham muốn|sinh lý)", r"làm tình", r"tình dục", r"thủ dâm", r"nứng", r"dâm\w*", r"khoe (?:hàng|ngực|núm|mông|thân)", r"lộ núm", r"khoả thân", r"(?:ảnh|clip|chụp) nude",
      r"cởi truồng", r"chuyện ấy", r"phòng the", r"18\+", r"sex")
_them("gợi", XEM, "từ gợi cảm dễ bị soi, nhất là đồ ngủ, đồ bơi", "đổi thành «nữ tính», «tôn dáng»", r"sexy", r"gợi cảm", r"nóng bỏng", r"mlem", r"thả rông", r"bốc lửa", r"cởi đồ", r"lộ (?:hàng|ngực|mông)")
_them("nhuc", CAM, "chê ngoại hình, TikTok cấm", "nói về dáng áo, ví dụ «form rộng, che bụng»", r"(?:béo|mập|to|xấu|lùn)\s+thấy ghê", r"(?:béo|mập|to|xấu|lùn|đi)\s+(?:\w+\s+)?như (?:con |cái )?(?:heo|lợn|voi|vịt|trâu|bò|lu|thùng phi)", r"béo (?:ú|ị|phì)", r"mập ú", r"lùn tịt", r"xấu xí", r"xấu đau đớn", r"đồ (?:béo|xấu|lùn)", r"con (?:béo|lùn|mập)", r"mẹ sề", r"đùi (?:voi|heo)",
      r"da (?:đen thui|đen nhẻm|trâu)", r"nhà quê", r"hai lúa")
_them("camban", CAM, "hàng cấm hoặc việc bị cấm quảng cáo", "bỏ", r"thuốc lá", r"vape", r"cần sa", r"ma tuý", r"cá độ", r"cờ bạc", r"cá cược", r"casino", r"nhà cái", r"viagra", r"thuốc phá thai", r"đa cấp", r"việc nhẹ lương cao", r"làm giàu nhanh", r"tự tử", r"tự sát", tru=r"(?:mùi|khử|ám|không|cai) (?:\w+ )?thuốc lá")

_AN = re.compile("[\u200b-\u200f\u2060\ufeff\u00ad]")
_DOI = str.maketrans("01345@$!€", "oieasasie")
_NE = _tu(_SAN.replace("|web", "").replace("|tiki", "").replace("|insta", ""), r"gi[aả]m c[aâ]n", r"tan m[oỡ]", r"tr[iị] m[uụ]n", r"r[eẻ] nh[aấ]t", r"t[oố]t nh[aấ]t", r"ch[ií]nh h[aã]ng", r"super\s?fake", r"replica", _THUONG_HIEU.replace("|lv", ""))
_CO_DAU = re.compile("[à-ỹđ]", re.I)


def _go_ne(t):
    """Gỡ kiểu viết lách để né lọc: «z.a.l.o», «s h o p e e», «sh0pee»."""
    t = _AN.sub("", t)
    t = re.sub(r"(?<=\w)[.\-_*·•|~+'](?=\w)", "", t)
    t = re.sub(r"(?<!\w)(?:\w ){3,}\w(?!\w)", lambda m: m.group().replace(" ", ""), t)
    return re.sub(r"[\w@$!€]*[\w@$€]", lambda m: m.group().translate(_DOI) if re.search(r"[^\W\d_]", m.group()) and re.search(r"[\d@$!€]", m.group()) else m.group(), t)


def _chu_ne(t, cum):
    """Chỗ viết lách đúng như người dùng gõ: «zalo» -> «z.a.l.o»."""
    m = re.search(r"[\W_]*".join("[" + re.escape({"o": "o0", "i": "i1!", "e": "e3€", "a": "a4@", "s": "s5$"}.get(c, c)) + "]" for c in cum.lower() if not c.isspace()), t, re.I)
    return m.group() if m else cum


@functools.lru_cache(maxsize=20000)
def soi(chu, nguon="", ai=False):
    """Các chỗ vướng quy định trong chu, nặng trước nhẹ sau. nguon: thông tin sản phẩm người bán đưa. ai=True: soi bài AI viết, kỹ hơn."""
    t, n = chuan(chu), chuan(nguon)
    if not t.strip():
        return ()
    ra, cho = [], []                                               # cho: các khoảng chữ đã báo, để một chỗ không báo hai lần
    for l in sorted(LUAT, key=lambda l: l.muc != CAM):
        if l.ai and not ai or l.tin and n and l.mau.search(n):
            continue
        for m in l.mau.finditer(t):
            a, b = m.span()
            if l.tru and l.tru.search(t[max(0, a - 22):b + 22]) or any(a < y and x < b for x, y in cho):
                continue
            cho.append((a, b))
            ra.append((l.muc != CAM, a, Loi(l.ma, l.muc, " ".join(chu[a:b].split()) if len(chu) == len(t) else " ".join(m.group().split()), l.vi_sao, l.sua)))
    lo = {x.group().lower() for x in _NE.finditer(t)}
    for m in _NE.finditer(_go_ne(t)):
        if m.group().lower() not in lo and not any(x[2].ma == "ne" for x in ra):
            ra.append((False, len(t), Loi("ne", CAM, _chu_ne(t, m.group()), "viết lách chữ để né bộ lọc, TikTok phạt như viết thẳng", "bỏ hẳn từ này")))
    if len(t.split()) >= 5 and not _CO_DAU.search(t) and re.search(r"[a-z]", t, re.I):
        ra.append((True, len(t), Loi("dau", XEM, "", "chữ không dấu nên app không soi được", "gõ lại có dấu")))
    gon = {}
    for _, _, x in sorted(ra, key=lambda x: x[:2]):
        gon.setdefault((x.ma, x.cum.lower()), x)
    return tuple(gon.values())


def khoa(x):
    """Tên của một chỗ vướng, để nhớ rằng người dùng đã xem và vẫn muốn dùng."""
    return f"{x.ma}|{x.cum.lower()}"


QUY_DINH = """Quy định TikTok Shop cho video gắn giỏ hàng. Bài vi phạm sẽ bị loại, nên tránh hẳn chứ đừng viết sát ranh giới.
- Không so sánh nhất hay tuyệt đối: «nhất», «số 1», «top 1», «duy nhất», «hàng đầu», «vô đối», «100%» (trừ thành phần vải người bán đưa), «cam kết», «đảm bảo», «tuyệt đối», «vĩnh viễn».
- Không nói chữa, trị, ngăn, giảm bệnh hay khuyết điểm: mụn, nám, thâm, sẹo, nếp nhăn, rụng tóc, đau nhức. Không nói làm trắng da. Không hứa hiệu quả sau mấy ngày, «ngay lập tức», «tức thì».
- Không nói quần áo hay sản phẩm làm giảm cân, giảm mỡ, «hack 5kg», tăng vòng 1, tạo đường cong. Được nói «tôn dáng», «che bụng», «nhìn gọn».
- Giá và ưu đãi chỉ lấy đúng thông tin được đưa. Không bịa lý do rẻ như «lỗi giá», «nhầm giá», «xả lỗ», «phá sản». Không bịa sắp hết hàng, chỉ hôm nay, chỉ còn vài cái, flash sale, voucher.
- Không nhắc nền tảng khác, trang web, số điện thoại, mã QR, link ngoài, inbox, chuyển khoản. Chỉ mời bấm vào giỏ hàng.
- Không đổi quà lấy theo dõi, thả tim, bình luận, chia sẻ. Không quay số, bốc thăm, tặng tiền.
- Không nói «chính hãng», «authentic», «độc quyền» và không nhắc tên hãng khác, trừ khi người bán đưa. Không có từ ngữ hàng nhái.
- Không chê shop khác hay hàng khác. Không bịa lời khen của khách, số đã bán, trải nghiệm bản thân, lời khuyên của bác sĩ hay chuyên gia.
- Không lời tục, không gợi dục, không chê ngoại hình người xem.
- Không viết lách để né, như chèn dấu chấm hay thay chữ bằng số."""
