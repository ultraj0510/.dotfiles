# 真实账号验收由谁做

- 2026-12-12，用户说「真实验收需要我来执行 以外的都委托给astra」。（已被下一条取代）
- 2026-12-26，用户纠正：「之前只是我没想到可以这么玩而已」。此后真实账号验收（打开打包版、读真实库状态、点击、同步、重启）由 Agent 通过 Codex computer use 或 Playwright 启动打包版来做。用户只负责 Agent 不能做的事：输入密码、验证码等凭据，以及 Nintendo 等平台的登录。
- 同日记录：Codex computer use 读取 PlayCabinet 窗口曾多次超时，见 [[pr-86-ticket-118]]；Playwright 驱动打包版是备选。

相关：[[wiki-location]]
- 2026-12-26，用户又决定界面验收也交给 Astra（computer use 或 Playwright 驱动打包版）。里程碑票 01、07、10、17 的检查点同样由 Astra 确认。已派 Luna 改 playcabinet AGENTS.md 与 CLAUDE.md 第 25、37、60 行，本地提交待推送。第 59 行「合并仍由用户决定」未改，与 2026-12-12 合并委托 Astra 的说法不一致，待用户决定。
- 2026-12-26，规则改动本地提交于 playcabinet 分支 `t3/delegate-acceptance-rules` `fb30dd7e`，主 Agent 核对过 diff 只改三行、两份文件一致。待用户同意推送。
- 2026-12-26，规则改动以 PR #91（head `d31c1808`，含第 59 行合并交给 Astra）提交，主 Agent 核对 diff 只改 25、37、59、60 行。已派 Astra 决定合并。
- 2026-12-26，Astra 合并 PR #91（merge `a7bc18b0`），规则自此生效。
- 2026-12-26，确证限制：Codex computer use 拒绝操作系统安全窗口，原文 `Computer Use is not allowed to use the app 'com.apple.SecurityAgent' for safety reasons.` 钥匙串授权弹窗只能由用户本人处理，属于「用户只负责凭据」的范围。
