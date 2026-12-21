"""Chèn popup (màu + chữ + logo) hàng loạt vào video bằng ffmpeg.

Ví dụ:
  python popup_tool.py --input danh_sach.xlsx --preview          # xem thử ảnh tĩnh
  python popup_tool.py --input danh_sach.xlsx --limit 3          # chạy thử 3 video
  python popup_tool.py --input danh_sach.xlsx --gpu --workers 3  # chạy tất cả

Xem README.md để biết cách đặt logo / hoa văn / font / sửa vị trí.
"""
import argparse, csv, datetime, json, os, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageChops, ImageDraw, ImageFont

if getattr(sys, "frozen", False):            # chạy từ file .exe: dữ liệu (templates, assets, fonts) nằm cạnh exe
    TOOL_DIR = os.path.dirname(os.path.abspath(sys.executable))
    os.environ["PATH"] = TOOL_DIR + os.pathsep + os.environ.get("PATH", "")   # ffmpeg.exe đi kèm
else:
    TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
REF_W, REF_H = 1080, 1920            # mọi toạ độ trong JSON tính theo khung 1080x1920
WIN_FONTS = r"C:\Windows\Fonts"
_warned = set()
NOWIN = 0x08000000 if os.name == 'nt' else 0   # không bật cửa sổ đen khi chạy từ app


def warn(msg):
    if msg not in _warned:
        _warned.add(msg)
        print("  [CẢNH BÁO]", msg)


# ------------------------------------------------------------------ font
def load_font(spec, size):
    if isinstance(spec, str):
        spec = {"file": spec}
    name = spec["file"]
    for base in (os.path.join(TOOL_DIR, "fonts"), WIN_FONTS, ""):
        p = os.path.join(base, name) if base else name
        if os.path.isfile(p):
            font = ImageFont.truetype(p, int(size))
            if spec.get("variation"):
                try:
                    font.set_variation_by_name(spec["variation"])
                except Exception:
                    warn(f"Font {name} không có kiểu '{spec['variation']}'")
            return font
    warn(f"Không tìm thấy font '{name}' (đặt vào tool\\fonts). Dùng font mặc định.")
    return ImageFont.truetype(os.path.join(WIN_FONTS, "arialbd.ttf"), int(size))


# ------------------------------------------------------------------ ảnh
def asset(path):
    p = path if os.path.isabs(path) else os.path.join(TOOL_DIR, path)
    if not os.path.isfile(p):
        warn(f"Thiếu file: {path} -> bỏ qua lớp này")
        return None
    return Image.open(p).convert("RGBA")


def paste_scaled(canvas, img, x, y, width=None, height=None):
    """Thu nhỏ bằng LANCZOS (không phóng to để khỏi vỡ)."""
    if width:
        height = round(img.height * width / img.width)
    elif height:
        width = round(img.width * height / img.height)
    else:
        width, height = img.size
    if width > img.width:
        warn(f"Ảnh {width}px rộng hơn file gốc {img.width}px -> sẽ bị mờ, hãy dùng file lớn hơn")
    img = img.resize((width, height), Image.LANCZOS)
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.paste(img, (round(x), round(y)))
    canvas.alpha_composite(layer)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def panel_gradient_bottom(canvas, p):
    y0 = int(p["start_y"])
    h = canvas.height - y0
    col = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        rgb = lerp(p["color_top"], p["color_bottom"], t)
        a = int(p.get("alpha_max", 235) * min(1, t * p.get("ramp", 1.6)) ** 1.2)
        col.putpixel((0, y), rgb + (a,))
    canvas.alpha_composite(col.resize((canvas.width, h)), (0, y0))


def panel_folder_card(canvas, p):
    x0, x1, yt, yc, ye = p["x0"], p["x1"], p["y_tab"], p["y_card"], p["y_end"]
    w, h = x1 - x0, ye - yt
    stops = p["stops"]
    row = Image.new("RGBA", (w, 1))
    for x in range(w):
        t = x / max(1, w - 1)
        a, b, u = (stops[0], stops[1], t / .5) if t < .5 else (stops[1], stops[2], (t - .5) / .5)
        row.putpixel((x, 0), lerp(a, b, u) + (255,))
    card = row.resize((w, h))
    r, top = p.get("radius", 33), yc - yt
    tab_w = int(w * p.get("tab_ratio", 0.46))
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, tab_w, top + 60], radius=r, fill=255)
    md.polygon([(tab_w - 45, 0), (tab_w + 60, top), (tab_w, top)], fill=255)
    md.rounded_rectangle([0, top, w, h], radius=r, fill=255)
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.paste(card, (x0, yt), mask)
    canvas.alpha_composite(layer)
    d = ImageDraw.Draw(canvas)
    if p.get("tab_color"):
        d.rounded_rectangle([x0, yt, x0 + tab_w, yc + 15], radius=r, fill=tuple(p["tab_color"]) + (255,))
    if p.get("bottom_strip", True):
        d.rounded_rectangle([x0, ye - 33, x1, ye], radius=18, fill=(255, 255, 255, 255))


def draw_panel(canvas, p):
    t = p["type"]
    if t == "gradient_bottom":
        panel_gradient_bottom(canvas, p)
    elif t == "folder_card":
        panel_folder_card(canvas, p)
    elif t == "image":
        im = asset(p["file"])
        if im:
            paste_scaled(canvas, im, 0, 0, width=REF_W)
    else:
        warn(f"Kiểu panel không biết: {t}")


# ------------------------------------------------------------------ chữ
def wrap(draw, text, font, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=font) <= max_w or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def draw_block(draw, cfg, text):
    """Vẽ khối chữ tự co cỡ vừa khung. Trả về y cuối của khối."""
    if cfg.get("uppercase"):
        text = text.upper()
    x, y, w, h = cfg["x"], cfg["y"], cfg["w"], cfg["h"]
    lh_ratio = cfg.get("line_height", 1.12)
    size = cfg["max_size"]
    while True:
        font = load_font(cfg["font"], size)
        lines = wrap(draw, text, font, w)
        lh = int(size * lh_ratio)
        if lh * len(lines) <= h or size <= cfg["min_size"]:
            break
        size -= 2
    color = tuple(cfg.get("color", [255, 255, 255])) + (255,)
    stroke = cfg.get("stroke")
    for i, ln in enumerate(lines):
        lx = x
        if cfg.get("align") == "center":
            lx = x + (w - draw.textlength(ln, font=font)) / 2
        kw = {"stroke_width": stroke[0], "stroke_fill": tuple(stroke[1:]) } if stroke else {}
        draw.text((lx, y + i * lh), ln, font=font, fill=color, **kw)
    return y + lh * len(lines)


def draw_date_tag(draw, cfg, text):
    font = load_font(cfg["font"], cfg["size"])
    w = int(draw.textlength(text, font=font)) + 54
    h = int(cfg["size"] * 1.55)
    x, y, sk = cfg["x"], cfg["y"], 18
    draw.polygon([(x + sk, y), (x + w + sk, y), (x + w, y + h), (x, y + h)],
                 fill=tuple(cfg.get("bg", [255, 255, 255, 70])))
    draw.text((x + 27 + sk // 2, y + h * 0.15), text, font=font,
              fill=tuple(cfg.get("color", [255, 255, 255, 235])))


# ------------------------------------------------------------------ dựng popup
def build_popup(tpl, row, vw, vh):
    ch = round(REF_W * vh / vw)                      # chiều cao canvas khi rộng = 1080
    off = ch - REF_H                                 # neo mọi thứ theo ĐÁY khung
    canvas = Image.new("RGBA", (REF_W, ch), (0, 0, 0, 0))

    # 1) panel
    panel = Image.new("RGBA", (REF_W, REF_H), (0, 0, 0, 0))
    draw_panel(panel, tpl["panel"])
    # 2) hoa văn (cắt theo vùng panel)
    pat = tpl.get("pattern")
    if pat:
        im = asset(pat["file"])
        if im:
            pl = Image.new("RGBA", (REF_W, REF_H), (0, 0, 0, 0))
            paste_scaled(pl, im, 0, 0, width=REF_W)
            a = pl.getchannel("A").point(lambda v: int(v * pat.get("opacity", 1.0)))
            if pat.get("clip_to_panel", True):
                a = ImageChops.darker(a, panel.getchannel("A").point(lambda v: 255 if v > 8 else 0))
            pl.putalpha(a)
            panel.alpha_composite(pl)
    # 3) logo
    for lg in tpl.get("logos", []):
        im = asset(lg["file"])
        if im:
            paste_scaled(panel, im, lg["x"], lg["y"], lg.get("width"), lg.get("height"))
    # 4) chữ
    d = ImageDraw.Draw(panel)
    if tpl.get("date_tag", {}).get("enabled") and row.get("date"):
        draw_date_tag(d, tpl["date_tag"], tpl["date_tag"].get("prefix", "") + row["date"])
    src = tpl.get("source", {})
    if src.get("enabled") and row.get("source"):
        font = load_font(src["font"], src["size"])
        d.text((src["x"], src["y"]), src.get("prefix", "") + row["source"].upper(),
               font=font, fill=tuple(src.get("color", [255, 255, 255, 235])),
               stroke_width=2, stroke_fill=(0, 0, 0, 90))
    end_y = tpl["title"]["y"]
    if row.get("title"):
        end_y = draw_block(d, tpl["title"], row["title"])
    desc = tpl.get("description")
    if desc and row.get("desc"):
        cfg = dict(desc)
        if desc.get("follow_title", True):
            cfg["y"] = end_y + desc.get("gap", 24)
        draw_block(d, cfg, row["desc"])

    canvas.alpha_composite(panel, (0, off)) if off >= 0 else canvas.alpha_composite(panel.crop((0, -off, REF_W, REF_H)))
    if (vw, vh) != canvas.size:
        canvas = canvas.resize((vw, vh), Image.LANCZOS)
    return canvas


# ------------------------------------------------------------------ ffmpeg
def probe(video):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                   "-show_entries", "stream=width,height", "-of", "csv=p=0", video],
                                  text=True, creationflags=NOWIN).strip().split(",")
    return int(out[0]), int(out[1])


def render(video, png, out, duration, fade, gpu):
    flt = (f"[1:v]format=rgba,fade=t=in:st=0:d={fade}:alpha=1,"
           f"fade=t=out:st={duration - fade}:d={fade}:alpha=1[p];[0:v][p]overlay=0:0:eof_action=pass[v]")
    enc = (["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-b:v", "0"] if gpu
           else ["-c:v", "libx264", "-preset", "fast", "-crf", "20"])
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video, "-loop", "1", "-t", str(duration), "-i", png,
           "-filter_complex", flt, "-map", "[v]", "-map", "0:a?", *enc,
           "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True, capture_output=True, creationflags=NOWIN)


def preview_frame(video, png, out_jpg, t):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", video, "-i", png,
                    "-filter_complex", "[0:v][1:v]overlay=0:0", "-frames:v", "1", out_jpg],
                   check=True, capture_output=True, creationflags=NOWIN)


# ------------------------------------------------------------------ đọc danh sách
ALIASES = {
    "video": ["video", "file", "ten_file", "tên file", "ten video"],
    "template": ["template", "mau", "mẫu", "mau_popup"],
    "title": ["title", "tieu_de", "tiêu đề", "tieu de"],
    "desc": ["desc", "description", "mo_ta", "mô tả", "mo ta"],
    "date": ["date", "ngay_dang", "ngày đăng", "ngay dang"],
    "source": ["source", "nguon", "nguồn"],
}


def read_rows(path):
    if path.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        ws = openpyxl.load_workbook(path, data_only=True).active
        raw = [list(r) for r in ws.iter_rows(values_only=True)]
    else:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            raw = list(csv.reader(fh))
    head = [str(h or "").strip().lower() for h in raw[0]]
    idx = {}
    for key, names in ALIASES.items():
        for n in names:
            if n in head:
                idx[key] = head.index(n)
                break
    rows = []
    for r in raw[1:]:
        row = {}
        for k, i in idx.items():
            v = r[i] if i < len(r) else None
            if isinstance(v, (datetime.date, datetime.datetime)):
                v = v.strftime("%d/%m/%Y")
            row[k] = "" if v is None else str(v).strip()
        if row.get("video"):
            rows.append(row)
    return rows


def load_template(name, cache={}):
    if name not in cache:
        with open(os.path.join(TOOL_DIR, "templates", name + ".json"), encoding="utf-8") as fh:
            cache[name] = json.load(fh)
    return cache[name]


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="file Excel/CSV danh sách")
    ap.add_argument("--videos", default=os.path.dirname(TOOL_DIR), help="thư mục chứa video")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(TOOL_DIR), "output"))
    ap.add_argument("--duration", type=float, default=3.0, help="số giây popup hiện")
    ap.add_argument("--fade", type=float, default=0.3)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--gpu", action="store_true", help="dùng NVENC (nhanh hơn)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true", help="làm lại cả video đã có")
    ap.add_argument("--preview", action="store_true", help="chỉ xuất ảnh xem thử (jpg)")
    a = ap.parse_args()

    rows = read_rows(a.input)
    if a.limit:
        rows = rows[:a.limit]
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="popup_")
    today = datetime.date.today().strftime("%d/%m/%Y")
    log, lock = [], threading.Lock()

    def work(i, row):
        name = os.path.splitext(row["video"])[0]
        video = os.path.join(a.videos, row["video"])
        tname = row.get("template") or "trending"
        # cùng 1 video xuất hiện nhiều dòng (nhiều mẫu) -> thêm tên mẫu để khỏi ghi đè
        suffix = ("_" + tname) if sum(x["video"] == row["video"] for x in rows) > 1 else ""
        out = os.path.join(a.out, name + suffix + (".jpg" if a.preview else ".mp4"))
        if not os.path.isfile(video):
            return row["video"], "LỖI: không thấy video"
        if os.path.isfile(out) and not a.force:
            return row["video"], "bỏ qua (đã có)"
        r = dict(row)
        r["date"] = r.get("date") or today
        vw, vh = probe(video)
        png = os.path.join(tmp, f"{i}.png")
        build_popup(load_template(tname), r, vw, vh).save(png)
        if a.preview:
            preview_frame(video, png, out, a.duration / 2)
        else:
            render(video, png, out, a.duration, a.fade, a.gpu)
        return row["video"], "OK"

    ok = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(work, i, r): r for i, r in enumerate(rows)}
        for n, fut in enumerate(as_completed(futs), 1):
            r = futs[fut]
            try:
                v, st = fut.result()
            except subprocess.CalledProcessError as e:
                v, st = r["video"], "LỖI ffmpeg: " + (e.stderr or b"").decode(errors="ignore")[-200:]
            except Exception as e:
                v, st = r["video"], f"LỖI: {e}"
            ok += st == "OK"
            log.append((v, st))
            print(f"[{n}/{len(rows)}] {v}: {st}")
    with open(os.path.join(a.out, "_log.csv"), "w", encoding="utf-8-sig", newline="") as fh:
        csv.writer(fh).writerows([("video", "trang_thai"), *log])
    print(f"Xong: {ok}/{len(rows)} thành công. Output: {a.out}")


if __name__ == "__main__":
    main()


