# Claude娘 Live2D Cubism → VTube Studio (`.moc3`) 完整制作与部署套件

本目录已为你准备好**除闭源 `.moc3` 二进制本体以外的全部 VTube Studio 配套文件**：

- `claude_chan_51layers_cubism_grouped.psd`：**13 组 × 51 层 Cubism 专用分组 2K 透明 PSD**（已将脖子 `neck` / 披肩内衬 `capelet_back` / 短靴 `boots` 独立拆出，内置全部 14 组原生 PSD 剪贴蒙版！）
- `expressions/B01_smile.exp3.json` ~ `B09_wink.exp3.json`：全部 9 套官设标准 Cubism 4 表情文件
- `claude_chan.physics3.json`：5 组多段摆锤物理配置（前刘海、侧发二段、后发二段、头顶发丝与花饰、裙摆与飘带）
- `claude_chan.cdi3.json`：Cubism 4 参数分组与中英名称显示信息
- `claude_chan.model3.json`：模型索引清单（已挂接物理、眨眼、口型与全部 9 套表情）
- `claude_chan.vtube.json`：VTube Studio 预绑定配置文件（已预设 ARKit/摄像头面捕参数映射 + `F1~F9` 九套表情快捷键！）

---

## 为什么压缩包里不能直接附带 `.moc3`？

`.moc3` 是 Live2D Inc. 的**闭源专有编译二进制格式**（VTube Studio 内置的 `Live2DCubismCore.dll` 仅接受官方 Live2D Cubism Editor 编译导出的 `.moc3`），无法由 Python 或开源脚本直接生成。

---

## 5 步生成 `.moc3` 并直接导入 VTube Studio

1. **安装官方免费编辑器**：前往 [Live2D Cubism Editor 官网](https://www.live2d.com/zh-CHS/download/cubism-editor/) 下载 **Free 免费版**（支持导出完整 `.moc3`）。
2. **拖入 49 层 PSD**：打开 Cubism Editor，直接将本文件夹内的 `claude_chan_49layers_2048x3072.psd` 拖入窗口，自动生成全部 49 个透明 ArtMesh（全部 14 组眼白/口腔/脸底/颈部剪贴蒙版已在 PSD 中就位）。
3. **快速绑骨（两条路线任选）**：
   - **极速套模板（约 3~5 分钟）**：点击菜单 `文件 → 应用模板（Apply Template）` 选择官方自带的女性角色模板，将脸部、眼睛、眉毛、嘴型、前后发对应连线后点确定，即可自动生成整套 `ParamAngleX/Y/Z`、眨眼、眼球与口型形变。
   - **手动精修绑骨**：按本套件 `claude_chan.cdi3.json` 中的标准参数 ID 绑定变形器与关键帧，并在物理窗口载入本目录的 `claude_chan.physics3.json` 预览摆动。
4. **导出 `.moc3` 与纹理图集**：
   - 菜单栏点击 `文件 → 导出嵌入式文件 → 导出为 moc3 文件`，文件名填写 **`claude_chan`**，导出至**本文件夹（`vts_cubism_kit/`）**。
   - 导出后本文件夹内会新增 `claude_chan.moc3` 与 `claude_chan.2048/texture_00.png`（请保留本套件自带的 `claude_chan.model3.json`、`claude_chan.physics3.json`、`claude_chan.vtube.json` 和 `expressions/`，或在导出时取消覆盖它们）。
5. **一键部署到 VTube Studio**：
   - 将整个 `vts_cubism_kit` 文件夹（可重命名为 `ClaudeChan`）复制到 VTube Studio 模型目录：  
     `Steam\steamapps\common\VTube Studio\VTube Studio_Data\StreamingAssets\Live2DModels\`
   - 重启 VTube Studio，在左侧模型列表选中 **Claude-chan (4K 49-Part)** 即可直接开播，按 **`F1` ~ `F9`** 即可一键切换 `B01~B08` 官设表情与 Wink！
