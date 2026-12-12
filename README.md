# WC2-Android-Shell

仅包含 WC2 Android WebView 壳，不包含游戏资源。
JDK 17 / Gradle 8.9 / AGP 8.7.3 / Android SDK 35 / Android 11+。
仅编译：`gradle :app:assembleDebug -PshellOnly=true`
输出：`app/build/outputs/apk/debug/app-debug.apk`。
完整游戏模式可在本地将 APK 放到根目录 game-assets.apk，或放置 app/src/main/assets/index.html 及资源；不要提交游戏资源。
保留 localhost:8080、原包名以及桥接接口 WC2Android.getMemorySnapshot / getBridgeVersion / exportDiagnostics / exitGame。GPU 物理占用及 WebView 渲染进程内存未知时返回 null。

## 2026-12-12 上传 APK：征服4测试基准
用户上传 APK SHA256：51e781e159a613db7375d96535ebb95d46609327471b31ab2de4d303d7687170。仓库 Release 仍是旧 APK；新的主分支工作流从固定 Release 重建并逐文件验证实际征服4所需核心逻辑、地图和剧本（16项 SHA256）。不使用旧 V4/V5 平衡覆盖，不代表整个 APK、其他剧本或 Android 壳已经逐字节同步。完整 APK 构建请使用用户上传的原始文件。运行 `WC2 uploaded APK 2026-12-12 Conquest 4 - 30 AI seeds`，仅测试层将英国观察者作为AI并按阵营终局或第300回合实际收入判定。

### 后续指定：征服4平衡V5
最新测试以已验证的上传APK核心逻辑为基础，仅将征服4 XML/BIN替换为平衡V5（XML SHA256 `ba94ca2178e38a597d6fc53d1f12c2663c7f925a917b256e06662a979e051ea1`，BIN SHA256 `1eb9a63b94ba3da87efd98dd0c6843f50db4e05673fdd6a9722a236cdae42522`）。完整APK Release尚未替换，测试资源重建不等于完整APK同步。

### 完整 APK 发布工作流
`Publish complete WC2 APK with Conquest 4 V5` 只允许在全部 4413 个非签名文件的整体 SHA256 清单匹配上传母包+V5 时签名并发布到 `wc2-babylon-4`。默认尝试从旧固定 Release 重建；若有任何未同步资源则生成差异检查清单并停止，不会发布不一致的 APK。也支持手动指定包含原始上传 APK 的 Release 标签与文件名。新签名不保证覆盖安装旧版。
