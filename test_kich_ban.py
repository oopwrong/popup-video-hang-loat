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
kt("cài đặt mặc định hợp lệ, mặc định không ghép thêm video", K.check(c) is None and E.DEFAULT_CFG["kb_ghep"] is False)
# đọc tiết kiệm: 50 kịch bản, 29 video như máy người dùng. Phải gắn được nhiều bằng khi đọc hết, mà không đọc cái chắc chắn không vừa
import voice as V
VD = [8.1, 9.6, 12.9, 12.9, 13.1, 13.1, 14.4, 15.0, 15.1, 15.6, 16.6, 18.1, 19.4, 19.4, 21.2, 21.4, 21.4, 23.5, 23.6, 23.7, 24.2, 25.8, 27.0, 28.9, 29.5, 29.7, 31.4, 34.1, 45.5]
VO = [10.4, 10.5, 10.7, 11.1, 11.2, 11.9, 12.0, 12.1, 12.1, 12.7, 13.3, 14.2, 15.1, 15.5, 16.3, 16.8, 17.2, 17.4, 18.2, 19.3, 19.7, 20.8, 27.1, 28.3, 28.6, 28.9, 29.1, 29.1, 29.6, 29.9, 30.6, 30.9, 31.0, 32.1, 32.8, 33.0, 37.6, 39.3, 39.4, 41.7, 42.0, 45.9, 46.1, 46.5, 46.9, 49.2, 49.2, 49.4, 50.9, 51.0]
def thu(vo, vd, seed, co_san=(), **them):
    r = random.Random(seed); vo = vo[:]; r.shuffle(vo); lech = [r.uniform(.92, 1.11) for _ in vo]; doc = []; cfg = dict(E.DEFAULT_CFG, voice_at=0.0, **them); bang = {}
    V.clean, V.estimate = lambda t, n=False: t, lambda t, c: vo[int(t)] / lech[int(t)]; V.measured = lambda t, c: vo[int(t)] if int(t) in co_san else None
    V.synth = lambda t, c, stop=None: (doc.append(int(t)), ("", vo[int(t)]))[1]; E.probe = lambda p: (0, 0, vd[int(p)]); K.M.loc = lambda src, c, stop: (src, "")
    ra, h, ghi = K.lam(cfg, [str(i) for i in range(len(vo))], [str(i) for i in range(len(vd))], set(), "", "", lambda: False, lambda i, g, c, t: i is None or bang.update({i: (g, c, t)}))
    het = sum(x is not None for x in K.chon([v + E.VOICE_DUOI for v in vo if cfg["kb_min"] - K.LECH <= v <= cfg["kb_max"] + K.LECH], [(str(i), d) for i, d in enumerate(vd)], cfg["kb_du"]))
    dung = all(vo[i] + .47 <= vd[int(p)] <= vo[i] + .53 + cfg["kb_du"] for i, p in ra) and len({p for _, p in ra}) == len(ra); return ra, h, ghi, doc, bang, het, dung, vo
K_ = [thu(VO, VD, s) for s in range(40)]
kt("50 kịch bản, 29 video: gắn được nhiều bằng khi đọc hết, 40 thứ tự khác nhau", all(len(x[0]) >= x[5] - 1 and x[6] for x in K_) and sum(len(x[0]) == x[5] for x in K_) >= 34, f"đủ {sum(len(x[0]) == x[5] for x in K_)}/40, hụt nhiều nhất {max(x[5] - len(x[0]) for x in K_)}")
kt("không đọc hết 50 cái, không đọc cái nào hai lần", all(len(set(x[3])) == len(x[3]) < 45 for x in K_), f"đọc {min(len(x[3]) for x in K_)}–{max(len(x[3]) for x in K_)} cái; {sum(sum(x[7][i] for i in x[3]) for x in K_) / 40:.0f}/{sum(VO):.0f} giây tiếng")
x = K_[0]; kt("kịch bản dư ghi là bỏ, không tính là lỗi, có báo tổng số", x[1] == 0 and sum(b[2] == "bo" for b in x[4].values()) == 50 - len(x[0]) and f"Bỏ {50 - len(x[0])} kịch bản" in x[2], x[2])
x = thu(VO, VD, 3, co_san=range(50)); kt("đã đọc sẵn cả 50 thì chia tối ưu", len(x[0]) == x[5], f"{len(x[0])}/{x[5]}")
x = thu([12.0, 20.0], [12.6, 13.0, 13.5, 21.0, 22.0], 1, kb_lan=2); kt("ít kịch bản hơn video, cho gắn 2 lần: mỗi kịch bản vào 2 video khác nhau", len(x[0]) == 4 and sorted(i for i, _ in x[0]) == [0, 0, 1, 1] and x[6])
x = thu([4.0, 80.0, 12.0], [12.6, 5.0, 81.0], 1); kt("kịch bản chắc chắn quá ngắn, quá dài thì báo đỏ mà không đọc", x[1] == 2 and [x[7][i] for i in x[3]] == [12.0] and len(x[0]) == 1)

print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
