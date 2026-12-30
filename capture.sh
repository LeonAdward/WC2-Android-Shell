set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 79
snap(){ sleep 6; adb exec-out screencap -p >"frames/$1.png"; }
record(){ adb shell screenrecord --bit-rate 1200000 --time-limit "$2" "/sdcard/$1.mp4" & pid=$!; }
finish(){ wait "$pid" || :; adb pull "/sdcard/$1.mp4" frames/; }
record start65 120
snap home
adb shell input tap 640 207
snap class
adb shell input tap 60 70
snap warrior
adb shell input tap 640 548
snap create
adb shell input tap 640 548
snap aim
adb shell input tap 495 395
sleep 38
snap entering
finish start65
record story65 145
snap entry
move(){ adb shell input swipe 175 448 "$1" "$2" 3400; sleep 2; }
attack(){ adb shell input swipe 1134 453 1134 453 5200; sleep 2; }
move 185 250
attack
snap first
move 175 250
attack
snap second
move 70 310
attack
move 60 280
attack
snap guard
move 180 235
attack
move 150 265
attack
snap exit
finish story65
adb logcat -d -s Unity:E AndroidRuntime:E |tail -80 > frames/errors.txt
