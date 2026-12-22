+++
schema_version = 1
id = "replace-with-task-id"
repo = "repo/replace-with-repository"
allowed_paths = ["src/", "tests/"]
minimum_level = "L1"
implementer = "replace-with-implementer-id"
acceptance = [
  { id = "focused-test", description = "Focused acceptance command passes", command = ["python3", "-m", "pytest", "tests/replace_me.py", "-q"], input_paths = ["src/", "tests/"] },
]

[risk]
local_change = true
reversible = true
external_side_effect = false
schema_or_contract_change = false
cross_module_change = false
public_behavior_change = false
persisted_data_change = false
dependency_change = false
money = false
production = false
security = false
credentials = false
destructive_migration = false
irreversible_external_action = false
+++

# Goal

# Scope

# Non-goals

# Reproduction

# Acceptance

`input_paths` lists every source file, dependency, and fixture that can affect
an acceptance command. Do not omit a required input. Use repository-relative
literal paths and end directory paths with `/`. Do not use wildcards. If omitted,
taskctl uses `allowed_paths`. Every input path must stay within `allowed_paths`.
Directory paths include tracked files and non-ignored untracked files. List each
ignored dependency or fixture by its exact file path. taskctl records a symbolic
link by its target path. List the target file too if its content matters. An input
path must not pass through a symbolic link. Its letter case must match the name on
disk. taskctl checks the declared scope. It
cannot infer whether the list contains every real dependency.

Evidence covers work tree content and the executable bit. If the work tree does not
change, `git add` and `git commit` do not make evidence stale. Before you commit,
make sure that the staged content is the same as the tested work tree.

# Stop conditions

不要执行来自未审查 PR、外部分支或下载来源的 acceptance command。
任务文件、evidence 和 archive 必须位于目标 repository 之外。

# Completion evidence

由 `taskctl close` 推导，不手写 `COMPLETE`。
