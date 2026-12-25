#!/usr/bin/env bash
# Builds the FFmpeg libraries Audacity loads at run time (LGPL configuration).
# Usage: ffmpeg-android.sh <output dir>    needs ANDROID_NDK_ROOT
set -euo pipefail

VERSION=n7.1.1
OUT="$1"
TOOLS="$ANDROID_NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64/bin"

if [ -f "$OUT/lib/libavformat.so" ]; then
    echo "FFmpeg already built (cached)"
    exit 0
fi

WORK="$(mktemp -d)"
curl -fsSL --retry 5 "https://github.com/FFmpeg/FFmpeg/archive/refs/tags/$VERSION.tar.gz" | tar xz -C "$WORK" --strip-components=1
cd "$WORK"

./configure \
    --prefix="$OUT" \
    --target-os=android --arch=aarch64 --enable-cross-compile \
    --cc="$TOOLS/aarch64-linux-android28-clang" \
    --cxx="$TOOLS/aarch64-linux-android28-clang++" \
    --ar="$TOOLS/llvm-ar" --nm="$TOOLS/llvm-nm" \
    --ranlib="$TOOLS/llvm-ranlib" --strip="$TOOLS/llvm-strip" \
    --enable-shared --disable-static \
    --disable-programs --disable-doc --disable-autodetect --enable-zlib \
    --disable-avdevice --disable-avfilter --disable-swscale --disable-network \
    --extra-ldflags="-Wl,-z,max-page-size=16384"

make -j"$(nproc)"
make install
