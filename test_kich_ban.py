"""Thử phần nhiều kịch bản: tách chữ, đọc file, chọn video (không cần giọng, không mở cửa sổ)."""
import itertools, os, random, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool"))
import kich_ban as K, mixer as M, engine as E
dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them and not dung else ""), flush=True)


def tach(ten, chu, muon):
    r = K.tach(chu); kt(ten, r == muon, repr(r))


tach("dòng trống ngăn cách, xuống dòng trong kịch bản vẫn là một", "Chị em ơi\nVáy này đẹp lắm\nmua ngay.\n\n\nCái thứ hai.\n", ["Chị em ơi. Váy này đẹp lắm mua ngay.", "Cái thứ hai."])
tach("không có dòng trống: mỗi dòng một cái", "Câu một.\nCâu hai.\r\nCâu ba.", ["Câu một.", "Câu hai.", "Câu ba."])
tach("Kịch bản 1, 2 kiểu ChatGPT, có mốc giây, gạch ngang", "Dưới đây là 2 kịch bản:\n\n**Kịch bản 1 (15s): Váy ngủ lụa**\n\n[0-3s] Chị em ơi!\n\n(3s - 15s) Mua ngay nhé.\n\n---\n### Kịch bản 2\nHôm nay sale to.", ["Chị em ơi! Mua ngay nhé.", "Hôm nay sale to."])
tach("lời đọc nằm ngay sau Kịch bản 1", "KB1: Chỉ còn 99k thôi.\nKB2: Mua một tặng một.", ["Chỉ còn 99k thôi.", "Mua một tặng một."])
tach("số thứ tự 1. 2. 3. không đọc", "1. Áo đẹp.\n2. Quần xinh.\n3) Váy sang.", ["Áo đẹp.", "Quần xinh.", "Váy sang."])
tach("số trong câu giữ nguyên", "99.000 đồng thôi.\n2 cái giá rẻ.", ["99.000 đồng thôi.", "2 cái giá rẻ."])
tach("câu có chữ kịch bản 2 giữa lời không bị cắt", "Kịch bản 2 này hay lắm.\nCâu sau.", ["Kịch bản 2 này hay lắm.", "Câu sau."])
tach("chép từ Excel, ô nhiều dòng", '"Dòng một\nDòng hai có ""ngoặc"""\nÔ thứ hai', ['Dòng một. Dòng hai có "ngoặc"', "Ô thứ hai"])
tach("chép 2 cột từ Excel thì lấy cột chữ", "1\tVáy ngủ mềm mịn.\n2\tÁo khoác ấm áp.", ["Váy ngủ mềm mịn.", "Áo khoác ấm áp."])
tach("trống, toàn dấu", " \n\n---\n *** \n", []); tach("dấu nhấn * giữ nguyên", "Vải *siêu mềm* luôn.", ["Vải *siêu mềm* luôn."])
D = tempfile.mkdtemp(); import openpyxl
wb = openpyxl.Workbook(); w = wb.active; [w.append(x) for x in (["STT", "Kịch bản", "Ghi chú rất là dài dòng để thử"], [1, "Áo\nđẹp lắm.", "x" * 90], [2, None, "y" * 90], [3, "Quần xinh.", ""])]; wb.save(D + "/a.xlsx")
kt("Excel có cột Kịch bản", K.doc_file(D + "/a.xlsx") == ["Áo đẹp lắm.", "Quần xinh."], str(K.doc_file(D + "/a.xlsx")))
wb = openpyxl.Workbook(); w = wb.active; [w.append(x) for x in (["a1", "Chị em ơi mua ngay kẻo hết."], ["a2", "Giảm giá sốc hôm nay thôi."])]; wb.save(D + "/b.xlsx")
kt("Excel không tiêu đề: cột chữ dài nhất", K.doc_file(D + "/b.xlsx") == ["Chị em ơi mua ngay kẻo hết.", "Giảm giá sốc hôm nay thôi."])
open(D + "/c.csv", "w", encoding="utf-8-sig", newline="").write('ma,noi dung\n1,"Đẹp, rẻ."\n2,Bền.\n'); kt("CSV", K.doc_file(D + "/c.csv") == ["Đẹp, rẻ.", "Bền."])
open(D + "/d.txt", "w", encoding="utf-16").write("Một.\n\nHai."); kt("TXT unicode của Notepad", K.doc_file(D + "/d.txt") == ["Một.", "Hai."])
# chọn video: so với cách thử hết mọi khả năng
r, sai = random.Random(5), 0
for _ in range(400):
    can = [round(r.uniform(10, 25), 1) for _ in range(r.randint(1, 5))]; co = [(str(i), round(r.uniform(9, 28), 1)) for i in range(r.randint(0, 6))]; du = r.choice([0.5, 2, 5])
    x = K.chon(can, co, du); dung = [i for i in x if i is not None]
    ok = len(set(dung)) == len(dung) and all(i is None or can[k] - .031 <= co[i][1] <= can[k] + du + .031 for k, i in enumerate(x))
    nhat = max(sum(co[i][1] >= can[k] - .03 and co[i][1] <= can[k] + du + .03 for k, i in enumerate(p) if i is not None) for p in itertools.permutations(list(range(len(co))) + [None] * len(can), len(can)) if True) if len(co) + len(can) <= 7 else None
    sai += not ok or nhat is not None and len(dung) != nhat
kt("400 lần chọn ngẫu nhiên: không dùng trùng, đúng khoảng, ghép được nhiều nhất", not sai, f"sai {sai}")
kt("ưu tiên video sát nhất", K.chon([12.0], [("a", 14.9), ("b", 12.4), ("c", 11.9)], 3) == [1])
u = [0] * 12; pc = [(f"v{i // 4}", i % 4 * 3.0, 3.0) for i in range(12)]; c = dict(E.DEFAULT_CFG, mix_count=1)
v = [M.plan(pc, dict(c, mix_len=t), random.Random(1), used=u)[0] for t in (11.3, 14.2)]
kt("ghép đoạn: đúng số giây, hai video không trùng đoạn khi còn đủ nguồn", [round(sum(f for _, _, f in x) / M.FPS, 1) for x in v] == [11.3, 14.2] and not {x[:2] for x in v[0]} & {x[:2] for x in v[1]})
kt("cài đặt mặc định hợp lệ, cách ghép mặc định có trong danh sách", K.check(c) is None and E.DEFAULT_CFG["kb_cach"] in K.CACH)
print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
