# 地形高程配准

原始高程取自 [GMT 的 IGPP Earth Relief](https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html)，使用 Scripps SRTM15+ v2.7 的像元中心配准版本。文件中的 `10m` 表示 10 角分。GMT 对原始网格使用全宽约 52.4 千米的高斯滤波。此数据适合表现大陆尺度的高原、盆地及山系，不能分辨真实街道或小尺度坡面。

请保留数据来源及论文引用。Tozer, B., D. T. Sandwell, W. H. F. Smith, C. Olson, J. R. Beale, and P. Wessel (2019). [Global bathymetry and topography at 15 arc sec: SRTM15+](https://doi.org/10.1029/2019EA000658). Earth and Space Science, 6, 1847–1864.

[原始数据提供方](https://topex.ucsd.edu/WWW_html/srtm15_plus.html) 与 [V2.7 说明](https://topex.ucsd.edu/pub/srtm15_plus/README_V2.7.txt) 公开提供下载和来源清单。下载的 GMT 文件未标注独立授权条款。说明中的公有领域陈述对应历史版 SRTM30_PLUS V1.0，不能据此断定当前全套数据具有相同许可。仓库不附带原始高程文件。分发时请核对适用的数据来源条款。

## 重新生成

环境为 Python 3、NumPy、SciPy 与系统 netCDF C 库。以下命令在仓库根目录运行。

```sh
curl -fL https://oceania.generic-mapping-tools.org/server/earth/earth_relief/earth_relief_10m_p.grd -o earth_relief_10m_p.grd
python3 patches/geo15/register.py WC2_Babylon_7_GUI.apk earth_relief_10m_p.grd dem15.npy
```

下载文件 SHA-256 为 `bf61348f617ae6c3d6df4f71192362f6eae6861eccabaa0c0334bf3686de8ec9`。输出为 2401 行、4436 列的小端单精度米制高程，包含海底负高程，坐标从地图左上角开始，行列间距均为 8 个地图像素。以 NumPy 2.3.5 和 SciPy 1.17.0 生成的数组内容 SHA-256 为 `d842e356dc29fb4246c731835d310b46df5810babc9dcbeb858c9905f31eee86`，不含 NPY 头部。

## 对齐与验证

地图对不同大陆进行了非均匀缩放。`control.txt` 包含 234 个近似位置约束，逐行依次为原高度网格横坐标、纵坐标、连续经度和纬度。超过 180° 的经度用于保持跨太平洋连续，画面外的控制点用于约束边缘。先用薄板样条拟合，再从粗到细按原地图海陆轮廓平滑修正偏移。这个步骤只读取原地图高度数据。

原版 1601 × 701 栅格以高度大于 0.45 为陆地，配准高程以大于 0 米为陆地。原地图陆地点的 97.19% 在配准后高于海平面，两个陆地掩码交并比为 91.86%。这是对参与拟合的海陆轮廓的检查，不能衡量山峰或城市定位精度。海岸、小岛、极区和低于海平面的陆地会有偏差。地形构建应继续使用游戏原始海陆边界。
