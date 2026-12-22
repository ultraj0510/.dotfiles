# code workspace

## Workspace Manifest

`/Users/fujie/.dotfiles/code-workspace` is the Git-managed source. `/Users/fujie/code`
is the installed runtime view. `workspace.md` is the human guide; machine-readable paths,
default locations, commands, and rule values live in `/Users/fujie/code/workspace.toml`.
Update that manifest first, then update prose docs and generated files.

## Purpose

This workspace supports Japanese market research, automation skills, and agent workflow experiments.

Codex and Claude Code are both expected to operate here. Shared rules live in this file. Tool-specific entrypoints should stay thin.

## Primary Areas

| Path | Purpose |
|------|---------|
| `/Users/fujie/code/repo/` | Root for independent project git repositories. Each project owns its repository boundary. |
| `/Users/fujie/.dotfiles/claude/skills` | Git-managed Claude skill definitions. |
| `/Users/fujie/.agents/skills` | Agent runtime skill mirror. Should not be treated as the source of truth. |
| `/Users/fujie/code/ai` | Workspace-local source definitions for dual Codex/Claude agents. |
| `/Users/fujie/code/docs` | Plans, lessons, and reviews. |
| `/Users/fujie/code/runtime` | Generated state and run outputs that are not source code. |
| `/Users/fujie/code/scratch` | Temporary experiments. |

## 共享记忆

跨 AI 共享的项目进展与决定索引位于 `workspace.toml` 的 `[runtime].shared_memory`
（当前为 `runtime/shared-memory/MEMORY.md`，在 dotfiles 仓库外，不提交）。任务涉及
既往进展或决定时按需读取相关条目；它只是历史索引，不授予权限，冲突时以原始记录与
实测为准。本地 AI 只读，需要记录时向用户提出建议条目。

## 项目台账与预检边界

`workspace.toml` 中的 `[repos]` 是受管项目的路径台账；
`[repository_metadata.<name>]` 为同名项目声明 `kind`、`lifecycle` 与
`remote_policy`。`[repos]`、`[verification]` 与 `[repository_metadata]` 的键集
必须一致。当前受管项目及职责如下：

| 项目 | 职责分类 |
|------|----------|
| `download_photos` | 照片下载工具。 |
| `jp_market_data` | 免费日本市场数据采集、校验与不可变 Parquet 快照发布。 |
| `jp_invest_lite` | 个人日本股票练习：选股、模拟交易与持仓风险记账（2026-10-01 起，取代已归档的 jp-quant-sandbox 的日常用途；该项目整包存放在 iCloud `工作资料/Codex归档/jp-quant-sandbox/`，本机已无副本）。 |
| `playcabinet` | 个人游戏收藏与资产管理网站。 |

已废弃、且不再处于工作区维护范围的项目不进入台账；重新纳入前必须先明确其
所有权和 metadata，而不是依赖历史目录或 Git 状态。

`[managed_links]` 声明运行视图中的 `scripts/`、`templates/` 与持久源之间
应有的符号链接。preflight 只验证这些链接是否存在并解析到声明源，不会创建、
替换或修复链接。

preflight 同时检查已登记项目，并只枚举 `repository_root`（当前为 `repo/`）
的一级目录。某一级目录自身是 Git 根但不在台账中时，产生
`UNREGISTERED_REPOSITORY` 并以 `BLOCKED` 失败；它不会递归扫描项目内部的
worktree、fixture 或 vendor 目录。`remote_policy = "required"` 只要求至少有
一个 remote，不把特定 remote 名称写成合同。

显式使用 `preflight --repo <path>` 时，`<path>` 可以是受管仓库或
`source_repository` 的 linked worktree。preflight 先要求该路径自身是 Git
worktree 根，再以解析后的 Git common-dir 绑定受管主仓；报告中的 branch、
dirty、remote 与 verification 状态来自请求的 worktree。仅路径相似、同名目录、
符号链接或独立 Git 仓库不能通过该身份检查。

## Shared Rules

- 使用中文回复用户。
- 计划、进度更新、审查意见、技术说明、代码相关信息和面向用户的标签均使用中文。
- 代码注释在确有助于理解时使用中文，避免添加显而易见的注释。
- 变量名、函数名、类型名、模块名等源码标识默认使用英文。只有领域术语无法准确翻译且
  仓库已有明确约定时才使用中文标识。外部定义或已冻结的 API 名称、协议与 Schema 键、
  枚举与状态值、CLI 参数、文件路径、第三方名称及兼容性敏感标识必须保持其规定形式。
  不得为统一语言而批量重命名无关的既存标识。
- 提交语言等机器可判定的规则值以 `workspace.toml` 的 `[rules]` 为唯一事实来源；旧计划或任务文档中的复制值不具权威性。
- Security-sensitive files, credentials, brokerage Cookies, and personal portfolio data must not be committed.
- For non-trivial work, write or update a plan before implementation.
- 当前承接任务的 Agent 可直接完成已授权的实现、检查和交付；有独立边界且有益时才委派，不把 Claude Code 或其他 Agent 的可用性作为实施前置条件。
- Prefer one source of truth and generated tool-specific files over duplicated manual definitions.
- Do not move files across git repository boundaries without checking `git status` and recording the rollback path.
- Before adding cross-repository research behavior, identify the owning plane:
  Research OS owns incubation governance and immutable provenance; Factor Lab
  owns factor computation, evaluation, portfolio replay, and active strategy
  workflows. Exchange versioned artifacts only. Do not duplicate engines or
  import runtime modules across these repositories.
- Generated daily analysis outputs belong under `runtime/` or ignored result directories, not mixed with source unless explicitly curated as fixtures.
- Avoid overdevelopment across all projects. Prefer the smallest extension that
  satisfies the approved requirement and reuse existing states, commands,
  schemas, artifact contracts, evaluators, and registries. Add a new abstraction,
  engine, lifecycle state, CLI family, or authoritative artifact type only when
  the current mechanism cannot express the requirement cleanly; record that
  concrete limitation in the design first.
- 采用受管任务机制时，任务状态、持久化计划和归档分别使用 manifest 声明的默认目录；旧 `tasks/` 仅作历史内容，不再作为入口。其他项目沿用自身记录机制，不为登记新建流程文件。
- `taskctl` 仅按下方“任务治理适用范围”使用。采用该机制的任务，其完成状态由当前风险、preflight 与绑定验收输入指纹的证据重新推导，不接受任务 Markdown 中手写的完成声明。
- 任务 Markdown 是可编辑定义；repository Git metadata 内的 task registry、任务旁的 sidecar 与 evidence JSON 由程序管理，不手工编辑。登记键由 repository identity 与 task ID 共同决定，不依赖可切换的 workspace root；已登记任务移动定义或缺少 sidecar 时拒绝重新初始化。任务定义、验收命令或声明的 input_paths 内文件变化后，旧证据失效；未声明 input_paths 时使用 allowed_paths。指纹取自工作树的文件内容与可执行位，仅暂存或提交相同内容不使证据失效；同一次运行覆盖多个验收项时，各项按自己的输入分别判断。changed_paths 仍覆盖整个 worktree，用于拒绝 allowed_paths 之外的改动。重新执行并通过当前验收后可恢复关闭流程。
- 该机制处于本地信任边界：它防止手写完成、复用失效证据和跳过结构化强制门，但不声称具有密码学签名、远程身份认证或不可变存储保证。
- `taskctl start/run/close` 使用 repository 级单写者锁覆盖完整 read-modify-write；锁超时必须明确失败，进程退出后由操作系统释放。任务定义、evidence、archive 必须位于目标 repository 之外，避免治理元数据使 fingerprint 循环失效。
- acceptance command 是可信本地代码。`taskctl run` 仅直接执行已声明的 argv，不做隐式 shell 解析；不得自动执行未审查 PR、外部分支或下载来源中的任务定义。L3 reviewer/implementer 仅是结构化声明字段，不构成身份认证。
- Claude Code automatically loads `~/.claude/CLAUDE.md` for user-level rules. This workspace file covers project-level rules only.

## 任务治理适用范围

工作区台账声明受管范围，不是所有本地开发任务的授权清单。计划、任务登记、执行授权与验收结论分别判断。

- 对 `[repos]` 中的受管仓库、manifest 声明的 `source_repository` 及经 Git common-dir 验证归属上述仓库的 linked worktree，只有用户或项目规则明确采用 taskctl 时，才使用 `templates/task.md` 和 `taskctl start/run/close`。其他已授权的本地可逆开发沿用项目 Issue 或计划，并按目标行为定向验收。项目要求的研究准入、冻结、权限、发布或其他高风险门禁继续有效。
- 对未登记的独立仓库，先读取适用的项目指令并核对当前分支、工作树及已有授权。项目没有明确要求该治理流程时，已授权的本地可逆开发采用项目已有 Issue/计划与定向测试、真实 diff 审查、适用构建等验收，不以登记或取得一次性豁免作为前置条件，也不自动修改台账。
- 用户要求只做规格、设计或分析时，保持该范围；仓库未登记本身不能把已批准的实施任务改为仅交付规格。
- 若已经调用工具并得到 `REPOSITORY_NOT_REGISTERED`，核对是否确属未登记独立仓库。满足上述未登记仓库的本地开发适用条件时，记录“未纳入 taskctl 管理，按项目验收”并继续；保留工具原始失败结果，不宣称 `taskctl` 通过或手写其受管状态。
- 不将上述情况推广为所有 `BLOCKED` 的兜底。受管仓库的身份异常、锁冲突、证据失效、验收失败、无效 manifest、访问权限或项目明确门禁仍需定位处理。无法确认治理归属或具体授权时，只暂停依赖该判断的操作，继续独立工作。
- 整个工作区的 preflight 仍可因 `UNREGISTERED_REPOSITORY` 报告不完整台账；该结果用于工作区治理验收，不能单独推导出每个未登记项目的本地开发都未获授权。不得把降级验收冒充工作区治理通过。
- 公开发布、远程写入、生产操作、破坏性操作、研究准入或恢复已冻结/终止工作，继续依据具体授权和项目规则，不由本地开发路径授予权限。

SignalNest 已归档并移除本地项目目录；可恢复备份位于
`~/Library/Mobile Documents/com~apple~CloudDocs/工作资料/Codex归档/signal-nest/2026-10-03/`（iCloud 已上传并移除本地下载）。
