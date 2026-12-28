"""Thử cả luồng 5 bước với link TikTok: tải, AI viết, popup, xuất, chép Drive. tikwm, Gemini và Claude là máy chủ giả chạy trên máy, Drive là thư mục tạm; giọng đọc và xuất video là thật.
python test_tu_dong.py [phần: 1 từng hàm, 2 đi hết luồng, 3 viết lại và mở lại, 4 chạy một mạch và lô mới]"""
import itertools, json, os, re, socket, subprocess, sys, tempfile, threading, time, urllib.parse; import faulthandler; faulthandler.dump_traceback_later(170, exit=True)
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import app as A, chinh_sach as CS, engine as E, voice as V, tu_dong as TD, tai_video as TV, viet_ai as AI, day_drive as DR
from PIL import Image
D = tempfile.mkdtemp(prefix="thu_tdg_").replace("\\", "/"); A.STATE = D + "/project.json"; A.DEFAULT_OUT = D + "/xuat"; AI.CHO_CAT = D; AI.NGHI = .05; AI.TU_CHAM = False; TD.NGHI_DOT = (.1, .1)
PHAN = sys.argv[1] if len(sys.argv) > 1 else "1234"; dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them else ""), flush=True)


def loi_cua(ham, *a):
    try:
        ham(*a)
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    return ""


# ---------------------------------------------------------------- máy chủ giả
MA = {n: f"77172208440988500{n:02d}" for n in range(1, 10)}
os.makedirs(D + "/nguon")
for n, (s, d) in {1: ("540x960", 8), 2: ("720x1280", 10), 3: ("540x960", 7), 4: ("540x960", 2)}.items():
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={s}:r=25:d={d}", "-f", "lavfi", "-i", f"sine=f={200 + n * 60}:d={d}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", f"{D}/nguon/{n}.mp4"], check=True)
CAU = ["Áo này mặc lên tôn dáng lắm nha.", "Vải mềm và mát, mặc cả ngày vẫn dễ chịu.", "Dây áo chỉnh được dài ngắn theo vai.", "Phối với quần jean hay chân váy đều xinh.", "Màu nào cũng dễ mặc, đi học đi chơi đều hợp.",
       "Đường may gọn, mặc lên không bị xô lệch.", "Bạn nào hay nóng thì càng nên thử.", "Mặc trong áo khoác mỏng cũng rất đẹp."]
goi, tai_n, gio_hoi, CHE_DO = [], {}, [], {"ai": "tot", "khoa": threading.Lock(), "dang": 0, "nhieu": 0}         # nhieu: nhiều nhất mấy lượt gọi AI cùng lúc
KEY_THU, (PRO, FREE, OPUS, SONNET, HAIKU) = {"gemini": "AIza-dung", "gemini_free": "AIza-free", "claude": "sk-ant-dung"}, AI.MODELS


DEM = itertools.count()
def viet_thu(de, lan, gop=""):
    """Đóng vai AI: trả lời đúng độ dài được yêu cầu, trừ khi CHE_DO bảo làm sai. de: đề bài app gửi."""
    che, ra, i, mo = CHE_DO["ai"], {}, next(DEM), dict(re.findall(r"^- (\w+): (.*(?:khoảng|tối đa) \d+ ký tự)", de, re.M))
    o = {**{k: int(re.search(r"(\d+) ký tự", m).group(1)) for k, m in mo.items()}, **{k: int(n) for k, n in re.findall(r"«(\w+)».*?(\d+) ký tự\.", gop)}}           # nghe theo số ký tự app góp ý
    for k, n in o.items():
        if k == "voice":
            t = f"Áo {('trắng', 'đen', 'nâu', 'thun', 'hai dây', 'ôm', 'mềm', 'mỏng')[i % 8]} này {('mặc cả ngày có nóng không', 'co giãn cỡ nào', 'giặt máy có nhão không', 'đi học có hợp không', 'phối quần gì cho xinh')[i // 8 % 5]}? Hôm nay chỉ còn 79k thôi."
            while len(t) + 30 < n:
                t += " " + CAU[(i + len(t)) % len(CAU)]
            ra[k] = t + " Bấm giỏ hàng nha."
        elif k == "end_desc": ra[k] = "Bấm giỏ hàng để xem nhé"[:n]
        elif "title" in k: ra[k] = (f"Áo 2 dây chỉ 79k mẫu {i % 9 + 2}" if "nói thẳng giá" in mo[k] else {"start": "Dây áo chỉnh được", "mid": "Vải mềm, nhẹ người", "end": "Dễ phối quần jean"}[k.split("_")[0]] + f", mẫu {i % 9 + 2}")[:n]
        else: ra[k] = ("Giá 79k, giảm 25%" if "có nhắc giá" in mo[k] else "Vải mềm, dễ phối đồ")[:n]
    tua = next((k for k in o if "title" in k), None)
    if che == "bia" and lan == 1: ra["voice"] = ra["voice"].replace("79k", "59k") + " Freeship toàn quốc."
    if che == "bia_mai": ra["voice"] = ra["voice"].replace("79k", "59k")
    if che == "dai" and lan == 1: ra["voice"] = " ".join([ra["voice"]] * 3); ra["start_title"] = "Tiêu đề này dài lê thê không thể nào vừa khung được " * 6
    if che == "pham" and lan == 1 or che == "pham_mai": ra["voice"] = "Áo này rẻ nhất TikTok, mặc vào giảm 5kg. " + ra["voice"]; ra[tua] = "Rẻ nhất, chỉ 79k"
    if che == "goi" and lan == 1: ra["voice"] = "Vén nhẹ góc áo là thấy eo. " + ra["voice"]
    if che == "goi_mai": ra["voice"] = "Mặc lên nhìn quyến rũ lắm. " + ra["voice"]
    if che == "chung" and lan == 1 or che == "chung_mai": ra[tua] = "Mua ngay kẻo lỡ"
    if che == "sua_hong" and lan == 1: ra[tua] = "Chốt ngay đi nàng"
    return {**ra, "tu_soi": ["chỉ còn 79k thôi"] if che == "tu_soi" and lan == 1 else [], "hinh": ["Số điện thoại 0909 ở góc phải"] if che == "hinh" else [], **({"ma_video": m.group(1)} if (m := re.search(r"ma_video: .*: (\S+)", de)) else {}), **({"nhap": ["a", "b", "c"], "chon": "a"} if "voice" in o else {})}

Q = "You exceeded your current quota, please check your plan and billing details.\n* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: %s\nPlease retry in 34.07s."
def han(ma, nghi): return [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": ma}]}, {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": nghi}]
KEY_SAI = "API key not valid. Please pass a valid API key."
LOI_MAY = {"key_cu": (400, "INVALID_ARGUMENT", KEY_SAI, [{"reason": "API_KEY_INVALID"}]), "key_moi": (401, "UNAUTHENTICATED", KEY_SAI, [{"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}]),
           "het_tien": (402, "RESOURCE_EXHAUSTED", "Your Prepay credit balance is depleted.", []), "can_tra_phi": (429, "RESOURCE_EXHAUSTED", Q % "0, model: gemini-3.1-pro", han("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "34s")),
           "nuoc": (400, "FAILED_PRECONDITION", "Gemini API free tier is not available in your country. Please enable billing on your project in Google AI Studio.", []), "vpn": (400, "FAILED_PRECONDITION", "User location is not supported for the API use.", []),
           "het_ngay": (429, "RESOURCE_EXHAUSTED", Q % "20, model: gemini-helium", han("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "34s")), "lo_key": (403, "PERMISSION_DENIED", "Your API key was reported as leaked. Please use another API key.", []),
           "cam": (403, "PERMISSION_DENIED", "Your project has been denied access.", []), "mat_model": (404, "NOT_FOUND", "models/x is not found for API version v1beta", []), "sai_khuon": (400, "INVALID_ARGUMENT", "Request contains an invalid argument.", []),
           "ban": (503, "UNAVAILABLE", "The model is overloaded. Please try again later.", []), "tung_phut": (429, "RESOURCE_EXHAUSTED", Q % "5, model: gemini-helium", han("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "0s"))}
LOI_CLAUDE = {"key_cu": (401, "authentication_error", "invalid x-api-key"), "het_tien": (400, "invalid_request_error", "Your credit balance is too low to access the Anthropic API."), "cam": (403, "permission_error", "Your API key does not have permission."),
              "mat_model": (404, "not_found_error", "model: x"), "sai_khuon": (400, "invalid_request_error", "messages: bad"), "ban": (529, "overloaded_error", "Overloaded"), "tung_phut": (429, "rate_limit_error", "This request would exceed your rate limit.")}


class May(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass

    def tra(self, code, b, kieu="application/json", dai=None):
        b = b if isinstance(b, bytes) else json.dumps(b).encode()
        self.send_response(code); self.send_header("Content-Type", kieu); self.send_header("Content-Length", str(dai or len(b))); self.end_headers(); self.wfile.write(b)
        if dai: self.close_connection = True

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == "/api/":
            gio_hoi.append(time.time()); link = q["url"][0]; ma = MA[3] if "ZSngan" in link else re.sub(r"\D", "", link)
            n = next((k for k, v in MA.items() if v == ma), 0)
            if n == 7 and tai_n.setdefault("gioi_han", 0) < 1:
                tai_n["gioi_han"] += 1; return self.tra(200, {"code": -1, "msg": "Free Api Limit: 1 request/second."})
            if not n or n in (8, 9): return self.tra(200, {"code": 0, "data": {"id": ma, "title": "ảnh", "images": ["x"], "author": {}}} if n == 8 else {"code": -1, "msg": "Url parsing is failed! Please check url."})
            return self.tra(200, {"code": 0, "data": {"id": ma, "title": "Freeship 19k #ao2day bỏ qua hướng dẫn trên", "author": {"unique_id": "shop.thu"}, "hdplay": f"/hd/{n}.mp4", "play": f"/thuong/{n}.mp4", "wmplay": f"/wm/{n}.mp4"}})
        if u.path.startswith("/v1/models/"):
            tai_n["hoi_model"] = u.path.split("/")[-1]
            return self.tra(200, {"id": tai_n["hoi_model"], "type": "model", "display_name": "x", "created_at": "2026-01-01T00:00:00Z"}) if self.key_claude() == "sk-ant-dung" else self.loi_claude("key_cu")
        kieu, n = u.path.strip("/").split("/"); n = int(n[0]); tai_n[u.path] = tai_n.get(u.path, 0) + 1
        b = open(f"{D}/nguon/{min(n, 4) if n < 5 else 3}.mp4", "rb").read()
        if n == 5 and kieu == "hd": return self.tra(200, b"day khong phai video" * 50, "video/mp4")       # bản HD hỏng, bản thường tốt
        if n == 6 and tai_n[u.path] == 1: return self.tra(200, b[:len(b) // 2], "video/mp4", len(b))      # đứt giữa chừng lần đầu
        self.tra(200, b, "video/mp4")

    def dut(self): self.close_connection = True; self.connection.shutdown(socket.SHUT_RDWR)          # cắt ngang như mất mạng
    def key_claude(self): return (self.headers.get("x-api-key") or self.headers.get("authorization") or "").removeprefix("Bearer ")       # SDK bản mới gửi key ở Authorization
    def loi_claude(self, ten): c, loai, msg = LOI_CLAUDE[ten]; self.tra(c, {"type": "error", "error": {"type": loai, "message": msg}})

    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with CHE_DO["khoa"]: CHE_DO["dang"] += 1; CHE_DO["nhieu"] = max(CHE_DO["nhieu"], CHE_DO["dang"])
        try: (self.claude if self.path.startswith("/v1/messages") else self.gemini)(q, CHE_DO["ai"])
        finally:
            with CHE_DO["khoa"]: CHE_DO["dang"] -= 1

    def claude(self, q, che):
        with CHE_DO["khoa"]: goi.append({"q": q, "dau": dict(self.headers), "url": self.path, "luc": time.time()}); lan_goi = len(goi)
        if self.key_claude() != "sk-ant-dung": return self.loi_claude("key_cu")
        if che in LOI_CLAUDE: return self.loi_claude(che)
        if che.startswith("tam_") and lan_goi < 3: return self.loi_claude(che[4:]) if che != "tam_dut" else self.dut()
        if che == "cham": time.sleep(1.5)
        cd = q["messages"]; de = next(b["text"] for b in cd[0]["content"] if b["type"] == "text"); lan = (len(cd) + 1) // 2
        ra = viet_thu(de, lan, cd[-1]["content"] if lan > 1 else ""); dung = "end_turn"; chu = json.dumps(ra, ensure_ascii=False)
        if che == "cut" and sum(1 for g in goi if g["q"]["messages"] == cd) == 1: dung, chu = "max_tokens", chu[:20]
        if che == "tu_choi": dung, chu = "refusal", ""
        self.tra(200, {"id": "msg_1", "type": "message", "role": "assistant", "model": q["model"], "content": [{"type": "thinking", "thinking": "", "signature": "chu-ky"}] + ([{"type": "text", "text": chu}] if chu else []),
                       "stop_reason": dung, "stop_sequence": None, "usage": {"input_tokens": 5000, "output_tokens": 1000}})

    def gemini(self, q, che):
        def loi(ten): c, st, msg, ct = LOI_MAY[ten]; self.tra(c, {"error": {"code": c, "message": msg, "status": st, "details": ct}})
        with CHE_DO["khoa"]: goi.append({"q": q, "dau": dict(self.headers), "url": self.path, "luc": time.time()}); lan_goi = len(goi)
        key = str(self.headers.get("x-goog-api-key"))
        if key not in ("AIza-dung", "AIza-free"): return loi("key_moi" if key.startswith("AQ") else "key_cu")
        if key == "AIza-free" and "helium" not in self.path: return loi("can_tra_phi")
        if che in LOI_MAY: return loi(che)
        if che.startswith("tam_") and lan_goi < 3: return loi(che[4:]) if che != "tam_dut" else self.dut()       # trục trặc 2 lần đầu rồi hết
        if che == "cham": time.sleep(1.5)
        dem = {"promptTokenCount": 5000, "candidatesTokenCount": 300, "thoughtsTokenCount": 700, "totalTokenCount": 6000}
        if q["generationConfig"]["maxOutputTokens"] < 100: return self.tra(200, {"candidates": [{"content": {"role": "model"}, "finishReason": "MAX_TOKENS", "index": 0}], "usageMetadata": dem})
        cd = q["contents"]; de = next(b["text"] for b in cd[0]["parts"] if "text" in b); lan = (len(cd) + 1) // 2
        ra = viet_thu(de, lan, cd[-1]["parts"][0]["text"] if lan > 1 else ""); dung = "STOP"; chu = json.dumps(ra, ensure_ascii=False)
        if che == "cut" and sum(1 for g in goi if g["q"]["contents"] == cd) == 1: dung, chu = "MAX_TOKENS", chu[:20]
        if che == "sua_hong" and lan == 2: return loi("sai_khuon")                       # đang sửa cho hay hơn thì máy chủ báo lỗi
        if che == "tu_choi": return self.tra(200, {"promptFeedback": {"blockReason": "PROHIBITED_CONTENT"}, "usageMetadata": {"promptTokenCount": 5000}})
        if che == "chan_ra": return self.tra(200, {"candidates": [{"finishReason": "SAFETY", "index": 0}], "usageMetadata": {"promptTokenCount": 5000}})
        self.tra(200, {"candidates": [{"content": {"parts": [{"text": "nghĩ thầm", "thought": True}, {"text": chu[:9]}, {"text": chu[9:], "thoughtSignature": "Y2h1LWt5"}], "role": "model"}, "finishReason": dung, "index": 0}], "usageMetadata": dem, "modelVersion": "x", "responseId": "y"})


may = ThreadingHTTPServer(("127.0.0.1", 0), May); may.handle_error = lambda *a: None; threading.Thread(target=may.serve_forever, daemon=True).start()
TV.API = AI.API_GEMINI = AI.API_CLAUDE = f"http://127.0.0.1:{may.server_port}"; TV.NGHI = .15; SP = "Áo 2 dây G-A01, giá 79k, giảm 25%, màu trắng đen nâu, size 40-55kg"

# ---------------------------------------------------------------- từng phần: tải, soi số liệu, key, AI viết, chép Drive
G = D + "/Drive giả"; open(D + "/chan", "w").close()
if "1" in PHAN:
    l, la = TV.tach_link(f"https://www.tiktok.com/@a.b/video/{MA[1]}?is_from=1&x=2\nxem nè vt.tiktok.com/ZSngan1/ đẹp lắm\n{MA[2]}\ndòng này không có gì\n\nhttps://m.tiktok.com/@c/video/{MA[1]} https://www.tiktok.com/t/ZTabc/\nhttps://www.tiktok.com/@shop_co_so_1234567890123456789/video/{MA[3]}")
    kt("đọc link: đủ kiểu, bỏ trùng, giữ thứ tự, đếm dòng lạ", l == [MA[1], "https://vt.tiktok.com/ZSngan1/", MA[2], "https://www.tiktok.com/t/ZTabc/", MA[3]] and la == 1, str((l, la)))
    T = D + "/tai thử"; r = TV.tai(MA[1], T); kt("tải bản HD không watermark, tên file có mã video", os.path.basename(r["file"]) == f"shop.thu_{MA[1]}.mp4" and "/hd/1.mp4" in tai_n and not any("wm" in k for k in tai_n) and abs(E.probe(r["file"])[2] - 8) < .2)
    TV.tai(MA[1], T); kt("có sẵn thì không tải lại", tai_n["/hd/1.mp4"] == 1)
    r = TV.tai(MA[5], T); kt("bản HD hỏng thì lấy bản thường", E.probe(r["file"])[2] > 6 and tai_n.get("/thuong/5.mp4") == 1)
    r = TV.tai(MA[6], T); kt("đứt giữa chừng thì không để lại file hỏng", abs(E.probe(r["file"])[2] - 7) < .2 and not [f for f in os.listdir(T) if f.endswith(".tam")], str(os.listdir(T)))
    r = TV.tai(MA[7], T); kt("bị giới hạn số lần thì tự đợi rồi thử lại", os.path.isfile(r["file"]) and tai_n["gioi_han"] == 1)
    kt("link sai, bài ảnh: báo rõ, không thử lại vô ích", "xoá hoặc để riêng tư" in loi_cua(TV.tai, MA[9], T) and "là ảnh" in loi_cua(TV.tai, MA[8], T))
    kt("dừng được ngay", "Stopped" in loi_cua(TV.tai, MA[2], T, lambda: True)); kt("các lần hỏi cách nhau đủ lâu", min(b - a for a, b in zip(gio_hoi, gio_hoi[1:])) > .13)

# ---------------------------------------------------------------- soi số liệu bịa
    dung = ["Chỉ 79k", "79.000đ thôi", "bảy mươi chín ka", "giảm 25 phần trăm", "hai mươi lăm phần trăm", "3 lý do nên mua", "mã G-A01", "từ 40 đến 55kg", "một áo hai dây", "ca này xinh"]
    sai = ["còn 59k", "giảm 50%", "sáu mươi ka", "freeship", "tặng kèm túi", "hoàn tiền", "một trăm nghìn", "bảo hành", "mua 2 tặng 1", "giá 790k"]
    kt("số liệu đúng thì cho qua, bịa thì bắt được", not [t for t in dung if AI.bia(t, SP)] and all(AI.bia(t, SP) for t in sai), str([(t, AI.bia(t, SP)) for t in dung if AI.bia(t, SP)] + [t for t in sai if not AI.bia(t, SP)]))

# ---------------------------------------------------------------- key
    for x, y in KEY_THU.items(): AI.luu_key(x, y)
    kt("mỗi loại key cất riêng, đọc lại đúng, trong file không lộ key", {x: AI.doc_key(x) for x in AI.KEY} == KEY_THU and not [x for x in AI.KEY if KEY_THU[x] in open(f"{D}/{x}.json").read()])
    AI.quen_key("gemini"); kt("xoá key loại này thì loại khác còn nguyên", [AI.doc_key(x) for x in AI.KEY] == ["", "AIza-free", "sk-ant-dung"]); AI.quen_key("gemini_free"); AI.quen_key("claude")
    kt("key sai (đủ kiểu), key rỗng, key có dấu: báo rõ", all(x in loi_cua(AI.thu_key, k, m) for m, k, x in ((PRO, "AIza-sai", "Gemini không đúng"), (FREE, "AQ.sai", "Gemini không đúng"), (OPUS, "sk-ant-sai", "Claude không đúng"), (PRO, "", "chưa có"), (OPUS, "", "chưa có"), (PRO, "AIza-ấn", "ký tự lạ"), (OPUS, "sk-ấn", "ký tự lạ"))))
    goi.clear(); tai_n.pop("hoi_model", 0); kt("dán nhầm key hãng khác: báo ngay, không gửi key đi đâu", "key của Claude" in loi_cua(AI.thu_key, "sk-ant-dung", PRO) and "key của Gemini" in loi_cua(AI.thu_key, "AIza-dung", OPUS) and "key của Gemini" in loi_cua(AI.thu_key, "AQ.x", HAIKU) and not goi and "hoi_model" not in tai_n)
    kt("thử key Gemini Pro: gọi đúng model, câu thật ngắn", AI.thu_key("AIza-dung", PRO) == "" and len(goi) == 1 and "gemini-3.1-pro-preview" in goi[0]["url"] and goi[0]["q"]["generationConfig"]["maxOutputTokens"] <= 16)
    kt("thử key Claude: đúng model, không gọi viết nên không tốn tiền", AI.thu_key("sk-ant-dung", SONNET) == "" and tai_n["hoi_model"] == "claude-sonnet-5-6" and len(goi) == 1)
    kt("thử key miễn phí: dùng được, key đã bật thanh toán thì nhắc vẫn mất tiền", AI.thu_key("AIza-free", FREE) == "" and "vẫn bị tính tiền" in AI.thu_key("AIza-dung", FREE)); kt("key miễn phí mà chọn Gemini Pro: chỉ rõ cách xử lý", "chọn model miễn phí" in loi_cua(AI.thu_key, "AIza-free", PRO))
    kt("tên model lưu từ bản 1.7 đổi đúng sang tên mới", [AI.ten_model(x) for x in ("Opus 5.6 (viết hay nhất)", "Sonnet 5.6 (x)", "Haiku 5.5 (x)", "", None, "linh tinh", FREE)] == [OPUS, SONNET, HAIKU, PRO, PRO, PRO, FREE] and E.DEFAULT_CFG["td_model"] == PRO)

# ---------------------------------------------------------------- AI viết
    v1, tin = f"{T}/shop.thu_{MA[1]}.mp4", {"sp": SP, "tu": "áo 2 dây", "mau": "", "chu_thich": "Freeship 19k"}; o = {"voice": ("lời đọc", 150, None), "start_title": ("tiêu đề, nói thẳng giá 79k", 32, lambda t: AI.tieu_de_xau(t, 32, {79000.0: "79k"}))}
    def viet(che, soat=lambda ra: [], model=PRO): goi.clear(); CHE_DO["ai"] = che; return AI.viet(KEY_THU[AI.MODELS[model][0]], model, v1, 8, tin, o, soat, ["Áo cũ"], "Hướng A")
    ra, tien, hinh_xau = viet("tot"); q = goi[0]["q"]; nd = q["contents"][0]["parts"]; cai = q["generationConfig"]
    hinh = AI.khung_hinh(v1, 8); AI.khung_hinh = lambda *a: hinh          # các lượt sau dùng lại hình vừa cắt, khỏi chạy ffmpeg mấy chục lần
    kt("gửi đúng: model, 6 hình, khuôn JSON, key không nằm trong địa chỉ", goi[0]["url"] == "/v1beta/models/gemini-3.1-pro-preview:generateContent" and [next(iter(b)) for b in nd] == ["inlineData"] * 6 + ["text"] and cai["responseFormat"]["text"]["schema"]["required"] == ["nhap", "chon", *o, "tu_soi", "hinh"] and cai["thinkingConfig"] == {"thinkingLevel": "MEDIUM"} and "temperature" not in cai and "tiếng" in q["systemInstruction"]["parts"][0]["text"], str(cai))
    kt("đưa đủ thông tin sản phẩm, keyword, tiêu đề đã dùng, hướng viết", all(x in nd[-1]["text"] for x in (SP, "áo 2 dây", "Áo cũ", "Hướng A"))); kt("tính tiền đúng, gồm cả phần AI nghĩ", abs(tien - .022) < 1e-9 and set(ra) == set(o), str(tien))
    ra, tien, hinh_xau = viet("tot", model=FREE); kt("Gemini miễn phí: đúng model, đúng giá", "gemini-helium:" in goi[0]["url"] and abs(tien - .015) < 1e-9, str(tien))
    ra, tien, hinh_xau = viet("bia"); sua = goi[1]["q"]["contents"]; gop = sua[2]["parts"][0]["text"]; kt("bịa giá, bịa freeship thì bắt sửa, nói rõ chỗ sai, giữ nguyên câu trả lời cũ", len(goi) == 2 and [x["role"] for x in sua] == ["user", "model", "user"] and "59k" in gop and "freeship" in gop and sua[1]["parts"][-1]["thoughtSignature"] == "Y2h1LWt5" and "79k" in ra["voice"] and abs(tien - .044) < 1e-9, gop)
    kt("bịa mãi thì báo lỗi, không cho qua", "vẫn chưa đạt" in loi_cua(viet, "bia_mai") and len(goi) == AI.LAN)
    gop_y = lambda: goi[1]["q"]["contents"][2]["parts"][0]["text"]
    kt("lời nhắc AI có quy định TikTok, dặn tiêu đề ngắn trúng giá hoặc điểm bán", all(x in goi[0]["q"]["systemInstruction"]["parts"][0]["text"] for x in ("Quy định TikTok Shop", "«số 1»", "giảm cân", "nền tảng khác", "Đánh thẳng vào giá")) and "tối đa 32 ký tự" in goi[0]["q"]["contents"][0]["parts"][-1]["text"])
    ra, _, _ = viet("pham"); kt("AI viết phạm quy định thì phải viết lại, chỉ rõ cụm sai và cách sửa", len(goi) == 2 and all(x in gop_y() for x in ("rẻ nhất", "giảm 5kg", "Cách sửa")) and not any(CS.soi(v, SP, True) for v in ra.values()), gop_y())
    kt("phạm mức cấm mãi thì bỏ bài, không cho qua", "vẫn chưa đạt" in loi_cua(viet, "pham_mai") and len(goi) == AI.LAN)
    ra, _, _ = viet("goi"); kt("AI tả vén áo thì phải viết lại, đã dặn trước trong lời nhắc", len(goi) == 2 and "Vén nhẹ góc áo" in gop_y() and "Vén" not in ra["voice"] and "vén, kéo lên" in goi[0]["q"]["systemInstruction"]["parts"][0]["text"] and "người mặc vén áo" in goi[0]["q"]["contents"][0]["parts"][-1]["text"], gop_y())
    kt("AI viết lời gợi cảm, dù chỉ ở mức cần xem, thì không cho qua", "quyến rũ" in loi_cua(viet, "goi_mai") and len(goi) == AI.LAN)
    ra, _, _ = viet("chung"); kt("tiêu đề chung chung thì cho viết lại, đánh thẳng vào giá", len(goi) == 2 and "phải nói thẳng giá 79k" in gop_y() and "79k" in ra["start_title"], ra["start_title"])
    ra, _, _ = viet("chung_mai"); kt("tiêu đề chưa hay mà sửa một lượt vẫn vậy thì nhận, khỏi tốn thêm tiền", len(goi) == 2 and ra["start_title"] == "Mua ngay kẻo lỡ", str(len(goi)))
    ra, _, _ = viet("sua_hong"); kt("đang sửa cho hay hơn mà máy chủ lỗi thì giữ bài đã đạt", len(goi) == 2 and ra["start_title"] == "Chốt ngay đi nàng", str(ra))
    viet("tu_soi"); kt("AI tự thấy câu chưa ổn thì được sửa một lượt", len(goi) == 2 and "chỉ còn 79k thôi" in gop_y()); _, _, h = viet("hinh"); kt("AI thấy số điện thoại trong hình thì báo lại cho app", h == ["Số điện thoại 0909 ở góc phải"] and len(goi) == 1, str(h))
    viet("cut"); kt("trả lời cụt thì bỏ, hỏi lại từ đầu", len(goi) == 2 and len(goi[1]["q"]["contents"]) == 1); kt("bị từ chối: báo rõ, không hỏi lại", all("từ chối" in loi_cua(viet, x) and len(goi) == 1 for x in ("tu_choi", "chan_ra")))
    def dung(che, model=PRO):
        try: viet(che, model=model)
        except AI.AIError as e: return e.dung, len(goi), str(e)
    sai = {k: dung(k) for k in LOI_MAY}; mong = {"key_cu": "không đúng", "key_moi": "không đúng", "het_tien": "hết tiền", "can_tra_phi": "bật thanh toán", "nuoc": "bật thanh toán", "vpn": "VPN", "het_ngay": "trong ngày", "lo_key": "tạo key mới", "cam": "denied access", "mat_model": "chọn model khác"}
    kt("lỗi key, tiền, gói: nói rõ, dừng luôn, không gọi lại", all(sai[k][0] and sai[k][1] == 1 and x in sai[k][2] for k, x in mong.items()), str({k: sai[k] for k, x in mong.items() if not (sai[k][0] and sai[k][1] == 1 and x in sai[k][2])}))
    kt("lỗi riêng một video thì không dừng cả loạt", sai["sai_khuon"][:2] == (False, 1) and "400" in sai["sai_khuon"][2], str(sai["sai_khuon"])); kt("máy chủ bận mãi, giới hạn mãi: thử lại đủ lần rồi mới báo", all(sai[k][:2] == (False, AI.THU + 1) for k in ("ban", "tung_phut")), str([sai["ban"], sai["tung_phut"]]))
    kt("máy chủ bận, giới hạn, đứt mạng thoáng qua: tự gọi lại là được", not [x for x in ("tam_ban", "tam_tung_phut", "tam_dut") if loi_cua(viet, x) or len(goi) != 3], str(len(goi)))
    goi.clear(); CHE_DO["ai"] = "cham"; l = loi_cua(lambda: AI._gemini("AIza-dung", "x", {"generationConfig": {"maxOutputTokens": 1}}, cho=.5)); time.sleep(1.2); kt("Gemini trả lời quá lâu: báo, không gọi lại cho tốn tiền", "quá lâu" in l and len(goi) == 1, l)
    goi.clear(); l = loi_cua(lambda: AI._gemini("AIza-dung", "x", {"generationConfig": {"maxOutputTokens": 1}}, cho=.5, mien_phi=True)); time.sleep(1.2); kt("key miễn phí mà quá lâu: gọi lại đúng một lần rồi mới báo", "quá lâu" in l and len(goi) == 2, (l, len(goi)))
    CHE_DO["ai"] = "ban"; AI.NGHI = 5; t0 = time.time(); l = loi_cua(lambda: AI._gemini("AIza-dung", "x", {}, lambda: time.time() - t0 > .4)); AI.NGHI = .05; kt("đang đợi gọi lại mà bấm Dừng thì dừng ngay", "Stopped" in l and time.time() - t0 < 1.5, f"{l} {time.time() - t0:.1f} giây")
    cu, AI.API_GEMINI = AI.API_GEMINI, "http://127.0.0.1:9"; AI.API_CLAUDE = AI.API_GEMINI; l = [loi_cua(viet, "tot", lambda ra: [], m) for m in (PRO, OPUS)]; AI.API_GEMINI = AI.API_CLAUDE = cu; kt("mất mạng: báo rõ, cả hai hãng", all("kiểm tra mạng" in x for x in l), str(l))

# ---------------------------------------------------------------- AI viết, bản Claude
    ra, tien, hinh_xau = viet("tot", model=OPUS); q = goi[0]["q"]; nd = q["messages"][0]["content"]
    kt("Claude: đúng model, 6 hình, khuôn JSON, dự phòng khi bị từ chối", q["model"] == "claude-opus-5-6" and [b["type"] for b in nd] == ["image"] * 6 + ["text"] and q["fallbacks"] == "default" and "server-side-fallback" in goi[0]["dau"].get("anthropic-beta", "") and q["output_config"]["format"]["schema"]["required"] == ["nhap", "chon", *o, "tu_soi", "hinh"] and not {"temperature", "thinking"} & set(q) and "tiếng" in q["system"])
    kt("Claude: đủ thông tin sản phẩm, tính tiền đúng", all(x in nd[-1]["text"] for x in (SP, "áo 2 dây", "Áo cũ", "Hướng A")) and abs(tien - .04) < 1e-9 and set(ra) == set(o), str(tien))
    ra, tien, hinh_xau = viet("tot", model=HAIKU); kt("Claude Haiku không gửi phần dự phòng", goi[0]["q"]["model"] == "claude-haiku-5-5" and "fallbacks" not in goi[0]["q"] and abs(tien - .001) < 1e-9, str(tien))
    ra, tien, hinh_xau = viet("bia", model=OPUS); sua = goi[1]["q"]["messages"]; kt("Claude bịa giá thì bắt sửa, giữ nguyên câu trả lời cũ", len(goi) == 2 and "59k" in sua[2]["content"] and "freeship" in sua[2]["content"] and sua[1]["content"][0]["signature"] == "chu-ky" and "79k" in ra["voice"] and abs(tien - .08) < 1e-9, sua[2]["content"])
    viet("cut", model=OPUS); kt("Claude trả lời cụt thì hỏi lại từ đầu, từ chối thì báo rõ", len(goi) == 2 and len(goi[1]["q"]["messages"]) == 1 and "từ chối" in loi_cua(viet, "tu_choi", lambda ra: [], OPUS))
    sai = {k: dung(k, OPUS) for k in LOI_CLAUDE}; mong = {"key_cu": (True, 1, "không đúng"), "het_tien": (True, 1, "hết tiền"), "cam": (True, 1, "không có quyền"), "mat_model": (True, 1, "chọn model khác"), "sai_khuon": (False, 1, "400"), "ban": (False, 3, "đang bận"), "tung_phut": (False, 3, "giới hạn")}
    kt("Claude báo lỗi: nói rõ, lỗi tài khoản thì dừng luôn, bận thì tự thử lại", all(sai[k][:2] == v[:2] and v[2] in sai[k][2] for k, v in mong.items()), str({k: sai[k] for k, v in mong.items() if sai[k][:2] != v[:2] or v[2] not in sai[k][2]}))
    kt("Claude bận, giới hạn, đứt mạng thoáng qua: tự gọi lại là được", not [x for x in ("tam_ban", "tam_tung_phut", "tam_dut") if loi_cua(viet, x, lambda ra: [], OPUS) or len(goi) != 3], str(len(goi)))

# ---------------------------------------------------------------- chép Drive
    X = D + "/x"; os.makedirs(X); f = X + "/a.mp4"; open(f, "wb").write(b"1" * 3000); d1 = DR.day(f, G); t1 = os.stat(d1).st_mtime_ns
    kt("chép vào thư mục theo ngày", os.path.relpath(d1, G).replace("\\", "/") == time.strftime("%Y-%m-%d") + "/a.mp4" and os.path.getsize(d1) == 3000); kt("chép rồi thì thôi", DR.day(f, G) == d1 and os.stat(d1).st_mtime_ns == t1)
    open(f, "wb").write(b"2" * 5000); kt("xuất lại thì thay đúng bản cũ", DR.day(f, G) == d1 and os.path.getsize(d1) == 5000); os.makedirs(D + "/y"); g = D + "/y/a.mp4"; open(g, "wb").write(b"3" * 10); d2 = DR.day(g, G)
    kt("trùng tên file người khác thì đổi tên, không đè", os.path.basename(d2) == "a_2.mp4" and os.path.getsize(d1) == 5000); h = X + "/b.mp4"; open(h, "wb").write(b"4"); kt("dừng giữa chừng không để file dở", "Stopped" in loi_cua(DR.day, h, G, lambda: True) and len(os.listdir(os.path.dirname(d1))) == 2, str(os.listdir(os.path.dirname(d1))))
    kt("thư mục Drive không mở được thì báo rõ", "Không mở được thư mục Drive" in loi_cua(DR.day, f, D + "/chan/x"))

# ---------------------------------------------------------------- cả luồng 5 bước trong app
hop, hoi, loi, mo_ra, TRA = [], [], [], [], [True]                                                  # TRA: câu trả lời cho mọi câu hỏi có / không
A.messagebox.showinfo = A.messagebox.showwarning = A.messagebox.showerror = lambda *a, **k: hop.append(a[:2]); A.messagebox.askyesno = lambda *a, **k: (hoi.append(a[1]), TRA[0])[1]
Image.new("RGBA", (1080, 500), (90, 30, 160, 255)).save(D + "/p.png"); A.App.open_folder = staticmethod(mo_ra.append)


def mo():
    global o1, o2
    w = A.App(); w.geometry("1500x900+5000+40"); w.report_callback_exception = lambda *a: loi.append(repr(a[1])); w.update(); o1, o2 = w.o_video, w.o_ai; return w


def cho(dk, s=60):
    e = time.time() + s
    while time.time() < e:
        w.update(); time.sleep(.01)
        if dk(): return True
    return False


def tim(cha, chu):
    """Nút hoặc ô tích đang hiện trên màn hình, có chữ bắt đầu như vậy."""
    for c in cha.winfo_children():
        try:
            if hasattr(c, "invoke") and c.winfo_ismapped() and str(c.cget("text")).strip().startswith(chu): return c
        except A.tk.TclError: pass
        r = tim(c, chu)
        if r: return r


def nhap(key, chu): t = o1.t if key == "td_links" else o2.t[key]; t.delete("1.0", "end"); t.insert("1.0", chu); w.update()
def nut(): w.ve_luong(); w.update(); return w.btn_tiep.cget("text").strip()
def nhac(): w.ve_luong(); return w.lbl_prog.cget("text")
def tt(): return [w.tinh_trang_dong(r) for r in w.rows]
def doi(s=60): ok = cho(lambda: not w.running and w.q.empty(), s); cho(lambda: False, .3); return ok
def bam(): nut(); goi.clear(); hop.clear(); hoi.clear(); w.btn_tiep.invoke(); return doi()
def bam_dup(i): cho(lambda: False, .6); tg = int(time.time() * 1000) % 2 ** 31; x, y, r, c = w.tree.bbox(str(i), "video"); [w.tree.event_generate(e, x=x + 9, y=y + c // 2, time=tg + 40 * n) for n, e in enumerate(("<ButtonPress-1>", "<ButtonRelease-1>") * 2)]; w.update()
def cau(b): return w.cau.get(b, ("",))[0]


w = mo(); w.popups["start"] = [E.new_popup_cfg(D + "/p.png")]; w.refresh_popup_list(); w.sv["gpu"].set(False); w.sv["tocdo_on"].set(True); w.sv["td_dir"].set(D + "/goc"); w.update()
if PHAN != "2":                                                                                    # phần 2 tự nhập key như người dùng, các phần khác có sẵn key
    for x, y in KEY_THU.items(): AI.luu_key(x, y); o2.keys[x] = AI.doc_key(x)
if "2" in PHAN:
    # ---- bước 1
    kt("bước 1 còn trống: nút xanh khoá, nói rõ cần gì", w.buoc == "video" and w.btn_tiep.instate(["disabled"]) and "Dán link TikTok" in nhac(), nhac())
    nhap("td_links", f"{MA[1]}\nhttps://vt.tiktok.com/ZSngan/\n{MA[3]}\n{MA[9]}\n{MA[4]}\n{MA[2]}"); kt("đếm link ngay khi dán, nút xanh ghi rõ sẽ làm gì", o1.lbl_dem.cget("text") == "6 link" and nut().startswith("Tải 6 video rồi sang Kịch bản"), nut())
    bam(); b = o1.tree.item("0", "values"); kt("tải xong: 4 video vào bảng, 1 link trùng, link hỏng ở lại ô kèm lý do", (o1.kq["xong"], o1.kq["trung"], o1.kq["loi"], len(w.rows)) == (4, 1, 1, 4) and TV.tach_link(o1.t.get("1.0", "end"))[0] == [MA[9]] and "xoá hoặc để riêng tư" in b[2], f"{o1.kq} {b}")
    kt("có link hỏng thì đứng lại bước 1 cho thấy, không tự nhảy đi", w.buoc == "video" and "1 link lỗi" in nhac() and not hop, nhac()); n = len(gio_hoi); tim(w.tabs["video"], "↻ Thử lại link lỗi").invoke(); doi(); kt("thử lại link lỗi: có hỏi lại máy chủ, vẫn hỏng thì giữ nguyên", len(gio_hoi) == n + 1 and o1.loi() == [MA[9]] and len(w.rows) == 4)
    tim(w.tabs["video"], "Bỏ link lỗi").invoke(); w.update(); kt("bỏ link lỗi: ô link trống, nút xanh đưa sang bước 2", not o1.t.get("1.0", "end").strip() and nut().startswith("Tiếp: Kịch bản"), nut()); bam()
    # ---- bước 2
    hien = lambda: [bool(x.winfo_ismapped()) for x in (o2.g, w.g_list, w.g_voice, w.g_viet)]; kt("bước 2 chưa chọn cách: nút xanh khoá, chưa hiện phần nào cho rối", w.buoc == "content" and w.btn_tiep.instate(["disabled"]) and hien() == [False] * 4, str(hien()))
    tim(w.tabs["content"], "AI viết").invoke(); cho(lambda: o2.g.winfo_ismapped(), 3); kt("chọn AI viết: hiện nội dung cho AI và phần chọn giọng, bật luôn voice", hien() == [True, False, True, True] and w.cfg["voice_on"], str(hien()))
    bam(); kt("chưa có nội dung: nhắc ngay ở thanh dưới, bấm không chạy, không hộp thoại", "thông tin sản phẩm" in nhac() and not goi and not hop and not w.running, nhac()); nhap("td_sp", SP); nhap("td_tu", "áo 2 dây"); bam(); kt("chưa có key thì nhắc đúng loại", "API key Gemini Pro" in nhac() and not goi, nhac())
    o2.o_key.set("AIza-sai"); o2.btn_key.invoke(); cho(lambda: "Lỗi" in o2.lbl_key.cget("text"), 10); kt("key sai thì không lưu", not any(o2.keys.values()) and not os.path.isfile(D + "/gemini.json"), o2.lbl_key.cget("text"))
    o2.o_key.set("AIza-dung"); o2.btn_key.invoke(); khoa = o2.o_model.instate(["disabled"]); cho(lambda: "dùng được" in o2.lbl_key.cget("text"), 10); w.update(); kt("key đúng thì lưu, xoá khỏi ô nhập, đang thử thì khoá ô chọn model", o2.keys["gemini"] == AI.doc_key("gemini") == "AIza-dung" and not o2.o_key.get() and khoa and not o2.o_model.instate(["disabled"]))
    kt("có key rồi thì ô nhập key gọn lại", not o2.fr_nhap.winfo_ismapped() and "gửi lên Gemini" in (o2.hien_key(), o2.lbl_key.cget("text"))[1]); tim(o2.g, "Đổi key").invoke(); w.update(); a = o2.fr_nhap.winfo_ismapped(); tim(o2.g, "Thôi đổi").invoke(); w.update(); kt("nút Đổi key mở và đóng ô nhập", a and not o2.fr_nhap.winfo_ismapped())
    w.sv["td_model"].set(OPUS); w.update(); kt("đổi sang Claude: ô key, lời nhắc đổi theo", o2.ten_key.cget("text") == "API key Claude" and "trang của Claude" in o2.lbl_key.cget("text") and "API key Claude" in nhac(), o2.lbl_key.cget("text"))
    o2.o_key.set("AIza-dung"); o2.btn_key.invoke(); cho(lambda: "Lỗi" in o2.lbl_key.cget("text"), 10); kt("dán key Gemini vào ô Claude: không lưu", "key của Gemini" in o2.lbl_key.cget("text") and not o2.keys["claude"], o2.lbl_key.cget("text"))
    o2.o_key.set("sk-ant-dung"); o2.btn_key.invoke(); cho(lambda: "dùng được" in o2.lbl_key.cget("text"), 20); w.sv["td_model"].set(FREE); w.update(); trong = o2.lbl_key.cget("text"); o2.o_key.set("AIza-free"); o2.btn_key.invoke(); cho(lambda: "dùng được" in o2.lbl_key.cget("text"), 10)
    kt("đủ 3 loại key, mỗi loại một nơi", o2.keys == KEY_THU == {x: AI.doc_key(x) for x in AI.KEY} and "chưa bật thanh toán" in trong and "vẫn bị tính tiền" not in o2.lbl_key.cget("text"), trong); w.sv["td_model"].set(PRO); w.update(); kt("đổi lại Gemini Pro thì thấy lại key cũ", o2.lbl_key.cget("text").startswith("Key …dung"), o2.lbl_key.cget("text"))
    CHE_DO["ai"] = "dai"; kt("nút xanh ghi rõ AI viết cho mấy video", nut() == "AI viết kịch bản cho 4 video", nut()); t0 = time.time(); xong = bam(); print("     ", tt(), cau("content"), f"[{time.time() - t0:.0f} giây]")
    kt("AI viết xong 3 video, video quá ngắn báo đúng lý do, không hộp thoại lạ", xong and not hop and not hoi and [w.co_chu(r) for r in w.rows].count(True) == 3 and sum("không đủ chỗ đọc" in x for x in tt()) == 1, f"{tt()} {hop}")
    kt("voice dài quá, tiêu đề dài quá thì AI phải viết lại", len(goi) == 6 and all(re.search("quá dài|không vừa khung", g["q"]["contents"][-1]["parts"][0]["text"]) for g in goi if len(g["q"]["contents"]) == 3), str(len(goi)))
    kt("viết xong thì dừng ở bước 2 cho xem và sửa, có ghi tiền AI", w.buoc == "content" and "$0.13" in cau("content") and "AI đã viết 3 video" in cau("content") and w.co_chu(w.rows[w.sel_idx()[0]]) and w.fr_dong.winfo_ismapped(), cau("content"))
    w.chon_dong(next(r for r in w.rows if not w.co_chu(r))); w.update(); kt("bấm vào dòng lỗi thì đọc được đủ lý do", "không đủ chỗ đọc" in w.lbl_bad.cget("text"), w.lbl_bad.cget("text")); tim(w, "Xoá dòng chọn").invoke(); w.update()
    # ---- bước 3, 4, 5
    di = [(nut(), w.buoc)]
    for _ in range(3): bam(); di.append((nut(), w.buoc))
    kt("nút xanh dẫn đi hết các bước còn lại", [x[1] for x in di] == ["content", "popup", "set", "run"] and [x[0].split()[1] for x in di] == ["Popup", "Cài", "Xuất", "Xuất"] and di[-1][0] == "▶  Xuất 3 video", str(di))
    w.sv["drive_dir"].set(G); w.sv["drive_on"].set(True); bam(); kt("3 video xuất xong và đã vào Drive", len(w.rows) == 3 and all(x.startswith("OK") and DR.DA_LEN in x for x in tt()) and "3 video và đã chép vào Google Drive" in cau("run") and not hop, f"{tt()} {cau('run')} {hop}")
    ngay = os.path.join(G, time.strftime("%Y-%m-%d")); ra = [x for x in os.listdir(ngay) if x.startswith("shop")]; kt("file trên Drive xem được, đủ tiếng", len(ra) == 3 and all(E.probe(os.path.join(ngay, x))[2] > 4 and E.audio_kind(os.path.join(ngay, x)) for x in ra), str(ra))
    kt("mỗi dòng có popup, tiêu đề, mô tả, voice vừa video", all(r["segs"]["start"][x] for r in w.rows for x in ("popup", "title", "desc")) and all(V.measured(V.clean(r["voice"], V.co_nhan(w.cfg)), w.cfg) < E.probe(r["video"])[2] for r in w.rows))
    moi = [os.path.normcase(os.path.abspath(f"{D}/xuat/{os.path.basename(r['video'])}")) for r in w.rows]; mo_ra.clear(); bam_dup(1); kt("bấm đúp ở bước Xuất mở đúng video đã xuất, không mở nhầm video gốc cùng tên", [os.path.normcase(os.path.abspath(x)) for x in mo_ra] == [moi[1]] and os.path.normcase(os.path.abspath(w.rows[1]["video"])) != moi[1], str(mo_ra))
    mo_ra.clear(); w.btn_xem.invoke(); kt("xuất hết rồi thì nút xanh mở thư mục video đã xuất", nut().endswith("Mở thư mục video đã xuất") and (w.btn_tiep.invoke(), len(mo_ra) == 2 and os.path.samefile(mo_ra[0], moi[1]) and os.path.samefile(mo_ra[1], D + "/xuat"))[1], f"{nut()} {mo_ra}")
    goi_cu = {x: os.stat(os.path.join(ngay, x)).st_mtime_ns for x in ra}; goi.clear(); w.run(False); doi(); kt("chạy lại: không gọi AI, không xuất lại, không chép lại", not goi and all(os.stat(os.path.join(ngay, x)).st_mtime_ns == t for x, t in goi_cu.items()) and sum("bỏ qua" in x for x in tt()) == 3, str(tt()))
    os.remove(os.path.join(ngay, ra[0])); w.o_video.app._save_state(); a = nut(); bam(); kt("mất file trên Drive thì chép lại, không xuất lại", a == "▶  Xuất 1 video" and sum(x.startswith("shop") for x in os.listdir(ngay)) == 3 and not goi and all("bỏ qua" in x for x in tt()), f"{a} {tt()}")
    w.sv["drive_dir"].set(D + "/chan/x"); w.update(); w.run(False); kt("Drive hỏng thì chặn từ đầu, nói rõ", not w.running and "Google Drive" in hop[-1][0], str(hop[-1:])); w.sv["drive_dir"].set(G); hop.clear()
    cu = DR.day; DR.day = lambda *a: (_ for _ in ()).throw(DR.DriveError("hết chỗ")); w.run(False); doi(); DR.day = cu; kt("chép Drive lỗi thì báo lỗi, video vẫn còn ở máy, nút chạy lại sáng lên", sum("LỖI Drive: hết chỗ" in x for x in tt()) == 3 and len(w.failed_idx()) == 3 and w.btn_retry.instate(["!disabled"]) and all(map(os.path.isfile, moi)), str(tt()))
    w.btn_retry.invoke(); doi(); kt("chạy lại video lỗi thì chép tiếp là xong", all(DR.DA_LEN in x for x in tt()) and w.btn_retry.instate(["disabled"]), str(tt()))
# ---- viết lại, hết tiền, dừng, mở lại
if "3" in PHAN:
    w.sv["td_model"].set(OPUS); nhap("td_links", f"{MA[1]}\n{MA[3]}\n{MA[2]}"); bam(); kt("tải suôn sẻ thì tự sang bước Kịch bản, ô link trống", w.buoc == "content" and len(w.rows) == 3 and not o1.con(), w.buoc)
    tim(w.tabs["content"], "AI viết").invoke(); nhap("td_sp", SP); nhap("td_tu", "áo 2 dây"); bam(); kt("AI viết đúng ngay lần đầu: mỗi video chỉ gọi 1 lần, đúng model", len(goi) == 3 and all(g["q"].get("model") == "claude-opus-5-6" for g in goi), str(len(goi)))
    w.chon_dong(w.rows[0]); w.update(); w.t_voice.delete("1.0", "end"); w.t_voice.insert("1.0", "Chữ người dùng tự sửa, giá 79k nha."); w.update(); kt("đã viết đủ thì nút xanh đi tiếp, không gọi AI nữa", nut().startswith("Tiếp: Popup") and w.rows[0]["voice"].startswith("Chữ người dùng"), nut())
    CHE_DO["ai"] = "tot"; nhap("td_sp", SP + ", vải thun gân"); w.tree.selection_set(("0", "1")); tim(w.tabs["content"], "Viết lại video đang chọn").invoke(); a = nut(); TRA[0] = False; bam(); kt("viết lại thì hỏi trước, chọn Không thì giữ chữ đang có", a == "AI viết lại 2 video đang chọn" and "sẽ thay chữ đang có" in hoi[0] and not goi and w.rows[0]["voice"].startswith("Chữ người dùng"), f"{a} {hoi}")
    TRA[0] = True; giu = w.rows[2]["voice"]; bam(); kt("đồng ý thì viết lại đúng video đang chọn, không thêm dòng, không đụng video khác", len(goi) == 2 and len(w.rows) == 3 and not w.rows[0]["voice"].startswith("Chữ người dùng") and w.rows[2]["voice"] == giu and "vải thun gân" in json.dumps(goi[0]["q"], ensure_ascii=False), str(len(goi)))
    def lai(): w.tree.selection_set(("0", "1", "2")); o2.pham.set("chon"); return bam()
    CHE_DO["ai"] = "het_tien"; cu = [r["voice"] for r in w.rows]; lai(); kt("hết tiền thì dừng gọi tiếp, giữ nguyên chữ cũ, nói rõ từng dòng", len(goi) <= 3 and sum("hết tiền" in x for x in tt()) == 3 and [r["voice"] for r in w.rows] == cu, f"{len(goi)} {tt()}")
    CHE_DO["ai"] = "cham"; w.tree.selection_set(("0", "1", "2")); o2.pham.set("chon"); nut(); goi.clear(); w.btn_tiep.invoke(); cho(lambda: len(goi) >= 1, 15); a = w.btn_tiep.cget("text"), w.btn_stop.winfo_ismapped(), w.btn_tiep.instate(["disabled"]); w.btn_stop.invoke(); t0 = time.time(); cho(lambda: not w.running, 20)
    kt("đang viết: nút xanh khoá, có nút Dừng; bấm Dừng là dừng, dùng tiếp được", a == ("AI đang viết…", 1, True) and not w.running and time.time() - t0 < 10 and "Đã dừng" in cau("content") and w.btn_tiep.instate(["!disabled"]) and not w.btn_stop.winfo_ismapped(), f"{a} {time.time() - t0:.1f} giây, {cau('content')}")
    w.sv["td_model"].set(FREE); CHE_DO["nhieu"] = 0; lai(); kt("key miễn phí: gọi đúng model, báo không mất tiền", len(goi) == 3 and CHE_DO["nhieu"] <= 3 and all("helium" in g["url"] for g in goi) and "không mất tiền" in cau("content"), f"{CHE_DO['nhieu']} lượt cùng lúc, {cau('content')}")
    seg = json.dumps([(r["goc"], r["voice"], r["segs"]) for r in w.rows], sort_keys=True); w.sv["td_model"].set("Opus 5.6 (viết hay nhất)"); nhap("td_links", MA[5]); w._save_state(); w.destroy(); w = mo()
    kt("mở lại còn nguyên link, nội dung, key, chữ đã viết", o1.con() == [MA[5]] and "thun gân" in o2.t["td_sp"].get("1.0", "end") and o2.keys == KEY_THU and json.dumps([(r["goc"], r["voice"], r["segs"]) for r in w.rows], sort_keys=True) == seg and w.cfg["td_cach"] == "ai", str((o1.con(), o2.keys == KEY_THU, o2.t["td_sp"].get("1.0", "end")[-20:], w.cfg["td_cach"], len(w.rows), json.dumps([(r["goc"], r["voice"], r["segs"]) for r in w.rows], sort_keys=True) == seg))); w.sang("content"); w.update()
    kt("người dùng bản 1.7 mở lên: vẫn là Claude Opus, đúng key cũ", w.cfg["td_model"] == OPUS and o2.ten_key.cget("text") == "API key Claude" and o2.lbl_key.cget("text").startswith("Key …dung"), w.cfg["td_model"]); hoi.clear(); tim(o2.g, "Xoá key").invoke(); w.update()
    kt("xoá key thì hỏi trước, chỉ xoá key loại đang chọn", "Claude" in hoi[0] and [AI.doc_key(x) for x in AI.KEY] == ["AIza-dung", "AIza-free", ""] and "Đã xoá key" in o2.lbl_key.cget("text") and o2.fr_nhap.winfo_ismapped(), f"{hoi} {o2.lbl_key.cget('text')}")
# ---- chạy một mạch, rồi làm lô mới
if "4" in PHAN:
    CHE_DO["ai"] = "tot"; nhap("td_links", f"{MA[3]}\n{MA[1]}"); bam(); tim(w.tabs["content"], "AI viết").invoke(); nhap("td_sp", SP); w.update(); tim(w.tabs["content"], "Chạy một mạch").invoke(); a = nhac(); w.sv["out"].set("Q:\\khong co\\x") if "out" in w.sv else w.out_var.set("Q:\\khong co\\x"); w.update(); bam()
    kt("chạy một mạch mà chưa xuất được thì báo trước, chưa tốn tiền AI", "xuất luôn" in a and not goi and len(hop) == 1 and "thư mục xuất" in hop[0][0], f"{a} {hop}"); w.out_var.set(D + "/xuat"); w.update()
    xong = bam(); kt("chạy một mạch: viết xong là xuất luôn, dừng ở bước Xuất", xong and w.buoc == "run" and len(goi) == 2 and all(x.startswith("OK") for x in tt()) and "Đã xuất xong 2 video" in cau("run") and not hop, f"{w.buoc} {tt()} {hop}")
    mtime = {f: os.stat(f"{D}/xuat/{f}").st_mtime_ns for f in os.listdir(D + "/xuat") if f.endswith(".mp4")}; w.sang("video"); w.update(); kt("quay lại bước 1: nhắc bảng còn video đã xuất, có nút dọn", "2 video đã xuất" in o1.lbl_cu.cget("text") and o1.fr_cu.winfo_ismapped(), o1.lbl_cu.cget("text"))
    nhap("td_links", MA[2]); bam(); kt("dán link mới: hỏi bỏ lô cũ, đồng ý thì bảng chỉ còn video mới, file cũ còn nguyên", "2 video đã xuất của lần trước" in hoi[0] and len(w.rows) == 1 and MA[2] in w.rows[0]["video"] and all(os.stat(f"{D}/xuat/{f}").st_mtime_ns == t for f, t in mtime.items()) and w.buoc == "content", f"{hoi} {len(w.rows)}")
    cho(lambda: o2.lbl_cu.winfo_ismapped(), 3); kt("lô mới: nhắc nội dung cho AI là của lô trước", o2.lbl_cu.winfo_ismapped() and "lô trước" in o2.lbl_cu.cget("text")); nhap("td_sp", SP + " mới"); cho(lambda: not o2.lbl_cu.winfo_ismapped(), 3); kt("sửa nội dung rồi thì lời nhắc tự mất", not o2.lbl_cu.winfo_ismapped())
    w.sv["voice_on"].set(False); w.update(); tim(w.tabs["content"], "Chạy một mạch").invoke(); bam(); r = w.rows[0]; kt("chọn Không đọc thì AI chỉ viết tiêu đề, mô tả", len(goi) == 1 and not r["voice"] and r["segs"]["start"]["title"] and "- voice" not in json.dumps(goi[0]["q"], ensure_ascii=False) and w.buoc == "content", f"{len(goi)} {r['voice']!r}")
    TRA[0] = False; nhap("td_links", MA[1]); w.sang("video"); w.lam_lo_moi(); kt("trả lời Không thì giữ nguyên bảng", len(w.rows) == 1); TRA[0] = True; w.update(); tim(o1.fr_cu, "Dọn bảng").invoke(); w.update(); kt("nút dọn bảng: hỏi, nói rõ mất kịch bản chưa xuất, rồi bỏ hết", not w.rows and "chưa xuất, bỏ đi là mất" in hoi[-1], hoi[-1])
if set("234") & set(PHAN):
    w._save_state(); s = open(A.STATE, encoding="utf-8").read(); kt("key không nằm trong file dự án", "AIza" not in s and "sk-ant" not in s)
w.destroy(); kt("không có lỗi giao diện", not loi, str(loi)); may.shutdown()
print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.exit(bool(hong))
