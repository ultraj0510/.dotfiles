# 2026-12-26 环境改进决定

来源：票 70 实施会话 retro（T3 子线程「复盘票 70 实施会话」）；用户 2026-12-26 回复「都按照你建议来」。

- 采纳，待实施：(1) 新增 `scripts/check-tickets.mjs` 接入 `scripts/check-v2.mjs`，Status 首词固定词表；验收全勾时 Status 不得为 `ready`、`ready-for-agent`、`in-progress`；反向（`done` 但有未勾项，02 至 09、14 至 17 共 12 张）不报错；AGENTS.md 第四节写明词表。(2) `check -- web` 与 `check -- desktop` 范围加 `tests/bdd` 类型检查和步骤文件 lint，README 范围列表补 `bdd`。
- 采纳，延后：(5) 用 Playwright 启动打包版做真实账号和界面验收，在 #86 重新打包后使用。
- 未采纳（本次）：(3) GitHub Actions CI；(4) AGENTS.md 第七节移出。
- 同日用户同意：规则分支与票状态分支推送建 PR；第 59 行合并改由 Astra 决定。见 [[real-account-acceptance]]、[[stale-ticket-status]]。
- 实施顺序：同项目最多 3 个并行实施任务，(1)(2) 等有空位再派。规则 (1) 在 main 上会把 45、53、62、64、70 判为违规，需在票状态 PR 合并后或基于其分支实施。
- 2026-12-26，(1)(2) 合为票 130（编号 125 至 129 被 PR #86 占用），派 Sol 6.2 high 基于 `27aea9bd` 在独立 worktree 实施。票 70 在 main 仍为 `ready`，其修正在票 70 PR 里，票 130 的 PR 须在其后合并。
- 2026-12-26，票 70 收尾时发现 `npm run test:smoke` 会重新生成 `.scratch/playcabinet-v2/evidence/31-*.png`。主 checkout 与 #86 工作树里那 9 个 PNG 的未提交改动很可能就是冒烟测试的副产物，不是用户的手工改动（推测，未核实）。待向用户提议。
- 2026-12-26，Sol 完成票 130，分支 `t3/ticket-status-check` `b09561e5`（未推送）：新增 `scripts/check-tickets.mjs` 与单测，接入所有 check 范围；web、desktop 加 BDD 类型检查与步骤 lint；规范化 9 张票的 Status 首词。实施者自报全量 check 通过、校验 122 张票。#86 在 `4aaa4f75` 时票 123 缺 `## Status`、124「待排期」不在词表，会被拦下；两 PR 合并顺序待定。已派 Opus 5.6 独立审查。
- 2026-12-26，Opus 5.6 审查票 130 `b09561e5`：可推送，无阻断。低级遗留：不识别围栏代码块、规则 B 只认精确「验收清单」标题、首词按空白切分。合并顺序定为先 130 后 #86；#86 需改 123:11 为 `## Status` + `proposed 待排期`，124:13 为 `proposed 待排期`。另发现票 41 已随 PR #51 合入但仍 `ready-for-agent`、验收全未勾。已派 Astra 合并 main、跑全量检查、推送建 PR 并决定合并。
- 2026-12-26，用户就 31-*.png 说「这个你定就行」。主 Agent 决定：冒烟测试默认把截图写到 git 忽略的位置，显式环境变量才写回 evidence；确认来源后再恢复主 checkout 与 #86 工作树里那 9 个文件。立为票 134，派 Sol 6.2 high 实施。
- 2026-12-26，Astra 合并票 130 PR #93（merge `359a9ea6`），合并前 `npm run check` 与 smoke 184 项通过。票据检查自此在 main 生效。
- 2026-12-26，Sol 完成票 134，分支 `t3/smoke-evidence-output` `0a3b3628`（未推送）。来源确证为 `tests/desktop/steam-history.spec.ts:129`，截图默认写 `test-results/`，`PLAYCABINET_UPDATE_EVIDENCE=1` 才写回。实施者报告基线 smoke 有 1 项 Nintendo 场景 PC-51-04 失败，修复后 184 项通过，可能是不稳定用例（待审查判断）。主 Agent 把主 checkout 的 9 个 31-*.png 备份到 session scratchpad 的 31-png-backup/ 后恢复为已提交版本。已派 Opus 5.6 审查。
- 2026-12-26，Opus 5.6 审查票 134：可推送，无阻断。PC-51-04 是既有偶发失败，`tests/bdd/steps/desktop/nintendo-store.steps.ts:135`，推测 `apps/web/src/game-content.tsx:210` 的非受控 `<details>` 重挂载后收起，可能是用户可见缺陷。已派 Astra 立票 135、merge main、全量检查、推送建 PR 并决定合并。
- 2026-12-26，Astra 合并票 134 PR #94（merge `dddd1cb6`），合并前 `npm run check` 与 smoke 184 项通过，PC-51-04 未复现，证据目录无改动。票 135 登记为 `proposed`。
