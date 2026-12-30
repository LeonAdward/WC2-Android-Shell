set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
snap(){ sleep "$2"; adb exec-out screencap -p >"frames/$1.png"; }
for mode in auto manual; do
 adb shell pm clear "$pkg"
 adb shell am start -n "$pkg/$act"
 snap "$mode-home" 17
 adb shell screenrecord --bit-rate 1200000 --time-limit 140 /sdcard/open.mp4 &
 pid=$!
 adb shell input tap 670 205
 snap "$mode-class" 4
 adb shell input tap 60 73
 snap "$mode-warrior" 3
 adb shell input tap 640 546
 snap "$mode-create" 10
 adb shell input tap 640 546
 snap "$mode-aim" 4
 if [ "$mode" = auto ]; then adb shell input tap 510 389; else adb shell input tap 772 389; fi
 snap "$mode-start" 6
 snap "$mode-play" 38
 adb shell input tap 970 466
 snap "$mode-move" 7
 adb shell input swipe 1150 458 1150 458 9200
 snap "$mode-hit" 5
 adb shell input swipe 122 438 144 292 2800
 snap "$mode-end" 4
 wait "$pid" || :
 adb pull /sdcard/open.mp4 "frames/$mode.mp4"
 adb logcat -d |grep -Ei 'CONSOLE|chromium|AndroidRuntime|WebGL|uncaught' |tail -150 >"frames/$mode-log.txt"
done
