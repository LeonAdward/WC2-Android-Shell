set -eu
pkg=$(awk -F"'" '/^package:/{print $2}' /tmp/info)
act=$(awk -F"'" '/^launchable-activity:/{print $2;exit}' /tmp/info)
mode=$1
adb logcat -c
adb shell settings put global heads_up_notifications_enabled 0
adb shell settings put secure immersive_mode_confirmations confirmed
adb shell settings put system screen_off_timeout 1800000
adb shell am start -n "$pkg/$act"
adb logcat -v time -s chromium AndroidRuntime ActivityManager WebViewFactory >frames/$mode-log.txt &
log=$!
trap 'kill $log || true' EXIT
snap(){
  sleep "$2"
  timeout 60 adb exec-out screencap -p >"frames/$mode-$1.png" || echo "missed $1"
  test -s "frames/$mode-$1.png"
  adb shell pidof "$pkg" || exit 1
  echo "$1 $(date +%s.%N) $(stat -c %s frames/$mode-$1.png)" >> "frames/$mode-times.txt"
}
tap(){ timeout 45 adb shell input tap "$(($1*864/1280))" "$(($2*396/586))" || echo "tap timeout"; }
sleep 13
tap 930 287
snap home 3
tap 670 205
snap class 10
tap 60 73
snap warrior 12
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
timeout 60 adb shell input swipe 789 314 789 314 20000 || :
snap hit 3
tap 751 522
snap end 12
tap 390 325
snap switching 3
snap world 65
adb shell input swipe 80 320 160 320 1850 || :
snap moved 9
python -m pip install pillow -q
python -c "import glob, PIL.Image as I; [I.open(f).convert('RGB').save(f[:-3]+'jpg',quality=85) for f in glob.glob('frames/*.png')]"
mv frames/*.png /tmp/
if grep -E 'CONSOLE.*(is not defined|Uncaught)' frames/$mode-log.txt; then exit 1; fi
python - "$mode" <<'PY'
from PIL import Image,ImageStat,ImageChops
import sys
def shot(name):
    im=Image.open('frames/'+sys.argv[1]+'-'+name+'.jpg').convert('RGB')
    assert im.size==(864,396)
    return im
assert sum(1 for r,g,b in shot('ready').crop((0,0,200,25)).getdata() if r>120 and r>1.5*g and r>1.5*b)>400,'no combat HUD'
world,moved=[shot(k).crop((200,100,680,355)) for k in ('world','moved')]
for im in (world,moved):
    r,g,b=ImageStat.Stat(im).mean
    assert r>105 and r>g>b and g>85,'world screen missing'
assert sum(ImageStat.Stat(ImageChops.difference(world,moved)).mean)>12,'world did not change'
PY
