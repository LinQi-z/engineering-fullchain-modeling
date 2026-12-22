# 工程软件状态

一张表看清本机六款工程软件是否安装、是否在运行：Fusion、SOLIDWORKS、Bambu Studio、嘉立创EDA、VS Code、火绒。Fusion 另有一条反向通道，可在 DSH 里读取文档信息、导出模型、读写参数、量测和截图。

## 怎么用

1. 设置 →「工程软件状态」查看总表，每 5 秒自动刷新。
2. 在会话里调用 `shopfloor_status` 得到同一份数据（含每行的判定依据与原始枚举）。
3. Fusion 能力：先 `shopfloor_install_addon`，再在 Fusion 的 Utilities ▸ Scripts and Add-Ins ▸ Add-Ins 里对 `ShopFloor` 点一次 **Run**（新装 Add-in 不会自动启动）。之后 `fusion_status` 可用。

## 限制

- **「未知」不等于「未运行」**。进程列表可能被系统策略拒绝读取，此时状态列显示「未知」，页面会给出原因。
- **只有 Fusion 有桥接**。其他五款目前只有状态探测，不会显示桥接在线/离线。
- **嘉立创EDA 的安装位置未确认**，安装列显示「安装未知」。
- **Fusion 必须开着 GUI**，没有无头模式；本机 Fusion 有偶发卡死，重开后需再确认 Add-in 已运行。
- **通道是工作区内的文件邮箱**，不是 HTTP 回环；导出与截图落盘后才返回路径。
- 读写路径受 `allowedRoots` 白名单限制，越界返回 `E_PATH_ESCAPE`。
- `/api/shopfloor/status` 是本机只读状态接口，仅返回安装/运行状态，不含凭据；但它不经过页面登录鉴权，任何本机进程都可读取。
