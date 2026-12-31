# GIS 自动化操作与控制 Skill

## v0.1.4 更新

换源或导出前可逐层比对预期数据源，检查图层清单和布局地图框。路径不完整、只返回文件名或同名图层无法区分时停止。完整数据源回读依赖接收端插件，未验证真实制图会话。


## v0.1.3 更新

替换图层数据源后，重开副本核实际目录、数据集与坐标基准。用一个应改变的点和一个应保持的点对照导出结果，避免同名文件掩盖旧引用。更新工作方法，插件与接口未改。

面向 Codex / AI 助手的 **ArcGIS Pro 本地自动化**：不依赖模拟鼠标，通过原生 SDK AddIn 控制地图、图层、视图、布局和导出，通过已安装的 ArcPy 进行后台地理处理。

<!-- project-support:start -->
> 如果本项目对你或你的 AI 开发有帮助，下载使用或借鉴后，欢迎点个 [Star](https://github.com/EagleRanger/arcgis-pro-local-automation-skill) 支持，也让更多有同类需求的人找到它。
<!-- project-support:end -->

关键词：ArcGIS Pro automation、ArcPy、GIS Skill、local MCP、APRX、GDB、SDK AddIn、no-mouse、map control、layout export。

## 包里有什么

- 可安装的 Pro 3.4 系列 x64 AddIn：`arcgis-pro-local-automation/assets/ArcGISProMCP.esriAddinX`。
- 插件完整对应源码、上游许可证及 Esri SDK 链接例外说明。
- 无第三方 Python 依赖的本地 TCP 客户端，默认只读、PID/工程核对、显式写入门禁、未知结果不自动重试。
- 接收方配置、后台 ArcPy、工程保存与出图验收引导。
- [我们已踩过的坑](arcgis-pro-local-automation/references/known-pitfalls.md)简记；不提供专门排障引导，新 bug 由接收方自行处理。

本 Skill 只打包自动化操作与控制能力，不附带特定项目的地形配色或制图风格方案。原生栅格渲染器读取/设置接口仍保留，它们属于控制能力，不是配色预设。

本包不包含 ArcGIS Pro、Esri SDK 程序集、许可证、Python 环境、原始地图、APRX/GDB/TIFF、账号或本机连接配置。接收方需合法安装 ArcGIS Pro 并自行准备数据与所需分析许可；其他 Pro 版本和 macOS 未验证。

## v0.1.2 更新

安装目录内增加离线测试和许可副本。进入 `arcgis-pro-local-automation` 目录后运行 `python -B -m unittest discover -s tests`。AddIn 二进制、对应源码和接口保持原版。

从[正式发布页](https://github.com/EagleRanger/arcgis-pro-local-automation-skill/releases/latest) 选择自定义 ZIP。对照该版本 SHA-256，解压到新目录，进入含有 `distribution.json` 的目录，用 `python -B verify_distribution.py` 验证文件。

升级前将旧版备份到 Skill 搜索路径外，核对后再移出原目录。先在独立目录验证新版。需要回滚时，保留新目录并移到其他位置，确认原路径空闲后放回旧备份。 本次只更新 Skill 文件，无需为此替换正在使用的 AddIn。

## 给接收方：从这里开始

1. 解压，把 **`arcgis-pro-local-automation` 整个文件夹**复制到你的 Codex Skills 目录，不是只复制 SKILL.md，也不是把仓库最外层当成 Skill。
2. 让 Codex 读取该文件夹的 `SKILL.md` 和 `references/setup.md`，检查现有 ArcGIS Pro 版本；不要先重装环境。
3. 按引导安装内置 AddIn，由用户正常启动 Pro、打开一个**测试工程副本**。先做只读握手，再在明确授权的副本/新输出目录中测试导出和保存。
4. 可直接说：`用 $arcgis-pro-local-automation 检查这个测试工程的图层与布局，先只读核对，不要覆盖原件。`

详细路径由接收方自身环境确定；不要抄发布者的端口、PID、项目路径或账号设置。

## 已验证与未验证

原功能基线在 2026-10-06 的 Pro 3.4.3 环境完成 34 个插件接口的分阶段验证，TCP 和 HTTP MCP 有真实调用；后台另有 36 个内置工具实测。两组不能混算，也不代表安装目录全部工具可用。

v0.1.1 公开包沿用去除调试路径后的插件二进制，移除了配色附件；26 项离线测试、结构、隐私和打包校验通过。**没有在真实 Pro 中加载此公开二进制**。原包的实测不冒充新包的安装验收。详见 [验证范围](arcgis-pro-local-automation/references/validation.md)。

## 来源和许可

插件主要基于 [Knight60/ArcGIS-Pro-MCP](https://github.com/Knight60/ArcGIS-Pro-MCP)，固定 commit 和本地调整见 [来源说明](UPSTREAM.md)。保留 AGPL-3.0-or-later、NOTICE 和完整对应源码。本仓库新增客户端、文档同按 AGPL-3.0-or-later 提供；Esri 产品权利和许可另行适用。

EagleRanger 提出需求、实测反馈和制图验收；OpenAI Codex 协助整理实现、迁移与验证。不代表上游或 Esri 对本包背书。


<!-- windows-app-automation-collection:start -->
## 独立项目与总索引

本仓库是独立项目，源码、使用说明和发布下载均在本仓库维护。

[查看全部项目索引](https://github.com/EagleRanger/windows-app-automation-skills) · [下载本项目](https://github.com/EagleRanger/arcgis-pro-local-automation-skill/releases/latest)。索引不代替本项目，也不是安装依赖。
<!-- windows-app-automation-collection:end -->
