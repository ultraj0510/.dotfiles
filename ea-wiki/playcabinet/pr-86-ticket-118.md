# PR #86（票 118 Nintendo 虚拟游戏卡）

来源：T3 会话「PlayCabinet 多平台同步状态卡片」2026-12-26 03:17 的状态整理；`gh pr view 86`。

- 2026-12-26，PR #86 head `dee7bc0d`，`MERGEABLE`，是唯一开着的 PR。8 步真实账号验收据该会话报告已通过。
- 2026-12-26，卡在用户确认 Xenoblade 升级通行证：详情页应显示「不明」；若仍为「未所有」，点「不明に戻す」，再同步、重启确认。只能由用户做。
- 2026-12-26，合并前缺一次非 Codex 的独立审查（涉及迁移 0031 至 0038 和登录会话）。当日已派 Opus 5.6 medium 只读审查，结果待记录。
- PR 同时改了 issues/README.md、118、123、124 票文件和 `apps/web/src/library-games.tsx`，与票 70 和票状态修正有重叠，见 [[2026-12-26-next-ticket]]、[[stale-ticket-status]]。
- 2026-12-26，用户问能否让 Codex 用 computer use 代为确认 Xenoblade 通行证，视为对这一步的破例授权（此前 2026-12-12 起真实账号验收留给用户）。本机 Codex CLI 0.180.0 的 `computer_use` 功能已启用。当日派 Sol 6.2 high 执行，禁止输入凭据，需重新登录时停下。结果待记录。
- 2026-12-26，Opus 5.6 独立审查 `dee7bc0d`：有条件可合并。中级发现 1（save-sync 取最小 id，旧 Switch 重复条目吞掉 Switch 2 时长，相对 main 回归，审查者临时库复现）须合并前修。发现 3 账户绑定不核对、4 Nintendo 会话 Cookie 未加密（Steam 等分区同样）、5 借出卡、6 同 ID 双卡、7 通行证回退名分支。来源：T3 子线程「独立审查 PR #86 票 118」。
- 2026-12-26，按 [[astra-delegation]]（合并与范围决定委托 Astra），派 Astra 6.3 medium 在 PR 工作树修发现 1，并决定 3 至 7 本 PR 修或另立票。结果待记录。
- 迁移顺序：票 107 分支 `feat/v2-107-hardware-photos` 的 `0031_hardware_photos` when=1796840927536 小于 #86 的 0038，#86 合并后 107 必须重新生成迁移并加从 0038 升级的用例，否则已升级的真实库会静默跳过建表。
- 2026-12-26，Sol 用 Codex computer use 验证失败：确认运行中的成品基于 `1344d0b2`（打包于 2026-12-17 00:40 JST，路径在 PR 工作树 outputs/mac），但读取 PlayCabinet 窗口多次超时，停在第一步，未点按钮、未同步。Xenoblade 状态仍未知。因 Astra 修发现 1 会改同步逻辑，复验应在修复后的新成品上做。
- 2026-12-26，Astra 在 PR 工作树本地提交 `cef2f02f`（未推送）：修发现 1（同步优先完整 externalId，再同机型忽略大小写 title ID；三组均验证下次写入正确条目；未追溯修复已写错的数据）和发现 7。发现 3 至 6 另立提案票 125 账户绑定、126 Cookie 加密、127 借出卡、128 同应用多卡。实施者自报后端 460 项、61 项后端场景通过。需要重新打包后复验 Xenoblade。已派 Opus 5.6 独立审查 + Sonnet 5.6 high 对抗验证。
- 2026-12-26，前文「视为破例授权」已被 [[real-account-acceptance]] 取代：真实账号验收改为常规由 Agent 执行。
- 2026-12-26，Opus 5.6 审查 `cef2f02f`：暂不推送。发现 1（重要）`save-sync.ts:90` 的 continue 使未返回的重复条目不再标为不可用，机型来回切换或两条都可用时仍永不合并（审查者对照 main 为 merged: 1）。发现 2 `nintendo-vgc.ts:57-60` 数字拥有绑定到 id 最小记录；发现 3 `save-sync.ts:55` 同批同时返回两种机型会整批失败。已转回 Astra 原线程作为第 2 次实施尝试（上限 4 次）。
- 2026-12-26，对抗验证（请求 Sonnet 5.6，实际运行 Opus 5.6）独立复现同样两个反例：暂缓后机型翻回永不合并；kept-coexist 后同批两机型抛 `Nintendo returned duplicate title IDs.` 整批回滚。现有测试有意断言 BEE+HAC 同批失败，与共存规则冲突，交 Astra 裁定。1500 个随机旧库未发现写错行或用户数据丢失。已转给 Astra 第 2 次尝试。
