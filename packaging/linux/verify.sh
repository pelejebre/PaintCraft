#!/usr/bin/env bash
set -euo pipefail
artifacts=$(realpath "${1:-$(dirname "$0")/../../dist/linux}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
clean=(env -i "HOME=$tmp" PATH=/usr/bin:/bin LANG=C.UTF-8 QT_QPA_PLATFORM=offscreen)
dpkg-deb -x "$artifacts/paintcraft_0.1.0_amd64.deb" deb
"${clean[@]}" "$artifacts/PaintCraft-0.1.0-x86_64.AppImage" --appimage-extract >/dev/null
for launcher in deb/usr/bin/paintcraft squashfs-root/AppRun; do
    echo "Checking $launcher"
    "${clean[@]}" "./$launcher" --version | grep -Fx 'PaintCraft 0.1.0'
    # A healthy GUI stays in its event loop until timeout terminates it.
    status=0
    "${clean[@]}" timeout -k 2 4 "./$launcher" || status=$?
    [[ $status == 124 ]] || { echo "Unexpected GUI status: $status" >&2; exit 1; }
done
