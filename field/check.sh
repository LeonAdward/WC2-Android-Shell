set -e
mkdir frames
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
export ANDROID_AVD_HOME="$HOME/.android/avd"
mkdir -p "$ANDROID_AVD_HOME"
sudo chmod 666 /dev/kvm
sdkmanager "emulator" "system-images;android-34;google_apis;x86_64" >/tmp/sdk.log
echo no | avdmanager create avd -n game -k "system-images;android-34;google_apis;x86_64"
echo 'disk.dataPartition.size=12G' >> ~/.android/avd/game.avd/config.ini
"$ANDROID_HOME/emulator/emulator" -avd game -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -feature -Vulkan -memory 5120 -cores 4 -skin 586x1280 -partition-size 12288 -camera-back none -camera-front none >/tmp/emu.log 2>&1 &
trap 'tail -16 /tmp/emu.log' ERR
timeout 240 bash -c 'until adb shell getprop sys.boot_completed 2>/dev/null|grep -q 1;do sleep 3;done'
adb shell getprop ro.product.cpu.abilist
adb root
adb wait-for-device
adb shell "setprop persist.sys.locale zh-CN; stop; start" || true
sleep 28
adb wait-for-device
adb shell getprop persist.sys.locale
adb shell wm size 586x1280
adb shell wm density 160
adb shell input keyevent 82
adb shell settings put system screen_off_timeout 1800000
adb shell settings put global heads_up_notifications_enabled 0
adb shell cmd overlay enable-exclusive --category com.android.internal.display.cutout.emulation.tall
sleep 9
adb shell dumpsys display |grep -i cutout |head -5 >frames/cutout.txt || true
adb install --streaming -r -g field.apk
"$ANDROID_HOME/build-tools/35.0.0/aapt" dump permissions field.apk | tee permissions.txt
! grep -q android.permission.INTERNET permissions.txt || exit 1
adb logcat -c
adb logcat -v brief -s AndroidRuntime Unity DEBUG ActivityManager linker libc libndk_translation UnityMain Zygote >frames/game.log &
adb shell am start -n com.ashthrone.offline/com.unity3d.player.UnityPlayerActivity
snap(){ sleep "$2"; timeout 45 adb exec-out screencap -p >"frames/$1.png"; adb shell pidof com.ashthrone.offline; }
if ! snap startup 32; then
  adb shell dumpsys activity exit-info com.ashthrone.offline >frames/exit.txt
  adb logcat -d | grep -iE 'il2cpp|ashthrone|linker|UnsatisfiedLink|libunity|ndk_translation|5322|fatal' | tail -120 >frames/load.txt
  adb shell am start -n com.ashthrone.offline/com.unity3d.player.UnityPlayerActivity
  snap retry 32
fi
snap home 62
adb shell input tap 660 275
snap options 4
adb shell input tap 1096 43
snap closed 3
adb shell input tap 670 207
snap class 14
adb shell input tap 109 85
snap first 6
adb shell input tap 720 95
snap shield 4
adb shell input tap 640 548
snap next 14
adb shell input swipe 264 105 132 105 620
sleep 2
adb shell input tap 220 337
snap tutorial 3
adb shell input tap 640 548
snap aim 7
adb shell input tap 500 390
if [ "$1" = Orc ]; then
  sleep 8
  for k in {1..22}; do
    adb shell input swipe 130 523 130 523 420
    snap "position$k" 2
  done
fi
snap game 20
adb shell dumpsys meminfo com.ashthrone.offline >frames/mem.txt
for area in anchor cart second supplies fence trail ; do
  adb shell input tap 1246 29
  sleep 2
  adb shell input swipe 130 523 130 523 520
  snap "$area" 5
done
grep -iE 'under the player|exception|failure|failed|error|crash|corrupt|unable to read|could not load' frames/game.log |tail -24 || true
head -18 frames/mem.txt
python -c "import glob, PIL.Image as I; [I.open(f).convert('RGB').save(f[:-3]+'jpg',quality=86) for f in glob.glob('frames/*.png')]"
