# IDBOSS 插件合集（公开区）

大众 ID. 系列车机（ICAS3，2978 / 2995 / 3001 固件）的插件整理与自研插件代码。

> **刷机有风险，出问题自负。** 改的是原厂车机，装坏了可能变砖、可能被拒保。详见 [DISCLAIMER.md](DISCLAIMER.md)。
> 本仓库仅供个人学习交流，禁止商业用途。

---

## 状态怎么标

每个插件目录里的说明第一段就是这个，三种：

| 标记 | 含义 |
|---|---|
| ✅ **已实车验证通过** | 在我们自己的车上真跑通了，有验收记录 |
| ⚠️ **已装上车，功能未逐项验证** | 装进车机了、界面能看到，但功能没一项一项验 |
| ❌ **未实车验证** | 只有设计思路和代码，没在车上跑过 |

**别看错：❌ 那些不是成品，是草稿。**

---

## 插件总表

| 插件 | 我们的状态 | 来源 | 干什么 |
|---|---|---|---|
| [blackbox](plugins/blackbox/README.md) | ❌ 未验证 | 自研 | 每 5 分钟把车机状态写日志，查"过一夜入口没了" |
| [recon](plugins/recon/README.md) | ❌ 未验证 | 自研 | 一次抓全车机环境（固件/进程/端口/屏幕） |
| [hud-frame](plugins/hud-frame/README.md) | ❌ 未验证 | 自研 | HUD 帧读写最小测试 |
| [hud3](plugins/hud3/README.md) | ❌ 未验证 | 自研 | HUD 三件套：歌词 / 红绿灯 / 盲区窗 |
| [hud360](plugins/hud360/README.md) | ❌ 未验证 | 自研 | 只读探测 360 的车速门限卡在哪一层 |
| [hud-lyric](plugins/hud-lyric/README.md) | ❌ 未验证 | 自研 | 手机取歌词 → HUD 两行显示（手机端 AutoJs） |
| [hud-lyric-bt](plugins/hud-lyric-bt/README.md) | ❌ 未验证 | 自研 | 蓝牙放歌来源的歌词上 HUD |
| [hud-lyric-cp](plugins/hud-lyric-cp/README.md) | ❌ 未验证 | 自研 | CarPlay 来源的歌词上 HUD |
| [hud-lyric-cl](plugins/hud-lyric-cl/README.md) | ❌ 未验证 | 自研 | CarLife 来源的歌词上 HUD |
| [carlife-res](plugins/carlife-res/README.md) | ❌ 未验证 | 自研 | 探测/修改 CarLife 投屏分辨率（带回滚） |
| [bench-console](plugins/bench-console/README.md) | ❌ 未装 | 第三方 Kingman | 应用网格里加终端入口 |
| [auto-day-night](plugins/auto-day-night/README.md) | ⚠️ 已装上车 | 第三方 官方 | 跟随日夜信号切主题 |
| [smartlight-agl](plugins/smartlight-agl/README.md) | ⚠️ 已装上车 | 第三方 官方 | 导航转弯 ID.Light 灯带联动 |
| [carplay-fullscreen](plugins/carplay-fullscreen/README.md) | ⚠️ 已装上车 | 我们基于元宝逻辑改 | CarPlay 连接后隐藏侧栏铺满屏 |
| [carlife-fullscreen](plugins/carlife-fullscreen/README.md) | ❌ 未验证 | 第三方 元宝 | CarLife 投屏铺满屏 |
| [carlife-fullscreen-opt](plugins/carlife-fullscreen-opt/README.md) | ❌ 未验证 | 自研优化 | 全屏方案的改进版 |
| [carlife-autoconnect](plugins/carlife-autoconnect/README.md) | ❌ 未验证 | 第三方 jackyyc | 手机发起无线 CarLife 后自动连 |
| [steering-key-enhance](plugins/steering-key-enhance/README.md) | ❌ 未验证 | 第三方 svw-skoda | 方向盘语音键接听挂断、OK 键控 CarLife |
| [ok-trip-reset](plugins/ok-trip-reset/README.md) | ❌ 未验证 | 第三方 jackyyc | 长按 OK 清零"自启动起"里程 |
| [favw-tencent-mycar-fix](plugins/favw-tencent-mycar-fix/README.md) | ❌ 未验证 | 第三方 AlieZ777 | 修微信发地点后车机不弹窗 |
| [gaode-location-fix](plugins/gaode-location-fix/README.md) | ❌ 未验证 | 自研 | 高德定位漂移修正（思路版） |

第三方插件的安装包**不在本仓库**，去原作者 [AGL-Apps-Public Releases](https://github.com/vw-id-headunit-lab/AGL-Apps-Public/releases) 下载。这里只有说明与索引。

---

## 唯一在车上真跑通的流程

**[实跑记录：U 盘 + 键盘 + 转接头 + 笔记本 → SSH 通](docs/实跑记录-U盘键盘笔记本SSH.md)**

ID.4 CROZZ / 3001 固件，实际走了一遍：`Ctrl+Alt+F1` 进 root 控制台 → `sh /tmp/swdlusb/install` → `addkey.sh` → 重启 → 笔记本连车机热点 → SSH 登入 → `idboss list`。文档里每步带验收点，末尾 10 条坑都是真踩的。

> 插件框架本体（`install`、`idboss.sh`、商店、文件管理等）不在这个公开区，只在私有开发仓。这里给的是流程，不是安装包。

---

## 效果图说明

HUD 相关的预览图（`plugins/hud3/hud3_preview.png`、`plugins/hud-lyric/preview-*.png`）都是**在电脑上按 1120×780 渲染的布局示意图，不是实车拍摄**。上车后的亮度、对比、透视完全不同，只能用来判断布局，不能当效果承诺。
