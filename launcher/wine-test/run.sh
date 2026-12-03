#!/bin/sh
# Test "Click here to start.exe" and "Click here to start (new screen).exe" under Wine
# with a stand-in pythonw (see build.md).
# Needs wine, xvfb-run, ImageMagick's import and `pip install ziglang`. Run from the
# app folder:  sh launcher/wine-test/run.sh  (PYTHON=... picks the Python that has
# ziglang). Screenshots of the two message boxes go to /tmp/hexmap-wine-test/.
set -e
APP=$(pwd)
T=/tmp/hexmap-wine-test
rm -rf "$T"; mkdir -p "$T/app" "$T/bin" "$T/reg"
"${PYTHON:-python3}" -m ziglang cc -target x86_64-windows-gnu -municode launcher/wine-test/standin.c \
    -o "$T/bin/pythonw.exe"
cp "$T/bin/pythonw.exe" "$T/reg/pythonw.exe"
cp "$APP/Click here to start.exe" "$APP/Click here to start (new screen).exe" "$T/app/"
echo "print('stand-in main')" > "$T/app/main.py"
mkdir -p "/run/user/$(id -u)" 2>/dev/null || true   # Wine needs its runtime folder
export XDG_RUNTIME_DIR="/run/user/$(id -u)" WINEPREFIX="$T/prefix" WINEDEBUG=-all
export STANDIN_LOG='Z:\tmp\hexmap-wine-test\standin.log'
cat > "$T/steps.sh" <<'STEPS'
cd "$T/app"
wine wineboot -i >/dev/null 2>&1
echo "1. pythonw on PATH; a dropped map is passed along:"
WINEPATH='Z:\tmp\hexmap-wine-test\bin' STANDIN_MODE=ok \
    wine "Click here to start.exe" 'Z:\maps\my map.hexmap'; cat "$T/standin.log"
rm -f "$T/standin.log"
echo "2. found in the registry (PEP 514):"
wine reg add 'HKCU\Software\Python\PythonCore\3.12\InstallPath' /v WindowedExecutablePath \
    /t REG_SZ /d 'Z:\tmp\hexmap-wine-test\reg\pythonw.exe' /f >/dev/null
WINEPATH='' STANDIN_MODE=ok wine "Click here to start.exe"; cat "$T/standin.log"
for MODE in fail old; do
    echo "3. $MODE: a message box (screenshot $T/$MODE.png)"
    WINEPATH='Z:\tmp\hexmap-wine-test\bin' STANDIN_MODE=$MODE wine "Click here to start.exe" &
    sleep 12; import -window root -crop 900x500+0+0 "$T/$MODE.png"; wineserver -k; wait || true
done
rm -f "$T/standin.log"
echo "4. the new screen's launcher: --new-screen, then the dropped map:"
WINEPATH='Z:\tmp\hexmap-wine-test\bin' STANDIN_MODE=ok \
    wine "Click here to start (new screen).exe" 'Z:\maps\my map.hexmap'; cat "$T/standin.log"
echo "5. its log, after an error (screenshot $T/new-screen-fail.png):"
WINEPATH='Z:\tmp\hexmap-wine-test\bin' STANDIN_MODE=fail wine "Click here to start (new screen).exe" &
sleep 12; import -window root -crop 900x500+0+0 "$T/new-screen-fail.png"; wineserver -k; wait || true
find "$WINEPREFIX/drive_c/users" -name 'Hexplore*.log' | sed 's|.*/||' | sort
STEPS
T="$T" xvfb-run -a -s "-screen 0 1280x800x24" sh "$T/steps.sh"
