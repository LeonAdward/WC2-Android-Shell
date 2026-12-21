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

## Babylon 7 完整资源构建与攻击动画

完整游戏模式以 WC2 Babylon 7 或其 GUI 版资源为基础。构建时 `importGameAssets` 将 `patches/WC2_CombinedArms.zip` 优先合入生成目录，保留未改动的原资源。母包和手工资源目录保持原样。仅壳模式不会引入补丁。旧版本和其他来源的游戏数据未验证。

整合包包含 Babylon GUI、Grip10 的八款步兵和非步兵动作。手动安装可将 ZIP 中的 assets 目录合并覆盖到解包后的同名目录。重新打包后需要签名。不要在已签名 APK 上直接追加文件。

`patches/units/Code` 保存各模型发射点和动画源码。用以下命令重建覆盖包，第二个参数为 Grip10 版本的原始覆盖补丁。

```sh
python3 patches/build.py WC2_Babylon_7_GUI.apk WC2_Grip10_Overlay.zip patches/WC2_CombinedArms.zip
```

非步兵射击使用现有战斗结算，航母、运输机分别沿用出击和空投。仅在可见的战场模型上播放。测试分支 `qa/fr-infantry-render` 的 `tests/units` 保留 WebGL 回归检查。

## 地形与地块着色

整合包内的 `assets/wc2-world3d/relief.bin` 仅用于原尺寸世界地图的显示。地表图片、地块归属、国界和飞行消耗仍由原游戏资源和规则决定。地形高度采用近似配准的真实高程，经压缩、海岸过渡和驻地平整处理。中远景减弱坡面明暗，在平缓区域减少三角形，保留海岸和相邻地形的公共边。点选、地面单位和建筑按当前三角网取高。

常规重建使用上面的三参数命令，复用仓库整合包中的地形数据。如需重新生成，先按[来源、配准与误差说明](patches/geo15/README.md)生成 `dem15.npy`，然后在仓库根目录运行以下命令。

```sh
python3 patches/bake_relief.py WC2_Babylon_7_GUI.apk dem15.npy relief.bin
python3 patches/build.py WC2_Babylon_7_GUI.apk WC2_Grip10_Overlay.zip patches/WC2_CombinedArms.zip relief.bin
```

测试分支的 `tests/units` 对 Gradle 合并后的 665 块地形检查共享边、各档三角形和采样高度，并用 Babylon.js 在 Chromium 中绘制两块地形的三档视图。测试场景使用简化配色，完整地图和 Android 性能需要另行验证。
