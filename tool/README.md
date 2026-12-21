# Tool chèn popup hàng loạt

## Cấu trúc
```
tool\
  popup_tool.py        <- chương trình chính
  make_assets.py       <- tạo file mẫu (chạy lại sẽ GHI ĐÈ assets + templates, cẩn thận!)
  templates\*.json     <- mỗi mẫu popup 1 file: vị trí, màu, cỡ chữ, font
  assets\*.png         <- logo + hoa văn (bạn thay file ở đây)
  fonts\               <- bỏ file font (.ttf/.otf) vào đây
danh_sach_mau.xlsx     <- danh sách video + nội dung chữ
```

## Cách chạy
```powershell
python tool\popup_tool.py --input danh_sach_mau.xlsx --preview          # ảnh xem thử (output\*.jpg), rất nhanh
python tool\popup_tool.py --input danh_sach_mau.xlsx --limit 3          # chạy thật 3 video đầu
python tool\popup_tool.py --input danh_sach.xlsx --gpu --workers 3      # chạy cả 500 video
```
Tuỳ chọn: `--videos <thư mục video>` · `--out <thư mục xuất>` · `--duration 3` (giây hiện popup) · `--fade 0.3` · `--force` (làm lại cả video đã xong). Video đã xuất sẽ tự bỏ qua khi chạy lại; kết quả ghi ở `_log.csv`.

## File Excel (các cột)
| Cột | Ý nghĩa |
|---|---|
| video | tên file video (nằm trong thư mục --videos) |
| template | tên mẫu = tên file trong `templates` (trending / beatvn / entertainment) |
| tieu_de | **Tiêu đề** (khối chữ lớn) |
| mo_ta | **Mô tả** (khối chữ nhỏ ngay dưới tiêu đề, để trống thì không hiện) |
| ngay_dang | để trống = lấy ngày hôm nay |
| nguon | tên nguồn (hiện ở góc trái trên) |

## File chuẩn để không bị vỡ
Tất cả là **PNG nền trong suốt (RGBA)**, xuất từ Photoshop/Figma/Canva ("Export PNG, transparent").

| File | Kích thước chuẩn | Ghi chú |
|---|---|---|
| Logo / badge | **gấp 2 lần** kích thước hiển thị. Vd logo hiển thị 420px rộng thì file rộng **840px** | Crop sát logo, không để viền trống thừa. Tool chỉ thu nhỏ, không phóng to; nếu file nhỏ hơn sẽ có cảnh báo |
| Hoa văn nền | **đúng 1080 x 1920 px**, trong suốt, hoa văn đặt ở vị trí muốn hiện | Chỉ phần nằm trên panel màu mới hiện (tự cắt theo panel). Chỉnh độ mờ bằng `opacity` trong JSON |
| Panel tự thiết kế (tuỳ chọn) | **1080 x 1920 px** | Nếu muốn tự vẽ cả thẻ nền: `"panel": {"type":"image","file":"assets/xxx.png"}` |

Các file mẫu trong `assets\` đúng kích thước chuẩn; chỉ cần **ghi đè giữ nguyên tên file**. Logo khác tỉ lệ thì chỉnh `width` trong JSON.
Video không phải 9:16 vẫn chạy: popup tự neo sát đáy khung.

## Sửa vị trí / chữ trong templates\*.json
Toạ độ tính bằng pixel trên khung **1080x1920**, gốc (0,0) ở góc trái trên.
- `title` (Tiêu đề): `x, y, w, h` là khung chữ; chữ tự xuống dòng và **tự co** từ `max_size` về `min_size` cho vừa khung.
- `description` (Mô tả): giống `title`. `follow_title: true` = mô tả tự nằm ngay dưới tiêu đề cách `gap` px (tiêu đề ngắn thì mô tả tự đẩy lên). Đặt `false` để cố định theo `x, y`.
- `uppercase` true/false: tự IN HOA. `align`: "left"/"center". `color`: [R,G,B]. `stroke`: [độ dày, R, G, B] để viền chữ.
- `date_tag`, `source`: bật/tắt bằng `enabled`.
- `logos`: danh sách logo, mỗi cái có `file, x, y, width`.
- `panel`: `gradient_bottom` (màu `color_top` → `color_bottom`, bắt đầu từ `start_y`), `folder_card` (thẻ kiểu Beatvn), hoặc `image`.

## Font
Bỏ file font vào `tool\fonts\`, rồi sửa trong JSON: `"font": {"file": "TenFont.ttf"}`.
Font phải **hỗ trợ tiếng Việt** (có đủ ạ ế ă ờ ữ...). Font hiện dùng: Bahnschrift (Windows, có sẵn).
Tạo template mới: copy 1 file trong `templates\`, đổi tên, ghi tên đó vào cột `template`.
