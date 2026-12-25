"""Mấy hàm nhỏ dùng ở nhiều chỗ."""
import math, os, random
from tkinter import messagebox
from PIL import Image


def hexcol(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c[:3])


class Deck:
    """Bốc ngẫu nhiên kiểu xáo bài: dùng hết cả danh sách rồi mới lặp lại."""
    def __init__(self, items):
        self.items, self.q = items, []

    def next(self):
        if not self.items:
            return ""
        if not self.q:
            self.q = self.items[:]
            random.shuffle(self.q)
        return self.q.pop()


def so(t):
    """Chữ trong ô -> số. Nhận cả 2,5 lẫn 2.5."""
    v = float(str(t).strip().replace(",", "."))
    if not math.isfinite(v):
        raise ValueError(t)
    return v


def doc_duoc_anh(path):
    try:
        with Image.open(path):
            return True
    except (OSError, ValueError):
        return False


def file_id(path):
    try:
        st = os.stat(path)
        return [path, st.st_size, int(st.st_mtime)]
    except OSError:
        return [path]


def image_size(path):
    """(rộng, cao) hoặc None + báo lỗi nếu file không phải ảnh dùng được."""
    try:
        with Image.open(path) as im:
            im.load()
            return im.size
    except Exception:
        messagebox.showerror("Không mở được ảnh", f"{os.path.basename(path)} không phải file ảnh hợp lệ hoặc đã hỏng.\nHãy chọn file PNG khác.")
        return None
