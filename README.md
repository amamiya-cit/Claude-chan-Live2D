<div align="center">

# Claude娘 Live2D Studio & VTube Studio Model

**4K 49 独立部件开源 Live2D 模型 · VTube Studio 真 `.moc3` 开箱即用 · WebGL2 实时面捕工作台**

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-orange.svg)](./LICENSE)
[![VTube Studio](https://img.shields.io/badge/VTube%20Studio-Ready%20(.moc3)-blueviolet.svg)](#-三分钟上手)
[![Live2D Cubism](https://img.shields.io/badge/Live2D%20Cubism-4.2%20%2F%205.3-ff7a3d.svg)](#-三分钟上手)

<br />

<img src="./docs/preview_demo.gif" alt="Claude-chan Live2D Studio Live Demo" width="820" />

</div>

基于 **11_Claude娘_Anthropic** 设定图重构的 4K 开源 Live2D 全家桶：内置 **VTube Studio 原生 `.moc3` 成品包**、**Live2D Cubism `.cmo3` / 51 层 PSD 工程源文件**，以及 **49 独立部件 WebGL2 实时面捕工作台**（多段发丝/裙摆物理、`B01~B08` + Wink 九宫格表情、摄像头 / iPhone VTS 面捕与 OBS 透明直播源）。

---

## ⚡ 一句话 Prompt 启动（推荐）

不用记命令行，直接把下面这句话发给 **Claude Code / Antigravity / Cursor** 等 AI 编程助手即可自动拉取并运行：

```text
帮我克隆 https://github.com/amamiya-cit/Claude-chan-Live2D.git，安装依赖并启动本地 Live2D 工作台，然后在浏览器打开。
```

<details>
<summary>🛠️ 手动命令行启动（Node.js 18+）</summary>

```bash
git clone https://github.com/amamiya-cit/Claude-chan-Live2D.git
cd Claude-chan-Live2D
npm install
npm run dev
```

也可直接运行 `npm run build` 后将 `dist/` 部署到 Cloudflare Pages / GitHub Pages / Vercel。

</details>

---

## 🎯 三分钟上手

| 你想做什么 | 怎么用（一步到位） |
| :--- | :--- |
| **套皮开播（VTube Studio / PrprLive / Warudo）** | 前往 **[Releases](../../releases)** 下载 `ClaudeChan_VTubeStudio_v9.5.zip`（约 10 MB），解压后把 `ClaudeChan_VTubeStudio/` 丢进 VTS 的 `Live2DModels/` 文件夹刷新即可。 |
| **网页工作台 + 直播透明源（OBS / TikTok / 直播伴侣）** | 启动工作台后，点击界面上的 **复制 OBS 透明源链接**（即 `?obs=1`），贴入直播软件的「浏览器源」即可；支持电脑摄像头与 iPhone VTS 面捕。 |
| **二次精修 / 绑骨学习（Cubism 5.3）** | 直接打开 `cubism_source/claude_chan_cubism5_ai_ready.cmo3` 或 51 层透明 `claude_chan_cubism5_ai_ready.psd`。 |

<details>
<summary>📺 直播软件透明源 / iPhone VTS 面捕 / URL 构图参数详细说明</summary>

### 1. 直播透明源快捷参数（`?obs=1`）
在工作台地址后拼接参数即可直接用于 **OBS Studio / TikTok LIVE Studio / 抖音直播伴侣 / B站直播姬**：
- **推荐半身透明源**：`http://127.0.0.1:5173/?obs=1&mode=demo&zoom=1.45&panY=-0.32`
- **常用参数**：`obs=1`（纯透明背景并隐藏 UI）、`mode=cursor|demo|webcam|manual`、`source=webcam|iphone`、`zoom=0.55~2.6`、`panX`/`panY=-0.8~0.8`。
- 若直播软件暂不支持透明网页源，可在工作台顶栏将背景切换为 **绿幕（`#00FF00`）**，用「窗口捕获 + 色度键抠像」。

### 2. 联动 iPhone VTube Studio（ARKit 52 高精度面捕）
1. 电脑与 iPhone 连接同一 Wi-Fi，用 `npm run dev` 启动工作台（内置 `scripts/vtsIphoneBridgePlugin.mjs` 会自动开启本地 UDP 桥接）。
2. iPhone 打开 **VTube Studio** → 设置 → 开启 **第三方 PC 客户端（3rd Party PC Clients）**，查看手机局域网 IP。
3. 在工作台左侧「面捕」切到 **iPhone VTS**，填入 IP 并连接即可实时驱动；再点 **复制 OBS 透明源链接** 贴入直播软件即可同步表情与面捕。

</details>

---

## ✨ 核心亮点

- **4K 49 独立部件分层 Rig**：4× 超分面部、原生透明 RGBA 赤橙大波浪长发、真 3D 披肩前后分层、7 层虹膜高光与下睑水光。
- **官设 `B01~B08` + Wink 九宫格**：平静 / 自然微笑 / 惊讶 / 害羞（4K 斜线红晕） / 鼓腮 / 闭眼轻笑 / 认真 / 委屈 / 俏皮眨眼。
- **Live2D 级 WebGL2 引擎**：5 态口型状态机（支持 AIUEO 与语音同步）、眼球椭圆硬钳位、多段耦合摆锤物理。

<details>
<summary>📂 仓库目录结构</summary>

```text
├── ClaudeChan_VTubeStudio/   # VTube Studio 开箱即用成品包（真 Cubism 4.2 .moc3 + 4K 图集）
├── cubism_source/            # 二次精修工程（.cmo3 + 51 层 PSD + B01~B09 .exp3.json）
├── public/model/             # 49-Part 4K Rig 清单与独立透明图层素材
├── src/                      # WebGL2 渲染器、多段物理、面捕与五语工作台界面
├── scripts/                  # Rig 装配、PSD/VTS 导出与 iPhone UDP 桥接脚本
└── docs/                     # README 演示动图与文档资源
```

</details>

---

## 📜 版权声明与致谢 (Credits & License)

- **原设作者**：**ZipZipPipe**（参考设定图：[ai-chan-sheets / 11_Claude娘_Anthropic](https://github.com/lmy414/ai-chan-sheets/tree/main/%E8%AE%BE%E5%AE%9A%E5%9B%BE/11_Claude%E5%A8%98_Anthropic)）
- **二创 / Live2D 总策划与绑骨导出**：**小雨（Xiaoyu）**（开源共享，转载或二次分发请保留原设与二创署名）
- **上游 Web Studio 框架**：基于 [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)（AGPL-3.0）深度改造
- **开源协议**：**GNU AGPL-3.0**，详见 [LICENSE](./LICENSE)（仅用于非商业学习、技术展示与二创交流）

<details>
<summary>🤖 AI 模型协作声明（Claude Opus 5.5 / GPT Image 2.5 / Fable 5.2 / Astra / Gemini）</summary>

| 模型 | 参与阶段与具体贡献 |
| :--- | :--- |
| **Claude Opus 5.5** | 早期整体架构设计、角色神态美学定位、呼吸与镜头动态节奏设计 |
| **GPT Image 2.5** | 全套分层立绘素材、4K 超清面部拆分与闭合嘴型 Delta 生成重绘 |
| **Claude Fable 5.2** | 两轮多模态交叉审查：400% 视觉缺陷定位、眼球边界分析与表情校准 |
| **GPT 6.3 Astra** | 两轮多模态交叉审查：几何比例核验、眼球椭圆钳位与 5 态口型公式设计 |
| **Gemini** | 全程工程落地、49-Part Rig 装配、WebGL2 着色器与物理引擎实现、51 层 PSD / VTS 打包与质检 |

</details>
