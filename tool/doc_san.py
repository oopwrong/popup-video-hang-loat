"""Đọc sẵn lời thoại ở dưới nền. Đọc một câu mất chừng 10 giây, dựng hình một video chỉ vài giây: đọc trước trong lúc người dùng chỉnh popup, cài đặt thì lúc bấm xuất gần như khỏi chờ.
Chỉ làm với giọng chạy ngay trên máy (không tốn tiền, không gửi chữ đi đâu). File đọc xong nằm trong voice_cache như mọi giọng khác nên lúc xuất lấy ra là có."""
import threading
import adam as AD
import engine as E
import voice as V


def doc_duoc(cfg):
    return cfg["voice_on"] and cfg["voice_engine"] in AD.GIONG and bool(AD.folder(cfg["voice_engine"]))


class DocSan:
    def __init__(self, bao):
        """bao(): gọi từ luồng nền mỗi khi đọc xong một câu."""
        self.bao, self.khoa = bao, threading.Lock()
        self.can, self.cho, self.dang, self.hong = {}, [], set(), set()             # can: {file: chữ} đang cần; cho: file chờ tới lượt; dang: file đang đọc; hong: file đọc lỗi, để lúc xuất đọc lại rồi báo lỗi
        self.cfg, self.toi_da, self.so = None, 0, 0                                # so: số luồng đang chạy

    def dat(self, can, cfg, toi_da):
        """Đổi danh sách cần đọc (kết quả của voice.chua_doc). Câu đang đọc dở mà không còn cần thì bỏ giữa chừng. toi_da: đọc mấy câu cùng lúc."""
        with self.khoa:
            self.can, self.cfg, self.toi_da = can, dict(cfg, voice_rate=0), toi_da
            self.cho = [f for f in can if f not in self.dang and f not in self.hong]
            them = min(toi_da - self.so, len(self.cho))
            self.so += max(0, them)
        for _ in range(them):
            threading.Thread(target=self._chay, daemon=True).start()

    def nghi(self):
        self.dat({}, {}, 0)

    def _chay(self):
        while True:
            with self.khoa:
                if not self.cho or self.so > self.toi_da:
                    self.so -= 1
                    return
                f, cfg = self.cho.pop(0), self.cfg
                chu = self.can[f]
                self.dang.add(f)
            try:
                V.synth(chu, cfg, lambda: f not in self.can)
            except E.Stopped:
                pass
            except Exception:
                self.hong.add(f)
            finally:
                with self.khoa:
                    self.dang.discard(f)
            self.bao()
