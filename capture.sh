set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 79
snap(){ sleep 6; adb exec-out screencap -p >"frames/$1.png"; }
adb shell input tap 640 275
snap base
adb shell input tap 833 482
snap gamepad
adb shell am force-stop "$pkg"
adb shell am start -n "$pkg/$act"
sleep 76
adb shell input tap 640 275
sleep 7
for i in 1 2; do adb shell input swipe 612 481 612 188 1500; sleep 4; done
snap bottom
adb shell input tap 552 471
snap fps
adb shell input tap 824 225
snap cloud
