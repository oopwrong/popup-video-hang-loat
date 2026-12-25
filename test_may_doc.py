"""Thử đọc giọng ở tiến trình riêng: không lẫn câu, huỷ được giữa chừng, tiến trình con chết thì tự mở lại, app tắt ngang thì nó tắt theo, và lúc nạp giọng app không đứng hình.
python test_may_doc.py [1: bộ đọc giả, thử các tình huống xấu, 2: giọng thật]"""
import os, random, subprocess, sys, tempfile, threading, time, wave; import faulthandler; faulthandler.dump_traceback_later(170, exit=True)
GOC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(GOC, "tool")); sys.stdout.reconfigure(encoding="utf-8")
import adam as AD, may_doc as MD, nhan_nha as NN


def doc_gia(text, path, stop=None, stopped=RuntimeError, giong=None, kieu=None):
    """Bộ đọc giả: «giây|việc|chữ». Ghi chính câu chữ vào file để biết có lẫn không."""
    giay, viec, chu = text.split("|", 2); het = time.time() + float(giay)
    if viec == "chet" or viec == "chet1" and not os.path.exists(chu): open(chu, "w").close(); os._exit(3)
    while time.time() < het:
        if stop and stop(): raise stopped()
        time.sleep(.01)
    if viec == "loi": raise AD.AdamError("thử lỗi: " + chu)
    if viec == "la": raise ValueError("lạ " + chu)
    print("in linh tinh ra stdout"); os.write(1, b"in thang ra fd 1\n"); NN.so_cum = 7
    with open(path, "wb") as f: f.write(f"{giong}|{kieu}|{os.getpid()}|{text}".encode())


CON = [sys.executable, os.path.abspath(__file__), "--con"]
if sys.argv[1:2] == ["--con"]: AD.save = doc_gia; MD.chay()
if sys.argv[1:2] == ["--cha"]:                                       # đóng vai app: đang đọc dở thì bị tắt ngang
    MD._lenh, MD.bat = lambda: CON, True; MD.save("0||", sys.argv[2]); threading.Thread(target=MD.save, args=("60||", sys.argv[2] + "2"), daemon=True).start(); time.sleep(.5); print(os.getpid(), flush=True); time.sleep(60)
PHAN = sys.argv[1] if len(sys.argv) > 1 else "12"; D = tempfile.mkdtemp(prefix="thu_md_"); dat = hong = 0


def kt(ten, dung, them=""):
    global dat, hong
    dat, hong = dat + bool(dung), hong + (not dung)
    print(("OK    " if dung else "HỎNG  ") + ten + (f"  ({them})" if them != "" and (not dung or len(str(them)) < 130) else ""), flush=True)


def song(pid):
    if os.name == "nt": return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, errors="replace").stdout
    try: os.kill(int(pid), 0); return True
    except OSError: return False
def cho(dk, s):
    e = time.time() + s
    while time.time() < e and not dk(): time.sleep(.02)
    return dk()
def loi(f):
    try: f(); return None
    except Exception as e: return e
def noi_dung(p): return open(p, encoding="utf-8").read().split("|", 3)
class Dung(Exception): pass


if "1" in PHAN:
    MD._lenh, MD.bat = lambda: CON, True; that = AD.save
    f = D + "/Tiếng Việt có dấu.mp3"; chu = '0.05||Giá "79k" — ư ơ ế 🎁\nxuống dòng\\'; MD.save(chu, f, giong="nu", kieu="vua"); n = noi_dung(f); kt("đọc một câu: đúng chữ, đúng giọng, đúng kiểu, file tên có dấu", n[3] == chu and n[:2] == ["nu", "vua"] and int(n[2]) != os.getpid() and NN.so_cum == 7, n)
    pid = int(n[2]); ra = {}

    def mot(i): MD.save(f"{random.uniform(0, .3):.3f}||câu số {i}", f"{D}/{i}.mp3", None, Dung, "adam", None); ra[i] = noi_dung(f"{D}/{i}.mp3")
    ls = [threading.Thread(target=mot, args=(i,)) for i in range(40)]; [x.start() for x in ls]; [x.join() for x in ls]
    kt("40 câu cùng lúc: câu nào về đúng file câu đó, vẫn một tiến trình", len(ra) == 40 and all(ra[i][3].endswith(f"|câu số {i}") and int(ra[i][2]) == pid for i in ra))
    co = [False]; threading.Timer(.4, lambda: co.__setitem__(0, True)).start(); t = time.time(); e = loi(lambda: MD.save("20||dài", D + "/huy.mp3", lambda: co[0], Dung)); t = time.time() - t
    kt("bấm dừng: thôi ngay, không để lại file", isinstance(e, Dung) and t < .9, f"{t:.2f} giây, {e!r}"); time.sleep(.3); kt("huỷ xong không sót file tạm", not [x for x in os.listdir(D) if "huy" in x], os.listdir(D)[:5])
    sai = []
    for i in range(80):                                              # huỷ đúng lúc vừa đọc xong
        co = time.time() + random.uniform(.06, .16); p = f"{D}/s{i}.mp3"; e = loi(lambda: MD.save(f"{random.uniform(.05, .15):.3f}||sát {i}", p, lambda: time.time() > co, Dung))
        if not (isinstance(e, Dung) or e is None and noi_dung(p)[3].endswith(f"sát {i}")): sai.append((i, e))
    kt("huỷ sát lúc vừa đọc xong, 80 lần: hoặc dừng, hoặc ra đúng câu", not sai and not MD._cho, sai[:3]); MD.save("0||", f); kt("huỷ nhiều lần vẫn một tiến trình", int(noi_dung(f)[2]) == pid)
    e = loi(lambda: MD.save("0|loi|hết RAM", f)); e2 = loi(lambda: MD.save("0|la|x", f)); kt("đọc lỗi thì báo đúng lời, lỗi lạ cũng thành lời báo", isinstance(e, AD.AdamError) and str(e) == "thử lỗi: hết RAM" and isinstance(e2, AD.AdamError) and "ValueError" in str(e2), (e, e2))
    cung = {}; xx = threading.Thread(target=lambda: cung.update(e=loi(lambda: MD.save("1.2||đang đọc cùng", D + "/cung.mp3")))); xx.start(); time.sleep(.2)
    MD.save(f"0|chet1|{D}/da_chet", f); n = noi_dung(f); xx.join(); kt("tiến trình chết giữa chừng: tự mở cái mới, làm lại câu đó và cả câu đang đọc cùng lúc", int(n[2]) != pid and song(n[2]) and cung["e"] is None and noi_dung(D + "/cung.mp3")[3].endswith("đang đọc cùng"), (n, cung)); pid = int(n[2])
    e = loi(lambda: MD.save(f"0|chet|{D}/x", f)); kt("câu nào đọc cũng chết thì báo lỗi rõ, không lặp mãi", isinstance(e, AD.AdamError) and "tắt giữa chừng" in str(e) and MD.bat, e)
    MD.save("0||", f); pid = int(noi_dung(f)[2]); xx = threading.Thread(target=lambda: MD.save("0.8||", D + "/ban.mp3")); xx.start(); time.sleep(.2); a = MD.nghi(); xx.join(); b = MD.nghi()
    kt("còn đang đọc thì không nhả RAM, xong thì đóng hẳn tiến trình", a is False and b is True and cho(lambda: not song(pid), 3)); MD.save("0||", f); kt("cần đọc lại thì mở cái mới", int(noi_dung(f)[2]) != pid)
    import voice as V; V._dung_cuoi[0] = time.time() - 999; pid = int(noi_dung(f)[2]); kt("app để không lâu: nhả RAM là đóng tiến trình", V.nha_ram() and cho(lambda: not song(pid), 3) and V._dung_cuoi[0] == 0.0)
    q = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--cha", D + "/cha.mp3"], stdout=subprocess.PIPE); cha = q.stdout.readline().decode().strip(); con = int(noi_dung(D + "/cha.mp3")[2]); a = song(con)
    subprocess.run(["taskkill", "/F", "/PID", cha] if os.name == "nt" else ["kill", "-9", cha], capture_output=True); kt("app bị tắt ngang lúc đang đọc: tiến trình đọc tắt theo, không chạy ngầm", a and cho(lambda: not song(con), 4), con)
    AD.save = doc_gia; MD.nghi(); MD._lenh = lambda: [D + "/khong_co.exe"]; MD.save("0||trong app", f); kt("không mở được tiến trình riêng: đọc ngay trong app", int(noi_dung(f)[2]) == os.getpid() and not MD.bat)
    MD.bat = True; MD._lenh = lambda: [sys.executable, "-c", "pass"]; MD.save("0||trong app 2", f); kt("tiến trình vừa mở đã tắt (bị chặn): cũng đọc trong app, không báo lỗi", noi_dung(f)[3].endswith("trong app 2") and int(noi_dung(f)[2]) == os.getpid() and not MD.bat); AD.save = that
if "2" in PHAN:
    import importlib, engine as E, voice as V; importlib.reload(MD); V.MD = MD; V.CACHE = D; MD.bat = True; hut, chay = [], [True]

    def nhip():
        c = time.perf_counter()
        while chay[0]:
            time.sleep(.005); n = time.perf_counter()
            if n - c > .1: hut.append(round((n - c) * 1000))
            c = n
    threading.Thread(target=nhip, daemon=True).start(); cfg = dict(E.DEFAULT_CFG, voice_on=True); cau = {"adam": "Áo thun cotton mặc mát, hôm nay chỉ còn 79k thôi nhé.", "nu": "Bao lì xì này mở ra có bánh chưng, giá 129k một bộ."}
    for g in [x for x in cau if AD.folder(x)]:
        hut.clear(); t = time.time(); w, d = V.synth(cau[g], dict(cfg, voice_engine=g)); t = time.time() - t; khung = max(hut, default=0)
        with wave.open(w) as q: import numpy as np; x = np.frombuffer(q.readframes(q.getnframes()), np.int16).astype(np.float32) / 32768; sr = q.getframerate()
        nghe = " ".join(a for a, _ in NN.moc_chu(x if sr == 48000 else np.repeat(x, 48000 // sr))); kt(f"giọng {g}: đọc đúng câu, có nhấn giá, mô hình không nằm trong app", 2 < d < 9 and NN.so_cum >= 1 and AD._eng is None and ("cotton" in nghe or "mát" in nghe if g == "adam" else "bánh chưng" in nghe), f"{d:.1f} giây tiếng, đọc mất {t:.1f} giây: {nghe[:60]}")
        kt("    lúc nạp và đọc, app không đứng hình", khung < 250, f"lâu nhất {khung} ms")
    chay[0] = False; MD.nghi()
print(f"TỔNG: đạt {dat}, hỏng {hong}"); sys.stdout.flush(); import shutil; shutil.rmtree(D, ignore_errors=True); os._exit(1 if hong else 0)
