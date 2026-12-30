set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
adb logcat -c
adb shell am start -n "$pkg/$act"
sleep 4
adb shell screenrecord --bit-rate 3000000 --time-limit 60 /sdcard/boot.mp4 &
pid=$!
for n in $(seq 1 13);do
 sleep 5
 adb exec-out screencap -p >frames/$n.png
 adb shell dumpsys window |grep -m1 mCurrentFocus || :
 if ! adb shell pidof "$pkg";then break;fi
done
adb logcat -d |grep -Ei 'unity|FATAL|AndroidRuntime|signal [0-9]|libndk_translation'|tail -35|cut -c1-200
wait "$pid" || :
adb pull /sdcard/boot.mp4 frames/ || :
