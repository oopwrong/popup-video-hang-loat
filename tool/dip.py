"""Mùa và dịp mua sắm theo ngày viết bài, để nội dung hợp thời điểm mà không gắn cứng vào Tết.
Trong mỗi lô chỉ một nửa số video được nói tới dịp, nửa còn lại viết kiểu dùng quanh năm, nên qua dịp vẫn đăng được."""
from datetime import date

TET = {2026: (2, 17), 2027: (2, 6), 2028: (1, 26), 2029: (2, 13), 2030: (2, 2), 2031: (1, 23), 2032: (2, 11), 2033: (1, 31), 2034: (2, 19), 2035: (2, 8)}         # mùng một theo lịch Việt Nam
TRUNG_THU = {2026: (9, 25), 2027: (9, 15), 2028: (10, 3), 2029: (9, 22), 2030: (9, 12)}

# (từ tháng/ngày, tới tháng/ngày, dịp, người mua đang nghĩ gì). Tết và Trung thu theo âm lịch nên tính riêng.
_NAM = [((2, 7), (2, 14), "Valentine 14/2", "chọn quà vừa túi tiền, món mặc đi chơi"),
        ((2, 20), (3, 8), "ngày 8/3", "quà cho mẹ, cho bạn, hoặc tự thưởng cho mình"),
        ((4, 10), (5, 2), "nghỉ lễ 30/4", "đồ đi biển, đi chơi xa, món gọn nhẹ dễ xếp vali"),
        ((5, 3), (7, 31), "mùa hè", "trời nóng, cần món mát, nhẹ, nhanh khô, đồ mặc nhà, đi du lịch"),
        ((8, 1), (9, 6), "mùa tựu trường", "đồ đi học, đi làm lại, sắp xếp góc học tập"),
        ((10, 1), (10, 20), "ngày 20/10", "quà cho mẹ, cho bạn, hoặc tự thưởng cho mình"),
        ((10, 21), (11, 30), "cuối thu", "miền Bắc bắt đầu se lạnh, miền Nam vẫn nóng, nên đừng nói chung là trời lạnh"),
        ((12, 1), (12, 25), "Giáng sinh và tiệc cuối năm", "đồ đi chơi, đi tiệc, quà nhỏ")]


def dip(ngay=None):
    """(tên dịp, người mua đang nghĩ gì) hợp với ngày này, không có dịp nào thì ("", "")."""
    n = ngay or date.today()
    if n.year in TET:
        con = (date(n.year, *TET[n.year]) - n).days
        if 0 >= con >= -14:
            return "đầu năm mới", "đi chùa, đi chơi xuân, gặp bạn bè, đi làm lại"
        if 0 < con <= 14:
            return "sát Tết", "món còn thiếu cho mấy ngày Tết, đồ mặc đi chúc Tết. Không hứa giao kịp Tết"
    sau = next((date(y, *TET[y]) for y in (n.year, n.year + 1) if y in TET and date(y, *TET[y]) > n), None)
    if sau and (sau - n).days <= 45:
        return "chuẩn bị Tết", "sắm đồ mặc Tết, chụp ảnh Tết, quà biếu, dọn và trang trí nhà"
    if n.year in TRUNG_THU and 0 <= (date(n.year, *TRUNG_THU[n.year]) - n).days <= 25:
        return "Trung thu", "đồ đi chơi, chụp ảnh, quà biếu"
    return next(((ten, nghi) for a, b, ten, nghi in _NAM if a <= (n.month, n.day) <= b), ("", ""))


def dan(theo_dip, ngay=None):
    """Câu dặn AI cho một video. theo_dip=False: viết kiểu dùng quanh năm."""
    ten, nghi = dip(ngay) if theo_dip else ("", "")
    if not ten:
        return ("Thời điểm: viết kiểu dùng quanh năm, đăng tháng nào cũng hợp. Không nhắc lễ, Tết, mùa hay thời tiết, trừ khi chính món hàng làm ra cho dịp đó.")
    return (f"Thời điểm: đang là lúc {ten}, người mua hay nghĩ tới: {nghi}. Chỉ nói tới dịp này nếu món hàng thật sự hợp, và chỉ một lần, qua một cảnh cụ thể. "
            "Món không liên quan thì bỏ qua dịp, nói nhu cầu hằng ngày. Được gọi tên dịp, nhưng không nói còn mấy ngày, không nói «hôm nay», vì video còn đăng dài ngày.")
