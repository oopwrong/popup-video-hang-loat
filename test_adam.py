"""Test phần nối giọng chạy trên máy vào app (không mở cửa sổ). dùng: test_adam.py [adam|nu]"""
import copy, os, sys, threading, time, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool"))
import engine as E, voice as V, adam as AD, nhan_nha as NN
V.CACHE = tempfile.mkdtemp(prefix="adam_test_")
c = copy.deepcopy(E.DEFAULT_CFG); assert c["voice_engine"] == "adam"
G = sys.argv[1] if len(sys.argv) > 1 else "adam"; c["voice_engine"] = AD.MAC_DINH = G; KHAC = {"adam": "nu", "nu": "adam"}[G]
ok = lambda n, b, i="": print(("ĐẠT  " if b else "HỎNG ") + n, i) or b
R = []
t = time.time(); f, d = V.synth("Đây là câu thử đầu tiên, giá 199.000 đồng.", c); R.append(ok("tạo giọng", 2 < d < 8, f"{d:.1f}s, mất {time.time()-t:.1f}s"))
t = time.time(); f2, _ = V.synth("Đây là câu thử đầu tiên, giá 199.000 đồng.", c); R.append(ok("lấy lại từ cache", f2 == f and time.time() - t < .1))
_, dn = V.synth("Đây là câu thử đầu tiên, giá 199.000 đồng.", dict(c, voice_rate=50)); R.append(ok("tăng tốc 50%", abs(dn - d / 1.5) < .25, f"{dn:.1f}s"))
_, dc = V.synth("Đây là câu thử đầu tiên, giá 199.000 đồng.", dict(c, voice_rate=-50)); R.append(ok("giảm tốc 50%", abs(dc - d * 2) < .4, f"{dc:.1f}s"))
R.append(ok("không lẫn cache với Edge", V._cache_file("a", c)[0] != V._cache_file("a", dict(c, voice_engine="edge"))[0]))
try: V.synth("Câu này sẽ bị dừng giữa chừng.", c, lambda: True); R.append(ok("bấm dừng", False))
except E.Stopped: R.append(ok("bấm dừng", True))
out = []; T = [threading.Thread(target=lambda i=i: out.append(V.synth(f"Video số {i} chạy cùng lúc.", c)[1])) for i in range(3)]
[x.start() for x in T]; [x.join() for x in T]; R.append(ok("3 video cùng lúc", len(out) == 3 and min(out) > .8, str([round(x, 1) for x in out])))
R.append(ok("không lẫn cache với giọng kia", V._cache_file("a", c)[0] != V._cache_file("a", dict(c, voice_engine=KHAC))[0]))
f0, e0 = AD._FILES, AD._eng; AD._FILES, AD._eng = ("khong-co",), None
try: V.synth("Thiếu bộ giọng thì sao?", c); R.append(ok("báo lỗi khi thiếu bộ giọng", False))
except V.VoiceError as e: R.append(ok("báo lỗi khi thiếu bộ giọng", AD.GIONG[G]["thu_muc"] in str(e), str(e)))
AD._FILES, AD._eng = f0, e0
R.append(ok("chữ toàn emoji", V.clean("😀😀") == ""))
DOC = {"chỉ 99k thôi": "chín mươi chín nghìn thôi", "199K/cái": "chín nghìn một cái", "đến 24/12": "ngày hai mươi bốn tháng mười hai", "ngày 5/6": "ngày năm tháng sáu",
       "sale 12.12": "sale ngày mười hai tháng mười hai", "giảm 1/2 giá": "một phần hai giá", "quay 4K nét": "bốn", "20/11/2026": "tháng mười một năm", "9h-21h": "chín giờ đến hai mươi mốt giờ",
       "50-70%": "năm mươi đến bảy mươi phần trăm", "xem https://a.vn/b nhé": "xem nhé", "giá 1.200.000đ": "một triệu hai trăm nghìn đồng", "dùng AI nhé": "ây ai", "AI CŨNG MÊ nha": "ai cũng mê"}
from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps as chuan
for a, b in DOC.items(): g = " ".join(chuan(AD.sua_chu(a), max_chars=256)[0]); R.append(ok(f"đọc '{a}'", b in g, g))
R.append(ok("sửa âm sút / xù, không đụng chữ khác", "s ˈuɜt̪" in AD.phien_am("cú sút phạt") and "sˌu2" in AD.phien_am("bị xù.") and "sˈu2ŋ" in AD.phien_am("sùng sục")))
if AD.folder(KHAC):                                        # đổi qua lại 2 giọng: chỉ 1 giọng nằm trong RAM, ra đúng 2 giọng khác nhau
    a, _ = V.synth("Đổi giọng giữa chừng nhé.", c); m1 = AD._dang; b, _ = V.synth("Đổi giọng giữa chừng nhé.", dict(c, voice_engine=KHAC)); m2 = AD._dang
    R.append(ok("đổi qua lại 2 giọng", a != b and (m1, m2) == (G, KHAC)))
D = tempfile.mkdtemp(prefix="adam_test_"); GOI = os.path.join(D, "PopupVideo.app", "Contents"); TM = os.path.join(GOI, "Resources", AD.GIONG[G]["thu_muc"]); TD = os.path.join(GOI, "Resources", "do_chu"); os.makedirs(TM); os.makedirs(TD); os.makedirs(os.path.join(GOI, "MacOS"))
[open(os.path.join(d, n), "w").close() for d, ns in ((TM, AD._FILES), (TD, NN._FILES)) for n in ns]; cung = lambda a, b: bool(a) and os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
luu = AD._BASE, NN._BASE, {k: os.environ.pop(k, None) for k in (AD.GIONG[G]["env"], "DO_CHU_DIR")}; AD._BASE = NN._BASE = os.path.join(GOI, "MacOS")
R.append(ok("bản Mac: thấy bộ giọng và bộ dò chữ trong gói .app", cung(AD.folder(), TM) and cung(NN.folder(), TD), f"{AD.folder()} | {NN.folder()}"))
os.remove(os.path.join(TM, "voice.npz")); R.append(ok("bản Mac: bộ giọng thiếu file thì coi như không có", AD.folder() is None))
AD._BASE, NN._BASE = luu[:2]; os.environ.update({k: v for k, v in luu[2].items() if v})
class LoaGia:                                              # Mac phát tiếng bằng một lệnh riêng: phát câu mới phải tắt câu cũ, bấm dừng phải tắt hẳn
    ds = []
    def __init__(self, lenh): self.lenh, self.keu = lenh, True; LoaGia.ds.append(self)
    def terminate(self): self.keu = False
that = V.subprocess.Popen, E.IS_WIN, E.IS_MAC; V.subprocess.Popen, E.IS_WIN, E.IS_MAC = LoaGia, False, True
try: V.stop_play(); V.play("a.wav"); V.play("b.wav"); hai = [(x.lenh, x.keu) for x in LoaGia.ds]; V.stop_play(); V.stop_play(); im = not any(x.keu for x in LoaGia.ds)
finally: V.subprocess.Popen, E.IS_WIN, E.IS_MAC = that
R.append(ok("bản Mac: nghe câu mới thì câu cũ tắt, bấm dừng thì tắt hẳn", hai == [(["afplay", "a.wav"], False), (["afplay", "b.wav"], True)] and im, str(hai)))
print("TỔNG:", sum(R), "/", len(R)); sys.exit(not all(R))
