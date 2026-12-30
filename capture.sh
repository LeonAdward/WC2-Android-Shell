set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
for mode in play settings multi; do
 sleep 70
 adb shell screenrecord --bit-rate 3000000 --time-limit 24 /sdcard/$mode.mp4 &
 pid=$!
 case "$mode" in
 play) y=208;;
 settings) y=275;;
 multi) y=343;;
 esac
 sleep 3
 adb shell input tap 640 "$y"
 sleep 9
 adb exec-out screencap -p >frames/$mode.png
 sleep 8
 adb exec-out screencap -p >frames/$mode-end.png
 wait "$pid" || :
 adb pull /sdcard/$mode.mp4 frames/
 if [ "$mode" != multi ]; then
  adb shell am force-stop "$pkg"
  adb shell am start -n "$pkg/$act"
 fi
done
