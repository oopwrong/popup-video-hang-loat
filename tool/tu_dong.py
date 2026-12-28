"""Hai bước đầu của luồng. Bước 1: tải video từ link TikTok. Bước 2, phần «AI viết»: AI xem hình trong video rồi viết lời đọc, tiêu đề, mô tả,
app đọc thử và bắt viết lại cho vừa độ dài video, vừa khung popup."""
import hashlib, json, os, random, re, threading, time, webbrowser
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import ttk, filedialog, messagebox
import engine as E
import cau_hook as H
import dip as DIP
import voice as V
import tai_video as TV
import viet_ai as AI
import giao_dien as GD
from giao_dien import px

DOC_DAI = 60                                                        # lời đọc dài nhất chừng này giây, dù video dài hơn
DOC_NGAN = 3                                                        # video còn ít hơn chừng này giây thì không đủ chỗ đọc
DAY = 0.76                                                          # lời bán hàng nhiều dấu phẩy, nhiều giá nên đọc chậm hơn V.chars_for tính chừng này (đo ở cả 2 giọng)
CUNG_LUC, NHIEU_KEY = 3, 5                                          # làm mấy video cùng lúc; nhiều nhất mấy key miễn phí, cũng là số video AI viết cùng lúc nhiều nhất
NGHI_DOT = (45, 120, 240)                                           # video hỏng vì máy chủ bận, quá lượt mỗi phút, đứt mạng: nghỉ chừng này giây rồi tự viết lại
# mỗi ô chữ trên hình nên dài tối đa chừng này ký tự: liếc một giây là đọc xong
MAX_CHU = {"start": {"title": 32, "desc": 70}, "mid": {"title": 28, "desc": 40}, "end": {"title": 28, "desc": 40}, "all": {"title": 18, "desc": 20}}
CHU = ("title", "desc")
VIET_XONG = "AI viết xong"


def _khoa(p):
    return os.path.normcase(os.path.abspath(p))


def dau_tin(tin):
    """Dấu của thông tin sản phẩm: video viết với cùng thông tin thì cùng dấu, để tiêu đề của chúng không trùng nhau."""
    return hashlib.sha1(json.dumps([tin[k].split() for k in ("sp", "tu", "mau")], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def cho_doc(cfg, goc):
    """(số giây nên đọc, số giây tối đa đọc được) của video gốc dài goc giây, tính theo tốc độ xuất."""
    k, at = E.toc(cfg), max(0.0, float(cfg["voice_at"]))
    return min(DOC_DAI, goc / k - at - E.VOICE_DUOI), goc / min(k, 1.0) - at - 0.1       # nhanh quá không đủ chỗ thì lúc xuất app tự giảm về 1x


def khung_mac_dinh():
    """Chưa có popup nào thì viết cho vừa khung chữ của popup chuẩn."""
    return {"file": "", "zones": {k: E.default_zone(k, E.STD_POPUP_W, 800) for k in E.KINDS}}


def nhan_gia(cac_gia):
    """Chữ trên nhãn giá hiện suốt video: «Giá 79k», có nhiều mức giá thì «Giá từ 79k». Không có giá thì rỗng."""
    return ("Giá từ " if len(cac_gia) > 1 else "Giá ") + cac_gia[min(cac_gia)] if cac_gia else ""


def tran_chu(p, s, k):
    """Số ký tự tối đa nên viết cho ô k của popup p ở phần s. Thẻ có sẵn tự co theo chữ, còn popup tự làm thì tuỳ khung chữ rộng hay hẹp."""
    z = p["zones"][k]
    return MAX_CHU[s][k] if p.get("gian") and not p.get("cao") else max(8, min(MAX_CHU[s][k], int(E.max_chars(z, (z["max_size"] + z["min_size"]) // 2) * 0.9)))


def can_viet(cfg, pops, giay, cac_gia=None, lech=0, trung=lambda loai, chu: False):
    """Các ô AI phải viết cho 1 video: {tên ô: (mô tả, số ký tự, hàm chỉ ra chỗ nên sửa)}.
    cac_gia: giá người dùng đưa. Có giá thì hoặc tiêu đề đầu hoặc câu chốt cuối nói giá, chỗ kia nói điểm đáng mua; lech chẵn là đầu video nói giá.
    trung(loại, chữ): video khác trong lô đã dùng câu hook hoặc tiêu đề này chưa."""
    kiem_hook = lambda t: H.xau(t) or H.kho(t) or ("câu mở đầu trùng với video khác. Đổi sang kiểu mở đầu khác hẳn" if trung("hook", H.cau_dau(t)) else "")
    o = {"voice": ("lời đọc thành tiếng, câu đầu tiên là câu hook", V.chars_for(giay * DAY, cfg), kiem_hook)} if cfg["voice_on"] else {}
    ten_gia = " hoặc ".join(list((cac_gia or {}).values())[:2])
    noi_gia = {"start": lech % 2 == 0, "end": lech % 2 == 1} if cac_gia else {}
    y = "nói thẳng một điểm đáng mua cụ thể, không nhắc giá"
    for s, p in pops.items():
        for k in CHU:
            if not p["zones"][k]["enabled"] or s == "all" and k == "title" and cac_gia:       # nhãn giá: app tự ghi đúng giá người dùng đưa, khỏi nhờ AI
                continue
            n, g = tran_chu(p, s, k), cac_gia if noi_gia.get(s) else None
            if k == "title":
                mo_ta = {"start": "tiêu đề hiện trên hình ở đầu video, " + (f"nói thẳng giá {ten_gia}" if g else y), "mid": "dòng chữ hiện ở giữa video, " + y + ", khác ý với tiêu đề đầu video",
                         "end": "câu chốt hiện ở cuối video, " + (f"nói thẳng giá {ten_gia}" if g else y + ", khác ý với các ô trên"),
                         "all": "nhãn nhỏ hiện suốt video, chỉ 2 đến 4 từ, một điểm đáng mua của sản phẩm"}[s]
                kiem = lambda t, n=n, g=g, s=s: AI.tieu_de_xau(t, n, g) or ("trùng với tiêu đề của video khác, đổi cách nói" if s == "start" and trung("tiêu đề", t) else "")
            else:
                mo_ta = {"end": "lời mời bấm vào giỏ hàng nằm dưới câu chốt, không hối thúc, không nói sắp hết hàng"}.get(
                    s, f"mô tả hiện trên hình ở {E.SEG_NAMES[s].lower()}, " + (f"có nhắc giá {ten_gia}" if s == "start" and cac_gia and not g and "all" not in pops else "nói thêm một điểm đáng mua mà tiêu đề chưa nói"))
                kiem = lambda t, n=n, s=s: f"dài {len(t)} ký tự, tối đa {n}. Rút còn một câu ngắn" if len(t) > n * 1.2 else "phải mời bấm vào giỏ hàng" if s == "end" and "giỏ" not in t.lower() else ""
            o[f"{s}_{k}"] = mo_ta, n, kiem
    return o


def soat(cfg, pops, giay, toi_da, stop, bao):
    """Hàm kiểm tra bài AI viết: chữ có vừa khung popup không, các tiêu đề có trùng nhau không, đọc lên có vừa video không.
    Hàm trả về có thêm .nhanh: kiểm y vậy nhưng độ dài lời đọc chỉ ước tính, dùng cho bài đã biết là phải viết lại."""
    def lam(ra, nhanh=False):
        loi, da = [], {}
        for s, p in pops.items():
            for k in E.khong_vua(p, {k: ra.get(f"{s}_{k}", "") for k in CHU}):
                if (o := f"{s}_{k}") in ra:
                    z = p["zones"][k]
                    loi.append(f"«{o}» dài {len(ra[o])} ký tự, không vừa khung. Rút còn dưới {max(6, min(MAX_CHU[s][k], int(E.max_chars(z, z['min_size']) * 0.9)))} ký tự.")
            t = " ".join(ra.get(f"{s}_title", "").lower().split())
            if t and da.setdefault(t, s) != s:
                loi.append(f"«{s}_title» trùng với «{da[t]}_title», hãy nói ý khác.")
        if loi or "voice" not in ra:
            return loi
        chu = V.clean(ra["voice"], V.co_nhan(cfg))
        if cfg["voice_engine"] == "eleven":                         # đọc thử là tốn credit, nên chỉ ước tính, chừa thêm cho chắc
            d = V.estimate(chu, cfg) * 1.1
        else:
            d = V.measured(chu, cfg) or V.estimate(chu, cfg)
            if not nhanh and giay * 0.45 < d < toi_da * 1.3:          # ước tính đã lệch hẳn thì khỏi đọc thử
                bao("đang đọc thử…")
                d = V.synth(chu, cfg, stop)[1]
        if d > toi_da or d < giay * 0.6:
            return [f"«voice» đọc mất {d:.1f} giây, {'quá dài' if d > toi_da else 'quá ngắn'}. Viết lại khoảng {max(20, int(len(chu) * giay * 0.9 / d / 10) * 10)} ký tự."]
        return []
    lam.nhanh = lambda ra: lam(ra, True)
    return lam


H.vi_du.update(H.goc(x.split("«")[1].split("»")[0]) for x in AI.KIEU_HOOK)
NOI_CAU = re.compile(r"(và|với|cùng|nhưng|mà|thì|là|cho|để|nên|vì|còn|của|bấm|xem|mua|đặt|giỏ|không còn|không chỉ|không phải|không lo|chẳng|đừng|thay vì|nếu|khi|dù|tuy|sau|trước)\b")     # mở đầu thế này thì đứng một mình không thành ý
LOI_NOI = re.compile(r"\b(chào|mình|em|shop|nha|nhé|ạ|ơi|đây|bạn|mọi người|cả nhà|hôm nay|video|tiktok|link|thôi)\b")            # câu nói chuyện, đọc thì hay mà để lên thẻ thì lạc


def _y_ngan(mo_ta, loi_doc=""):
    """Ý ngắn đầu tiên trong mô tả, đủ gọn để hiện ở giữa video: «Vải mềm, mặc mát cả ngày» → «Vải mềm»… Mô tả không có ý nào gọn thì tìm trong lời đọc, bỏ câu mở đầu và mấy câu nói chuyện. Vẫn không có thì rỗng."""
    for t, noi in ((mo_ta, False), (loi_doc[len(H.cau_dau(loi_doc)):], True)):
        for y in re.split(r"[.!?;,\n]+", t):
            y = " ".join(y.split())
            if 8 <= len(y) <= MAX_CHU["mid"]["title"] * 1.25 and y.count(" ") and not AI.gia(y) and not NOI_CAU.match(y.lower()) and not (noi and LOI_NOI.search(y.lower())):
                return y[0].upper() + y[1:]
    return ""


def goi_y(r, segs):
    """Chữ gợi ý cho các phần segs còn trống của một dòng, lấy từ chính lời đọc, tiêu đề, mô tả của dòng đó: {phần: {ô: chữ}}. Không có gì chắc chắn thì để trống."""
    chu = {k: r["segs"]["start"][k].strip() for k in CHU}
    gia = nhan_gia(AI.gia("\n".join([r["voice"], *(r["segs"][s][k] for s in E.SEGS for k in CHU)])))
    ra = {"all": {"title": gia}, "mid": {"title": _y_ngan(chu["desc"], r["voice"].strip())}}
    if any(chu.values()):
        chot = chu["title"] if 0 < len(chu["title"]) <= MAX_CHU["end"]["title"] else "" if "all" in segs else gia            # nhãn suốt video đã nói giá rồi thì câu chốt khỏi nhắc lại
        ra["end"] = {"title": chot, "desc": "Bấm giỏ hàng để xem thêm"} if chot else {"title": "Bấm giỏ hàng để xem"}
    return {s: {k: v for k, v in ra.get(s, {}).items() if v} for s in segs if any(ra.get(s, {}).values()) and not any(r["segs"][s][k].strip() for k in E.KINDS)}


def cung_luc(model, so_key):
    """AI viết mấy video cùng lúc. Claude tính giới hạn theo số chữ mỗi phút nên giữ ít hơn."""
    loai = AI.MODELS[AI.ten_model(model)][0]
    return NHIEU_KEY if loai == "gemini" else CUNG_LUC if loai == "claude" else min(NHIEU_KEY, max(CUNG_LUC, so_key))


class Viet:
    """Một lần AI viết. Cài đặt và nội dung chụp lại lúc bấm nút, nên lúc đang chạy người dùng sửa gì ở app cũng không ảnh hưởng.
    Mỗi video là một việc riêng: hình, đề bài, câu trả lời, bài sửa đều nằm trong lượt gọi mot(i) của nó, các video chỉ dùng chung danh sách câu đã dùng (có khoá).
    key: một hoặc nhiều key, cách nhau bằng xuống dòng. Key nào hỏng hoặc hết lượt thì bỏ key đó, video đang viết dở được viết lại từ đầu bằng key khác.
    viec: [{"ma", "video", "chu" (chú thích gốc trên TikTok), "pops": {phần: cài đặt popup}}]"""
    def __init__(self, cfg, key, tin, viec, tieu_de, stop, gui, hook=()):
        self.cfg, self.tin, self.viec, self.tieu_de, self.stop, self.gui, self.hook = cfg, tin, viec, list(tieu_de), stop, gui, list(hook)
        self.keys, self.hong = {k: [0, 0] for k in AI.cac_key(key)}, {}     # key -> [đang viết mấy video, đã nhận mấy video]; key không dùng được nữa -> lý do
        self.loi_doc = {}                                           # video -> lời đọc mới nhất, để các video không kể cùng một chuyện
        self.khoa, self.tien, self.chet, self.mo_lai = threading.Lock(), 0.0, "", 0             # chet: hết key dùng được, lý do; mo_lai: lúc có lượt miễn phí mới
        self.giu = {(loai, H.goc(t)): -1 for loai, ds in (("tiêu đề", self.tieu_de), ("hook", self.hook)) for t in ds}         # câu -> video đang giữ câu đó
        self.goc_nhin, self.kieu_hook = (random.sample(q, len(q)) for q in (AI.GOC_NHIN, AI.KIEU_HOOK))
        self.gia, self.lech = AI.gia(f"{tin['sp']}\n{tin['tu']}"), random.randrange(4)         # lech lẻ hay chẵn: đầu hay cuối video nói giá; từ 2 trở lên: video đầu viết kiểu quanh năm
        self.dau = [f"V{i + 1:02d}-" + "".join(random.choices("ACDEFGHKMNPQRTVWXY34679", k=5)) for i in range(len(viec))]

    def bai_khac(self, i, loi_doc):
        """Ghi lại bài mới nhất của video i, trả về bài của các video khác trong lô, kể cả video đang viết dở."""
        with self.khoa:
            self.loi_doc[i] = loi_doc
            return [t for j, t in self.loi_doc.items() if j != i]

    def lay_key(self):
        """Giao key đang rảnh nhất."""
        with self.khoa:
            con = [k for k in self.keys if k not in self.hong]
            if not con:
                raise AI.AIError(self.chet or "chưa có API key", True)
            k = min(con, key=self.keys.get)
            self.keys[k][0] += 1
            self.keys[k][1] += 1
            return k

    def bo_key(self, key, e):
        with self.khoa:
            if key in self.hong:
                return
            self.hong[key] = e
            self.mo_lai = min(filter(None, (self.mo_lai, e.mo_lai)), default=0)
            if len(self.hong) == len(self.keys):
                ly_do = list(dict.fromkeys(map(str, self.hong.values())))
                self.chet = ly_do[0] if len(ly_do) == 1 else "không còn key nào dùng được: " + "; ".join(f"…{k[-4:]} {x}" for k, x in self.hong.items())
        if len(self.keys) > 1:
            self.gui("keyhong", key, str(e), e.mo_lai)

    def trung(self, i, loai, chu):
        """Video khác đã dùng hoặc đang định dùng câu này thì True. Chưa ai dùng thì giữ luôn cho video i, nên hai video viết cùng lúc cũng không trùng câu."""
        g = H.goc(chu)
        with self.khoa:
            for k in [k for k, v in self.giu.items() if v == i and k[0] == loai]:              # bản nháp trước của chính video này thì nhả ra
                del self.giu[k]
            return bool(g) and self.giu.setdefault((loai, g), i) != i

    def mot(self, i):
        """Viết và đọc thử cho 1 video. Trả về {"voice", "segs", "khop", "hinh": thứ đáng ngại AI thấy trong hình}."""
        v, cfg = self.viec[i], self.cfg
        bao = lambda chu: self.gui("tam", v["ma"], chu)
        if self.stop():
            raise E.Stopped()
        if self.chet:
            raise AI.AIError(self.chet, True)
        bao("AI đang xem hình…")
        if not os.path.isfile(v["video"]):
            raise AI.AIError("không thấy file video")
        goc = E.probe(v["video"])[2]
        giay, toi_da = cho_doc(cfg, goc)
        if cfg["voice_on"] and giay < DOC_NGAN:
            raise AI.AIError(f"video chỉ dài {goc:.1f} giây, không đủ chỗ đọc")
        o = can_viet(cfg, v["pops"], giay, self.gia, i + self.lech, lambda loai, chu: self.trung(i, loai, chu))

        def doi_key(cu, e):
            nonlocal key
            self.bo_key(cu, e)
            key = self.lay_key()
            with self.khoa:
                self.keys[cu][0] -= 1
            return key

        while True:
            key = self.lay_key()
            with self.khoa:
                da_dung, hook_cu = list(self.tieu_de), list(self.hook)
            try:
                ra, tien, hinh = AI.viet(key, cfg["td_model"], v["video"], goc, dict(self.tin, chu_thich=v["chu"]), o, soat(cfg, v["pops"], giay, toi_da, self.stop, bao), da_dung,
                                         self.goc_nhin[i % len(self.goc_nhin)], self.stop, bao, self.kieu_hook[i % len(self.kieu_hook)], hook_cu, self.dau[i], DIP.dan((i + self.lech // 2) % 2 == 0), tu_cham=True, bai_khac=lambda loi_doc: self.bai_khac(i, loi_doc), doi_key=doi_key)
                break
            except AI.AIError as e:
                if not e.dung:
                    raise
                self.bo_key(key, e)
                if self.chet:
                    raise AI.AIError(self.chet, True)
                bao("đổi sang key khác…")
            finally:
                with self.khoa:
                    self.keys[key][0] -= 1
        with self.khoa:
            self.tien += tien
            self.tieu_de += [t for k, t in ra.items() if k.endswith("_title")][:1]
            self.hook += filter(None, [H.cau_dau(ra.get("voice"))])
            if ra.get("voice"):
                self.loi_doc[i] = ra["voice"]
        d = V.measured(V.clean(ra["voice"], V.co_nhan(cfg)), cfg) or giay if "voice" in ra else 0
        return {"voice": ra.get("voice"), "khop": d >= giay * 0.7 and giay < DOC_DAI, "hinh": hinh,
                "segs": {s: {"popup": p["file"], **({"title": nhan_gia(self.gia)} if s == "all" and self.gia else {}), **{k: ra[f"{s}_{k}"] for k in CHU if f"{s}_{k}" in ra}} for s, p in v["pops"].items()}}

    def chay(self):
        """Viết hết các video. Từng video xong thì báo gui("viet", i, bài, lỗi, đợi lượt miễn phí mới hay không).
        Video hỏng vì trục trặc nhất thời thì nghỉ một lúc rồi tự viết lại: thử một video trước, được thì mới viết tiếp các video kia."""
        con, dot = list(range(len(self.viec))), 0
        while con:
            hong = {}                                               # video hỏng vì trục trặc nhất thời -> lý do

            def lam(i):
                try:
                    self.gui("viet", i, self.mot(i), "", False)
                except E.Stopped:
                    self.gui("viet", i, None, "", False)
                except Exception as e:
                    if getattr(e, "tam", False):
                        hong[i] = E.loi_chu(e)
                    else:
                        self.gui("viet", i, None, E.loi_chu(e), bool(self.chet and self.mo_lai))
            tho = con[:1] if dot else []
            for i in tho:
                lam(i)
            if hong:                                                # video thử vẫn chưa được thì các video kia khỏi gọi cho mất công
                hong = dict.fromkeys(con, *hong.values())
            else:
                with ThreadPoolExecutor(max_workers=cung_luc(self.cfg["td_model"], len(self.keys))) as ex:
                    list(ex.map(lam, con[len(tho):]))
            con = sorted(hong)
            if dot == len(NGHI_DOT):                                # đợi mấy lượt rồi vẫn hỏng thì báo lỗi
                for i in con:
                    self.gui("viet", i, None, hong[i], False)
                return
            for i in con:
                self.gui("tam", self.viec[i]["ma"], f"{re.split(', (?:hãy|đợi)', hong[i])[0]}, {NGHI_DOT[dot]} giây nữa app tự viết lại")
            try:
                TV._cho(NGHI_DOT[dot] if con else 0, self.stop)
            except E.Stopped:
                for i in con:
                    self.gui("viet", i, None, "", False)
                return
            dot += 1


def tai_het(links, thu_muc, stop, gui):
    """Tải từng link vào thu_muc. Báo từng link qua gui("taixong", i, loại, dữ liệu): "xong", "trung" (cùng video với link khác), "loi", "dung"."""
    khoa, ma_cua = threading.Lock(), {}

    def nhan(i, ma):
        with khoa:
            return ma_cua.setdefault(ma, i) == i

    def lam(i):
        try:
            if stop():
                raise E.Stopped()
            gui("tai", i, "đang tải…")
            v = TV.tai(links[i], thu_muc, stop, lambda ma: nhan(i, ma))
            gui("taixong", i, "xong" if v else "trung", v)
        except E.Stopped:
            gui("taixong", i, "dung", None)
        except Exception as e:
            gui("taixong", i, "loi", E.loi_chu(e))
    with ThreadPoolExecutor(max_workers=CUNG_LUC) as ex:
        list(ex.map(lam, range(len(links))))


def o_chu(app, cha, key, cao, wrap, doi=None):
    """Ô chữ nhiều dòng gắn với một cài đặt, tự lưu. Trả về (khung, ô chữ). doi: gọi mỗi khi chữ đổi."""
    k = ttk.Frame(cha)
    t = tk.Text(k, height=cao, width=20, wrap=wrap, font=("Segoe UI", 10), undo=True)
    sb = ttk.Scrollbar(k, orient="vertical", command=t.yview)
    t.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    t.pack(side="left", fill="both", expand=True)
    t.insert("1.0", app.cfg[key])
    t.edit_reset()
    t.edit_modified(False)

    def sua(_):
        if t.edit_modified():
            t.edit_modified(False)
            app.cfg[key] = t.get("1.0", "end").strip()
            if doi:
                doi()
    t.bind("<<Modified>>", sua)
    return k, t


# ------------------------------------------------------------------ bước 1
class BuocVideo:
    """Ô link là hàng đợi: tải xong video nào thì video đó vào bảng và link của nó rời khỏi ô. Link lỗi ở lại để thử lại hoặc bỏ đi."""
    def __init__(self, app, ui, cha):
        self.app, self.hong, self.links = app, {}, []               # hong: link -> lý do không tải được
        note, group = ui.note, ui.group
        self.fr_cu = ttk.Frame(cha)                                  # chỉ hiện khi bảng đang có video
        ttk.Button(self.fr_cu, text="Dọn bảng, làm lô mới", command=app.lam_lo_moi).pack(side="right")
        self.lbl_cu = note(self.fr_cu, "", GD.CHU, width=1)
        self.lbl_cu.pack(side="left", fill="x", expand=True, padx=(2, 8))

        san = group(cha, "Hoặc lấy video có sẵn trong máy")
        san.pack(side="bottom", fill="x", padx=12, pady=(4, 10))
        k = ttk.Frame(san)
        k.pack(fill="x")
        for t, lenh in (("+ Thêm video…", app.add_files), ("+ Thêm cả thư mục…", app.add_folder), ("🔀 Trộn video…", app.open_mix)):
            ttk.Button(k, text=t, command=lenh).pack(side="left", padx=(0, 6))
        note(san, "Trộn video: cắt nhiều video thành đoạn ngắn rồi ghép ra video mới.").pack(fill="x", pady=(4, 0))

        g = self.g = group(cha, "Dán link TikTok")
        g.pack(fill="both", expand=True, padx=12, pady=(8, 6))
        g.columnconfigure(0, weight=1)
        g.rowconfigure(1, weight=1)
        g.rowconfigure(3, weight=1)
        note(g, "Mỗi dòng một link, dán cả danh sách được. App tải bản không watermark, tải xong thì video vào bảng bên trái.").grid(row=0, column=0, sticky="we", pady=(0, 4))
        k, self.t = o_chu(app, g, "td_links", 4, "none", self.dem)
        k.grid(row=1, column=0, sticky="nsew")
        h = ttk.Frame(g)
        h.grid(row=2, column=0, sticky="we", pady=(6, 4))
        self.lbl_dem = ttk.Label(h, text="", font=("Segoe UI", 10, "bold"))
        self.lbl_dem.pack(side="left")
        self.btn_bo = ttk.Button(h, text="Bỏ link lỗi", command=self.bo_loi)
        self.btn_lai = ttk.Button(h, text="↻ Thử lại link lỗi", command=self.thu_lai)
        k = self.fr_kq = ttk.Frame(g)
        k.grid(row=3, column=0, sticky="nsew", pady=(0, 4))
        self.tree = ttk.Treeview(k, columns=("so", "link", "tt"), show="headings", height=3, selectmode="browse")
        for c, t, r, dan in (("so", "#", 34, False), ("link", "Link / video", 250, True), ("tt", "Trạng thái", 300, True)):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=px(r), minwidth=px(30), anchor="w", stretch=dan)
        for t, mau in (("done", GD.XANH_CHU), ("err", GD.DO), ("bo", GD.MO)):
            self.tree.tag_configure(t, foreground=mau)
        sb = ttk.Scrollbar(k, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.ly_do)
        self.lbl_loi = note(g, "", GD.DO)                            # lý do dài quá cột thì đọc đủ ở đây
        self.lbl_loi.grid(row=4, column=0, sticky="we")
        self.lbl_loi.grid_remove()
        k = ttk.Frame(g)
        k.grid(row=5, column=0, sticky="we", pady=(2, 0))
        ttk.Label(k, text="Lưu video gốc ở").pack(side="left", padx=(0, 10))
        ttk.Button(k, text="Chọn…", command=self.chon_cho).pack(side="right", padx=(6, 0))
        ttk.Entry(k, textvariable=app.sv["td_dir"]).pack(side="left", fill="x", expand=True)
        self.bo_link({(r.get("goc") or {}).get("link") for r in app.rows})            # bản cũ để nguyên link đã tải trong ô
        self.dem()

    def chon_cho(self):
        d = filedialog.askdirectory(parent=self.app)
        if d:
            self.app.sv["td_dir"].set(d)

    def thu_muc(self):
        cfg = self.app.cfg
        return cfg["td_dir"].strip() or os.path.join(os.path.dirname(os.path.abspath(cfg["out"].strip() or ".")), "video_goc_tai_ve")

    def bo_link(self, bo):
        """Bỏ khỏi ô những dòng chỉ gồm các link này."""
        cu = self.t.get("1.0", "end").strip("\n").splitlines()
        moi = [d for d in cu if not (lk := TV.tach_link(d)[0]) or any(x not in bo for x in lk)]
        if len(moi) != len(cu):
            self.t.delete("1.0", "end")
            self.t.insert("1.0", "\n".join(moi))
            self.t.edit_reset()
            self.app.cfg["td_links"] = self.t.get("1.0", "end").strip()

    def con(self):
        """Link trong ô chưa thử tải lần nào."""
        return [x for x in TV.tach_link(self.app.cfg["td_links"])[0] if x not in self.hong]

    def loi(self):
        return [x for x in TV.tach_link(self.app.cfg["td_links"])[0] if x in self.hong]

    def ly_do(self, _=None):
        s = self.tree.selection()
        chu = str(self.tree.item(s[0], "values")[2]) if s else ""
        self.lbl_loi.configure(text=chu)
        self.lbl_loi.grid() if chu.startswith("LỖI") else self.lbl_loi.grid_remove()

    def dem(self):
        """Đếm lại link và vẽ lại bảng tiến độ. Đang tải thì để yên bảng."""
        app = self.app
        links, la = TV.tach_link(app.cfg["td_links"])
        loi = [x for x in links if x in self.hong]
        self.lbl_dem.configure(text=(f"{len(links)} link" + (f", {len(loi)} link lỗi" if loi else "") if links else "Chưa có link nào") + (f", {la} dòng không phải link TikTok" if la else ""),
                               foreground=GD.DO if la or loi else GD.CHU)
        for b in (self.btn_bo, self.btn_lai):
            b.pack(side="right", padx=(6, 0)) if loi and not app.running else b.pack_forget()
        if not app.running:
            self.tree.delete(*self.tree.get_children())
            for i, x in enumerate(links):
                self.tree.insert("", "end", iid=str(i), values=(i + 1, x, f"LỖI: {self.hong[x]}" if x in self.hong else "chưa tải"), tags=("err",) if x in self.hong else ())
            self.ly_do()
        co = bool(self.tree.get_children())
        self.fr_kq.grid() if co else self.fr_kq.grid_remove()
        self.g.rowconfigure(3, weight=int(co))                      # không có bảng tiến độ thì nhường hết chỗ cho ô dán link
        app.hen_ve()

    def ve_cu(self):
        """Dòng nhắc bảng đang có video của lần trước."""
        n, xong = len(self.app.rows), sum(map(self.app.da_xuat, self.app.rows))
        self.lbl_cu.configure(text=f"Bảng đang có {n} video" + (f", {xong} video đã xuất." if xong else "."))
        if n and not self.app.running:
            self.fr_cu.pack(side="top", fill="x", padx=12, pady=(8, 0), before=self.g)
        else:
            self.fr_cu.pack_forget()

    def viec_tiep(self, sang):
        """(chữ nút xanh, hàm, câu nhắc, màu) khi đang ở bước 1. sang: (chữ, hàm) để qua bước 2."""
        app, con, loi = self.app, self.con(), self.loi()
        if con:
            return f"Tải {len(con)} video rồi sang Kịch bản  →", self.chay, "Link được gửi lên tikwm.com để lấy bản không watermark.", GD.CHU
        if app.rows:
            return (*sang, *(app.cau.get("video") or ((f"{len(loi)} link chưa tải được, xem dòng đỏ. Bỏ qua thì bấm nút xanh để đi tiếp.", GD.DO) if loi else (f"Có {len(app.rows)} video trong bảng.", GD.CHU))))
        if loi:
            return f"↻ Thử lại {len(loi)} link lỗi", self.thu_lai, "Chưa tải được video nào, xem lý do ở dòng đỏ.", GD.DO
        return sang[0], None, "Dán link TikTok, hoặc thêm video có sẵn trong máy để bắt đầu.", GD.CHU

    def thu_lai(self):
        self.chay(self.loi())

    def bo_loi(self):
        self.bo_link(set(self.loi()))
        self.app.cau.pop("video", None)
        self.dem()

    def chay(self, links=None):
        app = self.app
        links = links or self.con()
        if app.running or not links:
            return
        thu_muc = self.thu_muc()
        try:
            os.makedirs(thu_muc, exist_ok=True)
        except OSError as e:
            return messagebox.showerror("Không dùng được thư mục lưu video gốc", f"{thu_muc}\n\n{e.strerror or e}\nHãy chọn thư mục khác.")
        cu = [r for r in app.rows if app.da_xuat(r)]
        if cu and messagebox.askyesno("Làm lô mới", f"Bảng còn {len(cu)} video đã xuất của lần trước. Bỏ chúng khỏi bảng để làm lô mới cho gọn?\n\n"
                                                    "File trong máy vẫn còn nguyên. Chọn No thì video mới xếp chung với video cũ."):
            app.bo_dong(cu)
        app.sv["td_dir"].set(thu_muc)
        self.links, self.moi, self.kq = links, [], {"xong": 0, "co": 0, "trung": 0, "loi": 0, "dung": 0}
        for x in links:
            self.hong.pop(x, None)
        self.tree.delete(*self.tree.get_children())
        for i, x in enumerate(links):
            self.tree.insert("", "end", iid=str(i), values=(i + 1, x, "đang chờ"))
        app.cau.pop("video", None)
        app.bat_dau("Đang tải…", f"Đang tải {len(links)} video…", len(links))
        self.ly_do()
        self.dem()

        def runner():
            loi = ""
            try:
                tai_het(links, thu_muc, lambda: app.stop_flag, lambda *a: app.q.put(a))
            except Exception as e:
                loi = E.loi_chu(e)
            app.q.put(("taihet", loi))
        app._runner = threading.Thread(target=runner, daemon=True)
        app._runner.start()

    def ghi(self, i, chu, tag="", link=None):
        if self.tree.exists(str(i)):
            c = self.tree.item(str(i), "values")
            self.tree.item(str(i), values=(c[0], link or c[1], chu), tags=(tag,) if tag else ())
            self.tree.see(str(i))

    def mot_xong(self, i, loai, v):
        app, link = self.app, self.links[i]
        if loai == "xong":
            r = next((x for x in app.rows if _khoa(x["video"]) == _khoa(v["file"])), None)
            loai = "co" if r else "xong"
            if r is None:
                r = app.new_row(v["file"])
                app.rows.append(r)
                self.moi.append(r)
            r["goc"] = {"link": link, "dau": (r.get("goc") or {}).get("dau", ""), "chu": v["chu_thich"]}
            app.refresh_table()
        self.kq[loai] += 1
        if loai == "loi":
            self.hong[link] = v
        elif loai != "dung":
            self.bo_link({link})
        self.ghi(i, *{"xong": ("đã tải, đã vào bảng", "done"), "co": ("đã có sẵn trong bảng", "bo"), "trung": ("trùng với một link khác", "bo"),
                      "loi": (f"LỖI: {v}", "err"), "dung": ("đã dừng, chưa tải", "bo")}[loai], os.path.basename(v["file"]) if loai in ("xong", "co") else None)
        n = sum(self.kq.values())
        app.tien_do(n, f"Đang tải video: xong {n}/{len(self.links)}…")
        app._save_state()

    def xong(self, loi):
        app, k = self.app, self.kq
        app.ket_thuc()
        s = ". ".join(x for x in (f"LỖI: {loi}" if loi else "", f"Đã tải {k['xong']} video" if k["xong"] else "", f"{k['co']} video đã có sẵn trong bảng" if k["co"] else "", f"{k['trung']} link trùng" if k["trung"] else "",
                                  f"{k['loi']} link lỗi, xem dòng đỏ" if k["loi"] else "", "Đã dừng giữa chừng" if k["dung"] else "") if x) + "."
        app.log_line(f"Tải từ link TikTok: {s}")
        xau = bool(loi or k["loi"])
        app.cau["video"] = (s, GD.DO if xau else GD.CHU)
        if self.moi:
            app.chon_dong(self.moi[0])
        if not xau and not k["dung"] and app.rows and app.buoc == "video":
            app.sang("content")
        self.dem()


# ------------------------------------------------------------------ bước 2, phần AI viết
class BangAI:
    def __init__(self, app, ui, cha):
        self.app, self.keys, self.t, self.viec, self.dong, self._dang_thu, self._mo_key = app, {loai: AI.doc_key(loai) for loai in AI.KEY}, {}, None, [], False, False
        self.tt_key, self.hen, self._hen_job = {}, None, None       # key -> (tình trạng, màu); hẹn giờ viết tiếp khi hết lượt miễn phí
        app.sv["td_model"].set(AI.ten_model(app.cfg["td_model"]))   # tên model lưu từ bản cũ thì đổi sang tên mới
        note, group = ui.note, ui.group
        self.note = note
        dam = ("Segoe UI", 10, "bold")
        g = self.g = group(cha, "Nội dung để AI viết")
        self.lbl_cu = note(g, "Đây là nội dung của lô trước. Lô này là sản phẩm khác thì sửa lại trước khi bấm viết.", GD.DO)
        self.lbl_sp = ttk.Label(g, text="Thông tin sản phẩm: tên, giá, ưu đãi, chất liệu, màu, size…", font=dam)
        self.lbl_sp.pack(anchor="w", pady=(0, 2))
        k, self.t["td_sp"] = o_chu(app, g, "td_sp", 4, "word", self.da_sua)
        k.pack(fill="x")
        k = ttk.Frame(g)
        k.pack(fill="x", pady=(6, 2))
        k.columnconfigure((0, 1), weight=1, uniform="k")
        for c, (key, ten) in enumerate((("td_tu", "Keyword cần có"), ("td_mau", "Kịch bản mẫu (không bắt buộc)"))):
            ttk.Label(k, text=ten, font=dam).grid(row=0, column=c, sticky="w", padx=(c * 10, 0), pady=(0, 2))
            f, self.t[key] = o_chu(app, k, key, 2, "word", self.da_sua)
            f.grid(row=1, column=c, sticky="we", padx=(c * 10, 0))
        note(g, "Giá và ưu đãi AI chỉ được dùng đúng những gì ghi ở đây.").pack(fill="x", pady=(0, 4))

        k = ttk.Frame(g)
        k.pack(fill="x")
        k.columnconfigure(1, weight=1)
        ttk.Label(k, text="Model AI").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=2)
        h = ttk.Frame(k)
        h.grid(row=0, column=1, sticky="we")
        self.o_model = ttk.Combobox(h, textvariable=app.sv["td_model"], values=list(AI.MODELS), state="readonly", width=32)
        self.o_model.pack(side="left")
        self.btn_doi = ttk.Button(h, text="Đổi key…", command=self.mo_key)
        self.btn_xoa = ttk.Button(h, text="Xoá key", command=self.xoa_key)
        self.ten_key = ttk.Label(k, text="")
        self.ten_key.grid(row=1, column=0, sticky="w", padx=(0, 12), pady=2)
        h = self.fr_nhap = ttk.Frame(k)
        h.grid(row=1, column=1, sticky="we")
        self.o_key = tk.StringVar()
        self.e_key = ttk.Entry(h, textvariable=self.o_key, show="•", width=12)
        self.btn_key = ttk.Button(h, text="Lưu & kiểm tra", command=self.thu_key)
        ttk.Button(h, text="Lấy key ↗", command=lambda: webbrowser.open(AI.KEY[self.loai()][1])).pack(side="right")
        self.btn_key.pack(side="right", padx=4)
        self.e_key.pack(side="left", fill="x", expand=True)
        self.lbl_key = note(k, "", width=1)
        self.lbl_key.grid(row=2, column=1, sticky="we")
        self.fr_ds = ttk.Frame(k)                                   # có từ 2 key trở lên thì mỗi key một dòng
        self.fr_ds.columnconfigure(1, weight=1)
        app.sv["td_model"].trace_add("write", self.doi_model)

    def khung_viet(self, cha):
        """Phần «viết cho video nào», đặt sau phần chọn giọng."""
        self.fr_hen = ttk.Frame(cha)
        ttk.Button(self.fr_hen, text="Không đợi nữa", command=self.bo_hen).pack(side="right", padx=(8, 0))
        self.lbl_hen = self.note(self.fr_hen, "", GD.CAM, width=1)
        self.lbl_hen.pack(side="left", fill="x", expand=True)
        self.pham, self.rb = tk.StringVar(value="moi"), {}
        for v in ("moi", "chon"):
            self.rb[v] = ttk.Radiobutton(cha, value=v, variable=self.pham, command=self.app.ve_luong)
            self.rb[v].pack(anchor="w")
        ttk.Checkbutton(cha, text="Chạy một mạch: viết xong thì gắn popup và xuất luôn, không dừng lại cho xem", variable=self.app.sv["td_luon"],
                        command=self.app.ve_luong).pack(anchor="w", pady=(6, 0))
        self.hien_key()
        self.nho_hen(self.app.cfg["td_hen"])

    def da_sua(self):
        self.app.cfg["td_cu"] = False
        self.app.hen_ve()

    def ve(self):
        """Cập nhật số video và lời nhắc theo bảng."""
        app = self.app
        moi, chon = len(self.chua_co()), len(app.sel_idx())
        self.rb["moi"].configure(text=f"Các video chưa có kịch bản ({moi} video)")
        self.rb["chon"].configure(text=f"Viết lại video đang chọn ở bảng ({chon} video)")
        if app.cfg["td_cu"]:
            self.lbl_cu.pack(fill="x", pady=(0, 4), before=self.lbl_sp)
        else:
            self.lbl_cu.pack_forget()
        if self.hen:
            self.lbl_hen.configure(text=f"Hết lượt miễn phí hôm nay. App tự viết tiếp {len(self.con_hen())} video lúc {AI.gio(self.hen['luc'])}, cứ để app mở.")
            self.fr_hen.pack(fill="x", pady=(0, 6), before=self.rb["moi"])
        else:
            self.fr_hen.pack_forget()
        for x in (self.o_model, self.btn_key, self.btn_doi, self.btn_xoa):
            x.state(["disabled"] if app.running or self._dang_thu else ["!disabled"])

    # ---- key
    def loai(self, model=None):
        """Model (mặc định là model đang chọn) dùng loại key nào."""
        return AI.MODELS[AI.ten_model(model or self.app.sv["td_model"].get())][0]

    def doi_model(self, *_):
        self._mo_key = False
        self.hien_key()

    def mo_key(self):
        self._mo_key = not self._mo_key
        self.hien_key()
        if self._mo_key:
            self.e_key.focus_set()

    def hien_key(self, chu="", mau=GD.MO):
        """Có key rồi thì gọn lại một dòng, chưa có thì hiện ô nhập. Gemini miễn phí giữ được nhiều key, có từ 2 key thì liệt kê từng key."""
        loai = self.loai()
        ds, nhieu = AI.cac_key(self.keys[loai]), loai == "gemini_free"
        self.ten_key.configure(text="API key " + AI.KEY[loai][0])
        hang = "Claude" if loai == "claude" else "Gemini"
        self.lbl_key.configure(foreground=mau, text=(f"Key …{ds[0][-4:]}  ·  " if len(ds) == 1 else f"{len(ds)} key  ·  " if ds else "") + (chu or (
            f"Đã lưu trên máy này, viết {cung_luc(self.app.sv['td_model'].get(), len(ds))} video cùng lúc. Khi viết, hình trong video và nội dung ở trên được gửi lên {hang}." if ds else AI.KEY[loai][2])))
        nhap = not ds or self._mo_key
        for x in (self.ten_key, self.fr_nhap):
            x.grid() if nhap else x.grid_remove()
        self.btn_doi.configure(text=("Thôi thêm" if nhieu else "Thôi đổi") if self._mo_key else "Thêm key…" if nhieu else "Đổi key…")
        can = [x for x, co in ((self.btn_doi, ds and (len(ds) < NHIEU_KEY or not nhieu or self._mo_key)), (self.btn_xoa, len(ds) == 1)) if co]
        if can != [x for x in (self.btn_doi, self.btn_xoa) if x.winfo_manager()]:
            for x in (self.btn_doi, self.btn_xoa):
                x.pack_forget()
            for x in can:
                x.pack(side="left", padx=(6, 0))
        for x in self.fr_ds.winfo_children():
            x.destroy()
        for i, key in enumerate(ds if len(ds) > 1 else []):
            tt, m = self.tt_key.get(key, ("đã lưu", GD.MO))
            ttk.Label(self.fr_ds, text=f"Key {i + 1}  …{key[-4:]}").grid(row=i, column=0, sticky="w", padx=(0, 10))
            ttk.Label(self.fr_ds, text=tt, foreground=m, width=1).grid(row=i, column=1, sticky="we")
            ttk.Button(self.fr_ds, text="Xoá", width=5, command=lambda key=key: self.xoa_key(key)).grid(row=i, column=2, pady=1)
        self.fr_ds.grid(row=3, column=1, sticky="we", pady=(2, 0)) if len(ds) > 1 else self.fr_ds.grid_remove()
        self.app.hen_ve()

    def thu_key(self):
        loai, model, moi = self.loai(), self.app.sv["td_model"].get(), self.o_key.get().strip()
        moi = (AI.cac_key(moi) if loai == "gemini_free" else [moi] if moi else []) or AI.cac_key(self.keys[loai])
        if not moi:
            self.e_key.focus_set()
            return self.hien_key("Hãy dán API key vào ô trên trước.", GD.DO)
        self._dang_thu = True                                       # đang thử thì khoá, kẻo lưu nhầm key sang loại khác
        self.ve()
        self.hien_key("Đang kiểm tra…" if len(moi) == 1 else f"Đang kiểm tra {len(moi)} key…")

        def mot(key):
            try:
                return key, "", AI.thu_key(key, model)
            except Exception as e:                                  # key đúng mà hôm nay hết lượt thì vẫn lưu
                return (key, "", E.loi_chu(e)) if getattr(e, "mo_lai", 0) else (key, E.loi_chu(e), "")

        def go():
            with ThreadPoolExecutor(max_workers=NHIEU_KEY) as ex:
                self.app.q.put(("aikey", loai, list(ex.map(mot, moi))))
        threading.Thread(target=go, daemon=True).start()

    def key_xong(self, loai, kq):
        """kq: [(key, lỗi, lời nhắc)]. Key đúng thì lưu, key sai thì chỉ báo."""
        self._dang_thu = False
        cu = AI.cac_key(self.keys[loai]) if loai == "gemini_free" else []
        for key, loi, nhac in kq:
            self.tt_key[key] = (self.gon_loi(loi), GD.DO) if loi else (self.gon_loi(nhac), GD.CAM) if nhac else ("dùng được", GD.XANH_CHU)
        tot, sai = [k for k, loi, _ in kq if not loi], [f"…{k[-4:]} {loi}" if len(kq) > 1 else loi for k, loi, _ in kq if loi]
        ds = list(dict.fromkeys(cu + tot))
        thua, ds = len(ds[NHIEU_KEY:]), ds[:NHIEU_KEY]
        if tot:
            try:
                AI.luu_key(loai, "\n".join(ds))
            except (OSError, ValueError) as e:
                tot, sai = [], [f"không lưu được key ({e})"]
        if not tot:
            self.ve()
            return self.hien_key("Lỗi: " + "; ".join(sai), GD.DO)
        self.keys[loai], self._mo_key = "\n".join(ds), False
        self.o_key.set("")
        self.ve()
        nhac = " ".join(dict.fromkeys(x for _, loi, x in kq if x and not loi)) if len(ds) == 1 else ""
        chu = " ".join(filter(None, ("Key dùng được, đã lưu trên máy này." if len(tot) == 1 else f"{len(tot)} key dùng được, đã lưu trên máy này.", nhac,
                                     f"Không lưu {len(sai)} key: {'; '.join(sai)}." if sai else "", f"App giữ nhiều nhất {NHIEU_KEY} key nên bỏ bớt {thua} key." if thua else "")))
        self.hien_key(chu, GD.DO if nhac or sai else GD.XANH_CHU)

    @staticmethod
    def gon_loi(loi):
        """Rút câu báo lỗi của key cho vừa một dòng trong danh sách."""
        return re.sub(r"^(?:Nhưng key này|API key của Gemini|API key này|key này) |\s*\(.*?\)|(?<=tính tiền)\..*", "", loi)

    def key_hong(self, key, loi, mo_lai):
        """Đang viết mà một key hết lượt hoặc bị khoá: ghi ở dòng key đó, các key khác vẫn viết tiếp."""
        self.tt_key[key] = (self.gon_loi(loi), GD.CAM if mo_lai else GD.DO)
        self.app.log_line(f"Key …{key[-4:]}: {loi}")
        self.hien_key()

    def xoa_key(self, key=None):
        loai = self.loai()
        ds = AI.cac_key(self.keys[loai])
        key = key or (ds[0] if ds else "")
        if ds and messagebox.askyesno("Xoá key", f"Xoá API key {AI.KEY[loai][0]} …{key[-4:]} khỏi máy này?"):
            ds.remove(key)
            AI.luu_key(loai, "\n".join(ds)) if ds else AI.quen_key(loai)
            self.keys[loai], self._mo_key = "\n".join(ds), False
            self.hien_key("Đã xoá key khỏi máy này." + ("" if ds else " " + AI.KEY[loai][2]))

    # ---- hết lượt miễn phí thì hẹn giờ viết tiếp
    HEN = ("td_sp", "td_tu", "td_mau", "td_model", "td_luon")       # chụp lại để lúc viết tiếp vẫn đúng nội dung của lô này, dù người dùng đã nhập lô khác

    def con_hen(self):
        """Các dòng đang đợi viết tiếp: còn trong bảng và chưa có chữ."""
        return [i for i, r in enumerate(self.app.rows) if self.hen and r["ma"] in self.hen["ma"] and not self.app.co_chu(r)]

    def dat_hen(self, luc, dong, cfg, lan):
        self.nho_hen({"luc": luc, "ma": [r["ma"] for r in dong], "lan": lan, "cfg": {k: cfg[k] for k in self.HEN}})
        self.app._save_state()

    def nho_hen(self, hen):
        """Nhận hẹn vừa đặt, hoặc hẹn lưu từ lần mở trước. Mở app lên mà đã quá giờ thì thôi, để người dùng tự bấm."""
        try:
            self.hen = hen if hen and hen["luc"] > time.time() and hen["ma"] and not set(self.HEN) - set(hen["cfg"]) else None
        except (TypeError, KeyError, AttributeError):
            self.hen = None
        self.app.cfg["td_hen"] = self.hen
        self._xem_hen()

    def bo_hen(self):
        self.nho_hen(None)
        self.app._save_state()
        self.app.ve_luong()

    def _xem_hen(self):
        if self._hen_job:
            self.app.after_cancel(self._hen_job)
            self._hen_job = None
        if self.hen and time.time() >= self.hen["luc"] and not self.app.running and not self._dang_thu:
            hen, idx = self.hen, self.con_hen()
            self.nho_hen(None)
            if idx:
                self.app.log_line(f"Có lượt miễn phí mới, AI viết tiếp {len(idx)} video.")
                self.chay(idx, hen)
        elif self.hen:
            self._hen_job = self.app.after(3000, self._xem_hen)

    # ---- chạy
    def chua_co(self):
        return [i for i, r in enumerate(self.app.rows) if not self.app.co_chu(r)]

    def idx(self):
        """Các dòng sẽ viết khi bấm nút xanh."""
        return self.app.sel_idx() if self.pham.get() == "chon" else self.chua_co()

    def thieu(self):
        """(còn thiếu gì, ô cần điền), ("", None) nếu đủ rồi."""
        app = self.app
        if not (app.cfg["td_sp"].strip() or app.cfg["td_tu"].strip()):
            return "Nhập thông tin sản phẩm hoặc keyword để AI biết viết gì.", self.t["td_sp"]
        if not self.keys[self.loai()]:
            return f"Chưa có API key {AI.KEY[self.loai()][0]}. Dán key rồi bấm «Lưu & kiểm tra», hoặc chọn model khác.", self.e_key
        if not app.cfg["voice_on"] and not any(map(app.seg_on, E.SEGS)):
            return "Đang chọn «Không đọc» và cũng không chèn popup ở phần nào, nên AI không có gì để viết.", None
        return "", None

    def viec_tiep(self, sang):
        """(chữ nút xanh, hàm, câu nhắc, màu) khi đang ở bước 2 và chọn AI viết. sang: (chữ, hàm) để qua bước 3."""
        app, idx = self.app, self.idx()
        cau = app.cau.get("content")
        if self.pham.get() == "chon":
            nhan = f"AI viết lại {len(idx)} video đang chọn" if idx else "AI viết lại"
            if not idx:
                return nhan, None, "Bấm chọn video cần viết lại ở bảng bên trái.", GD.CHU
        elif not idx:
            return (*sang, *(cau or (f"Cả {len(app.rows)} video đã có kịch bản. Bấm vào từng video ở bảng để xem và sửa.", GD.XANH_CHU)))
        else:
            nhan = f"AI viết kịch bản cho {len(idx)} video"
        loi = self.thieu()[0]
        if not loi and cau and cau[1] == GD.DO:
            return nhan, self.chay, *cau
        if not loi and self.hen:
            return nhan, self.chay, f"{AI.gio(self.hen['luc'])} app tự viết tiếp. Muốn viết ngay thì đổi model hoặc thêm key rồi bấm nút xanh.", GD.CHU
        return nhan, self.chay, loi or ("Viết xong app gắn popup và xuất luôn." if app.cfg["td_luon"] else "Viết xong app dừng lại cho bạn xem và sửa, rồi mới sang Popup."), GD.DO if loi else GD.CHU

    def chay(self, idx=None, hen=None):
        """Viết cho các dòng idx (mặc định theo lựa chọn «Viết cho»). hen: tới giờ hẹn thì app tự gọi, dùng đúng nội dung đã chụp lại lúc hẹn."""
        app = self.app
        if app.running:
            return
        loi, o = ("", None) if hen else self.thieu()
        if loi:                                                     # lý do đã hiện đỏ ở thanh dưới, đưa con trỏ tới đúng ô còn thiếu
            if o:
                app.sc_chu.hien(o)
                o.focus_set()
            return app.bell()
        idx = self.idx() if idx is None else idx
        co = sum(app.co_chu(app.rows[i]) for i in idx)
        if not idx or co and not messagebox.askyesno("AI viết lại", f"{co} video đã có kịch bản. Chữ mới của AI sẽ thay chữ đang có. Tiếp tục?"):
            return
        cfg = json.loads(json.dumps({**app.cfg, **(hen["cfg"] if hen else {})}))
        if cfg["td_luon"] and not hen and not app.xuat_duoc():                  # chạy một mạch thì chỗ xuất phải sẵn sàng từ đầu
            return
        tin = {"sp": cfg["td_sp"], "tu": cfg["td_tu"], "mau": cfg["td_mau"]}
        self.dau, self.tin = dau_tin(tin), f"{tin['sp']}\n{tin['tu']}".strip()
        segs = [s for s in E.SEGS if app.seg_on(s)]
        kho = {s: app.deck([p for p in app.popups[s] if p.get("on", True)]) for s in segs}
        self.dong, viec = [app.rows[i] for i in idx], []
        for r in self.dong:
            pops = {s: app.pop_by_path(r["segs"][s]["popup"], s) or kho[s].next() or khung_mac_dinh() for s in segs}
            viec.append({"ma": r["ma"], "video": r["video"], "chu": (r.get("goc") or {}).get("chu", ""), "pops": json.loads(json.dumps(pops))})
        lam = {r["ma"] for r in self.dong}
        cu = [next((r["segs"][s]["title"] for s in E.SEGS if r["segs"][s]["title"]), "") for r in app.rows if r["ma"] not in lam and (r.get("goc") or {}).get("dau") == self.dau]
        self.kq, self.doi, self.lan_hen, cfg["td_cu"], app.cfg["td_cu"] = {"ok": 0, "loi": 0, "dung": 0, "doi": 0}, [], hen["lan"] if hen else 0, False, False
        self.nho_hen(None)                                          # viết bây giờ rồi thì khỏi đợi giờ hẹn nữa
        v = self.viec = Viet(cfg, self.keys[self.loai(cfg["td_model"])], tin, viec, [t for t in cu if t], lambda: app.stop_flag, lambda *a: app.q.put(a), [H.cau_dau(r["voice"]) for i, r in enumerate(app.rows) if i not in idx and r["voice"].strip()])
        app._save_state()
        app.cau.pop("content", None)
        self.cung = min(len(viec), cung_luc(cfg["td_model"], len(v.keys)))
        app.bat_dau("AI đang viết…", f"AI đang viết cho {len(viec)} video{f', {self.cung} video cùng lúc' if self.cung > 1 else ''}…", len(viec))
        for r in self.dong:
            app.ghi_tam(r["ma"], "chờ AI viết")

        def runner():
            loi = ""
            try:
                v.chay()
            except Exception as e:
                loi = E.loi_chu(e)
            app.q.put(("viethet", loi))
        app._runner = threading.Thread(target=runner, daemon=True)
        app._runner.start()

    def mot_xong(self, i, du, loi, doi):
        """Một video viết xong: ghi vào đúng dòng của video đó (theo dòng, không theo vị trí trong bảng) và lưu ngay, để có dừng giữa chừng cũng không mất phần đã trả tiền AI.
        doi: chưa viết được vì hết lượt miễn phí trong ngày."""
        app, r = self.app, self.dong[i]
        self.kq["ok" if du else "doi" if doi else "loi" if loi else "dung"] += 1
        if doi:
            self.doi.append(r)
        if du and any(x is r for x in app.rows):
            if du["voice"] is not None:
                r["voice"] = du["voice"]
                r.pop("khop", None)
                if du["khop"]:
                    r["khop"] = True
            for s, sg in du["segs"].items():
                r["segs"][s].update({k: v for k, v in sg.items() if v or k != "popup"})
            r["status"], r["goc"], r["hinh"], r["goi"] = "", {"link": "", "chu": "", **(r.get("goc") or {}), "dau": self.dau, "tin": self.tin}, du["hinh"], list(du["segs"])
            app._save_state()
        app.ghi_tam(r["ma"], VIET_XONG if du else "đợi lượt miễn phí mới" if doi else f"LỖI: {loi}" if loi else "")
        if app.la_dang_chon(r):
            app.on_select()
        n = sum(self.kq.values())
        app.tien_do(n, f"AI đang viết{f' {self.cung} video cùng lúc' if self.cung > 1 else ''}: xong {n}/{len(self.dong)} video…")

    def xong(self, loi):
        app, k = self.app, self.kq
        app.ket_thuc()
        self.pham.set("moi")
        free = self.loai(self.viec.cfg["td_model"]) == "gemini_free"
        cho = [r for r in self.doi if any(x is r for x in app.rows)]
        if cho:                                                     # tới giờ hẹn mà Google vẫn chưa trả lượt thì một tiếng sau thử lại, quá hai lần thì đợi hôm sau
            som, luc = self.lan_hen in (1, 2) and not k["ok"], self.viec.mo_lai + 90
            self.dat_hen(min(luc, time.time() + 3600) if som else luc, cho, self.viec.cfg, self.lan_hen + 1 if som else 1)
        s = ". ".join(x for x in (f"LỖI: {loi}" if loi else "", f"AI đã viết {k['ok']} video" if k["ok"] else "", f"{k['loi']} video chưa viết được, xem lý do ở dòng đỏ" if k["loi"] else "", "Đã dừng" if k["dung"] else "",
                                  f"Hết lượt miễn phí hôm nay, {AI.gio(self.hen['luc'])} app tự viết tiếp {len(cho)} video, cứ để app mở" if cho else "",
                                  f"Tiền AI khoảng ${self.viec.tien:.2f}" + (" (key miễn phí thì không mất tiền)" if free else "") if self.viec.tien else "") if x) + "."
        app.log_line(f"AI viết kịch bản: {s}")
        xau, viet_roi = bool(loi or k["loi"]), [r for r in self.dong if app.tam.get(r["ma"]) == VIET_XONG]
        app.cau["content"] = (s + ("" if xau or k["dung"] else " Bấm vào từng video để xem và sửa, ổn rồi thì đi tiếp."), GD.DO if xau else GD.XANH_CHU)
        xem = next((r for r in self.dong if app.tam.get(r["ma"], "").startswith("LỖI")), None) if xau and not viet_roi else viet_roi[0] if viet_roi else None
        if xem:
            app.chon_dong(xem)
        if viet_roi and not loi and not k["dung"] and app.cfg["td_luon"]:
            return app.xuat_mot_mach(viet_roi)
        if viet_roi and app.buoc == "content":
            app.after_idle(lambda: app.sc_chu.hien(app.fr_dong))
        app.ve_luong()
