---
name: swarm
description: "显式调用 swarm 时按全局分工协作。Astra 主持日常对话、复杂实施和长任务，Sol 负责常规及并行实施、视觉验证和常规审查，Luna 负责机械任务，Neon 和 Opus 按全局分工提供独立判断，Neon 负责交叉审查。"
disable-model-invocation: true
---

# Swarm

派发任何任务前，读取 `~/.dotfiles/agent-guidance/swarm.md`，并将 `~` 解析为用户主目录。若文件缺失或无法读取，停止委派并报告阻塞。

## Codex 与 Claude 宿主

按 `~/.dotfiles/agent-guidance/personal-workstyle.md` 的「模型与协作」分工。主 Agent 可直接实施，也可按独立边界派发。用户明确指定只协调时，实施全部交给 worker。

在 T3 Code 中遵循宿主的委派工具规则。使用 `delegate_task` 时，先从模型目录核对可用型号。将 `target.providerInstanceId` 设为 `codex`（Astra、Sol、Luna）或 `antigravity`（Gemini Neon、Claude Opus 5.5）。按全局分工设置 `target.model`。Codex 推理档用 `target.options.reasoningEffort` 指定。Google 通道使用 `gemini-4-neon` 或 `claude-opus-5-5`，均显式设置 `target.options.thought_level` 为 `medium`。仅在用户明确指定 Claude 直连时选择 `claudeAgent`。独立方案和审查使用不继承主会话历史的新任务。并行写入用 `isolation: "worktree"`。

机械任务在 Codex 优先用 `luna_worker`（`gpt-6-luna`）。T3 之外仅使用宿主允许且能明确选择所需模型的入口。无法独立派发时报告缺口，继续可独立完成的工作。

一般改动测试全部通过且 diff 不超过 50 行时，可由主 Agent 直接验收。该例外不覆盖高风险审查、业务逻辑的独立验证或项目要求的检查。

Luna 实施失败时由 Astra 接手。重试附上失败命令、原始输出或审查意见，不原样重派。同一任务合计最多 4 次实施尝试，换模型不重置次数。达到上限后暂停该任务，向用户报告失败记录，由用户决定改方案或拆小任务。

## 其他宿主

OpenCode 等其他宿主（例如 DeepSeek）不默认开启 swarm，也没有固定 worker。用户在这些宿主中显式调用 swarm 时，报告该宿主没有定义固定 worker 并暂停，不自行选择模型。
