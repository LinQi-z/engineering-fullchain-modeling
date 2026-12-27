# 工程全链路 · 建模生产

「工程全链路」项目的**建模生产分支**：3D 建模（Claude 3D Builds + SolidCraft 并行，两者都接入 CadQuery 脚本建模工具）→ 输出 → 拓竹（Bambu）生产。

- 项目级主决策（内部库）：`现役任务/工程软件联动/工程全链路/决策.md`
- 本分支细节决策：[`决策.md`](决策.md)
- 另一分支（软硬件）的公开参赛仓：[`engineering-fullchain-hardware`](https://github.com/LinQi-z/engineering-fullchain-hardware)

## 仓库内容

| 文件 / 目录 | 说明 |
| --- | --- |
| `决策.md` | 建模生产分支细节决策（路线、分工、未定项） |
| `MCP-SolidCraft-整合方案.md` | SolidCraft 作为第二后端通过 MCP 接入的方案（已交、未实施） |
| `SolidCraft→SW-转换规范.md` | C1–C7 转换规范 v0.1 草案 |
| `探针报告.md` / `验证记录.md` | 早期工程软件探针与验证记录 |
| `样本/`、`probe/`、`tools/`、`shopfloor-bridge/` | 样本、探针数据、工具与桥接参考模板 |

## 当前状态

- **2026-12-27**：本分支转为**公开**仓；硬件、建模两仓均交免费模型推进，半成品按阶段入仓。
- 2026-12-22 记录：仓库建立；SolidCraft 尚未安装（方案已交、未实施）；Claude 3D Builds / CadQuery 接入尚未开始；拓竹无头 CLI 此前已被真机证伪，拓竹生产链路需另找接入方式。
