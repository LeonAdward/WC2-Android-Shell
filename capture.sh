set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 79
snap(){ sleep 6; adb exec-out screencap -p >"frames/$1.png"; }
adb shell screenrecord --bit-rate 1800000 --time-limit 106 /sdcard/play60.mp4 &
pid=$!
sleep 3
adb shell input tap 640 208
snap create
adb shell input tap 65 94
snap warrior
adb shell input tap 160 92
snap mage
adb shell input tap 640 548
snap next
sleep 5
adb shell input tap 640 548
snap next2
sleep 12
snap post
adb shell input tap 640 548
snap start
sleep 10
adb shell input swipe 176 450 245 405 2000
snap move
adb shell input tap 1120 456
snap action
wait $pid || :
adb pull /sdcard/play60.mp4 frames/
