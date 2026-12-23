# Matt Pocock Skills 的缺省约定

优先沿用项目约定及当前会话决定。按任务选择下列内容，缺少文件不阻塞工作。

## 工单与规格（按需读取 docs/agents/issue-tracker.md）

任务跟踪沿用项目已有 Issue 或本地记录。尚无约定且当前任务确实需要持久化规格或工单时，默认采用 `.scratch/<feature>/spec.md` 与 `.scratch/<feature>/issues/<NN>-<slug>.md`；普通任务保留会话计划即可。Git 远端的存在不等于选择了远程 Issue 跟踪器，远程写入仍按已有授权边界判断。

## 分诊（按需读取 docs/agents/triage-labels.md）

仅在使用 `triage` 时解析标签映射；优先沿用项目映射，未定义时五个角色使用同名标签：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。本地工单以 `Status:` 记录状态；状态或标签本身不授予执行权限。

## 领域建模（按需读取 docs/agents/domain.md）

领域文档沿用现有布局，按任务读取相关 `CONTEXT.md`、`CONTEXT-MAP.md` 和 ADR。没有既有布局时采用根目录 `CONTEXT.md` 与 `docs/adr/`，仅在实际形成术语或决策时创建；文件缺失不阻塞工作，也不自动搭建多上下文结构。

## 项目配置与审查

这些缺省约定无需在每个项目重复初始化。用户要求项目级配置或切换跟踪器时，再调用 `setup-matt-pocock-skills` 并记录项目差异；使用其他技能时，缺少 `docs/agents/` 不单独触发 setup。Skill 的代码审阅与现有 `using-simplify` 收尾复用同一 diff 和已有验证，补足实际缺口即可。
