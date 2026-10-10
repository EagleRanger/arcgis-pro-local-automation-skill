# 来源、借鉴与许可

## 实际包含的实现

主要插件：[Knight60/ArcGIS-Pro-MCP](https://github.com/Knight60/ArcGIS-Pro-MCP)，固定 commit `e63d4808522171e94f913f4330fb5ce8f9e25d3b`，本地基线 AddIn 1.1.4。

保留上游 AGPL-3.0-or-later LICENSE、NOTICE、COMMERCIAL-LICENSE.md。NOTICE 包含 AGPL 第 7 条对 Esri 安装的 SDK 程序集链接/传送的额外许可；它不授予 Esri 软件本身的分发许可。本包不包含这些专有程序集。COMMERCIAL-LICENSE 描述上游的商业许可渠道，不代表 EagleRanger 能代授该许可。

本地调整见 `arcgis-pro-local-automation/assets/addin-source/LOCAL_CHANGES.md`：Pro 3.4/.NET 8、隔离插件身份、34 命令白名单、Buffer/Clip 限制、无 Python 回退、loopback TCP/HTTP、异步视图/布局控制和栅格配色接口。完整对应源码随二进制提供。新客户端、文档和地形算法按本仓库 AGPL-3.0-or-later 提供。

## 调研和验证参考（未混入代码）

以下是项目历史研究过的来源，列出不代表每个实现都随本包分发、全部功能通过，或获得上游背书：

| 项目 | 固定 commit |
| --- | --- |
| [Jasper0122/CLI-Anything-Arcgis-Pro](https://github.com/Jasper0122/CLI-Anything-Arcgis-Pro) | fb7a17f690fb2bd70a438a2c49f1d2b9e2e5044d |
| [muend/arcgis-mcp-bridge](https://github.com/muend/arcgis-mcp-bridge) | 3f85729ecd6b0091e2229575b48ae1b2464846c0 |
| [muend/geoai-skills](https://github.com/muend/geoai-skills) | 096e5d4e6825a128e376b017783ee4c8c7323f9b |
| [danmaps/gis-agent-skills](https://github.com/danmaps/gis-agent-skills) | 3ff82b73fe02b2c6df8541e6d9f1a16b73fcba56 |
| [geo2004/MCP-ArcGISPro](https://github.com/geo2004/MCP-ArcGISPro) | 98435d80382ba13d9a05eb58d73e54511de71e50 |
| [nicogis/MCP-Server-ArcGIS-Pro-AddIn](https://github.com/nicogis/MCP-Server-ArcGIS-Pro-AddIn) | e3383804d1682ed56b8e9dffda3e639064fb5230 |
| [thaparSAAB14/ARCclaude](https://github.com/thaparSAAB14/ARCclaude) | a749b06d929ef57099a6cdf31920ecbb984deea3 |
| [Ahmed-salah-muhammed/ArcGIS_Salah_MCP](https://github.com/Ahmed-salah-muhammed/ArcGIS_Salah_MCP) | 6074858fca812a1021e84f42400b748734741ffb |

历史上跨来源的 PASS、BLOCKED、崩溃跳过数量不属于本插件支持接口统计。本包没有重新分发许可证不明或非商业限制来源的代码。
