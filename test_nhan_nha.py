"""Bài thử kiểu đọc bán hàng. Chạy: ADAM_DIR=... python reup-app/test_nhan_nha.py (khoảng 30 giây)"""
import os, sys, time, numpy as np
R = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(R, "tool")); os.environ.setdefault("ADAM_DIR", os.path.join(R, "..", "giong_adam")); os.environ.setdefault("DO_CHU_DIR", os.path.join(R, "..", "do_chu"))
import adam, nhan_nha as H
from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps as N
ok = n = 0
def dung(ten, dk, them=""):
    global ok, n; n += 1; ok += bool(dk); print("ĐẠT " if dk else "HỎNG", ten, them)
def cum(t, d=()):
    W, C = H.tim_cum(N(adam.sua_chu(t), max_chars=256)[0], d); return {" ".join(W[a:b]): m for a, b, m in C}
c = cum("Giá gốc 320k, hôm nay chỉ còn 159k một bộ thôi nhé cả nhà ơi."); dung("nhấn giá mới, không nhấn giá cũ", c == {"chỉ còn một trăm năm mươi chín nghìn": 3}, c)
c = cum("Hàng này đang giảm ngay 40% cho khách mới, mọi người xem kỹ mẫu mã rồi chọn nhé."); dung("nhấn giảm phần trăm", c == {"giảm ngay bốn mươi phần trăm": 3}, c)
c = cum("Combo này mua 2 tặng 1, ai cần thì nhắn cho mình để giữ hàng trước nhé."); dung("nhấn mua tặng", c == {"mua hai tặng một": 3}, c)
c = cum("Cậu bé năm tuổi ngồi bên cửa sổ, nhìn ra cánh đồng và chờ mẹ về."); dung("văn kể chuyện không bị nhấn", not c, c)
s, d = H.bo_dau("Áo này *mặc mát* lắm, *99k* thôi"); dung("tách dấu *", (s, d) == ("Áo này mặc mát lắm, 99k thôi", ["mặc mát", "99k"]))
c = cum("Áo này mặc mát lắm nên mùa hè ai cũng thích mua để ở nhà.", ["mặc mát"]); dung("nhấn chữ người dùng đánh dấu", c.get("mặc mát") == 3, c)
W, C = H.tim_cum(["đặt ngay, mua hai tặng một, miễn phí, siêu mát, chốt đơn ngay, kẻo hết."]); dung("không nhấn quá nhiều từ phụ", not any(m < 3 for *_, m in C), C)
t0 = time.time(); np.random.seed(1); T = "Áo thun này mặc mát lắm, hôm nay chỉ còn 99k thôi nhé."; x = adam.synth(T); td = time.time() - t0
y = H.psola(x, np.zeros(len(x)), np.ones(len(x))); L = min(len(x), len(y)); dung("không chỉnh thì giữ nguyên âm", 10 * np.log10(((y[:L] - x[:L]) ** 2).mean() / (x ** 2).mean()) < -60)
for ten, f in (("nam", 130.0), ("nữ", 235.0)):
    t = np.arange(48000 * 2) / 48000; p = np.cumsum(2 * np.pi * (f + 15 * np.sin(4 * t)) / 48000); z = sum(np.sin(k * p) / k for k in range(1, 12)) * .1; F = H._f0(z); a = np.median(F[F > 0])
    G = H._f0(H.psola(z, np.full(len(z), 3.0), np.ones(len(z)))); dung(f"đo và nâng cao độ giọng {ten}", abs(a / f - 1) < .04 and abs(12 * np.log2(np.median(G[G > 0]) / a) - 3) < .5, f"{a:.0f}Hz +{12*np.log2(np.median(G[G>0])/a):.1f}")
t0 = time.time(); y = H.ap(x, T); tn = time.time() - t0; dung("nhấn xong âm có đổi, không vỡ, không rỗng", len(y) > len(x) * .95 and .3 < np.abs(y).max() <= .8901 and np.isfinite(y).all() and not np.array_equal(x, y), f"đọc {td:.1f}s nhấn {tn:.1f}s (gồm nạp bộ dò)")
w = " ".join(m[0] for m in H.moc_chu(y)); dung("nhấn xong vẫn nghe ra giá", "chín mươi chín nghìn" in w, w)
dung("kiểu thường: không đụng vào âm", H.ap(x, T, kieu="thuong") is x)
g = H.folder; H.folder = lambda: None; dung("thiếu bộ dò chữ: trả lại giọng gốc", H.ap(x, T) is x); H.folder = g
dung("chữ và âm không khớp: trả lại giọng gốc", H.ap(x, "Một câu hoàn toàn khác, giá 500k, chẳng liên quan gì tới âm thanh ở trên cả.") is x)
dung("âm quá ngắn không làm sập", H.ap(np.zeros(2000, np.float32), T) is not None)
e = np.r_[np.full(4800, .3), np.full(4800, 1.6), np.full(4800, .3)].astype(np.float32); q = H.chan_dinh(e); dung("chặn đỉnh chỉ ghìm chỗ vượt", np.abs(q).max() <= .8901 and np.allclose(q[:4000], .3) and np.allclose(q[-4000:], .3))
print("TỔNG:", ok, "/", n); sys.exit(ok != n)
