set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 79
snap(){ sleep 6; adb exec-out screencap -p >"frames/$1.png"; }
adb shell input tap 640 275
snap base
for i in 1 2 3 4 5 6; do
 adb shell input swipe 612 481 612 188 1550
 snap scroll$i
done
for i in 1 2 3 4; do adb shell input swipe 612 120 612 510 250; sleep 2; done
snap top
adb shell input tap 833 482
snap gamepad
