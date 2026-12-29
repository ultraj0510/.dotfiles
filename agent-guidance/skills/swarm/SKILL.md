---
name: swarm
description: "显式调用 swarm 时遵循全局「模型与协作」的分工、额度路由和独立审查要求。"
disable-model-invocation: true
---

# Swarm

派发任何任务前，读取 `~/.dotfiles/agent-guidance/swarm.md`，并将 `~` 解析为用户主目录。若文件缺失或无法读取，停止委派并报告阻塞。

## Codex 与 Claude 宿主

按 `~/.dotfiles/agent-guidance/personal-workstyle.md` 的「模型与协作」分工。主 Agent 可直接实施，也可按独立边界派发。用户明确指定只协调时，实施全部交给 worker。

在 T3 Code 中遵循宿主委派规则和全局「模型与协作」。模型、档位、实施者排除和待审条件均以该节为准。独立方案和审查使用不继承主会话历史的新任务。并行写入用 `isolation: "worktree"`。

T3 之外，机械任务在 Codex 优先用 `luna_worker`（`gpt-6-luna`）。仅使用宿主允许且能明确选择所需模型的入口。无法独立派发时报告缺口，继续可独立完成的工作。

一般改动测试全部通过且 diff 不超过 50 行时，可由主 Agent 直接验收。该例外不覆盖高风险审查、业务逻辑的独立验证或项目要求的检查。

Luna 实施失败时由 Astra 接手。重试附上失败命令、原始输出或审查意见，不原样重派。同一任务合计最多 4 次实施尝试，换模型不重置次数。达到上限后暂停该任务，向用户报告失败记录，由用户决定改方案或拆小任务。

## 其他宿主

OpenCode 等其他宿主（例如 DeepSeek）不默认开启 swarm，也没有固定 worker。用户在这些宿主中显式调用 swarm 时，报告该宿主没有定义固定 worker 并暂停，不自行选择模型。
