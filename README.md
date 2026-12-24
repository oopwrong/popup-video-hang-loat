# Popup Video Hàng Loạt

Tool chèn popup (màu + chữ + logo) hàng loạt vào video. Popup do bạn tự thiết kế (PNG), app chèn chữ ngẫu nhiên từ danh sách, chèn ở đầu / giữa / cuối video.

## Đi theo 5 bước
Thanh 5 bước nằm trên cùng, làm từ trái sang phải. Góc dưới bên phải luôn có đúng một nút xanh, bấm nút đó là làm xong việc của bước đang mở và sang bước kế. Bấm thẳng vào tên bước để mở bước đó lúc nào cũng được.

1. **Video**: dán list link TikTok (app tải bản không watermark), hoặc thêm video, cả thư mục có sẵn trong máy, hoặc trộn video.
2. **Kịch bản**: chọn «AI viết» hoặc «Tự thêm». Chọn xong thì phần giọng đọc hiện ngay bên dưới. Viết xong bấm từng video ở bảng để xem, sửa.
3. **Popup**: thêm file PNG, đặt khung chữ và logo. Tích Đầu, Giữa, Cuối để chọn chỗ chèn.
4. **Cài đặt**: vị trí và giờ hiện popup, tiếng video, nhạc nền, phóng hình, tốc độ, logo, watermark, biểu tượng nhỏ.
5. **Xuất**: chọn thư mục lưu, tích chép vào Google Drive nếu cần. Nên bấm «Xuất thử 1 video rồi mở xem» trước, ổn rồi hãy xuất hết.

- Bảng bên trái luôn hiện. Bấm đúp vào một video: ở bước Xuất thì mở **video đã xuất**, ở các bước khác thì mở kịch bản của video đó. Muốn xem video gốc thì bấm chuột phải.
- Dòng đỏ là chữ dài hơn khung popup, hoặc video bị lỗi (lý do ghi dưới bảng).
- Sửa chữ, popup hay cài đặt sau khi xuất thì video đó ghi «cần xuất lại», nút xanh chỉ xuất lại các video đó. Video đã xuất mà file không nằm trong thư mục xuất đang chọn (xuất vào thư mục khác, đã dời đi) thì ghi «đã xuất trước đó», app không tự xuất lại.
- Làm lô mới: ở bước Video bấm «Dọn bảng, làm lô mới». Popup, giọng đọc và cài đặt vẫn giữ, file trong máy còn nguyên.
- Bước Popup, «Áp dụng cho tất cả popup»: chép X, Y, Rộng, Cao của khung đang chỉnh sang khung cùng tên ở mọi popup của cả Đầu, Giữa, Cuối. Tích thêm ô bên dưới thì chép cả cỡ chữ, giãn dòng, font (không chép màu). Có nút Hoàn tác cho tới khi chỉnh tiếp.
- Màu, cỡ chữ nằm trong `tool/giao_dien.py`, thanh bước ở `tool/luong.py`, chỉ áp dụng màu trên Windows. Thử ở màn hình phóng 150%: đặt biến môi trường `POPUP_DPI=144`.
- Thử tự động: `python test_giao_dien.py`, `python test_luong.py 1` (rồi `2`, `4`, `5`). Phần 3 bấm mọi nút của từng bước: `python test_luong.py 3 video` (rồi `content`, `popup`, `set`, `run`, `trộn`, `"kịch bản"`).

## Tải từ TikTok và AI viết kịch bản
- Bước Video: dán danh sách link (link dài, link rút gọn vt./vm., hoặc mã video). Link hỏng ở lại trong ô kèm lý do, thử lại hoặc bỏ được; các video khác vẫn đi tiếp.
- Bước Kịch bản, «AI viết»: nhập thông tin sản phẩm và keyword. AI (Gemini hoặc Claude) xem 6 khung hình của từng video rồi viết lời đọc, tiêu đề, mô tả. Viết xong app dừng lại cho xem và sửa.
- Muốn chạy thẳng tới lúc xuất xong thì tích «Chạy một mạch» (phải có popup sẵn).
- Mỗi lượt dùng chung một thông tin sản phẩm, nên mỗi loại sản phẩm làm riêng một lô.
- AI chỉ được dùng con số và ưu đãi có trong ô thông tin sản phẩm hoặc keyword. App soi lại từng con số, đọc thử voice và đo chữ trong khung; chưa đạt thì cho AI sửa, tối đa 3 lần viết.
- App chỉ viết cho video chưa có kịch bản, không đụng tới chữ bạn đã sửa. Muốn viết lại thì chọn video ở bảng rồi chọn «Viết lại video đang chọn ở bảng».
- Chọn model ở ô «Model AI», mỗi loại dùng một API key riêng và app nhớ key của từng loại:
  - **Gemini 3.1 Pro**: key tạo ở aistudio.google.com/apikey, phải bật thanh toán, trả theo lượng dùng.
  - **Gemini Helium (miễn phí)**: key tạo ở cùng trang, trong project chưa bật thanh toán. Google giới hạn số lần gọi mỗi phút và mỗi ngày nên app làm từng video một; Google được dùng nội dung gửi lên để cải thiện sản phẩm. Dán key đã bật thanh toán vào đây thì vẫn bị tính tiền, app sẽ nhắc.
  - **Claude Opus 5.6, Sonnet 5.6, Haiku 5.5**: key tạo ở platform.claude.com/settings/keys, nạp tiền trước, trả theo lượng dùng.
- Key lưu trên máy ở `gemini.json`, `gemini_free.json`, `claude.json`, Windows mã hoá theo tài khoản, không đưa lên GitHub. Dán nhầm key của hãng khác thì app báo ngay, không gửi đi.
- Tải video qua dịch vụ tikwm.com: dịch vụ này ngừng thì không tải được, phần còn lại của app vẫn chạy. Chỉ dùng video bạn có quyền dùng lại.
- Google Drive (bước Xuất): cần cài Google Drive cho máy tính. App chép video vào thư mục Drive (chia theo ngày), app của Google tự tải lên mây.
- Thử tự động: `python test_tu_dong.py 1` (rồi `2`, `3`, `4`), không cần mạng, không tốn tiền.

## Biểu tượng nhỏ (bước Cài đặt)
- Chọn một thư mục ảnh PNG nền trong. Mỗi video tự bốc vài cái, hiện rồi biến mất ở chỗ và lúc ngẫu nhiên, né popup và logo. «Đổi chỗ khác» để xếp lại.
- Mặc định 5 cái rải từ đầu tới cuối, mỗi cái 1,5 giây, có lúc trống. Tích «Hiện nối tiếp» thì phủ kín cả video, số lượng tự tính (tối đa 60).
- Logo chìm để đánh dấu video của mình: chọn logo rồi đặt độ đậm khoảng 5–10%.

## Phóng to / thu nhỏ hình video (bước Cài đặt)
- Từ -50% tới 100%, mặc định tắt, bật lên là phóng to 8%. Phóng to thì cắt đều mép; thu nhỏ thì phần trống là nền mờ hoặc nền đen. Kích thước file xuất không đổi; popup, logo, watermark không bị phóng theo.
- Thử tự động: `python test_phong.py`.

## Tốc độ video (bước Cài đặt)
- Từ 0.5x tới 2x, mặc định tắt, bật lên là 1.1x, áp dụng cho mọi video lúc xuất (kể cả video từ cửa sổ Trộn). Tiếng gốc đổi tốc độ theo hình, giữ nguyên độ cao giọng; giọng đọc AI, nhạc nền, số giây hiện popup không đổi.
- Cửa sổ Nhiều kịch bản chọn video theo số giây sau khi đổi tốc độ.
- Video có giọng đọc mà nhanh quá không đủ chỗ đọc: tự giảm tốc độ riêng video đó (thấp nhất 1x), ghi rõ ở cột Trạng thái.
- Thử tự động: `python test_toc_do.py`.

## Watermark (bước Cài đặt)
- Logo của mình nghiêng chéo, rải 1–12 cái (mặc định 5) khắp khung, hiện suốt video, nằm trên cả popup. Để trống ô logo thì dùng logo chính.
- Xếp «So le khắp khung» hoặc «Thẳng đường chéo»; chỉnh được độ nghiêng, cỡ, độ đậm.
- Thử tự động: `python test_watermark.py`, `python test_bieu_tuong.py`.

## Giọng đọc AI (bước Kịch bản)
- **Adam (mặc định)**: chạy hẳn trên máy, miễn phí, không cần mạng, không gửi chữ đi đâu. Cần Windows 64-bit, khoảng 2 GB RAM trống; không cần card đồ họa. Bộ giọng là thư mục `giong_adam` cạnh app (540 MB), bộ cài đã kèm sẵn.
- **Kiểu đọc của Adam và Nữ bán hàng**: «Bán hàng» (mặc định) tự nhấn giá, giảm giá, mua tặng, miễn phí, đặt ngay; giá cũ không nhấn. Muốn tự chọn thì đặt chữ giữa hai dấu sao: `vải *siêu mềm* luôn`. «Kể chuyện» đọc đều. Cần thư mục `do_chu` (74 MB) cạnh app để dò vị trí từng chữ.
- **Nữ bán hàng**: giọng nữ nhấn nhá kiểu bán hàng, cũng chạy hẳn trên máy như Adam, nhịp đọc nhanh hơn. Đọc xong app tự nghe lại, sai chữ thì đọc lại (tối đa 3 lần), nên có câu lâu hơn Adam. Bộ giọng là thư mục `giong_nu` (540 MB), bộ cài đã kèm sẵn.
- ElevenLabs: bấm nút «ElevenLabs» ở phần Giọng đọc, dán API key (không cần đăng nhập trong app). Key lưu ở `eleven.json` trên máy, không đưa lên GitHub.
- Edge TTS: giọng Việt miễn phí (cần mạng, chữ được gửi lên máy chủ Microsoft; không phải API chính thức nên có lúc chậm hoặc lỗi).
- Mỗi video một nội dung đọc, tách riêng khỏi popup đầu / giữa / cuối; chọn được giây bắt đầu đọc. Để trống = không đọc. App chỉ đọc nội dung này, không bao giờ đọc tiêu đề, mô tả trên popup.
- App báo voice dài bao nhiêu giây so với video và nên viết khoảng bao nhiêu ký tự (trung bình ~17 ký tự/giây ở tốc độ 0%, giọng Nữ bán hàng ~20). Số giây là ước tính cho tới khi bấm «Nghe lời đọc này».
- «Tiếng gốc của video» (bước Cài đặt): mặc định video nào có giọng đọc thì tắt hẳn tiếng gốc, video không có thì giữ nguyên. Có thể đổi thành tắt ở mọi video, hoặc giữ và tự nhỏ lại khi đọc.

## Nhạc nền (bước Cài đặt)
- Chọn 1 bài hoặc cả thư mục (mp3, m4a, aac, wav, flac, ogg, opus, wma). Chọn thư mục thì chia đều các bài cho các video; mỗi video giữ bài của nó cho tới khi đổi thư mục, nên chạy lại không bị xuất lại.
- Mọi bài được đưa về cùng độ to (-16 LUFS, ngang giọng đọc) rồi mới nhân với mức đã chọn: «Âm lượng nhạc khi đang đọc» 20%, «khi không đọc» 60%, kéo được từ 0 tới 200%. Bấm «Nghe thử voice và nhạc» rồi kéo thì app phát lại ngay với mức mới. Cửa sổ Nhiều kịch bản cũng có thanh này khi đang bật nhạc. Bài ngắn hơn video thì tự lặp, cuối video nhỏ dần.
- Áp dụng cho mọi video khi xuất, kể cả video không có giọng đọc.
- App không kèm sẵn bài nào. Dùng nhạc có quyền sử dụng, nếu không nền tảng có thể tắt tiếng video.
- Thử tự động: `python test_am_thanh.py 1`, `python test_am_thanh.py 2`.

## Trộn video (nút «🔀 Trộn video…» ở bước Video)
- Nguồn là một thư mục, hoặc mọi video trong bảng. Video chỉ có hình đứng yên được bỏ qua (bỏ tích được).
- Cắt các video nguồn thành đoạn ngắn, bốc ngẫu nhiên rồi ghép thành video mới. Video trộn xong tự vào bảng để chèn popup, logo, voice.
- Trong một video không lặp đoạn; giữa các video, đoạn ít dùng nhất được lấy trước.
- Mặc định: khung dọc 1080x1920, 30fps, đoạn 3 giây, tắt tiếng gốc.
- Đoạn được cắt theo số giây, chưa tự nhận biết chỗ chuyển cảnh.

## Nhiều kịch bản đọc (nút «📝 Nhiều kịch bản đọc…» ở bước Kịch bản, «Tự thêm»)
- Dán nhiều kịch bản một lúc: cách nhau một dòng trống, hoặc bắt đầu bằng «Kịch bản 1», «Kịch bản 2»…; lấy từ file Excel, CSV, TXT cũng được (cột tên «Kịch bản», «Nội dung», «Voice»). Tên kịch bản, số thứ tự, mốc giây kiểu `[0-3s]` không bị đọc lên.
- Số video trong bảng là chuẩn: bảng có bao nhiêu video thì xuất bấy nhiêu. App đọc kịch bản bằng giọng đang chọn ở bước Kịch bản, đo số giây thật, rồi gắn voice vào video dài khớp: bằng voice cộng 0,5 giây, hoặc dư không quá 3 giây (chỉnh được). Lúc xuất, phần dư tự cắt.
- Kịch bản không có video vừa độ dài thì bỏ. App ước tính trước theo số chữ nên cái nào chắc chắn không vừa thì khỏi đọc, đủ video thì dừng.
- Nguồn luôn là mọi video trong bảng, không phụ thuộc dòng đang chọn. Mỗi video chỉ gắn một kịch bản, video đã tự nhập voice thì để yên.
- Gắn xong, sang bước Xuất bấm nút xanh: video có voice hay không đều ra, kèm popup và logo. Dòng chưa có popup được bốc sẵn, dòng đã có thì giữ nguyên. Cột «Voice» trong bảng cho biết video nào đã gắn.
- Video chỉ là một tấm hình đứng yên thì không gắn voice (bỏ tích được), nhưng vẫn được xuất như thường.
- Muốn kịch bản dư cũng thành video thì tích «Ghép thêm video mới cho kịch bản còn dư»: app cắt đoạn từ các video trong bảng, ghép thành video mới đúng độ dài. Độ dài mỗi đoạn, khung hình lấy theo cửa sổ Trộn video.
- Muốn làm lại từ đầu thì bấm «Gỡ voice đã gắn…», file đã xuất vẫn giữ nguyên.
- Voice ngoài khoảng 10–60 giây (chỉnh được) thì bỏ qua và báo đỏ.
- App chọn theo số giây, chưa hiểu nội dung video. Mỗi loại sản phẩm nên làm riêng một lượt.
- Tốc độ đọc là một cài đặt chung cho mọi video: kéo ở cửa sổ này hay ở phần Giọng đọc đều như nhau (-50% tới 100%). Đổi tốc độ rồi thì bấm chạy lại, app tự xuất lại và cắt video theo voice mới. Đọc chậm lại mà voice dài hơn video thì app báo lỗi dòng đó, lúc này chạy lại Kịch bản để chọn video khác.
- Tích «Xong thì xuất tất cả video luôn» để chạy một mạch.
- Thử tự động: `python test_kich_ban.py`, `python test_kich_ban_app.py 1` (rồi `2`, `3`; chạy riêng từng phần).

## Tải về
Vào mục **Releases** của repo này, lấy bản mới nhất (số phiên bản hiện trên tiêu đề cửa sổ app):
- **Windows 64-bit**: `PopupVideo_Setup_1.8.exe` (khoảng 1,3 GB vì kèm sẵn hai giọng đọc). Cài đè được lên bản 1.5, 1.6, 1.6.1, 1.6.2, 1.6.3, 1.6.4, 1.7 và 1.7.1, giữ nguyên dữ liệu. Bản 1.0 nằm ở thư mục khác nên vẫn còn, không dùng nữa thì tự gỡ.
- **macOS**: `PopupVideo_mac_arm64.dmg` (Mac chip M) hoặc `PopupVideo_mac_x86_64.dmg` (Mac Intel). Lần đầu mở: chuột phải → Open. Bản Mac không có giọng Adam và Nữ bán hàng, chỉ dùng Edge TTS hoặc ElevenLabs.

## Chạy từ mã nguồn
```
pip install pillow openpyxl edge-tts anthropic numpy onnxruntime tokenizers sea-g2p soundfile soxr pyyaml sherpa-onnx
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
- **1.8** (25/12/2026): gộp cả app thành một luồng 5 bước nối liền: Video, Kịch bản, Popup, Cài đặt, Xuất, mỗi lúc một nút xanh để đi tiếp. Bấm đúp ở bước Xuất mở đúng video đã xuất (trước đây mở nhầm video gốc cùng tên). Thêm «Xuất thử 1 video rồi mở xem», cột Trạng thái ghi rõ video nào chưa xuất, cần xuất lại. Sửa lỗi báo hỏng oan khi OneDrive, trình diệt virus hay trình xem video đang giữ file. App không còn khựng trong lúc xuất, khung xem trước vẽ nhanh gấp đôi.
- **1.7.1** (24/12/2026): AI viết kịch bản chọn được Gemini 3.1 Pro, Gemini miễn phí hoặc Claude, mỗi loại một API key; cửa sổ «Từ link TikTok» hiện đủ ô trên màn hình nhỏ.
- **1.7** (24/12/2026): thêm làm tự động từ link TikTok (tải video, AI viết voice, tiêu đề, mô tả, xuất) và tự chép video đã xuất vào Google Drive.
- **1.6.4** (23/12/2026): sửa lỗi bật tốc độ video thì video có giọng đọc bị báo không vừa; nay tự giảm tốc độ riêng video đó.
- **1.6.3** (23/12/2026): thêm tốc độ video (tab Cài đặt).
- **1.6.2** (23/12/2026): thêm phóng to / thu nhỏ hình video, watermark logo nghiêng rải khắp khung, biểu tượng nhỏ hiện ngẫu nhiên (đều ở tab Cài đặt).
- **1.6.1** (23/12/2026): sửa lỗi «Đọc và ghép video» chỉ lấy đúng dòng đang chọn nên video ghép ra toàn một hình; giờ gắn voice thẳng vào video trong bảng, bảng có bao nhiêu video thì xuất bấy nhiêu, kịch bản không có video vừa thì bỏ. Bỏ qua video chỉ có hình đứng yên, thêm cột «Voice».
- **1.6** (23/12/2026): thêm giọng đọc chạy trên máy Adam và Nữ bán hàng, kiểu đọc bán hàng tự nhấn giá và ưu đãi, nhạc nền, trộn video, nhiều kịch bản, giao diện 5 tab.
- **1.0** (21/12/2026): bản đầu tiên.

Số phiên bản ghi ở một chỗ duy nhất: `tool/phien_ban.py`.
