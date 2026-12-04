---
name: swarm
description: "把实施交给 worker（Claude 侧由 gpt-6.2-sol 出方案、Claude Sonnet 5.5 审查、Claude Haiku 5.5 与 gpt-6-luna 实施，Codex 侧为 gpt-6-luna），主 Agent 负责协调和验收。用于显式调用 swarm、上级指定 swarm 的委派，或全局指令声明默认开启的会话。"
disable-model-invocation: true
---

# Swarm

派发任何任务前，读取 `~/.dotfiles/agent-guidance/swarm.md`，并将 `~` 解析为用户主目录。若文件缺失或无法读取，停止委派并报告阻塞。

## Claude 宿主

主 Agent（Opus）负责拆解、派发、协调和最终验收。各模型角色固定，不按任务难度换人。

Codex 的 `gpt-6.2-sol` 只当顾问，不做实施，也不做审查。每个任务开工前，Sol 读相关代码，产出改动方案和验收测试或明确的验收命令。实施失败时，Sol 按下文规则诊断根因。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `codex`，将 `target.model` 设为 `gpt-6.2-sol`。在 T3 Code 之外，用本机 `codex exec --model gpt-6.2-sol` 派发。

worker 完成后，由 Claude Sonnet 5.5 审查 diff，确认实现符合 Sol 的方案且没有绕过验收。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `claudeAgent`，将 `target.model` 设为 `claude-sonnet-5-5`。在 T3 Code 之外，使用 Claude Code 原生 `Agent`，并将 `model` 设为 `sonnet`。

单文件的机械改动，主 Agent 能直接写清改动和验收命令时，跳过 Sol 的方案和 Sonnet 的审查，由主 Agent 验收。

实施由两个 worker 分工。Claude Haiku 5.5 接机械性实施：按方案改配置或单个文件、运行测试、资料整理。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `claudeAgent`，将 `target.model` 设为 `claude-haiku-5-5`。在 T3 Code 之外，使用 Claude Code 原生 `Agent`，并将 `model` 设为 `haiku`。

`gpt-6-luna` 接需要多想一步的实施：多文件改动、需要自己补测试的功能、按诊断修复。首次派发使用 medium 推理档，重试时升到 high。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `codex`，将 `target.model` 设为 `gpt-6-luna`，将 `target.options.reasoningEffort` 设为 `medium` 或 `high`。在 T3 Code 之外，用本机 `codex exec --model gpt-6-luna -c model_reasoning_effort="medium"` 派发，重试时把 `medium` 换成 `high`。

派给 Luna 的任务必须写明要读和要改的文件，范围控制在一次会话能完成的大小。主 Agent 预计任务需要通读大量文件或跨越多个模块时，先拆成更小的任务再派发。

worker 失败或 Sonnet 审查不通过时，主 Agent 把失败命令、原始输出或审查意见附在任务中重派，不原样重派。重派时可以换成另一个实施 worker。第 2 次失败后，主 Agent 请 Sol 诊断一次根因，之后的重试都附上该诊断。同一任务最多 4 次实施尝试。达到上限后暂停该任务，向用户报告每次的失败记录和 Sol 的诊断，由用户决定改方案、拆小任务或破例让 Sol 实施。某个模型的两种入口均不可用时，暂停该任务并报告，不换成本节未列出的模型。

## Codex 宿主

优先使用具名 `luna_worker`，并依据当前工具元数据或角色配置确认模型为 `gpt-6-luna` 且满足指定的运行设置。具名角色不可用、设置不符或启动失败时，使用可以明确指定该模型和所需设置的调度入口，并在回报中说明实际入口。无法满足时报告具体限制。遵循共通规则。

## 其他宿主

OpenCode 等其他宿主（例如 DeepSeek）不默认开启 swarm，也没有固定 worker。用户在这些宿主中显式调用 swarm 时，报告该宿主没有定义固定 worker 并暂停，不自行选择模型。
