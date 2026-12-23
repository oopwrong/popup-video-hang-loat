# Popup Video Hàng Loạt

Tool chèn popup (màu + chữ + logo) hàng loạt vào video. Popup do bạn tự thiết kế (PNG), app chèn chữ ngẫu nhiên từ danh sách, chèn ở đầu / giữa / cuối video.

## Giao diện
- 5 tab theo thứ tự làm việc: Nội dung, Popup, Cài đặt, Voice, Xuất. Nút Đầu / Giữa / Cuối chỉ có ở Nội dung và Popup; các tab còn lại dùng chung cho cả video.
- Bấm đúp vào video trong bảng (hoặc nút «Sửa chữ…») để sửa chữ riêng cho video đó. Dòng đỏ là chữ dài hơn khung popup.
- Tab Popup, «Áp dụng cho tất cả popup»: chép X, Y, Rộng, Cao của khung đang chỉnh sang khung cùng tên ở mọi popup của cả Đầu, Giữa, Cuối. Tích thêm ô bên dưới thì chép cả cỡ chữ, giãn dòng, font (không chép màu). Có nút Hoàn tác cho tới khi chỉnh tiếp.
- Màu, cỡ chữ nằm trong `tool/giao_dien.py`, chỉ áp dụng trên Windows. Thử ở màn hình phóng 150%: đặt biến môi trường `POPUP_DPI=144`.
- Thử tự động cả app: `python test_giao_dien.py`.

## Giọng đọc AI (tab Voice)
- **Adam (mặc định)**: chạy hẳn trên máy, miễn phí, không cần mạng, không gửi chữ đi đâu. Cần Windows 64-bit, khoảng 2 GB RAM trống; không cần card đồ họa. Bộ giọng là thư mục `giong_adam` cạnh app (540 MB), bộ cài đã kèm sẵn.
- **Kiểu đọc của Adam và Nữ bán hàng**: «Bán hàng» (mặc định) tự nhấn giá, giảm giá, mua tặng, miễn phí, đặt ngay; giá cũ không nhấn. Muốn tự chọn thì đặt chữ giữa hai dấu sao: `vải *siêu mềm* luôn`. «Kể chuyện» đọc đều. Cần thư mục `do_chu` (74 MB) cạnh app để dò vị trí từng chữ.
- **Nữ bán hàng**: giọng nữ nhấn nhá kiểu bán hàng, cũng chạy hẳn trên máy như Adam, nhịp đọc nhanh hơn. Đọc xong app tự nghe lại, sai chữ thì đọc lại (tối đa 3 lần), nên có câu lâu hơn Adam. Bộ giọng là thư mục `giong_nu` (540 MB), bộ cài đã kèm sẵn.
- ElevenLabs: chọn ở «Nguồn giọng», dán API key (không cần đăng nhập trong app). Key lưu ở `eleven.json` trên máy, không đưa lên GitHub.
- Edge TTS: giọng Việt miễn phí (cần mạng, chữ được gửi lên máy chủ Microsoft; không phải API chính thức nên có lúc chậm hoặc lỗi).
- Mỗi video một nội dung đọc, tách riêng khỏi popup đầu / giữa / cuối; chọn được giây bắt đầu đọc. Để trống = không đọc. App chỉ đọc nội dung này, không bao giờ đọc tiêu đề, mô tả trên popup.
- App báo voice dài bao nhiêu giây so với video và nên viết khoảng bao nhiêu ký tự (trung bình ~17 ký tự/giây ở tốc độ 0%, giọng Nữ bán hàng ~20). Số giây là ước tính cho tới khi bấm "Nghe thử & đo giây thật".
- «Tiếng gốc của video»: mặc định video nào có giọng đọc thì tắt hẳn tiếng gốc, video không có thì giữ nguyên. Có thể đổi thành tắt ở mọi video, hoặc giữ và tự nhỏ lại khi đọc.

## Nhạc nền (cuối tab Voice)
- Chọn 1 bài hoặc cả thư mục (mp3, m4a, aac, wav, flac, ogg, opus, wma). Chọn thư mục thì chia đều các bài cho các video; mỗi video giữ bài của nó cho tới khi đổi thư mục, nên chạy lại không bị xuất lại.
- Mọi bài được đưa về cùng độ to (-16 LUFS, ngang giọng đọc) rồi mới nhân với mức đã chọn: «Âm lượng nhạc khi đang đọc» 20%, «khi không đọc» 60%, kéo được từ 0 tới 200%. Bấm «Nghe thử voice và nhạc» rồi kéo thì app phát lại ngay với mức mới. Cửa sổ Nhiều kịch bản cũng có thanh này khi đang bật nhạc. Bài ngắn hơn video thì tự lặp, cuối video nhỏ dần.
- Áp dụng cho mọi video khi xuất, kể cả video không có giọng đọc.
- App không kèm sẵn bài nào. Dùng nhạc có quyền sử dụng, nếu không nền tảng có thể tắt tiếng video.
- Thử tự động: `python test_am_thanh.py 1`, `python test_am_thanh.py 2`.

## Trộn video (nút «🔀 Trộn video…» ở cột trái)
- Nguồn là một thư mục, hoặc mọi video trong bảng. Video chỉ có hình đứng yên được bỏ qua (bỏ tích được).
- Cắt các video nguồn thành đoạn ngắn, bốc ngẫu nhiên rồi ghép thành video mới. Video trộn xong tự vào bảng để chèn popup, logo, voice.
- Trong một video không lặp đoạn; giữa các video, đoạn ít dùng nhất được lấy trước.
- Mặc định: khung dọc 1080x1920, 30fps, đoạn 3 giây, tắt tiếng gốc.
- Đoạn được cắt theo số giây, chưa tự nhận biết chỗ chuyển cảnh.

## Nhiều kịch bản (nút «📝 Nhiều kịch bản…» ở cột trái hoặc tab Voice)
- Dán nhiều kịch bản một lúc: cách nhau một dòng trống, hoặc bắt đầu bằng «Kịch bản 1», «Kịch bản 2»…; lấy từ file Excel, CSV, TXT cũng được (cột tên «Kịch bản», «Nội dung», «Voice»). Tên kịch bản, số thứ tự, mốc giây kiểu `[0-3s]` không bị đọc lên.
- Số video trong bảng là chuẩn: bảng có bao nhiêu video thì xuất bấy nhiêu. App đọc kịch bản bằng giọng đang chọn ở tab Voice, đo số giây thật, rồi gắn voice vào video dài khớp: bằng voice cộng 0,5 giây, hoặc dư không quá 3 giây (chỉnh được). Lúc xuất, phần dư tự cắt.
- Kịch bản không có video vừa độ dài thì bỏ. App ước tính trước theo số chữ nên cái nào chắc chắn không vừa thì khỏi đọc, đủ video thì dừng.
- Nguồn luôn là mọi video trong bảng, không phụ thuộc dòng đang chọn. Mỗi video chỉ gắn một kịch bản, video đã tự nhập voice thì để yên.
- Gắn xong, bấm «Chạy TẤT CẢ» ở tab Xuất: video có voice hay không đều ra, kèm popup và logo. Dòng chưa có popup được bốc sẵn, dòng đã có thì giữ nguyên. Cột «Voice» trong bảng cho biết video nào đã gắn.
- Video chỉ là một tấm hình đứng yên thì không gắn voice (bỏ tích được), nhưng vẫn được xuất như thường.
- Muốn kịch bản dư cũng thành video thì tích «Ghép thêm video mới cho kịch bản còn dư»: app cắt đoạn từ các video trong bảng, ghép thành video mới đúng độ dài. Độ dài mỗi đoạn, khung hình lấy theo cửa sổ Trộn video.
- Muốn làm lại từ đầu thì bấm «Gỡ voice đã gắn…», file đã xuất vẫn giữ nguyên.
- Voice ngoài khoảng 10–60 giây (chỉnh được) thì bỏ qua và báo đỏ.
- App chọn theo số giây, chưa hiểu nội dung video. Mỗi loại sản phẩm nên làm riêng một lượt.
- Tốc độ đọc là một cài đặt chung cho mọi video: kéo ở cửa sổ này hay ở tab Voice đều như nhau (-50% tới 100%). Đổi tốc độ rồi thì bấm chạy lại, app tự xuất lại và cắt video theo voice mới. Đọc chậm lại mà voice dài hơn video thì app báo lỗi dòng đó, lúc này chạy lại Kịch bản để chọn video khác.
- Tích «Xong thì xuất tất cả video luôn» để chạy một mạch.
- Thử tự động: `python test_kich_ban.py`, `python test_kich_ban_app.py`.

## Tải về
Vào mục **Releases** của repo này, lấy bản mới nhất (số phiên bản hiện trên tiêu đề cửa sổ app):
- **Windows 64-bit**: `PopupVideo_Setup_1.6.1.exe` (khoảng 1,3 GB vì kèm sẵn hai giọng đọc). Cài đè được lên bản 1.5 và 1.6, giữ nguyên dữ liệu. Bản 1.0 nằm ở thư mục khác nên vẫn còn, không dùng nữa thì tự gỡ.
- **macOS**: `PopupVideo_mac_arm64.dmg` (Mac chip M) hoặc `PopupVideo_mac_x86_64.dmg` (Mac Intel). Lần đầu mở: chuột phải → Open. Bản Mac không có giọng Adam và Nữ bán hàng, chỉ dùng Edge TTS hoặc ElevenLabs.

## Chạy từ mã nguồn
```
pip install pillow openpyxl edge-tts numpy onnxruntime tokenizers sea-g2p soundfile soxr pyyaml sherpa-onnx
pip install --no-deps vieneu==3.9.0
python tool/app.py
```
Cần ffmpeg trong PATH. Bộ giọng `giong_adam`, `giong_nu` và `do_chu` không có trong mã nguồn; muốn dùng thì chép từ thư mục đã cài vào trong thư mục `tool`.

Xem `mac/HUONG_DAN_MAC.md` để build bản Mac.

## Lưu ý khi chạy
- Máy không có card NVIDIA: app tự thử rồi chuyển sang xuất bằng CPU, chậm hơn nhưng không phải chỉnh gì.
- Chỉ mở được một cửa sổ app; mở lần nữa thì cửa sổ đang có tự hiện lên.
- Giọng Adam và Nữ bán hàng chiếm khoảng 2 GB RAM lúc đọc, để không 5 phút thì tự nhả.
- Lỗi bất ngờ được ghi vào `loi.txt` cạnh app.
- Chạy bài thử: `python test_ra_soat.py 1`, `python test_ra_soat.py 2`.

## Phiên bản
- **1.6.1** (23/12/2026): sửa lỗi «Đọc và ghép video» chỉ lấy đúng dòng đang chọn nên video ghép ra toàn một hình; giờ gắn voice thẳng vào video trong bảng, bảng có bao nhiêu video thì xuất bấy nhiêu, kịch bản không có video vừa thì bỏ. Bỏ qua video chỉ có hình đứng yên, thêm cột «Voice».
- **1.6** (23/12/2026): thêm giọng đọc chạy trên máy Adam và Nữ bán hàng, kiểu đọc bán hàng tự nhấn giá và ưu đãi, nhạc nền, trộn video, nhiều kịch bản, giao diện 5 tab.
- **1.0** (21/12/2026): bản đầu tiên.

Số phiên bản ghi ở một chỗ duy nhất: `tool/phien_ban.py`.
