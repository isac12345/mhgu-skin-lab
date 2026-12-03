#!/bin/sh
# Install a built skin from an artifact dir: install_skin.sh <src-dir> "<Skin Name>"
set -e
SRC="$1"
NAME="$2"
DEST="/sdcard/MHGU/mods/skin-loader-skins/romfs/nativeNX/arc/skins/$NAME/romfs/nativeNX/arc/player/com/f/001"
rm -rf "/sdcard/MHGU/mods/skin-loader-skins/romfs/nativeNX/arc/skins/$NAME"
mkdir -p "$DEST"
for p in body arm helm leg wst; do
  if [ -f "$SRC/$p.arc" ]; then cp "$SRC/$p.arc" "$DEST/$p.arc"; fi
done
ls -l "$DEST"
