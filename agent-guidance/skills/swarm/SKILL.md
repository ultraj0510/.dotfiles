---
name: swarm
description: "把实施交给 worker（Claude 侧按难度分派 Claude Haiku 5.5 与 gpt-6.3-astra 实施、gpt-6.1-terra 接视觉任务、gpt-6.2-sol 或 gpt-6.3-astra 审查，Codex 侧为 gpt-6-luna），主 Agent 负责协调和验收。用于显式调用 swarm、上级指定 swarm 的委派，或全局指令声明默认开启的会话。"
disable-model-invocation: true
---

# Swarm

派发任何任务前，读取 `~/.dotfiles/agent-guidance/swarm.md`，并将 `~` 解析为用户主目录。若文件缺失或无法读取，停止委派并报告阻塞。

## Claude 宿主

主 Agent（Opus）负责拆解、派发、协调和最终验收。实施和审查都交给 worker，主 Agent 的 Claude 额度只用于协调。

简单任务派给 Claude Haiku 5.5：单文件或边界清楚的改动、有现成测试或明确验收命令的任务、资料整理和运行测试。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `claudeAgent`，将 `target.model` 设为 `claude-haiku-5-5`。在 T3 Code 之外，使用 Claude Code 原生 `Agent`，并将 `model` 设为 `haiku`。

难任务派给 Codex 的 `gpt-6.3-astra`，包括跨模块改动、架构或接口设计、根因不明的调试、并发与安全相关代码。无法判断难度时按难任务处理。默认使用 medium，特别复杂时使用 high。Codex 周额度紧张且仍可用时，可改用 `gpt-6.2-sol` 实施，并在回报中说明原因。

在 T3 Code 中派发难任务时，使用 `delegate_task`，将 `target.providerInstanceId` 设为 `codex`，将 `target.model` 设为选定的模型，将 `target.options.reasoningEffort` 设为对应推理档。在 T3 Code 之外，用本机 `codex exec --model <模型> -c model_reasoning_effort="<推理档>"` 派发。

视觉类任务派给 Codex 的 `gpt-6.1-terra`：UI 截图核对、浏览器内的操作验证等需要看界面的工作。Terra 不接其他实施任务。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `codex`，将 `target.model` 设为 `gpt-6.1-terra`。在 T3 Code 之外，用本机 `codex exec --model gpt-6.1-terra` 派发。

worker 完成后另开独立的 Codex 会话审查 diff，确认实现符合任务要求且没有绕过验收。一般改动由 `gpt-6.2-sol` 以 high 推理档审查。跨模块、并发、安全或数据迁移相关的改动由 `gpt-6.3-astra` 以 medium 推理档审查。在 T3 Code 中使用 `delegate_task`，将 `target.providerInstanceId` 设为 `codex`，将 `target.model` 设为 `gpt-6.2-sol` 或 `gpt-6.3-astra`，将 `target.options.reasoningEffort` 设为对应推理档。在 T3 Code 之外，用本机 `codex exec --model <模型> -c model_reasoning_effort="<推理档>"` 派发。仅当一般改动的测试全部通过且 diff 不超过 50 行时，跳过审查，由主 Agent 验收。

同一项目内所有模型合计最多同时运行 3 个实施任务。并行的任务改动的文件必须互不重叠，每个任务使用独立 worktree：在 T3 Code 中将 `delegate_task` 的 `isolation` 设为 `worktree`。不同项目之间可以各自并行。

Haiku 的任务失败或审查不通过时，主 Agent 附上失败命令、原始输出或审查意见，按上述难任务规则重新派发，不让 Haiku 重试。Astra、Sol 或 Terra 的任务失败或审查不通过时，主 Agent 把失败信息附在任务中重派，不原样重派。同一任务最多 4 次实施尝试。达到上限后暂停该任务，向用户报告每次的失败记录，由用户决定改方案或拆小任务。某个模型的两种入口均不可用时，暂停该任务并报告，不换成本节未列出的模型。

## Codex 宿主

优先使用具名 `luna_worker`，并依据当前工具元数据或角色配置确认模型为 `gpt-6-luna` 且满足指定的运行设置。具名角色不可用、设置不符或启动失败时，使用可以明确指定该模型和所需设置的调度入口，并在回报中说明实际入口。无法满足时报告具体限制。遵循共通规则。

## 其他宿主

OpenCode 等其他宿主（例如 DeepSeek）不默认开启 swarm，也没有固定 worker。用户在这些宿主中显式调用 swarm 时，报告该宿主没有定义固定 worker 并暂停，不自行选择模型。
