# 票 Status 滞后

2026-12-26，在 `ultraj0510/playcabinet@6e83ca49` 上发现：

- 62（psn-title-brackets）仍写 `Status: ready`，验收清单已全部勾选，PR #70 已合并于 `d4dcbddf`。
- 64 同样仍为 `ready`，PR #76 已合并于 `7f3259d2`。

影响：子 Agent 选票时必须额外核对合并记录。2026-12-26 已向用户提议修正这些 Status，结果待记录。（已由下一条取代）

2026-12-26，用户同意修正，并扫描其他同类票。交给 Luna 在独立 worktree 进行，先不推送。

相关：[[ticket-selection]]

2026-12-26，另一会话报告约 25 张票（21 至 31、33 至 35、37 至 42）代码已合并但仍写 ready 或待验收，其中 35、39 等仍差用户界面或真实账号验收。因此规则定为：只有验收清单全勾且有合并证据才改为完成。见 [[pr-86-ticket-118]]。

2026-12-26，Luna 在分支 `t3/fix-completed-ticket-status`（`d2b16c37`，未推送）把 37、38、45、53、62、64、104 改为 `done`，每张验收清单全勾并有合并 PR。主管核对过 diff 只改 7 行 Status，`done` 是已有写法。21 至 31、33 至 35、39 至 42 代码已合并但验收未勾完，保留原状态。

2026-12-26，retro 发现票 70 实施后验收全勾但 Status 仍为 `ready`；另有 02 至 09、14 至 17 共 12 张为 `done` 但有未勾项（可能有意保留人工验收）。retro 建议新增 `scripts/check-tickets.mjs` 接入 `check-v2.mjs`，已向用户提议，结果待记录。

2026-12-26，票状态修正以 PR #90（head `d2b16c37`）提交，已派 Astra 决定合并。

2026-12-26，Astra 合并 PR #90（merge `27aea9bd`）。主 Agent 把主 checkout 的 main 快进到 `27aea9bd`。
