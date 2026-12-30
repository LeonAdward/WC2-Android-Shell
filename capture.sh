set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 79
snap(){ sleep 6; adb exec-out screencap -p >"frames/$1.png"; }
adb shell screenrecord --bit-rate 1500000 --time-limit 48 /sdcard/menu62.mp4 &
pid=$!
sleep 3
adb shell input swipe 640 276 640 276 1250
snap settings
adb shell input swipe 1095 225 1095 467 2400
snap thumb
adb shell input tap 1070 43
sleep 5
adb shell input swipe 640 207 640 207 1150
snap play
adb shell input tap 640 548
sleep 6
adb shell input tap 640 548
sleep 6
adb shell input tap 495 404
wait "$pid" || :
adb pull /sdcard/menu62.mp4 frames/
sleep 35
adb shell screenrecord --bit-rate 1800000 --time-limit 95 /sdcard/fight62.mp4 &
pid=$!
snap stage
walk(){ adb shell input swipe 175 448 "$1" "$2" 2750; sleep 2; }
hit(){ adb shell input swipe 1134 453 1134 453 3900; sleep 2; }
walk 190 285
hit
snap swing
walk 180 280
hit
snap advance
walk 70 310
hit
snap fight
walk 200 300
hit
snap end
wait "$pid" || :
adb pull /sdcard/fight62.mp4 frames/
