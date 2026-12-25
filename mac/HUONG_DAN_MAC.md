# Bản cài đặt macOS

File `.dmg` **chỉ build được trên máy Mac** (hoặc máy chủ Mac trên mạng). Có 2 cách:

## Cách 1: Build trên máy Mac (bạn hoặc đồng nghiệp có Mac)
1. Chép cả thư mục dự án sang Mac (cần thư mục `tool`, `mac`).
2. Cài Python 3.11 từ python.org (bản này có sẵn Tk), chừa khoảng 8 GB ổ trống.
3. Mở Terminal, chạy:
   ```
   bash mac/build_mac.sh
   ```
4. Kết quả: `installer/PopupVideo_mac_arm64.dmg` (Mac M1/M2/M3...) hoặc `PopupVideo_mac_x86_64.dmg` (Mac Intel).
   Một file .dmg chỉ chạy cho đúng loại chip nó được build.

Script tự tải bộ giọng Adam, Nữ bán hàng (khoảng 500 MB) từ mục Releases về `mac/giong`. Build xong nó cho app đọc thử cả hai giọng và xuất thử một video, không đạt thì không đóng gói; kết quả nằm ở `mac/thu`.

## Cách 2: Build tự động bằng GitHub (không cần có Mac)
1. Đưa thư mục dự án lên 1 repo GitHub (riêng tư cũng được).
2. Vào tab Actions → "Build macOS dmg" → Run workflow.
3. Sau vài phút tải 2 file .dmg ở mục Artifacts (Apple Silicon + Intel).

## Cài trên Mac
Cần macOS 13.4 trở lên và khoảng 2 GB RAM trống khi đọc giọng Adam, Nữ bán hàng.
1. Mở file .dmg, kéo PopupVideo vào Applications.
2. Bấm đúp để mở. Lần đầu macOS sẽ chặn vì app chưa có chữ ký Apple Developer, bấm Done để đóng thông báo.
3. Vào System Settings → Privacy & Security, kéo xuống mục Security, bấm **Open Anyway** rồi xác nhận. Từ lần sau mở bình thường.

## Khác biệt so với bản Windows
- Dữ liệu (danh sách video, popup, font thêm) lưu ở `~/Library/Application Support/PopupVideo`.
- Font mặc định là Arial Bold (Mac không có Bahnschrift). Bạn vẫn chọn font riêng bằng "Chọn file font…".
- Tích "Dùng card đồ hoạ" trên Mac dùng VideoToolbox thay cho NVIDIA. Nếu báo lỗi mã hoá thì bỏ tích.
- Thư mục xuất mặc định: `Documents/PopupVideo/output`.
