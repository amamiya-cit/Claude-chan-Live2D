<div align="center">

# Claude娘 Live2D Studio & VTube Studio Model (4K 49-Part Flagship)

<img src="./public/model/master_front.png" alt="Claude-chan Live2D Preview" width="380" />

**4K 49 独立部件开源 Live2D 模型 · VTube Studio 真 `.moc3` 开箱即用 · Live2D Cubism `.cmo3` / 51 层 PSD 开源 · WebGL2 实时面捕工作台**

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-orange.svg)](./LICENSE)
[![Live2D Cubism](https://img.shields.io/badge/Live2D%20Cubism-4.2%20%2F%205.3-ff7a3d.svg)](#5-部署到-vtube-studio--prprlive--warudo--animaze开箱即用)
[![VTube Studio](https://img.shields.io/badge/VTube%20Studio-Ready%20(.moc3)-blueviolet.svg)](#路线-a直接导入原生-moc3-到-vtube-studio30-秒开播最推荐)

</div>

基于 **11_Claude娘_Anthropic** 设定图重构的开源 4K Live2D 全家桶：既包含**开箱即用的原生 VTube Studio 模型（`claude_chan.moc3`，Cubism 4.2 黄金兼容版）**与**可二次精修的 Live2D Cubism 工程源文件（`.cmo3` + 51 层 PSD）**，也包含 **49 独立部件 WebGL2 实时交互工作台**（多段摆锤物理、官设 `B01~B08` 八套表情 + 彩蛋 Wink、摄像头/iPhone VTS 面捕、语音口型与 OBS 透明源）。

> 💡 **只想直接在 VTube Studio 里用皮套？** 直接前往本仓库右侧 **[Releases](../../releases)** 下载轻量版 `ClaudeChan_VTubeStudio_v9.5.zip`（约 10 MB），解压后丢进 VTS 的 `Live2DModels` 文件夹即可开播！

---

## 版权与署名声明 (Credits & Attribution)

- **原设作者（Original Character Designer）**：**ZipZipPipe**  
  参考设定图仓库：[ai-chan-sheets / 11_Claude娘_Anthropic](https://github.com/lmy414/ai-chan-sheets/tree/main/%E8%AE%BE%E5%AE%9A%E5%9B%BE/11_Claude%E5%A8%98_Anthropic)
- **二创作者 / Live2D 总策划与绑骨导出（Derivative Creator, Director & Rigging）**：**小雨（Xiaoyu）**  
  本着开源精神免费对外开源（含成品 `.moc3`、`.cmo3` 工程文件、51 层 PSD 与 Web Studio 全量源码），欢迎学习、交流与基于同等开源协议进行二次创作；转载或二次分发请保留原设作者 **ZipZipPipe**、二创作者 **小雨** 以及下方模型与框架署名。
- **上游 Web Studio 框架致谢**：本工作台前端与 WebGL2 渲染管线基于 [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)（AGPL-3.0）深度改造与扩展。

---

## AI 模型协作声明 (AI Model Credits & Disclosure)

本着公开透明的开源精神，特此完整声明这份 Live2D 作品从立绘重绘、分层拆解、架构调优到多轮审查与打包过程中所经手参与的所有 AI 模型：

| 模型 | 参与阶段与具体贡献 |
| :--- | :--- |
| **Claude Opus 5.5** (`claude-opus-5-5`) | 早期整体架构设计、角色神态美学定位、呼吸与镜头动态节奏设计参与 |
| **GPT Image 2.5** (`gpt-image-2.5`) | 全套分层立绘素材（身体服饰部件、4K 超清面部拆分、原生透明 RGBA 长发/刘海与 `B05`/`B08` 闭合嘴型 Delta）生成与对齐重绘 |
| **Claude Fable 5.2** (`claude-fable-5-2`) | 两轮多模态交叉审查：400% 视觉缺陷定位、眼球视界边界分析、表情美学校准与 V9.4/V9.5 共识修订 |
| **GPT 6.3 Astra** (`gpt-6.3-astra`) | 两轮多模态交叉审查：几何比例核验、WebGL2 眼球椭圆钳位与 5 态口型状态机公式设计、官设 `B01~B08` 参数映射 |
| **Gemini**（Google DeepMind / Antigravity） | 全程工程落地、49-Part 4K Rig 装配管线重构、WebGL2 着色器与表情物理引擎实现、Cubism 5.3 AI 专用 51 层 PSD 导出、VTS 配置文件装配、400% 离线/实机质检与开源打包 |

---

## 核心特性 (Features)

- **4K 49 独立部件分层 Rig**：含 4× 超分头部 ROI、原生透明 RGBA 赤橙大波浪长发与顺滑刘海、真 3D 披肩前后分层（双袖无缝探出）、独立腰带飘带与胸针流苏、7 层虹膜/高光/睫毛与下睑水光雾泽。
- **完整官设 `B01~B08` 表情 + Wink 九宫格**：
  - `B02 平静` / `B01 自然微笑` / `B03 惊讶` / `B04 害羞`（4K 斜线红晕纹理 + 三区高斯红晕着色器）
  - `B05 鼓腮`（独立抿紧闭合唇 + 局部下颊鼓腮形变） / `B06 闭眼轻笑` / `B07 认真`（局部眉头 S 型弯折） / `B08 委屈`（八字柔眉 + 下睑水光 + 下弯闭唇） / `俏皮眨眼 Wink`
- **Live2D 级 WebGL2 引擎**：
  - 5 态口型状态机（闭唇 / 鼓腮闭唇 / 委屈闭唇 / 说话开口 / 惊讶圆唇 O），支持 AIUEO 快捷口型与语音朗读同步
  - 眼球椭圆硬钳位（防穿帮越界）+ 果冻高光视差 + 互补零重影眨眼
  - 多段耦合摆锤物理（前刘海、侧发二段、后发二段、呆毛、头饰、裙摆与飘带）
- **多种驱动模式**：光标跟随（眼先头后双临界阻尼弹簧）、自动演示、浏览器摄像头 MediaPipe 面捕、iPhone VTube Studio UDP 桥接、OBS 透明背景源（`?obs=1`）。

---

## 快速启动 (Quick Start)

### 方式一：本地开发运行（推荐，含完整源码与热更新）

需要 Node.js 18+：

```bash
npm install
npm run dev
```

启动后访问终端输出的地址（默认 `http://localhost:5173/`）。

### 方式二：构建生产静态包 / 直接预览 `dist/`

```bash
npm run build
npm run preview
```

> 也可以直接把压缩包内已预构建好的 `dist/` 目录上传到 **Cloudflare Pages / GitHub Pages / Vercel / Nginx**，零本地环境开箱即用。

---

## 部署到直播软件教程（TikTok LIVE Studio / OBS / 抖音直播伴侣 / B站直播姬）

本项目内置**纯透明通道输出模式（`?obs=1`）**、**绿幕抠像模式**与 **URL 构图参数**，无需繁琐插件即可直接作为实时 2D 虚拟皮套接入主流直播软件。

### URL 快捷参数说明（可自由组合）

| 参数 | 可选值 / 范围 | 作用 |
| :--- | :--- | :--- |
| `obs=1` | `1` / `true` | 开启纯透明 Alpha 背景并隐藏所有控制按钮（直播源推荐） |
| `mode` | `cursor` / `demo` / `webcam` / `manual` | 初始驱动模式（光标跟随 / 自动演示 / 面捕 / 手动） |
| `source` | `webcam` / `iphone` | 指定面捕数据源（摄像头 / iPhone VTS） |
| `zoom` | `0.55` ~ `2.6` | 调整镜头缩放（半身直播推荐 `1.35` ~ `1.6`） |
| `panX` / `panY` | `-0.8` ~ `0.8` | 微调人物水平/垂直构图位置（半身推荐 `panY=-0.32`） |

> 示例（半身透明自动演示源）：`http://127.0.0.1:5173/?obs=1&mode=demo&zoom=1.45&panY=-0.32`

---

### 1. TikTok LIVE Studio 部署教程

1. 在电脑启动本地工作台（`npm run dev`，默认端口 `5173`），或先将 `dist/` 部署到 Cloudflare Pages / GitHub Pages 获取在线地址。
2. 打开 **TikTok LIVE Studio**，点击左侧场景里的 **添加来源（Add Source）** → 选择 **链接（Link / Web Page）**。
3. 在链接地址框填入透明源 URL：
   - 本地模式：`http://127.0.0.1:5173/?obs=1&zoom=1.35&panY=-0.28`
   - 若同时需要联动 iPhone VTS 面捕，填入：`http://127.0.0.1:5173/?obs=1&mode=webcam&source=iphone`
4. 推荐画布尺寸设置为 **`1080 × 1920`**（竖屏）或 **`1280 × 720`**（横屏），帧率设为 **60 FPS**。
5. **兼容兜底（绿幕抠像方案）**：若部分旧版 LIVE Studio 的网页源未开启透明底色，可在浏览器打开工作台，点顶部工具栏将背景切换为 **绿幕（`#00FF00`）**，在 LIVE Studio 中改用 **窗口捕获（Window Capture）** 并添加 **色度键（Chroma Key）** 滤镜抠除纯绿背景即可。

### 2. OBS Studio 部署教程（原生透明通道最佳体验）

1. 启动本地工作台（`npm run dev`），或托管 `dist/`。
2. 打开 **OBS Studio**，在「来源」栏点击 **`+`** → 选择 **浏览器（Browser）**。
3. 填入 URL：`http://127.0.0.1:5173/?obs=1`（如需配合左侧控制面板实时切表情与推 iPhone 面捕，直接在控制面板点 **复制 OBS 透明源链接** 粘贴即可）。
4. 宽度建议 `1080`、高度建议 `1920`（或按需 `1280×720`），勾选 **“使用自定义帧率” → `60`**。
5. OBS 原生支持透明 Alpha 网页源，皮套会直接悬浮在你的游戏或桌面画面之上，边缘无任何锯齿或绿边。

### 3. 抖音直播伴侣 / B站直播姬 / Streamlabs 部署教程

- **浏览器源方式（推荐）**：添加素材 → 选择 **网页 / 浏览器源** → 填入 `http://127.0.0.1:5173/?obs=1`（可附带 `&zoom=1.4&panY=-0.3` 调整半身构图）→ 拖动到画面右下角或合适位置。
- **窗口捕获 + 绿幕方式**：若客户端限制本地 `127.0.0.1` 网页访问，可在 Chrome/Edge 打开工作台，点顶栏切换 **绿幕** 背景，在直播软件中添加 **窗口捕获** 并开启 **色度抠像（绿色）**。

### 4. 联动 iPhone VTube Studio（ARKit 52 高精度面捕）

本地通过 `npm run dev` 启动时，内置插件 `scripts/vtsIphoneBridgePlugin.mjs` 会自动开启本地 UDP 桥接（监听端口 `11125`）：

1. 确保电脑与 iPhone 连接在**同一个 Wi-Fi 局域网**下。
2. 在 iPhone 打开 **VTube Studio** → 设置 → 开启 **第三方 PC 客户端（3rd Party PC Clients）**，记下界面显示的 **iPhone 局域网 IP**（端口默认 `21412`）。
3. 在浏览器打开工作台 `http://127.0.0.1:5173/`，左侧「面捕」切换至 **iPhone VTS**，输入 iPhone IP 并点击 **连接 iPhone 面捕**。
4. 点击界面中的 **复制 OBS 透明源链接**，将链接贴入 **OBS / TikTok LIVE Studio / 直播伴侣** 的浏览器源中；此后你在浏览器主控台切换 `B01~B08` 表情、隐藏/显示图层或校准中立位时，直播软件里的透明源会实时同步！

### 5. 部署到 VTube Studio / PrprLive / Warudo / Animaze（开箱即用！）

#### 路线 A：直接导入原生 `.moc3` 到 VTube Studio（30 秒开播，最推荐！）

本开源包已直接内置实测通过的成品目录 **`ClaudeChan_VTubeStudio/`**（真·**Cubism 4.2** 黄金兼容版 `claude_chan.moc3` + 单张 `4096×4096` 超清纹理图集 + 预校准 VTS 1.35 参数配置 `claude_chan.vtube.json` + 256×256 列表头像 `icon.png`）：

1. 打开 **VTube Studio** → 点击左上角第一个 **人形图标（选择模型）** → 点击 **导入你自己的模型 → 打开文件夹**（Steam 默认路径通常为 `Steam\steamapps\common\VTube Studio\VTube Studio_Data\StreamingAssets\Live2DModels\`）。
2. 将压缩包中的整个 **`ClaudeChan_VTubeStudio/`** 文件夹直接复制粘贴进 `Live2DModels/` 目录下。
3. 回到 **VTube Studio** 刷新模型列表，点击带头像的 **`Claude-chan`** 即可加载！
4. 开启电脑摄像头或 iPhone VTS 面捕，她就会立刻跟着你转头、歪头、转眼球、眨眼、说话张嘴、左右摇身与自然呼吸。
5. **PrprLive / Warudo / Animaze / Live2D Viewer EX**：同样直接导入 `ClaudeChan_VTubeStudio/claude_chan.model3.json` 即可使用（Cubism 4.2 格式全平台通杀）。

#### 路线 B：使用网页端 WebGL2 工作台 + iPhone VTS 推流（含完整 B01~B08 表情与多段物理）

1. 按上方「第 4 节」将手机端 **VTube Studio（免费版即可）** 通过 **第三方 PC 客户端（UDP 协议）** 连接到本工作台，获得完整的 iPhone ARKit 52 精准面捕与 `B01~B08` 完整官设表情九宫格、多段头发/飘带物理。
2. 点击本工作台的 **复制 OBS 透明源链接**，将透明通道链接贴入 **OBS Studio / TikTok LIVE Studio / 抖音直播伴侣 / B站直播姬**。

#### 路线 C：打开 `.cmo3` / 51 层 PSD 进行社区二次精修（加物理、加 B01~B08 按键表情）

我们在 **`cubism_source/`** 目录完整开源了本次制作的全部可编辑工程源文件，欢迎社区创作者继续精修升级：

- **`cubism_source/claude_chan_cubism5_ai_ready.cmo3`**：Live2D Cubism Editor 5.3 完整绑定工程文件（直接双击打开即可微调网格、继续添加头发/裙摆物理或绑定更多表情参数）。
- **`cubism_source/claude_chan_cubism5_ai_ready.psd`**：`2048×3072` 51 层无杂边透明 RGBA PSD（按 Cubism 5.3 AI 自动面部生成 18 组 + 2 个嵌套眼珠子组规范排布，独立拆分 `neck` / `capelet_back` / `boots` 并自带 14 组原生剪贴蒙版）。
- **`cubism_source/vts_cubism_kit/`**：预生成的 9 套官设表情文件（`expressions/B01~B09.exp3.json`）、多段摆锤物理参考（`claude_chan.physics3.json`）与进阶指南（`VTS_Cubism_Guide.md`）。
- **复现脚本**：`scripts/export_cubism_psd.py` 与 `scripts/export_vts_cubism_kit.py`。

---

## 目录说明 (Directory Layout)

```text
├── ClaudeChan_VTubeStudio/          # ★ 开箱即用 VTube Studio 成品包 (直接复制进 Live2DModels!)
│   ├── claude_chan.moc3             # 真·Cubism 4.2 二进制模型（VTS 实测通过）
│   ├── claude_chan.4096/            # 4096×4096 单张超清纹理图集 (texture_00.png)
│   ├── claude_chan.model3.json      # 模型索引（含 EyeBlink 与 LipSync 分组）
│   ├── claude_chan.cdi3.json        # 中文参数显示名称
│   ├── claude_chan.vtube.json       # VTube Studio 1.35 预校准面捕配置
│   └── icon.png                     # 256×256 模型列表头像
├── cubism_source/                   # ★ Live2D Cubism 二次精修开源工程包
│   ├── claude_chan_cubism5_ai_ready.cmo3  # Cubism 5.3 绑定工程源文件
│   ├── claude_chan_cubism5_ai_ready.psd   # 51 层 Cubism 5.3 AI 专用分组 PSD
│   └── vts_cubism_kit/              # 9 套 B01~B09 .exp3.json 表情 + physics3.json 物理参考 + 指南
├── public/model/
│   ├── rig.json                     # 49-Part 4K Live2D Rig 描述清单
│   ├── master_front.png             # 正面参考立绘
│   └── parts/*.png                  # 49 张独立透明图层素材
├── src/
│   ├── engine/                      # WebGL2 渲染器、多段摆锤物理、面捕与语音口型驱动
│   ├── components/                  # Studio 工作台界面、参数面板、图层检视与语音面板
│   ├── i18n/                        # 简中 / 繁中 / EN / 日本語 / 한국어 五语界面
│   └── types/                       # 参数定义与官设 B01~B08 表情预设表
├── scripts/
│   ├── build_claude_v9_rig.py       # 49-Part 4K Rig 装配与质检脚本
│   ├── export_cubism_psd.py         # 一键导出 Live2D Cubism 51 层 AI 专用 PSD 脚本
│   ├── export_vts_cubism_kit.py     # 一键生成 Cubism 4 & VTS 配套工程文件脚本
│   └── vtsIphoneBridgePlugin.mjs    # iPhone VTube Studio 本地 UDP 桥接插件
├── dist/                            # 预编译生产静态产物（可直接部署）
├── LICENSE                          # GNU AGPL-3.0 开源许可证
└── README.md                        # 本说明文档
```

---

## 开源协议 (License)

本项目代码遵循 **GNU Affero General Public License v3.0 (AGPL-3.0)** 开源，详见根目录 [LICENSE](./LICENSE)。  
角色原设版权归原设作者 **ZipZipPipe** 所有；本开源项目仅用于非商业学习、技术展示与二创交流。
