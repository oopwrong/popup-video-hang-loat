"""Thử bước AI đọc lại bài rồi viết lại bài yếu, không gọi mạng. python test_doc_lai.py"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool")); sys.stdout.reconfigure(encoding="utf-8")
import engine as E, viet_ai as AI
dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + ("" if dung else f"  ({them})"))


CU, MOI, BIA = "Đồ ở nhà cũng cần chọn kỹ. Set này 89k, xem giỏ hàng nha.", "Sáng ngủ dậy lưng quần in nguyên vằn. Set này lưng chun bản to, 89k, xem giỏ hàng nha.", "Sáng ngủ dậy lưng quần in vằn. Set này 59k, xem giỏ hàng nha."
AI.khung_hinh = lambda *a: []; goi, tra = [], []; that = AI._hoi_gemini


def gia(key, ma, hinh, de, sua, khuon, stop, bao, he=None):
    goi.append(("chấm" if he else "viết", de, sua)); x = tra.pop(0)
    if isinstance(x, Exception): raise x
    if callable(x): x = x(de)
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False), "", 1000, 100, {"goc": len(goi)}


AI._hoi_gemini = gia; bai = lambda v: {"nhap": ["a"], "chon": "a", "voice": v, "tu_soi": [], "hinh": []}
diem = lambda **d: (lambda de: {"bai": [{"ma": f"B{i}", "loi": "câu mở chung chung", **dict.fromkeys(AI._MUC, d["moi"] if (MOI in b or BIA in b) else d["cu"])} for i, b in enumerate(de.split("<bai ma=")[1:], 1)]})
GEM = next(m for m in AI.MODELS if AI.MODELS[m][0] == "gemini"); tin = {"sp": "Set đồ bộ, lưng chun bản to, giá 89k", "tu": "", "mau": "", "chu_thich": ""}


def viet(*t, cham=True, stop=None, **k):
    goi.clear(); tra[:] = t; bao = []; r = AI.viet("AIza-x", GEM, "v", 8, tin, {"voice": ("lời đọc", 100, None)} if "o" not in k else k["o"], lambda ra: [], stop=stop, bao=bao.append, tu_cham=cham); return r[0].get("voice"), [g[0] for g in goi], r[1], bao


v, g, t1, b = viet(bai(CU), diem(cu=7, moi=7)); kt("bài khá: đọc lại một lượt rồi dùng luôn", (v, g) == (CU, ["viết", "chấm"]), (v, g)); kt("đang đọc lại thì báo cho người dùng biết", "AI đang đọc lại…" in b, b)
v, g, t2, b = viet(bai(CU), diem(cu=3, moi=8), bai(MOI), diem(cu=3, moi=8)); kt("bài yếu: viết lại một lần, hay hơn thì thay", (v, g) == (MOI, ["viết", "chấm", "viết", "chấm"]), (v, g)); kt("lượt viết lại nói rõ câu dở, kèm đúng bài cũ", "câu mở chung chung" in goi[2][2][0][1] and goi[2][2][0][0] == {"goc": 1}, goi[2][2]); kt("tiền tính đủ cả lượt đọc lại", t2 > t1 > 0, (t1, t2))
kt("đổi chỗ hai bài ngẫu nhiên mà không bao giờ lấy nhầm", all(viet(bai(CU), diem(cu=3, moi=m), bai(MOI), diem(cu=3, moi=m))[0] == dung for m, dung in ((8, MOI), (2, CU), (3, CU)) for _ in range(12)))
v, g, *_ = viet(bai(CU), diem(cu=3, moi=9), bai(BIA)); kt("bài viết lại mà sai giá thì bỏ, giữ bài cũ", (v, g) == (CU, ["viết", "chấm", "viết"]), (v, g))
v, g, *_ = viet(bai(CU), diem(cu=3, moi=9), "không phải JSON"); kt("bài viết lại hỏng định dạng thì giữ bài cũ", v == CU, v)
for ten, x in (("chấm trả về linh tinh", "xin chào"), ("chấm thiếu bài", {"bai": []}), ("chấm thiếu mục", {"bai": [{"ma": "B1", "loi": "x"}]}), ("chấm hết lượt gọi", AI.AIError("hết lượt", True)), ("chấm quá giờ", AI.AIError("quá lâu"))):
    v, g, *_ = viet(bai(CU), x); kt(f"{ten}: vẫn dùng bài đã đạt, không gọi thêm", (v, len(g)) == (CU, 2), (v, g))
v, g, *_ = viet(bai(CU), diem(cu=3, moi=9), AI.AIError("mất mạng")); kt("đang viết lại mà mất mạng: giữ bài cũ", v == CU, v)
v, g, *_ = viet(bai(CU), cham=False); kt("không bật thì không đọc lại", g == ["viết"], g)
v, g, *_ = viet({"start_title": "Set 89k", "tu_soi": [], "hinh": []}, o={"start_title": ("tiêu đề", 30, None)}); kt("chỉ viết chữ trên hình, không có lời đọc: không đọc lại", g == ["viết"], g)
dung = []; n = [0]
def bam_dung(): n[0] += 1; return n[0] > 1
try: viet(bai(CU), diem(cu=3, moi=9), stop=bam_dung)
except E.Stopped: dung.append(1)
kt("bấm Dừng lúc đang đọc lại thì dừng ngay", dung and len(goi) == 1, (dung, len(goi)))
d = lambda a, b, c, r, m=7: dict(zip(AI._MUC, (a, b, c, r, m))); kt("ngưỡng bài yếu", AI.bai_yeu(d(4, 9, 9, 9)) and AI.bai_yeu(d(9, 9, 9, 4)) and AI.bai_yeu(d(5, 5, 4, 5, 5)) and AI.bai_yeu(d(9, 9, 9, 9, 3)) and not AI.bai_yeu(d(5, 5, 5, 5, 5)))
kho = lambda de: {"bai": [{"ma": f"B{i}", "loi": "x", **(d(9, 9, 9, 3) if MOI in b else d(3, 3, 3, 6))} for i, b in enumerate(de.split("<bai ma=")[1:], 1)]}
kt("bài viết lại điểm cao mà khó hiểu thì vẫn giữ bài cũ", all(viet(bai(CU), diem(cu=3, moi=8), bai(MOI), kho)[0] == CU for _ in range(10)))
goi.clear(); tra[:] = [bai(CU), diem(cu=3, moi=8), bai(MOI), diem(cu=3, moi=8)]; ghi = []
AI.viet("AIza-x", GEM, "v", 8, tin, {"voice": ("lời đọc", 100, None)}, lambda ra: [], tu_cham=True, bai_khac=lambda v: ghi.append(v) or ["Chuyện của video khác."])
kt("đọc lại thì được xem bài của video khác, viết lại thì được dặn tránh", ghi == [CU] and "Chuyện của video khác." in goi[1][1] and "Chuyện của video khác." in goi[2][2][0][1] and "<bai_khac>" in goi[3][1], (ghi, goi))
kt("video ngắn được dặn khuôn ba câu, video dài thì không", "đúng ba câu" in goi[0][1] and (viet(bai(CU), o={"voice": ("lời đọc", 250, None)}, cham=False), "đúng ba câu" not in goi[0][1])[1])
dk = lambda *t: (goi.clear(), tra.__setitem__(slice(None), t), doi.clear(), AI.viet("k1", GEM, "v", 8, tin, {"voice": ("lời đọc", 100, None)}, lambda ra: [], tu_cham=True, doi_key=lambda k, e: doi.append(k) or f"{k}x")[0]["voice"])[3]; doi = []
kt("key hết lượt lúc đọc lại và lúc viết lại: đổi key, vẫn sửa được bài yếu", dk(bai(CU), AI.AIError("hết", True), diem(cu=3, moi=8), AI.AIError("hết", True), bai(MOI), diem(cu=3, moi=8)) == MOI and doi == ["k1", "k1x"], doi)
kt("lỗi mạng lúc đọc lại thì không bỏ key", dk(bai(CU), AI.AIError("mạng", tam=True)) == CU and not doi, doi)
import tu_dong as TD
x = TD.Viet({"td_model": GEM}, "", {"sp": "", "tu": "", "mau": ""}, [{}, {}, {}], [], None, None); kt("mỗi video chỉ thấy bài của video khác, bài mới thay bài cũ", (x.bai_khac(0, "a"), x.bai_khac(1, "b"), x.bai_khac(0, "c"), x.bai_khac(1, "d")) == ([], ["a"], ["b"], ["c"]))
print(f"\nTỔNG: {dat} đạt, {hong} hỏng"); sys.exit(bool(hong))
