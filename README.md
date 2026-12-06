# WC2-Android-Shell

仅包含 WC2 Android WebView 壳，不包含游戏资源。
JDK 17 / Gradle 8.9 / AGP 8.7.3 / Android SDK 35 / Android 11+。
仅编译：`gradle :app:assembleDebug -PshellOnly=true`
输出：`app/build/outputs/apk/debug/app-debug.apk`。
完整游戏模式可在本地将 APK 放到根目录 game-assets.apk，或放置 app/src/main/assets/index.html 及资源；不要提交游戏资源。
保留 localhost:8080、原包名以及桥接接口 WC2Android.getMemorySnapshot / getBridgeVersion / exportDiagnostics / exitGame。GPU 物理占用及 WebView 渲染进程内存未知时返回 null。
