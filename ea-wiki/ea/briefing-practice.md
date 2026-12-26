# 子 Agent 委派写法

- 2026-12-26，对票 70 实施会话的 retro 发现：Codex 启动时已注入仓库 AGENTS.md，委派里再要求「先读 AGENTS.md」会导致重复读取和输出截断。之后委派只列票面、相关 spec 小节和 `path:line` 起点，不再要求读 AGENTS.md。`path:line` 起点被证实有效，保留。
- 2026-12-26，同一 retro：新工作树没有 `node_modules`，实施者花两三次调用才运行 `npm ci`。委派 playcabinet 新工作树的实施时，在说明里写明先运行 `npm ci`，直到环境本身解决。
- 2026-12-26，委派实施时要写明本票完成后 Status 改成什么（playcabinet 已有写法为 `done`），否则实施者会勾完验收项却留着 `ready`，见 [[stale-ticket-status]]。

来源：T3 子线程「复盘票 70 实施会话」。
