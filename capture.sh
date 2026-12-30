set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
mode=$1
adb logcat -c
adb shell settings put secure immersive_mode_confirmations confirmed
adb shell settings put system screen_off_timeout 1800000
adb shell am start -n "$pkg/$act"
adb logcat -v time -s chromium AndroidRuntime ActivityManager WebViewFactory >frames/$mode-log.txt &
log=$!
trap 'kill $log || true' EXIT
snap(){
  sleep "$2"
  timeout 12 adb exec-out screencap -p >"frames/$mode-$1.png" || echo "missed $1"
  echo "$1 $(date +%s.%N) $(stat -c %s frames/$mode-$1.png)" >> "frames/$mode-times.txt"
}
tap(){ timeout 8 adb shell input tap "$(($1*864/1280))" "$(($2*396/586))" || echo "tap timeout"; }
sleep 13
tap 930 287
snap home 3
tap 670 205
snap class 5
tap 60 73
snap warrior 3
tap 640 546
snap create 9
tap 640 546
snap aim 3
if [ "$mode" = auto ];then tap 510 389;else tap 772 389;fi
snap start 2
snap loading 5
snap play 21
snap ready 12
tap 751 522
snap move 6
timeout 18 adb shell input swipe 789 314 789 314 10500 || :
snap hit 3
tap 751 522
snap end 12
tap 390 325
snap switching 3
snap world 48
adb shell input swipe 80 320 160 320 1850 || :
snap moved 9
if command -v mogrify >/dev/null; then
  mogrify -format jpg -quality 89 frames/*.png
  for f in frames/*.png; do if test -s "${f%.png}.jpg"; then mv "$f" /tmp/; fi; done
fi
if grep -E 'CONSOLE.*(is not defined|Uncaught)' frames/$mode-log.txt; then exit 1; fi
