# 子 Agent 委派写法

- 2026-12-26，对票 70 实施会话的 retro 发现：Codex 启动时已注入仓库 AGENTS.md，委派里再要求「先读 AGENTS.md」会导致重复读取和输出截断。之后委派只列票面、相关 spec 小节和 `path:line` 起点，不再要求读 AGENTS.md。`path:line` 起点被证实有效，保留。
- 2026-12-26，同一 retro：新工作树没有 `node_modules`，实施者花两三次调用才运行 `npm ci`。委派 playcabinet 新工作树的实施时，在说明里写明先运行 `npm ci`，直到环境本身解决。
- 2026-12-26，委派实施时要写明本票完成后 Status 改成什么（playcabinet 已有写法为 `done`），否则实施者会勾完验收项却留着 `ready`，见 [[stale-ticket-status]]。

来源：T3 子线程「复盘票 70 实施会话」。
- 2026-12-26，经 delegate_task 请求 `claude-sonnet-5-6` 的对抗验证，提供方报告实际运行 `claude-opus-5-6`。请求的型号不一定被尊重，回报里要核对并告知用户。
