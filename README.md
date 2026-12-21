# Popup Video Hàng Loạt

Tool chèn popup (màu + chữ + logo) hàng loạt vào video. Popup do bạn tự thiết kế (PNG), app chèn chữ ngẫu nhiên từ danh sách, chèn ở đầu / giữa / cuối video.

## Tải về
Vào mục **Releases** của repo này:
- **Windows**: `PopupVideo_Setup.exe` (chạy là cài, cài đè được bản cũ).
- **macOS**: `PopupVideo_mac_arm64.dmg` (Mac chip M) hoặc `PopupVideo_mac_x86_64.dmg` (Mac Intel). Lần đầu mở: chuột phải → Open.

## Chạy từ mã nguồn
```
pip install pillow openpyxl
python tool/app.py
```
Cần ffmpeg trong PATH.

Xem `mac/HUONG_DAN_MAC.md` để build bản Mac.
