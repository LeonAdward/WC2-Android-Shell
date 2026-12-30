set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 79
snap(){ sleep 6; adb exec-out screencap -p >"frames/$1.png"; }
adb shell screenrecord --bit-rate 1800000 --time-limit 125 /sdcard/play61.mp4 &
pid=$!
sleep 3
adb shell input tap 640 208
snap create
adb shell input tap 640 548
snap options
adb shell input tap 235 455
snap female
adb shell input tap 640 548
snap prompt
adb shell input tap 495 404
snap confirm
sleep 16
snap loaded
sleep 15
snap stage
adb shell input swipe 175 450 245 395 2300
snap move
adb shell input tap 1120 455
snap hit
sleep 10
snap end
wait $pid || :
adb pull /sdcard/play61.mp4 frames/
