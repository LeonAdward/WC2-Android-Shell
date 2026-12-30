set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 83
adb shell screenrecord --bit-rate 4000000 --time-limit 52 /sdcard/boot.mp4 &
pid=$!
snap(){ sleep 5; adb exec-out screencap -p >frames/$1.png; }
tap(){ adb shell input tap "$1" "$2"; snap "$3"; }
snap home
tap 1184 24 languages
adb shell input keyevent 4
snap back
tap 673 275 settings
adb shell input keyevent 4
snap back2
tap 673 207 characters
snap wait
wait "$pid" || :
adb pull /sdcard/boot.mp4 frames/
