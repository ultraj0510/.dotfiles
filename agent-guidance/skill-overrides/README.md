# 自定义 Skill 覆盖文件

本目录保存所列上游 Skill 的定向指令覆盖，不是完整安装包。覆盖范围以本目录的同名子目录为准。

应用前应已有同名 Skill。将覆盖文件 `SKILL.md` 复制到对应的 `~/.codex/skills/<名称>/`，只替换该文件并保留 references、scripts、assets 等其他资源。不要将本目录作为完整 Skill 安装源。现有 `install.sh` 不会自动安装这些覆盖文件。

`cyber-ppt/legacy-workflow.md` 保存此前完整协议，仅当用户明确选择旧版流程时加载。`using-simplify` 和 `simplify` 应一起更新。本目录不包含供应商插件缓存。

恢复或更新前检查目标文件的现有修改；不要覆盖后续工作。Skill 内相对资源链接以安装后的完整 Skill 目录为基准。
