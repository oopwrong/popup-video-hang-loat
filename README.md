# Popup Video Hàng Loạt

Tool chèn popup, giọng đọc, câu hook hàng loạt vào video. App có sẵn 11 bộ popup (mỗi bộ gồm thẻ đầu, giữa, cuối video và nhãn giá suốt video), tự căn theo hình của từng video; popup tự thiết kế (PNG) cũng dùng được.

## Đi theo 5 bước
Thanh 5 bước nằm trên cùng, làm từ trái sang phải. Góc dưới bên phải luôn có đúng một nút xanh, bấm nút đó là làm xong việc của bước đang mở và sang bước kế. Bấm thẳng vào tên bước để mở bước đó lúc nào cũng được.

1. **Video**: dán list link TikTok (app tải bản không watermark), hoặc thêm video, cả thư mục có sẵn trong máy, hoặc trộn video.
2. **Kịch bản**: chọn «AI viết» hoặc «Tự thêm». Chọn xong thì phần giọng đọc hiện ngay bên dưới. Viết xong bấm từng video ở bảng để xem, sửa.
3. **Popup**: tích Đầu, Giữa, Cuối, Suốt video để chọn chỗ chèn, rồi chọn một bộ có sẵn hoặc thêm file PNG của bạn. Kéo thẳng trên hình để chỉnh từng video.
4. **Cài đặt**: giờ hiện popup, tiếng video, nhạc nền, phóng hình, tốc độ, logo, watermark, biểu tượng nhỏ.
5. **Xuất**: chọn thư mục lưu, tích chép vào Google Drive nếu cần. App soi quy định TikTok Shop trước, chữ nào vi phạm rõ thì chặn xuất video đó. Nên bấm «Xuất thử 1 video rồi mở xem» trước, ổn rồi hãy xuất hết.

- Bảng bên trái luôn hiện. Bấm đúp vào một video: ở bước Xuất thì mở **video đã xuất**, ở các bước khác thì mở kịch bản của video đó. Muốn xem video gốc thì bấm chuột phải.
- Dòng đỏ là chữ dài hơn khung popup, hoặc video bị lỗi (lý do ghi dưới bảng).
- Sửa chữ, popup hay cài đặt sau khi xuất thì video đó ghi «cần xuất lại», nút xanh chỉ xuất lại các video đó. Video đã xuất mà file không nằm trong thư mục xuất đang chọn (xuất vào thư mục khác, đã dời đi) thì ghi «đã xuất trước đó», app không tự xuất lại.
- Làm lô mới: ở bước Video bấm «Dọn bảng, làm lô mới». Popup, giọng đọc và cài đặt vẫn giữ, file trong máy còn nguyên.
- Bước Popup, «Áp dụng cho tất cả popup»: chép X, Y, Rộng, Cao của khung đang chỉnh sang khung cùng tên ở mọi popup của cả Đầu, Giữa, Cuối. Tích thêm ô bên dưới thì chép cả cỡ chữ, giãn dòng, font (không chép màu). Có nút Hoàn tác cho tới khi chỉnh tiếp.
- Màu, cỡ chữ nằm trong `tool/giao_dien.py`, thanh bước ở `tool/luong.py`, chỉ áp dụng màu trên Windows. Thử ở màn hình phóng 150%: đặt biến môi trường `POPUP_DPI=144`.
- Thử tự động: `python test_giao_dien.py`, `python test_luong.py 1` (rồi `2`, `4`, `5`). Phần 3 bấm mọi nút của từng bước: `python test_luong.py 3 video` (rồi `content`, `popup`, `set`, `run`, `trộn`, `"kịch bản"`).

## Popup có sẵn, tự căn theo từng video (bước Popup)
- 11 bộ, mỗi bộ bốn loại thẻ cùng kiểu: đầu video (tiêu đề, mô tả), giữa video (một điểm hay của sản phẩm), cuối video (nhắc bấm giỏ hàng) và nhãn giá nhỏ hiện suốt video. Màu dịu, thẻ tự co theo chữ, giá được tô nổi.
- «Tự căn theo hình từng video» (mặc định): app xem hình lúc popup hiện, chọn chỗ ít che nhất, né khuôn mặt, né chi tiết nổi, rồi chọn cỡ và màu chữ dễ đọc trên nền đó. Tắt đi thì mọi video giống nhau.
- Muốn tự tay chỉnh một video: kéo popup hoặc kéo góc ngay trên hình; đổi vị trí tiêu đề, mô tả, cỡ chữ, màu chữ, font ở «Chỉnh kỹ hơn». Vừa ý thì bấm «Đặt mọi video giống video này».
- Mọi thứ nằm trong vùng an toàn của TikTok (chỗ không bị nút và chữ của TikTok che). Ở khung 1080x1920: ngang 120 tới 840, dọc 252 tới 1280. Tích «Hiện vùng an toàn TikTok» để thấy trên hình.
- Lên từ bản 1.8: popup màu cũ đi kèm app được đổi sang bộ mới, video đã xuất ghi «cần xuất lại». Muốn giữ popup cũ thì bấm «Dùng lại popup cũ» ở bước Popup. Popup bạn tự thêm thì giữ nguyên.
- Vẽ lại bộ popup: sửa `tool/ve_popup.py` rồi chạy `python tool/ve_popup.py`. Thử tự động: `python test_popup.py 1` (tới `5`), `python test_gia.py`, `python test_nang_cap.py`.

## Câu hook
- Câu đầu tiên của lời đọc là câu hook: hiện chữ to trên hình lúc giọng đang đọc câu đó, giọng nhấn mạnh hơn, đọc xong thì biến mất rồi popup đầu mới hiện. Tắt ở ô «Hiện câu hook nổi trên hình» (bước Kịch bản).
- AI viết câu hook ngắn, vào thẳng giá, nỗi băn khoăn hay điểm hay nhất của sản phẩm.
- Thử tự động: `python test_hook.py 1` (tới `3`).

## Soi quy định TikTok Shop
- App soi lời đọc, tiêu đề, mô tả, chữ popup theo quy định cho video gắn giỏ hàng: giá và ưu đãi không có trong thông tin sản phẩm, cam kết tuyệt đối («tốt nhất», «số 1», «100%»), công dụng chữa bệnh, giảm cân, kéo khách ra ngoài TikTok, mượn tên thương hiệu lớn, viết lách để né lọc…
- Chỗ tô đỏ là từ bị cấm: phải sửa thì mới xuất được video đó. Chỗ tô cam chỉ được nói khi đúng sự thật, app hỏi một lần trước khi xuất. Bấm «Tới chỗ đó» để mở đúng ô cần sửa.
- AI được dặn các quy định này trước khi viết; viết xong app soi lại, còn vi phạm thì bắt viết lại.
- App chỉ soi được **chữ**. Đăng lại video của người khác vẫn bị coi là nội dung không nguyên bản dù đã sửa, nên chỉ dùng video bạn có quyền dùng. Giá trên video phải đúng giá đang bán, và nhớ bật nhãn nội dung AI khi đăng. Soi đạt không có nghĩa là chắc chắn không bị phạt.
- Danh sách quy định nằm trong `tool/chinh_sach.py`, kèm ngày và mã bài của Trung tâm Học viện TikTok Shop. Thử tự động: `python test_chinh_sach.py`, `python test_soi_app.py 1` (tới `3`).

## Tải từ TikTok và AI viết kịch bản
- Bước Video: dán danh sách link (link dài, link rút gọn vt./vm., hoặc mã video). Link hỏng ở lại trong ô kèm lý do, thử lại hoặc bỏ được; các video khác vẫn đi tiếp.
- Bước Kịch bản, «AI viết»: nhập thông tin sản phẩm và keyword. AI (Gemini hoặc Claude) xem 6 khung hình của từng video rồi viết lời đọc, tiêu đề, mô tả. Viết xong app dừng lại cho xem và sửa.
- Muốn chạy thẳng tới lúc xuất xong thì tích «Chạy một mạch» (phải có popup sẵn).
- Mỗi lượt dùng chung một thông tin sản phẩm, nên mỗi loại sản phẩm làm riêng một lô.
- AI chỉ được dùng con số và ưu đãi có trong ô thông tin sản phẩm hoặc keyword. App soi lại từng con số, quy định TikTok Shop, đọc thử voice và đo chữ trong khung; chưa đạt thì cho AI sửa, tối đa 3 lần viết.
- AI viết 3 tới 5 video cùng lúc. Mỗi video có một mã riêng, AI phải ghi lại đúng mã đó, sai mã thì app bỏ bài và cho viết lại, nên nội dung không lẫn sang video khác. Hai video cũng không trùng câu hook hay tiêu đề.
- Hết lượt Gemini miễn phí trong ngày thì app tự hẹn giờ viết tiếp video còn thiếu lúc Google cấp lượt mới, cứ để app mở. Video đã viết xong giữ nguyên.
- App chỉ viết cho video chưa có kịch bản, không đụng tới chữ bạn đã sửa. Muốn viết lại thì chọn video ở bảng rồi chọn «Viết lại video đang chọn ở bảng».
- Chọn model ở ô «Model AI», mỗi loại dùng một API key riêng và app nhớ key của từng loại:
  - **Gemini 3.1 Pro**: key tạo ở aistudio.google.com/apikey, phải bật thanh toán, trả theo lượng dùng.
  - **Gemini Helium (miễn phí)**: key tạo ở cùng trang, trong project chưa bật thanh toán. Google giới hạn số lần gọi mỗi phút và mỗi ngày, app tự giữ nhịp cho vừa. Dán được tối đa 5 key, mỗi dòng một key, app chia video cho các key chạy cùng lúc. Google tính giới hạn theo project chứ không theo key: các key cùng một project dùng chung một phần lượt. Điều khoản của Google không cho lách giới hạn, nên đừng lập nhiều tài khoản chỉ để lấy thêm lượt miễn phí; cần nhanh hơn thì dùng key trả tiền. Google được dùng nội dung gửi lên để cải thiện sản phẩm. Dán key đã bật thanh toán vào đây thì vẫn bị tính tiền, app sẽ nhắc.
  - **Claude Opus 5.6, Sonnet 5.6, Haiku 5.5**: key tạo ở platform.claude.com/settings/keys, nạp tiền trước, trả theo lượng dùng.
- Key lưu trên máy ở `gemini.json`, `gemini_free.json`, `claude.json`, Windows mã hoá theo tài khoản, không đưa lên GitHub. Dán nhầm key của hãng khác thì app báo ngay, không gửi đi.
- Tải video qua dịch vụ tikwm.com: dịch vụ này ngừng thì không tải được, phần còn lại của app vẫn chạy. Chỉ dùng video bạn có quyền dùng lại.
- Google Drive (bước Xuất): cần cài Google Drive cho máy tính. App chép video vào thư mục Drive (chia theo ngày), app của Google tự tải lên mây.
- Thử tự động: `python test_tu_dong.py 1` (rồi `2`, `3`, `4`), `python test_song_song.py 1` (tới `3`), không cần mạng, không tốn tiền.

## Biểu tượng nhỏ (bước Cài đặt)
- Có sẵn bộ hình vẽ mờ (sao, tim, hoa, nơ…). Hình hiện dần rồi tan dần quanh viền video, trôi nhẹ, né popup, câu hook và logo; thỉnh thoảng có một cái ở giữa video. Độ mờ, cỡ, số lượng chỉnh được, cả video tối đa 48 lượt hiện nên không bị rối.
- Dùng ảnh của bạn thì chọn thư mục PNG nền trong. «Đổi chỗ khác» để xếp lại.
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
- Thử tự động: `python test_watermark.py`, `python test_bieu_tuong.py 1` (rồi `2`).

## Giọng đọc AI (bước Kịch bản)
- **Adam (mặc định)**: chạy hẳn trên máy, miễn phí, không cần mạng, không gửi chữ đi đâu. Cần Windows 64-bit hoặc macOS 13.4 trở lên, khoảng 2 GB RAM trống; không cần card đồ họa. Bộ giọng là thư mục `giong_adam` cạnh app (540 MB, trên Mac nằm trong gói app), bộ cài đã kèm sẵn. Phần đọc chạy ở một tiến trình riêng nên cửa sổ app không đứng hình lúc nạp giọng; để không 5 phút thì tự đóng, trả lại RAM.
- **Kiểu đọc của Adam và Nữ bán hàng**: «Bán hàng» (mặc định) tự nhấn giá, giảm giá, mua tặng, miễn phí, đặt ngay; giá cũ không nhấn. Muốn tự chọn thì đặt chữ giữa hai dấu sao: `vải *siêu mềm* luôn`. «Kể chuyện» đọc đều. Cần thư mục `do_chu` (74 MB) cạnh app để dò vị trí từng chữ.
- **Nữ bán hàng**: giọng nữ nhấn nhá kiểu bán hàng, cũng chạy hẳn trên máy như Adam, nhịp đọc nhanh hơn. Đọc xong app tự nghe lại, sai chữ thì đọc lại (tối đa 3 lần), nên có câu lâu hơn Adam. Bộ giọng là thư mục `giong_nu` (540 MB), bộ cài đã kèm sẵn.
- ElevenLabs: bấm nút «ElevenLabs» ở phần Giọng đọc, dán API key (không cần đăng nhập trong app). Key lưu ở `eleven.json` trên máy, không đưa lên GitHub.
- Edge TTS: giọng Việt miễn phí (cần mạng, chữ được gửi lên máy chủ Microsoft; không phải API chính thức nên có lúc chậm hoặc lỗi).
- Mỗi video một nội dung đọc, tách riêng khỏi popup đầu / giữa / cuối; chọn được giây bắt đầu đọc. Để trống = không đọc. App chỉ đọc nội dung này, không bao giờ đọc tiêu đề, mô tả trên popup.
- App báo voice dài bao nhiêu giây so với video và nên viết khoảng bao nhiêu ký tự (trung bình ~17 ký tự/giây ở tốc độ 0%, giọng Nữ bán hàng ~20). Số giây là ước tính cho tới khi bấm «Nghe lời đọc này». Đọc xong mà còn từ 3 giây hình trở lên không có tiếng gì thì app nhắc, để viết dài thêm hoặc bật nhạc nền.
- «Tiếng gốc của video» (bước Cài đặt): mặc định video nào có giọng đọc thì tắt hẳn tiếng gốc, video không có thì giữ nguyên. Có thể đổi thành tắt ở mọi video, hoặc giữ và tự nhỏ lại khi đọc.
- Thử tự động: `python test_adam.py`, `python test_doc_san.py 1` (tới `3`), `python test_may_doc.py`.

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
- **Windows 64-bit**: `PopupVideo_Setup_1.9.3.exe` (khoảng 1,3 GB vì kèm sẵn hai giọng đọc). Tắt app rồi cài đè lên bản 1.5 tới 1.9.2, giữ nguyên dữ liệu. Bản 1.0 nằm ở thư mục khác nên vẫn còn, không dùng nữa thì tự gỡ.
- **macOS 13.4 trở lên**: `PopupVideo_mac_arm64.dmg` (Mac chip M) hoặc `PopupVideo_mac_x86_64.dmg` (Mac Intel), cũng kèm sẵn hai giọng đọc. Bản mới nhất chưa có file Mac thì lấy ở trang bản trước. Lần đầu mở sẽ bị máy chặn: vào System Settings → Privacy & Security, kéo xuống bấm **Open Anyway**.

## Chạy từ mã nguồn
```
pip install pillow openpyxl edge-tts anthropic numpy onnxruntime tokenizers sea-g2p soundfile soxr pyyaml sherpa-onnx
pip install --no-deps vieneu==3.9.0
python tool/app.py
```
Cần ffmpeg trong PATH. Bộ giọng `giong_adam`, `giong_nu` và `do_chu` không có trong mã nguồn: tải [bo_giong_1.tar.xz](https://github.com/oopwrong/popup-video-hang-loat/releases/tag/bo-giong-1) rồi giải nén vào thư mục `tool`.

Xem `mac/HUONG_DAN_MAC.md` để build bản Mac.

## Lưu ý khi chạy
- Máy không có card NVIDIA: app tự thử rồi chuyển sang xuất bằng CPU, chậm hơn nhưng không phải chỉnh gì.
- Chỉ mở được một cửa sổ app; mở lần nữa thì cửa sổ đang có tự hiện lên.
- Giọng Adam và Nữ bán hàng chiếm khoảng 2 GB RAM lúc đọc, để không 5 phút thì tự nhả.
- Lỗi bất ngờ được ghi vào `loi.txt` cạnh app.
- Chạy bài thử: `python test_ra_soat.py 1`, `python test_ra_soat.py 2`.

## Phiên bản
- **1.9.3** (28/12/2026): AI viết bằng Gemini miễn phí hay hơn. Mỗi video AI nháp ba bài khác hẳn nhau rồi chọn một, sau đó tự đọc lại như biên tập viên, bài yếu hoặc trùng ý với video khác thì viết lại một lần. Video ngắn có khuôn ba câu riêng. Key hết lượt giữa chừng thì tự đổi sang key khác, Gemini im quá lâu thì gọi lại. Mỗi video tốn 2 tới 4 lượt gọi AI, trước thường là 1. Bộ soi bắt thêm phản ứng tự dựng («ông bà hỏi mua ở đâu») và tỉ lệ tự đặt, bớt vài chỗ báo nhầm.
- **1.9.2** (27/12/2026): AI viết tiêu đề, mô tả và lời đọc hay hơn. Câu mở đầu phải trọn nghĩa, nói đúng món hàng; app tự bắt viết lại câu cụt, câu úp mở, câu trùng hoặc chép ví dụ. Trong một lô, một nửa video viết theo dịp đang tới, nửa còn lại dùng được quanh năm. Bộ soi quy định siết thêm: bịa số đã bán và khách khen, giá gốc ảo, hối thúc, xin tương tác, chê ngoại hình, nói bóng gió. Bài phải viết lại thì không đọc thử thừa nên xong nhanh hơn. Bộ soi vẫn có thể sót, hãy tự xem lại trước khi đăng.
- **1.9.1** (25/12/2026): siết bộ soi quy định TikTok. Chặn thêm lời gợi dục, tả vén/kéo/cởi đồ, dụ trẻ em mua, xin thương hại, đổi quà lấy tương tác, may rủi, bịa giá, hứa kết quả trên người, chê ngoại hình, hàng cấm. AI thấy cảnh hở hang, vén áo hay số điện thoại trong hình thì app giữ video lại; cho qua hình chỉ tính cho đúng video đó. Bộ soi chỉ dựa vào chữ và vài khung hình nên vẫn có thể sót, hãy tự xem lại trước khi đăng.
- **1.9** (25/12/2026): 11 bộ popup mới màu dịu cho đầu, giữa, cuối video và nhãn giá suốt video; popup, tiêu đề, mô tả tự căn theo hình từng video trong vùng an toàn TikTok, né khuôn mặt, kéo chỉnh được ngay trên hình. Câu hook hiện nổi và được đọc nhấn. Soi quy định TikTok Shop cho video gắn giỏ hàng, chữ vi phạm rõ thì chặn xuất. AI viết tiêu đề ngắn trúng giá hoặc điểm hay của sản phẩm, viết 3 tới 5 video cùng lúc, dùng được tới 5 key Gemini miễn phí, hết lượt thì tự hẹn giờ viết tiếp. Biểu tượng nhỏ vẽ lại, mờ, quanh viền. Đọc sẵn giọng trong lúc xuất nên xuất nhanh hơn khoảng 3 lần (đo với 3 video: 31 giây còn 10,6 giây). Bản Mac có thêm hai giọng Adam và Nữ bán hàng. Sửa lỗi app đứng hình vài giây lúc nạp giọng đọc, đọc sai «1 triệu rưỡi» thành 1.000.000đ và popup chồng nhau ở video ngắn.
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
