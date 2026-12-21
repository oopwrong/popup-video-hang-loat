# Bản cài đặt macOS

File `.dmg` **chỉ build được trên máy Mac** (hoặc máy chủ Mac trên mạng). Có 2 cách:

## Cách 1: Build trên máy Mac (bạn hoặc đồng nghiệp có Mac)
1. Chép cả thư mục dự án sang Mac (cần thư mục `tool`, `mac`).
2. Cài Python 3 từ python.org (bản này có sẵn Tk).
3. Mở Terminal, chạy:
   ```
   bash mac/build_mac.sh
   ```
4. Kết quả: `installer/PopupVideo_mac_arm64.dmg` (Mac M1/M2/M3...) hoặc `PopupVideo_mac_x86_64.dmg` (Mac Intel).
   Một file .dmg chỉ chạy cho đúng loại chip nó được build.

## Cách 2: Build tự động bằng GitHub (không cần có Mac)
1. Đưa thư mục dự án lên 1 repo GitHub (riêng tư cũng được).
2. Vào tab Actions → "Build macOS dmg" → Run workflow.
3. Sau vài phút tải 2 file .dmg ở mục Artifacts (Apple Silicon + Intel).

## Cài trên Mac
1. Mở file .dmg, kéo PopupVideo vào Applications.
2. Lần đầu mở: **chuột phải → Open → Open** (vì app chưa có chữ ký Apple Developer, macOS sẽ cảnh báo).
   Nếu bị chặn: System Settings → Privacy & Security → "Open Anyway".

## Khác biệt so với bản Windows
- Dữ liệu (danh sách video, popup, font thêm) lưu ở `~/Library/Application Support/PopupVideo`.
- Font mặc định là Arial Bold (Mac không có Bahnschrift). Bạn vẫn chọn font riêng bằng "Chọn file font…".
- Tích "Dùng card đồ hoạ" trên Mac dùng VideoToolbox thay cho NVIDIA. Nếu báo lỗi mã hoá thì bỏ tích.
- Thư mục xuất mặc định: `Documents/PopupVideo/output`.
