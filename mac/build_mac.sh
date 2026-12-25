#!/bin/bash
# Build bản cài đặt macOS (.dmg).  CHẠY TRÊN MÁY MAC:   bash mac/build_mac.sh
# Cần: Python 3.11 có Tk (bản từ python.org), khoảng 8 GB ổ trống và kết nối mạng.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"                          # dùng đường dẫn tuyệt đối vì PyInstaller tính tương đối theo thư mục --specpath
ARCH="$(uname -m)"                     # arm64 (M1/M2/M3...) hoặc x86_64 (Intel)
MAC_CU=13                              # app chạy từ macOS 13 trở lên, vì bộ đọc giọng cần vậy
VER="$(python3 -c 'import runpy; print(runpy.run_path("tool/phien_ban.py")["VER"])')"
echo "== Build PopupVideo $VER cho Mac ($ARCH) =="

# Các thư viện đọc giọng ghim đúng bản đang dùng trên Windows để hai bên đọc như nhau
python3 -m pip install --upgrade pip pyinstaller pillow openpyxl edge-tts anthropic imageio-ffmpeg \
  onnxruntime==1.23.2 tokenizers==0.23.3 huggingface-hub==2.8.0 sea-g2p==0.13.0 soundfile==0.14.0 soxr==1.2.0 pyyaml==6.0.5 sherpa-onnx==2.0.4
python3 -m pip install --no-deps vieneu==3.9.0
# numpy có loại chỉ chạy từ macOS 14, máy dựng đời mới sẽ tự chọn loại đó: lấy đích danh loại cho macOS cũ hơn
rm -rf mac/build mac/dist
python3 -m pip download --no-deps --only-binary=:all: --platform "macosx_${MAC_CU}_0_$ARCH" -d mac/build/whl numpy==2.2.6
python3 -m pip install --no-deps --force-reinstall mac/build/whl/numpy-*.whl

# ffmpeg đi kèm app (để máy khác không phải cài). Ưu tiên file bạn tự đặt vào mac/bin/
mkdir -p mac/bin
if [ ! -x mac/bin/ffmpeg ]; then
  FF="$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
  cp "$FF" mac/bin/ffmpeg && chmod +x mac/bin/ffmpeg
fi
ADD=(--add-binary "$ROOT/mac/bin/ffmpeg:.")
[ -x mac/bin/ffprobe ] && ADD+=(--add-binary "$ROOT/mac/bin/ffprobe:.")   # không bắt buộc, thiếu thì app dùng ffmpeg
for d in popup_san bieu_tuong; do ADD+=(--add-data "$ROOT/tool/$d:$d"); done              # bộ popup và biểu tượng nhỏ có sẵn

# Hai giọng Adam, Nữ bán hàng và bộ dò chữ nặng hơn 1 GB nên không nằm trong mã nguồn: tải ở mục Releases về mac/giong, có rồi thì dùng luôn
if [ ! -f mac/giong/giong_nu/voice.npz ]; then
  rm -rf mac/giong; mkdir -p mac/giong
  curl -fsSL --retry 5 -o mac/giong.tar.xz "https://github.com/oopwrong/popup-video-hang-loat/releases/download/bo-giong-1/bo_giong_1.tar.xz"
  echo "0d2c125e0f1f0ea1415475894b974a6efbd87fade31058d6dfcb980a2bd7f077  mac/giong.tar.xz" | shasum -a 256 -c -
  tar -xJf mac/giong.tar.xz -C mac/giong
  rm -f mac/giong.tar.xz
fi

GOM=(--collect-binaries onnxruntime --collect-binaries sherpa_onnx --collect-data sea_g2p)
for m in PIL.ImageTk openpyxl sea_g2p.sea_g2p_rs vieneu._v3_turbo_engine.onnx_runtime_lite vieneu_utils.phonemize_text vieneu_utils.core_utils \
  tokenizers yaml sherpa_onnx sherpa_onnx.lib._sherpa_onnx; do GOM+=(--hidden-import "$m"); done
for m in torch torchaudio transformers gradio librosa scipy matplotlib pandas sympy onnx IPython; do GOM+=(--exclude-module "$m"); done
python3 -m PyInstaller --noconfirm --clean --windowed --name PopupVideo \
  --distpath mac/dist --workpath mac/build --specpath mac \
  --paths tool "${GOM[@]}" "${ADD[@]}" tool/app.py
APP="mac/dist/PopupVideo.app"
rm -rf mac/build mac/dist/PopupVideo
cp -cR mac/giong/do_chu mac/giong/giong_adam mac/giong/giong_nu "$APP/Contents/Resources/"

PL="$APP/Contents/Info.plist"
ghi() { /usr/libexec/PlistBuddy -c "Add :$1 $2 $3" "$PL" 2>/dev/null || /usr/libexec/PlistBuddy -c "Set :$1 $3" "$PL"; }
ghi NSRequiresAquaSystemAppearance bool true       # luôn dùng giao diện sáng (chữ của app khó đọc trên nền tối)
ghi LSAppNapIsDisabled bool true                   # thu nhỏ cửa sổ thì vẫn đọc giọng và xuất video hết tốc độ
ghi CFBundleShortVersionString string "$VER"

# Soi mọi thư viện trong gói: cái nào đòi macOS mới hơn thì dừng, kẻo người dùng máy cũ cài xong không mở được
CAN="$(find "$APP/Contents" -type f \( -name '*.so' -o -name '*.dylib' -o -perm +111 \) -exec otool -l {} \; 2>/dev/null \
  | awk '/LC_BUILD_VERSION/{b=1} /LC_VERSION_MIN_MACOSX/{m=1} b&&$1=="minos"{print $2;b=0} m&&$1=="version"{print $2;m=0}' | sort -t. -k1,1n -k2,2n | tail -1)"
echo "== Cần macOS $CAN trở lên =="
[ "${CAN%%.*}" -le "$MAC_CU" ]
ghi LSMinimumSystemVersion string "$CAN"           # máy cũ hơn thì macOS báo rõ lý do, không mở lên rồi tắt ngang

# Ký "ad-hoc" để macOS cho mở (chưa có chữ ký Apple Developer)
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"

# Tự thử bản vừa build: xuất một video có đủ popup, câu hook, logo, biểu tượng và đọc bằng cả hai giọng. Không đạt thì không đóng gói. Kết quả để ở mac/thu
T="$ROOT/mac/thu"; rm -rf "$T"; mkdir -p "$T"
mac/bin/ffmpeg -v error -y -f lavfi -i testsrc=s=720x1280:r=30:d=12 -f lavfi -i sine=d=12 -c:v libx264 -pix_fmt yuv420p -c:a aac "$T/a.mp4"
BD=$SECONDS
perl -e 'alarm 900; exec @ARGV' "$ROOT/$APP/Contents/MacOS/PopupVideo" --selftest "$T/a.mp4" "$T/b.mp4" || true
KQ="$(cat "$T/b.mp4.txt" 2>/dev/null || echo 'không chạy được')"
echo "== Tự thử sau $((SECONDS - BD)) giây: $KQ =="
case "$KQ" in "OK "*"(adam"*"(nu)"*) ;; *) echo "Bản này chưa đạt, không đóng gói."; exit 1 ;; esac

# Đóng gói .dmg có sẵn lối tắt Applications để kéo thả
STAGE="mac/dist/dmg"; rm -rf "$STAGE"; mkdir -p "$STAGE" installer
cp -cR "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
OUT="installer/PopupVideo_mac_${ARCH}.dmg"
rm -f "$OUT"
for n in 1 2 3 4; do                   # ULMO nén chậm (10 tới 30 phút) nhưng file nhẹ nhất
  hdiutil create -volname "Popup Video" -srcfolder "$STAGE" -ov -format ULMO "$OUT" && break
  [ "$n" = 4 ] && exit 1
  sleep 5
done
hdiutil verify -quiet "$OUT"
echo "== Xong: $OUT, $(( $(stat -f %z "$OUT") / 1000000 )) MB =="
