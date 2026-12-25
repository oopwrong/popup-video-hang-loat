#!/bin/bash
# Build bản cài đặt macOS (.dmg).  CHẠY TRÊN MÁY MAC:   bash mac/build_mac.sh
# Cần: Python 3 có Tk (bản từ python.org, hoặc "brew install python-tk") và kết nối mạng.
set -euo pipefail
cd "$(dirname "$0")/.."
ARCH="$(uname -m)"                     # arm64 (M1/M2/M3...) hoặc x86_64 (Intel)
echo "== Build PopupVideo cho Mac ($ARCH) =="

python3 -m pip install --upgrade pip pyinstaller pillow numpy openpyxl edge-tts anthropic imageio-ffmpeg

# ffmpeg đi kèm app (để máy khác không phải cài). Ưu tiên file bạn tự đặt vào mac/bin/
mkdir -p mac/bin
if [ ! -x mac/bin/ffmpeg ]; then
  FF="$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
  cp "$FF" mac/bin/ffmpeg && chmod +x mac/bin/ffmpeg
fi
ROOT="$(pwd)"                          # dùng đường dẫn tuyệt đối vì PyInstaller tính tương đối theo thư mục --specpath
ADD=(--add-binary "$ROOT/mac/bin/ffmpeg:.")
[ -x mac/bin/ffprobe ] && ADD+=(--add-binary "$ROOT/mac/bin/ffprobe:.")   # không bắt buộc, thiếu thì app dùng ffmpeg
for d in popup_san bieu_tuong; do ADD+=(--add-data "$ROOT/tool/$d:$d"); done              # bộ popup và biểu tượng nhỏ có sẵn

rm -rf mac/build mac/dist
python3 -m PyInstaller --noconfirm --clean --windowed --name PopupVideo \
  --distpath mac/dist --workpath mac/build --specpath mac \
  --paths tool --hidden-import PIL.ImageTk --hidden-import openpyxl "${ADD[@]}" tool/app.py

# Luôn dùng giao diện sáng (chữ của app khó đọc trên nền tối)
PL="mac/dist/PopupVideo.app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :NSRequiresAquaSystemAppearance bool true" "$PL" || \
  /usr/libexec/PlistBuddy -c "Set :NSRequiresAquaSystemAppearance true" "$PL"

# Ký "ad-hoc" để macOS cho mở (chưa có chữ ký Apple Developer)
codesign --force --deep --sign - mac/dist/PopupVideo.app

# Tự thử bản vừa build: xuất một video có đủ popup, câu hook, logo, biểu tượng. Chỉ in kết quả ra xem, không chặn việc đóng gói.
T="$(mktemp -d)"
mac/bin/ffmpeg -v error -y -f lavfi -i testsrc=s=720x1280:r=30:d=12 -f lavfi -i sine=d=12 -c:v libx264 -pix_fmt yuv420p -c:a aac "$T/a.mp4" || true
perl -e 'alarm 400; exec @ARGV' "$ROOT/mac/dist/PopupVideo.app/Contents/MacOS/PopupVideo" --selftest "$T/a.mp4" "$T/b.mp4" || true
echo "== Tự thử: $(cat "$T/b.mp4.txt" 2>/dev/null || echo 'không chạy được') =="
rm -rf "$T"

# Đóng gói .dmg có sẵn lối tắt Applications để kéo thả
STAGE="mac/dist/dmg"; rm -rf "$STAGE"; mkdir -p "$STAGE" installer
cp -R mac/dist/PopupVideo.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"
OUT="installer/PopupVideo_mac_${ARCH}.dmg"
rm -f "$OUT"
for n in 1 2 3 4; do
  hdiutil create -volname "Popup Video" -srcfolder "$STAGE" -ov -format UDZO "$OUT" && break
  [ "$n" = 4 ] && exit 1
  sleep 5
done
echo "== Xong: $OUT =="
