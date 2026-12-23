"""Trộn video: cắt video nguồn thành nhiều đoạn ngắn, bốc ngẫu nhiên từ nhiều video rồi ghép thành video mới."""
import os, random, shutil, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
import engine as E

FPS = 30
HZ = 48000
PAR = 4                                                             # số đoạn cắt cùng lúc, tính chung mọi video
_SLOTS = threading.BoundedSemaphore(PAR)
SIZES = {"Dọc 1080x1920": (1080, 1920), "Ngang 1920x1080": (1920, 1080), "Vuông 1080x1080": (1080, 1080)}
FITS = ["Cắt bớt cho đầy khung", "Giữ nguyên khung, nền mờ"]


class MixError(Exception):
    """Lỗi hiện thẳng cho người dùng."""


def check(cfg):
    if cfg["mix_count"] < 1:
        raise MixError("Số video cần tạo phải từ 1 trở lên.")
    if cfg["mix_min"] < 0.5 or cfg["mix_max"] < cfg["mix_min"]:
        raise MixError("Độ dài đoạn không hợp lệ: ít nhất 0.5 giây, và số «đến» không được nhỏ hơn số «từ».")
    if cfg["mix_len"] < cfg["mix_min"]:
        raise MixError("Độ dài mỗi video phải dài hơn 1 đoạn.")
    if cfg["mix_head"] < 0 or cfg["mix_tail"] < 0:
        raise MixError("Số giây bỏ đầu / bỏ cuối không được âm.")


def loc(src, cfg, stop=None):
    """Bỏ các video chỉ là một tấm hình đứng yên khỏi nguồn (nếu đang tích). Trả về (nguồn còn lại, câu báo)."""
    if not cfg["mix_yen"]:
        return src, ""
    with ThreadPoolExecutor(max_workers=6) as ex:
        yen = list(ex.map(lambda x: not (stop and stop()) and E.dung_yen(*x), src))
    bo = [os.path.basename(p) for (p, _), y in zip(src, yen) if y]
    if bo and len(bo) == len(src):
        raise MixError(("Video nguồn này" if len(bo) == 1 else f"Cả {len(bo)} video nguồn") + " chỉ là hình đứng yên, ghép ra sẽ không có chuyển động. "
                       "Hãy thêm video khác, hoặc bỏ tích «Bỏ qua video chỉ có hình đứng yên».")
    return [x for x, y in zip(src, yen) if not y], f"Không dùng {len(bo)} video hình đứng yên ({', '.join(bo[:2])}{'…' if len(bo) > 2 else ''}). " if bo else ""


def cut(sources, cfg, rnd=random):
    """sources: [(đường dẫn, số giây)] -> [(đường dẫn, bắt đầu, dài)], các đoạn không chồng lên nhau."""
    lo, hi, out = cfg["mix_min"], cfg["mix_max"], []
    for path, dur in sources:
        t, end = cfg["mix_head"], dur - max(cfg["mix_tail"], 0.1)     # khung hình cuối hay bị thiếu
        while end - t >= lo:
            d = min(rnd.uniform(lo, hi), end - t)
            out.append((path, t, d))
            t += d
    return out


def plan(pieces, cfg, rnd=random, used=None):
    """Chọn đoạn cho từng video. Trong 1 video không lặp đoạn; giữa các video ưu tiên đoạn ít dùng nhất;
    hai đoạn liền nhau lấy từ hai video nguồn khác nhau nếu còn chọn được.
    used: số lần mỗi đoạn đã dùng, đưa vào khi gọi nhiều lần liên tiếp để các lần sau tránh đoạn cũ."""
    target = cfg["mix_len"]
    have = sum(d for _, _, d in pieces)
    if have < target:
        raise MixError(f"Nguồn chỉ cắt được {have:.0f} giây, không đủ cho 1 video {target:g} giây. "
                       "Hãy thêm video nguồn, giảm độ dài video, hoặc giảm số giây bỏ đầu / bỏ cuối.")
    used, videos = [0] * len(pieces) if used is None else used, []
    for _ in range(cfg["mix_count"]):
        left, chosen, per_src, prev, total = set(range(len(pieces))), [], {}, None, 0.0
        while total < target - 0.001 and left:
            k = min(left, key=lambda i: (pieces[i][0] == prev, used[i], per_src.get(pieces[i][0], 0), rnd.random()))
            left.remove(k)
            prev = pieces[k][0]
            per_src[prev] = per_src.get(prev, 0) + 1
            used[k] += 1
            total += pieces[k][2]
            chosen.append(pieces[k])
        # dư bao nhiêu thì rút đều các đoạn, để video dài đúng số giây và không có mẩu cụt ở cuối
        ratio, clips, t, f0 = min(1.0, target / total), [], 0.0, 0
        for path, start, d in chosen:
            t += d * ratio
            f1 = round(t * FPS)
            clips.append((path, start, f1 - f0))
            f0 = f1
        videos.append(clips)
    return videos


def _video_filter(cfg):
    w, h = SIZES[cfg["mix_size"]]
    fill = f"scale={w}:{h}:force_original_aspect_ratio=increase:out_range=tv,crop={w}:{h}"
    # mọi đoạn phải cùng cỡ, fps, định dạng màu thì mới ghép thẳng được; nguồn hụt vài khung thì giữ khung cuối
    end = (f"setsar=1,fps={FPS}:start_time=0,setpts=N/{FPS}/TB,tpad=stop=-1:stop_mode=clone,format=yuv420p,"
           "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709[v]")
    if cfg["mix_fit"] == FITS[0]:
        return f"[0:v:0]{fill},{end}"
    sw, sh = w // 8 * 2, h // 8 * 2                                   # làm mờ ở cỡ nhỏ cho nhanh
    return (f"[0:v:0]split[a][b];[a]scale={sw}:{sh}:force_original_aspect_ratio=increase:out_range=tv,crop={sw}:{sh},"
            f"boxblur=12:2,scale={w}:{h},setsar=1[bg];"
            f"[b]scale={w}:{h}:force_original_aspect_ratio=decrease:out_range=tv,setsar=1[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,{end}")


def _encoder(gpu):
    gpu = gpu and E.gpu_ok()
    if gpu and E.IS_MAC:
        enc = ["-c:v", "h264_videotoolbox", "-b:v", "16M"]
    elif gpu:
        enc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-b:v", "0"]
    else:
        enc = ["-c:v", "libx264", "-preset", "fast", "-crf", "18"]
    return enc + ["-bf", "0"]                                         # không B-frame để chỗ nối không lệch giờ


def render(clips, out, cfg, stop=None, audio=None):
    """clips: [(đường dẫn, bắt đầu, số khung hình)]. Mã hoá từng đoạn rồi nối lại (không mã hoá hình lần hai).
    audio: {đường dẫn: có tiếng hay không}, chỉ cần khi giữ tiếng gốc."""
    tmp, part = tempfile.mkdtemp(prefix="popupmix_"), out + ".dangxuat"
    keep = cfg["mix_audio"]
    bad = []

    def halt():
        return bool(bad) or bool(stop and stop())

    def piece(k, path, start, frames):
        sec = frames / FPS
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{sec + 0.2:.3f}", "-i", path]
        flt, maps = _video_filter(cfg), ["-map", "[v]"]
        if keep:
            src = "[0:a:0]"
            if not audio[path]:
                cmd += ["-f", "lavfi", "-i", f"anullsrc=r={HZ}:cl=stereo"]
                src = "[1:a]"
            n = frames * HZ // FPS
            flt += (f";{src}aresample={HZ}:async=1:first_pts=0,aformat=sample_fmts=s16:channel_layouts=stereo,"
                    f"apad,atrim=end_sample={n},afade=t=in:d=0.03,afade=t=out:st={max(0, sec - 0.03):.3f}:d=0.03[a]")
            maps += ["-map", "[a]", "-c:a", "pcm_s16le"]
        with _SLOTS:
            try:
                if halt():
                    raise E.Stopped()
                E._run_ffmpeg(cmd + ["-filter_complex", flt, *maps, "-frames:v", str(frames), *_encoder(cfg["gpu"]),
                                     os.path.join(tmp, f"{k:04d}.mov")], halt)
            except Exception as e:                                  # một đoạn hỏng thì dừng luôn các đoạn còn lại
                bad.append(e)

    try:
        with ThreadPoolExecutor(max_workers=PAR) as ex:
            for k, clip in enumerate(clips):
                ex.submit(piece, k, *clip)
        if bad:
            raise bad[0]
        names = [f"{k:04d}.mov" for k in range(len(clips))]
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w", encoding="utf-8") as fh:
            fh.writelines(f"file '{n}'\n" for n in names)
        E._run_ffmpeg(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-map", "0", "-c:v", "copy",
                       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-f", "mp4", part], stop)
        os.replace(part, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.isfile(part):
            try:
                os.remove(part)
            except OSError:
                pass
