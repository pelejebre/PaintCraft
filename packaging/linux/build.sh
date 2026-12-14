#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
umask 022
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo "Requires Linux x86_64" >&2; exit 1; }
for file in src/paintcraft/{__main__.py,window.py,icon.svg} docs/logo.png; do
    [[ -s $file ]] || { echo "Missing $file" >&2; exit 1; }
done
desktop-file-validate packaging/linux/paintcraft.desktop
mkdir -p dist/linux
work=$(mktemp -d "$PWD/dist/linux/.build.XXXXXXXX")
trap 'rm -rf "$work"' EXIT

runtime=dist/runtime-x86_64
if [[ ! -f $runtime ]]; then
    curl -fsSL https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 \
        -o "$work/runtime"
    mv "$work/runtime" "$runtime"
fi
echo "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  $runtime" | sha256sum -c -

python=dist/.build-venv/bin/python
if [[ ! -x $python ]]; then
    "${PYTHON:-python3}" -m venv dist/.build-venv
fi
unset PYTHONPATH PYTHONHOME
"$python" -c 'import sys; assert sys.version_info >= (3, 12), "Python 3.12+ required"'
"$python" -m pip install PyInstaller==6.22.3 PySide6-Essentials==6.12.1 Pillow==13.0.0
app="$work/AppDir"
"$python" -B -m PyInstaller --onedir --name paintcraft --paths src \
    --add-data "$PWD/src/paintcraft/icon.svg:paintcraft" --specpath "$work" \
    --workpath "$work/build" --distpath "$app/usr/lib" packaging/launcher.py
mkdir -p "$app/usr/bin"
ln -s ../lib/paintcraft/paintcraft "$app/usr/bin/paintcraft"
install -Dm644 packaging/linux/paintcraft.desktop "$app/usr/share/applications/paintcraft.desktop"
icon=usr/share/icons/hicolor/256x256/apps/paintcraft.png
install -d "$(dirname "$app/$icon")"
"$python" -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS).save(sys.argv[2], format="PNG", optimize=True)' docs/logo.png "$app/$icon"

install -Dm644 packaging/linux/control "$app/DEBIAN/control"
deb=paintcraft_0.1.0_amd64.deb
dpkg-deb --root-owner-group -Zgzip --build "$app" "$work/$deb"
rm -r "$app/DEBIAN"

ln -s usr/bin/paintcraft "$app/AppRun"
ln -s usr/share/applications/paintcraft.desktop "$app/paintcraft.desktop"
ln -s "$icon" "$app/paintcraft.png"
ln -s paintcraft.png "$app/.DirIcon"
image=PaintCraft-0.1.0-x86_64.AppImage
mksquashfs "$app" "$work/payload" -noappend -all-root -no-progress
cat "$runtime" "$work/payload" > "$work/$image"
chmod 755 "$work/$image"
packaging/linux/verify.sh "$work"
mv "$work/$deb" "$work/$image" dist/linux/
