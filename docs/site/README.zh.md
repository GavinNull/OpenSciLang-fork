# OpenSciLang 研究站

[English](README.md)

[打开研究站](https://ai-native-research.github.io/OpenSciLang/) · [搜索研究记录](https://ai-native-research.github.io/OpenSciLang/#library)

按 `/` 搜索课题和记录。用空格组合关键词，如 `冰核 150`，或加上 `@作者` 限定作者。搜索范围包括标题、编号、学科和作者，不含正文。在「研究记录」页可以按课题和状态筛选。复制地址就能分享当前筛选条件，分享前请检查网址中的搜索词。

[研究站前端](journal/index.html)沿用原站配图，结合 Silhouette-my 在 [Fusion #221](https://github.com/ai-native-research/OpenSciLang/pull/221) 中提出的互动实验、原记录与复核对照、浏览器本地关注等设计。[原始预览页](../preview/OpenSciLang-Fusion.html)保留供对照。

## 构建与预览

在仓库根目录用 Git 和 Python 3.9 或更高版本运行以下命令。每次构建请使用新的输出目录。

```sh
python3 docs/site/tools/journal.py --output .cache/journal
python3 -m http.server 8765 --bind 127.0.0.1 --directory .cache/journal/site
```

浏览器打开 `http://127.0.0.1:8765/`，或双击离线版 `.cache/journal/OpenSciLang-Journal.html`。两版都从当前检出的记录和翻译构建，排除已隐藏和已归档的记录。网页版按需加载正文。附件和投稿表单仍在 GitHub 上，收藏与关注保存在本机浏览器中。

## 维护

[维护流程](MAINTAIN.zh.md)说明课题标签、短问题、封面和页面引用的记录怎样更新，以及哪些步骤需要人确认。下面的命令列出待办，并在提交前做构建和浏览器检查，都只读取仓库：

```sh
python3 docs/site/tools/maintain.py status --live
python3 docs/site/tools/maintain.py check --browser
```

课题封面用仓库内的 [topic-image skill](skill/topic-image/SKILL.zh.md) 制作。

## 请管理员处理

1. 请先审核 PR 和[工作流](../../.github/workflows/journal.yml)生成的 **OpenSciLang-Journal** 预览包。下载并解压 ZIP 后，打开其中的 HTML。PR 阶段只生成预览。
2. 审核合并后，请主仓库管理员或有 Pages 管理权限的成员进入 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。
3. 在 **Actions → OpenSciLang Journal → Run workflow** 中选择 **main** 并运行。若 `github-pages` 环境要求审批，请完成审批，然后通过运行结果中的部署链接验收。
4. 后续更新需在 main 再次手动运行。合并代码和投稿都不会自动发布网站。如需改用其他发布来源，请先与管理员确认。
5. **隐藏记录或附件的改动合入 main 后，请立即重新发布。** 旧快照仍会显示原有内容。发布后核对线上索引和原链接，确认需要撤下的内容已经移除。重新发布无法撤回已下载的离线副本。

详见 [GitHub 发布来源设置说明](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。

## 旧版网站原型

以下各节介绍原有的独立原型。

## 打开方式

用浏览器直接打开 [index.html](index.html)，不需要服务器、构建或联网。也可以在本地起一个服务：

```sh
python3 -m http.server 8765 --directory docs/site
```

[配图成果页](gallery.html)列出每张图和图注。

## 页面

| 页面 | 内容 |
|---|---|
| 研究 | 本周问题、课题、参与人物、研究方法、计算工具和协作研究 |
| 参与 | 按类型分组的待办任务 |
| 动态 | 全部记录，可按课题、状态或作者筛选 |
| 关于 | 社区规则和原项目 |

虚线框表示仓库里暂时没有内容的栏目。

## 数据

- 页面读取的是提交 `1c0c0ba`（2026 年 12 月 26 日）的 `state.json`、记录正文、课题说明和规则的快照，不会自动更新。
- [build_data.py](tools/build_data.py) 用 GitHub CLI 重新生成快照，只读取公开仓库。
- 最新的 5 个课题还没有进入快照，它们的主图暂时只在配图成果页展示。

## 配图

- 课题主图都是三维渲染或程序生成的，不是照片，画面里没有文字。
- 冰的主图使用 `problems/ice/files/ice-baseline` 中 UknownPerson 的 TIP4P 团簇坐标（CC BY 4.0）。
- 甲骨的主图使用 OBIMD（Li、Luo、Liang 等，CC BY 4.0）中字 `7b9lf` 的九块拓片，取自 `problems/oracle-bones/sightings`。
- 示意部分在各图注中写明：湍流的条纹、地幔隆起的形状、宽双星的尺度和自旋液体图中的雾。
- 三张计算工具卡片是科学计算文档示例的手写式推演，数字已复算。
- 场景脚本在 `render/`，需要 Blender 的 `bpy` 模块。工具函数和多个 AI 那张图的稿纸贴图在 [skill/topic-image](skill/topic-image/) 中。

## 局限

- 这是原型。指向记录的链接打开的是快照，不是仓库的实时内容。
- 这里的内容都不是 `tools/build.py` 生成的，也不会改动记录或验证状态。
