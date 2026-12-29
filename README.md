# hw-ai-hyw

基于 AI 与 **Blender 5.2** 的 **江西省赣州市厚德外国语学校（兴国路校区，兴国路 8 号）** 1:1 写实校园三维建模协作仓库。

> 校区说明：本项目目标为**本部（兴国路校区）**（紧邻赣州市体育中心、兴国路公交枢纽）。已结合 **学校官方抖音账号（`gzhdwgy`）10 条兴国路校区实景视频**、官网高清实拍图与 OpenStreetMap `Way 973982278` 矢量数据进行交叉核验，严格剔除了香江路校区 / 经开区校区素材。

## 校园分区与建模进度

| 分区 | 对应集合 | 主要脚本 | 状态 |
| :--- | :--- | :--- | :--- |
| 场地、道路与 OSM 校界 | `01_Site_Terrain_Roads_XingguoRd` | `build_houde_real_1to1.py` | ✅ 基础完成 |
| 兴国路 8 号南门精细立面、门卫室、蓝色闸机、周界围墙与城市背景 | `01B_PhotoMatched_XingguoFrontage_Perimeter_Context` | `upgrade_perimeter_xingguo_frontage_and_context.py` | ✅ 已精修（含赣州市体育中心 48 段平滑波浪银灰顶棚） |
| 400m 标准跑道、足球场、绕场通高围网与体育节横幅、东网球场与高杆灯 | `02_Sports_Track_Soccer_Courts` / `02B_PhotoMatched_Stadium_Rostrum_And_Courts` | `upgrade_stadium_track_rostrum_and_east_courts.py` | ✅ 已按抖音实景修正（移除虚构 5 层看台，补齐围网与蓝柱篮球架） |
| 南门、孔子像广场与求索楼（5F）南立面 | `03_PhotoMatched_SouthGate_Confucius_Qiusuo` / `03B_PhotoMatched_Confucius_Qiusuo_Details` | `upgrade_real_1to1_from_photos.py` / `upgrade_confucius_qiusuo_shangde_from_photos.py` | ✅ 已完成 |
| 求索楼北/西/东立面与中央 **`求/索/楼`** 竖牌 | `03C_PhotoMatched_Qiusuo_NorthWest_And_Courtyard` | `upgrade_west_central_academic_wings_and_cloister.py` | ✅ 已精修 |
| 西区与中轴教学楼群、110m 长廊、体育馆、连廊与尚德楼 | `04_West_Central_Academic_Buildings` / `04B_...` / `04C_...` | `widen_west_courtyards_and_passages.py` / `upgrade_west_central_academic_wings_and_cloister.py` | ✅ 已精修（含翼楼横幅标语、`行知/至善` 红字、乒乓球台与红叶石楠，清理 28 处穿模树与 16 个浮空窗） |
| 东一 / 东二 / 东三号楼、中庭与空中连廊 | `05A_...` – `05E_...` | `adjust_east_courtyard_and_gate.py` / `upgrade_east3_interior_and_campus_details.py` / `add_east23_corridor_and_view_match.py` / `upgrade_west_central_academic_wings_and_cloister.py` | ✅ 已精修（修复东一着色黑块、补齐文化墙与彩玻立柱） |

## 仓库内容说明

- `houde_real_1to1/houde_real_1to1.blend`：最新 1:1 写实主模型（Blender 5.2 压缩保存，约 **4.43 MB**，全部 **18 张**新增中文标识、横幅与高层立面贴图已内嵌打包，可直接打开浏览或渲染）。
- 本次新增模块化升级脚本（支持相对路径、`HOUDE_BLEND_PATH` 环境变量覆盖、严格幂等重置各自集合）：
  1. `houde_real_1to1/upgrade_stadium_track_rostrum_and_east_courts.py` — 依据抖音 `gzhdwgy` 实景移除虚构大型阶梯看台，改为绕场通高深绿包塑围网 + 西侧 `体育节` 红色横幅 + 轻巧东侧主席台与三旗杆；修复 8 道凸面跑道与分道线、足球场完整 FIFA 标线与立体球门、南 D 区抬高跳远沙坑、东侧双网球场、蓝色钢柱篮球架、`BLENDED` 真透明网片与 6 座高杆灯。
  2. `houde_real_1to1/upgrade_west_central_academic_wings_and_cloister.py` — 恢复求索楼中央山花下竖排 **`求 / 索 / 楼`** 红底金字铭牌与浅暖米白外墙/炭灰门厅；补全求索楼北/西/东立面、西/中轴端墙与圆角楼梯间窗户、焊接平滑蓝拱顶体育馆弧面；新增 SW/SE 翼楼高清横幅标语（`和风细雨显淑女气质 温良谦让展绅士风度` / `为每个孩子一生的幸福奠定优良基础`）与立体 **`行 / 知 / 至 / 善`** 红字、老庭院蓝橙乒乓球台与红叶石楠；补强东一文化墙/彩玻连廊/`校园之窗` 与东三屋顶封口；自动移除 16 个遗留浮空窗与 28 个穿模树岛。
  3. `houde_real_1to1/upgrade_perimeter_xingguo_frontage_and_context.py` — 原位贴合既有 `Houde_HP_SouthGate`：右侧主柱 **`赣州厚德外国语学校`**（中右英左）+ 顶部绿金徽标、双侧红底金字对联、门卫室带框窗与 **`兴国路 8`** 门牌、左侧蓝色人行闸机与黄黑条纹护栏、半开不锈钢电动伸缩门、矩形青灰石板广场与鹅卵石镶边、红旗灯杆、前后停车场校车/轿车、13 顶点 OSM 校界围墙、兴国路公交枢纽、周边 OSM 实测高度高层建筑群与**赣州市体育中心 48 段平滑放样波浪形银灰顶棚**。
- 验证渲染图（`1600×900` EEVEE）：
  - 原有：`real_01_...png` – `real_14_...png`
  - 新增：`real_15_full_campus_aerial_drone_match.png`、`real_16_stadium_rostrum_track_sports_meet.png`、`real_17_east_tennis_and_sports_fencing.png`、`real_18_qiusuo_north_courtyard_and_twin_wings.png`、`real_19_west_courtyards_gym_and_sw_se_wings.png`、`real_20_xingguo_road_south_frontage_panorama.png`、`real_21_douyin_angle_match.png`。

## 本地复现与运行

```powershell
# 依次运行本次新增的 3 个幂等升级脚本（默认操作脚本同目录下的 houde_real_1to1.blend）
blender -b --python houde_real_1to1/upgrade_stadium_track_rostrum_and_east_courts.py
blender -b --python houde_real_1to1/upgrade_west_central_academic_wings_and_cloister.py
blender -b --python houde_real_1to1/upgrade_perimeter_xingguo_frontage_and_context.py
```

如需指定自定义 `.blend` 路径，可设置环境变量 `HOUDE_BLEND_PATH`。脚本包含材质回退机制；直接打开仓库中的 `houde_real_1to1.blend` 即可获得已打包全部贴图的完整效果。

## 协作建议

1. 后续补充**兴国路校区**实拍/抖音素材时，请核对南门 `兴国路 8` 与西侧赣州市体育中心方位，避免混入香江路校区。
2. 新建区域请采用独立集合命名与幂等脚本，保存时请启用 `compress=True` 以保持仓库轻量。
3. 提交 PR 前请附带 `1600×900` EEVEE 验证图与简要改动说明。
