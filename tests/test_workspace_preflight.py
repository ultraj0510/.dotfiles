import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "code-workspace" / "ai" / "checks" / "check_workspace.py"
PREFLIGHT = ROOT / "code-workspace" / "scripts" / "preflight"
INSTALL_LINKS = ROOT / "code-workspace" / "scripts" / "install-links"


def load_checker():
    spec = importlib.util.spec_from_file_location("workspace_preflight", CHECKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(*args, cwd=None, check=True, env=None):
    return subprocess.run(
        args,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=check,
        env=env,
    )


def write_executable(path, contents):
    path.write_text("#!/bin/sh\n" + contents)
    path.chmod(0o755)
    return path


def git(path, *args):
    return run("git", *args, cwd=path).stdout.strip()


def init_repo(path, *, commit=True):
    path.mkdir(parents=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "preflight@example.invalid")
    git(path, "config", "user.name", "Preflight Test")
    if commit:
        (path / "tracked.txt").write_text("base\n")
        git(path, "add", "tracked.txt")
        git(path, "commit", "-qm", "base")
    return path


def create_install_source(tmp_path):
    source = init_repo(tmp_path / "persistent source", commit=False)
    workspace = source / "code-workspace"
    scripts = workspace / "scripts"
    templates = workspace / "templates"
    scripts.mkdir(parents=True)
    templates.mkdir()
    shutil.copy2(INSTALL_LINKS, scripts / "install-links")
    (workspace / "workspace.toml").write_text(
        "[workspace]\n"
        f"source_repository = {json.dumps(str(source.resolve()))}\n"
    )
    git(source, "add", "code-workspace")
    git(source, "commit", "-qm", "test source")

    return source


def write_manifest(tmp_path, repos, verification=None, metadata=None, links=None):
    runtime = tmp_path / "runtime view"
    source = tmp_path / "dotfiles source"
    source_workspace = source / "code-workspace"
    source_workspace.mkdir(parents=True)
    runtime.mkdir(exist_ok=True)
    (runtime / "workspace.md").write_text("guide\n")
    for relative in ("runtime/tasks", "docs/plans", "docs/archive"):
        (runtime / relative).mkdir(parents=True)
    (runtime / "docs/lessons.md").write_text("lessons\n")
    repository_root = runtime / "repo"
    repository_root.mkdir(exist_ok=True)
    if links is None:
        links = {
            "scripts": {"path": "scripts", "source": "code-workspace/scripts"},
            "templates": {"path": "templates", "source": "code-workspace/templates"},
        }
    for link in links.values():
        target = runtime / link["path"]
        source_path = source / link["source"]
        target.parent.mkdir(parents=True, exist_ok=True)
        source_path.mkdir(parents=True, exist_ok=True)
        target.symlink_to(source_path)

    repo_lines = "\n".join(
        f'{name} = "{path.relative_to(runtime).as_posix()}"'
        for name, path in repos.items()
    )
    if verification is None:
        verification = {
            name: {"test_command": ["git", "status"], "verify_command": ["git", "status"]}
            for name in repos
        }
    if metadata is None:
        metadata = {
            name: {"kind": "test", "lifecycle": "active", "remote_policy": "optional"}
            for name in repos
        }
    verification_lines = []
    for name, commands in verification.items():
        verification_lines.extend(
            [
                f"[verification.{name}]",
                f'test_command = {json.dumps(commands["test_command"])}',
                f'verify_command = {json.dumps(commands["verify_command"])}',
                "",
            ]
        )
    metadata_lines = []
    for name, values in metadata.items():
        metadata_lines.extend(
            [
                f"[repository_metadata.{name}]",
                f'kind = {json.dumps(values["kind"])}',
                f'lifecycle = {json.dumps(values["lifecycle"])}',
                f'remote_policy = {json.dumps(values["remote_policy"])}',
                "",
            ]
        )
    link_lines = "\n".join(
        f'{name} = {{ path = {json.dumps(link["path"])}, source = {json.dumps(link["source"]) } }}'
        for name, link in links.items()
    )

    manifest = source_workspace / "workspace.toml"
    manifest.write_text(
        f'''[workspace]
root = "{runtime}"
runtime_view = "{runtime}"
source_repository = "{source}"
repository_root = "repo"
human_documentation = "workspace.md"
default_task_dir = "runtime/tasks"
default_plan_dir = "docs/plans"
default_archive_dir = "docs/archive"
default_lessons_file = "docs/lessons.md"

[managed_links]
{link_lines}

[rules]
commit_language = "zh"

[repos]
{repo_lines}

{"\n".join(verification_lines)}
{"\n".join(metadata_lines)}'''
    )
    os.symlink(manifest, runtime / "workspace.toml")
    return runtime / "workspace.toml"


def test_report_schema_and_renderers_share_one_result(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})

    report = checker.build_report(manifest)
    rendered = checker.render_human(report)
    encoded = json.loads(checker.render_json(report))

    assert list(report) == [
        "schema_version",
        "status",
        "workspace",
        "repositories",
        "artifacts",
        "findings",
    ]
    assert report["schema_version"] == 1
    assert encoded == report
    assert f"status={report['status']}" in rendered
    assert [item["code"] for item in encoded["findings"]] == [
        item["code"] for item in report["findings"]
    ]


def test_legacy_checker_defaults_to_manifest_beside_its_implementation():
    checker = load_checker()
    args = checker.parse_args([])

    assert args.manifest == ROOT / "code-workspace" / "workspace.toml"


@pytest.mark.parametrize(
    ("status", "expected"),
    [("PASS", 0), ("WARN", 1), ("BLOCKED", 2), ("ERROR", 3)],
)
def test_status_exit_code_contract(status, expected):
    checker = load_checker()
    assert checker.exit_code(status) == expected


def test_final_status_uses_deterministic_highest_severity():
    checker = load_checker()
    warn = checker.make_finding("WARN_TEST", "WARN", "test", "warn")
    blocked = checker.make_finding("BLOCK_TEST", "BLOCKED", "test", "blocked")
    error = checker.make_finding("ERROR_TEST", "ERROR", "test", "error")

    assert checker.evaluate_report({}, [], [warn])["status"] == "WARN"
    assert checker.evaluate_report({}, [], [warn, blocked])["status"] == "BLOCKED"
    assert checker.evaluate_report({}, [], [error, warn, blocked])["status"] == "ERROR"


def test_collect_repository_clean_dirty_staged_unstaged_and_untracked(tmp_path):
    checker = load_checker()
    repo = init_repo(tmp_path / "repo with spaces")

    clean = checker.collect_repository("sample", repo, {})
    assert clean["dirty"] is False
    assert clean["staged"] == []
    assert clean["unstaged"] == []
    assert clean["untracked"] == []

    (repo / "tracked.txt").write_text("unstaged\n")
    (repo / "staged.txt").write_text("staged\n")
    (repo / "untracked.txt").write_text("untracked\n")
    git(repo, "add", "staged.txt")
    dirty = checker.collect_repository("sample", repo, {})

    assert dirty["dirty"] is True
    assert dirty["staged"] == ["staged.txt"]
    assert dirty["unstaged"] == ["tracked.txt"]
    assert dirty["untracked"] == ["untracked.txt"]


def test_non_executable_verification_command_is_unavailable(tmp_path):
    checker = load_checker()
    repo = init_repo(tmp_path / "repo")
    command = repo / "verify"
    command.write_text("#!/bin/sh\n")

    facts = checker.collect_repository(
        "sample",
        repo,
        {"test_command": ["./verify"], "verify_command": []},
    )

    assert facts["verification"]["test_command_exists"] is False


def test_managed_links_must_exist_and_resolve_to_persistent_source(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})

    (runtime / "scripts").unlink()
    missing = checker.build_report(manifest)

    assert missing["workspace"]["managed_links"] == [
        {
            "path": "scripts",
            "source": "code-workspace/scripts",
            "status": "MISSING",
        },
        {
            "path": "templates",
            "source": "code-workspace/templates",
            "status": "VALID",
        },
    ]
    assert "MANAGED_LINK_MISSING" in {item["code"] for item in missing["findings"]}

    (runtime / "scripts").symlink_to(runtime / "workspace.md")
    invalid = checker.build_report(manifest)

    assert "MANAGED_LINK_INVALID" in {item["code"] for item in invalid["findings"]}


def test_managed_links_reject_intermediate_symlink_escapes(tmp_path):
    checker = load_checker()
    target_root = tmp_path / "target escape"
    target_runtime = target_root / "runtime view"
    target_repo = init_repo(target_runtime / "repo" / "sample")
    target_manifest = write_manifest(
        target_root,
        {"sample": target_repo},
        links={
            "scripts": {
                "path": "target-parent/scripts",
                "source": "code-workspace/scripts",
            }
        },
    )
    target_source = target_root / "dotfiles source" / "code-workspace" / "scripts"
    target_link = target_runtime / "target-parent" / "scripts"
    target_link.unlink()
    (target_runtime / "target-parent").rmdir()
    outside_target = target_root / "outside target"
    outside_target.mkdir()
    (outside_target / "scripts").symlink_to(target_source)
    (target_runtime / "target-parent").symlink_to(outside_target)

    target_report = checker.build_report(target_manifest)

    assert target_report["workspace"]["managed_links"][0]["status"] == "INVALID"
    assert "MANAGED_LINK_INVALID" in {item["code"] for item in target_report["findings"]}

    source_root = tmp_path / "source escape"
    source_runtime = source_root / "runtime view"
    source_repo = init_repo(source_runtime / "repo" / "sample")
    source_manifest = write_manifest(
        source_root,
        {"sample": source_repo},
        links={
            "scripts": {
                "path": "scripts",
                "source": "code-workspace/source-parent/scripts",
            }
        },
    )
    source_parent = source_root / "dotfiles source" / "code-workspace" / "source-parent"
    (source_parent / "scripts").rmdir()
    source_parent.rmdir()
    outside_source = source_root / "outside source"
    (outside_source / "scripts").mkdir(parents=True)
    source_parent.symlink_to(outside_source)

    source_report = checker.build_report(source_manifest)

    assert source_report["workspace"]["managed_links"][0]["status"] == "INVALID"
    assert "MANAGED_LINK_INVALID" in {item["code"] for item in source_report["findings"]}


def test_unregistered_direct_repository_is_blocked(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    unregistered = init_repo(runtime / "repo" / "unregistered")

    report = checker.build_report(manifest)

    finding = next(
        item for item in report["findings"] if item["code"] == "UNREGISTERED_REPOSITORY"
    )
    assert finding["severity"] == "BLOCKED"
    assert finding["details"] == {"path": str(unregistered)}


def test_explicit_registered_linked_worktree_uses_requested_checkout(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    primary = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": primary})
    linked = tmp_path / "linked sample"
    git(
        primary,
        "worktree",
        "add",
        "-b",
        "feature/linked-preflight",
        str(linked),
        "HEAD",
    )
    (linked / "worktree-only.txt").write_text("dirty\n")

    report = checker.build_report(manifest, linked)

    assert "REPOSITORY_NOT_REGISTERED" not in {
        item["code"] for item in report["findings"]
    }
    assert report["workspace"]["scanned_repositories"] == ["sample"]
    assert len(report["repositories"]) == 1
    repository = report["repositories"][0]
    assert repository["path"] == str(linked.resolve())
    assert repository["branch"] == "feature/linked-preflight"
    assert repository["dirty"] is True
    assert repository["untracked"] == ["worktree-only.txt"]


def test_explicit_workspace_source_linked_worktree_is_accepted(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    primary = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": primary})
    source = manifest.resolve().parents[1]
    git(source, "init", "-q")
    git(source, "config", "user.email", "preflight@example.invalid")
    git(source, "config", "user.name", "Preflight Test")
    git(source, "remote", "add", "origin", "https://example.invalid/source.git")
    git(source, "add", ".")
    git(source, "commit", "-qm", "source")
    linked = tmp_path / "linked source"
    git(
        source,
        "worktree",
        "add",
        "-b",
        "feature/source-preflight",
        str(linked),
        "HEAD",
    )

    report = checker.build_report(manifest, linked)

    assert "REPOSITORY_NOT_REGISTERED" not in {
        item["code"] for item in report["findings"]
    }
    assert report["workspace"]["scanned_repositories"] == [
        "workspace_source"
    ]
    assert report["repositories"][0]["path"] == str(linked.resolve())
    assert report["repositories"][0]["branch"] == "feature/source-preflight"


def test_explicit_unrelated_repository_remains_blocked(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    registered = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": registered})
    unrelated = init_repo(tmp_path / "unrelated")

    report = checker.build_report(manifest, unrelated)

    finding = next(
        item
        for item in report["findings"]
        if item["code"] == "REPOSITORY_NOT_REGISTERED"
    )
    assert finding["severity"] == "BLOCKED"
    assert finding["subject"] == str(unrelated)
    assert report["repositories"] == []


def test_repository_discovery_does_not_recurse_or_scan_outside_root(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    nested = init_repo(runtime / "repo" / "container" / "nested")
    outside = init_repo(runtime / "outside")

    report = checker.build_report(manifest)

    assert "UNREGISTERED_REPOSITORY" not in {item["code"] for item in report["findings"]}
    encoded = json.dumps(report)
    assert str(nested) not in encoded
    assert str(outside) not in encoded


def test_target_preflight_ignores_unrelated_unregistered_repository(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    target = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": target})
    unrelated = init_repo(runtime / "repo" / "unregistered")

    targeted = checker.build_report(manifest, target)
    workspace = checker.build_report(manifest)

    assert targeted["status"] != "BLOCKED"
    assert not any(
        finding["code"] == "UNREGISTERED_REPOSITORY"
        for finding in targeted["findings"]
    )
    assert str(unrelated.resolve()) in targeted["workspace"]["unregistered_repositories"]
    assert workspace["status"] == "BLOCKED"
    assert any(
        finding["code"] == "UNREGISTERED_REPOSITORY"
        and finding["details"]["path"] == str(unrelated.resolve())
        for finding in workspace["findings"]
    )


def test_repository_root_symlink_escape_is_blocked_without_running_git_outside_runtime(
    tmp_path, monkeypatch
):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    outside = tmp_path / "outside repository root"
    init_repo(outside / "unregistered")
    (runtime / "escaped-root").symlink_to(outside)
    source_manifest = manifest.resolve()
    source_manifest.write_text(
        source_manifest.read_text().replace(
            'repository_root = "repo"',
            'repository_root = "escaped-root"',
        ).replace('sample = "repo/sample"', 'sample = "escaped-root/sample"')
    )
    git_calls = []
    original_run_git = checker.run_git

    def record_git_call(repo_path, *args, **kwargs):
        git_calls.append(Path(repo_path).resolve())
        return original_run_git(repo_path, *args, **kwargs)

    monkeypatch.setattr(checker, "run_git", record_git_call)

    report = checker.build_report(manifest)

    finding = next(
        item for item in report["findings"] if item["code"] == "REPOSITORY_ROOT_INVALID"
    )
    assert finding["details"] == {"path": "escaped-root"}
    assert report["status"] == "BLOCKED"
    assert git_calls == []


@pytest.mark.parametrize(
    "registered_path",
    [
        '"/absolute/repository"',
        '"repo/../outside"',
        '"repo/sample/nested"',
    ],
)
def test_repository_registry_paths_must_be_direct_children_of_repository_root(
    tmp_path, registered_path
):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    source_manifest = manifest.resolve()
    source_manifest.write_text(
        source_manifest.read_text().replace(
            'sample = "repo/sample"', f"sample = {registered_path}"
        )
    )

    report = checker.build_report(manifest)

    assert report["status"] == "ERROR"
    assert [item["code"] for item in report["findings"]] == ["MANIFEST_INVALID"]


def test_repository_symlink_escape_is_blocked_without_running_git_outside_root(
    tmp_path, monkeypatch
):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    registered = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": registered})
    outside = init_repo(tmp_path / "outside")
    shutil.rmtree(registered)
    registered.symlink_to(outside)
    git_calls = []
    original_run_git = checker.run_git

    def record_git_call(repo_path, *args, **kwargs):
        git_calls.append(Path(repo_path).resolve())
        return original_run_git(repo_path, *args, **kwargs)

    monkeypatch.setattr(checker, "run_git", record_git_call)

    report = checker.build_report(manifest)

    assert report["status"] == "BLOCKED"
    assert "REPOSITORY_PATH_INVALID" in {item["code"] for item in report["findings"]}
    assert git_calls == []


def test_required_remote_is_blocked_and_optional_remote_is_allowed(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    required = init_repo(runtime / "repo" / "required")
    optional = init_repo(runtime / "repo" / "optional")
    manifest = write_manifest(
        tmp_path,
        {"required": required, "optional": optional},
        metadata={
            "required": {"kind": "test", "lifecycle": "active", "remote_policy": "required"},
            "optional": {"kind": "test", "lifecycle": "active", "remote_policy": "optional"},
        },
    )

    report = checker.build_report(manifest)

    assert [
        item["subject"]
        for item in report["findings"]
        if item["code"] == "REPOSITORY_REQUIRED_REMOTE_MISSING"
    ] == ["required"]


def test_upstream_remote_satisfies_required_policy(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    remote = tmp_path / "remote.git"
    run("git", "init", "--bare", "-q", str(remote))
    git(repo, "remote", "add", "upstream", str(remote))
    git(repo, "push", "-qu", "upstream", "HEAD")
    manifest = write_manifest(
        tmp_path,
        {"sample": repo},
        metadata={
            "sample": {"kind": "test", "lifecycle": "active", "remote_policy": "required"}
        },
    )

    report = checker.build_report(manifest)

    assert report["repositories"][0]["remotes"] == ["upstream"]
    assert "REPOSITORY_REQUIRED_REMOTE_MISSING" not in {
        item["code"] for item in report["findings"]
    }


def test_empty_verification_commands_are_silent(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(
        tmp_path,
        {"sample": repo},
        verification={"sample": {"test_command": [], "verify_command": []}},
    )

    report = checker.build_report(manifest)

    assert {item["code"] for item in report["findings"]}.isdisjoint(
        {"TEST_COMMAND_UNAVAILABLE", "VERIFY_COMMAND_UNAVAILABLE"}
    )


@pytest.mark.parametrize(
    "metadata",
    [
        {"kind": "test", "lifecycle": "invalid", "remote_policy": "optional"},
        {"kind": "test", "lifecycle": "active", "remote_policy": "invalid"},
    ],
)
def test_invalid_repository_metadata_is_manifest_error(tmp_path, metadata):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo}, metadata={"sample": metadata})

    report = checker.build_report(manifest)

    assert report["status"] == "ERROR"
    assert [item["code"] for item in report["findings"]] == ["MANIFEST_INVALID"]


@pytest.mark.parametrize(
    "metadata",
    [
        {"kind": "test", "lifecycle": ["active"], "remote_policy": "optional"},
        {"kind": "test", "lifecycle": "active", "remote_policy": ["optional"]},
    ],
)
def test_array_repository_metadata_enums_are_manifest_errors(tmp_path, metadata):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo}, metadata={"sample": metadata})

    report = checker.build_report(manifest)

    assert report["status"] == "ERROR"
    assert [item["code"] for item in report["findings"]] == ["MANIFEST_INVALID"]


def test_scalar_verification_entry_is_manifest_error(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    source_manifest = manifest.resolve()
    content = source_manifest.read_text()
    start = content.index("[verification.sample]")
    end = content.index("[repository_metadata.sample]")
    source_manifest.write_text(
        content[:start] + "[verification]\nsample = 1\n\n" + content[end:]
    )

    report = checker.build_report(manifest)

    assert report["status"] == "ERROR"
    assert [item["code"] for item in report["findings"]] == ["MANIFEST_INVALID"]


def test_collect_repository_ahead_and_behind(tmp_path):
    checker = load_checker()
    remote = tmp_path / "remote.git"
    run("git", "init", "--bare", "-q", str(remote))
    seed = init_repo(tmp_path / "seed")
    git(seed, "remote", "add", "origin", str(remote))
    git(seed, "push", "-qu", "origin", "HEAD")
    branch = git(seed, "branch", "--show-current")

    peer = tmp_path / "peer"
    run("git", "clone", "-q", str(remote), str(peer))
    git(peer, "config", "user.email", "preflight@example.invalid")
    git(peer, "config", "user.name", "Preflight Test")
    (peer / "peer.txt").write_text("peer\n")
    git(peer, "add", "peer.txt")
    git(peer, "commit", "-qm", "peer")
    git(peer, "push", "-q")

    (seed / "local.txt").write_text("local\n")
    git(seed, "add", "local.txt")
    git(seed, "commit", "-qm", "local")
    git(seed, "fetch", "-q", "origin")
    facts = checker.collect_repository("sample", seed, {})

    assert facts["branch"] == branch
    assert facts["upstream"] == f"origin/{branch}"
    assert facts["ahead"] == 1
    assert facts["behind"] == 1


def test_collect_repository_without_upstream_and_detached_head(tmp_path):
    checker = load_checker()
    repo = init_repo(tmp_path / "repo")

    no_upstream = checker.collect_repository("sample", repo, {})
    assert no_upstream["upstream"] is None
    assert no_upstream["ahead"] is None
    assert no_upstream["behind"] is None

    git(repo, "checkout", "-q", "--detach")
    detached = checker.collect_repository("sample", repo, {})
    assert detached["detached"] is True
    assert detached["branch"] is None


def test_missing_and_non_git_repository_are_findings(tmp_path):
    checker = load_checker()
    missing = checker.collect_repository("missing", tmp_path / "missing", {})
    plain = tmp_path / "plain"
    plain.mkdir()
    non_git = checker.collect_repository("plain", plain, {})

    assert missing["collection_status"] == "MISSING"
    assert non_git["collection_status"] == "NOT_GIT"
    report = checker.evaluate_report({}, [missing, non_git])
    assert report["status"] == "BLOCKED"
    assert {item["code"] for item in report["findings"]} == {
        "REPOSITORY_PATH_MISSING",
        "REPOSITORY_NOT_GIT",
    }


def test_nested_directory_is_not_accepted_as_repository_root(tmp_path):
    checker = load_checker()
    parent = init_repo(tmp_path / "parent")
    nested = parent / "nested"
    nested.mkdir()

    facts = checker.collect_repository("nested", nested, {})

    assert facts["collection_status"] == "NOT_GIT"


def test_corrupt_git_metadata_is_collection_error(tmp_path):
    checker = load_checker()
    repo = tmp_path / "corrupt"
    repo.mkdir()
    (repo / ".git").write_text("gitdir: missing-worktree-metadata\n")

    facts = checker.collect_repository("corrupt", repo, {})
    report = checker.evaluate_report({}, [facts])

    assert facts["collection_status"] == "ERROR"
    assert report["status"] == "ERROR"
    assert report["findings"][0]["code"] == "GIT_COMMAND_FAILED"


def test_git_command_failure_is_error(tmp_path, monkeypatch):
    checker = load_checker()
    repo = init_repo(tmp_path / "repo")

    def fail_git(*args, **kwargs):
        raise checker.GitCollectionError("simulated failure")

    monkeypatch.setattr(checker, "run_git", fail_git)
    facts = checker.collect_repository("sample", repo, {})
    report = checker.evaluate_report({}, [facts])

    assert report["status"] == "ERROR"
    assert report["findings"][0]["code"] == "GIT_COMMAND_FAILED"


def test_artifacts_only_use_untracked_git_facts(tmp_path):
    checker = load_checker()
    repo = init_repo(tmp_path / "repo")
    fixture = repo / "tests" / "fixtures" / "outputs" / "golden.json"
    fixture.parent.mkdir(parents=True)
    fixture.write_text("{}\n")
    git(repo, "add", str(fixture.relative_to(repo)))
    git(repo, "commit", "-qm", "fixture")
    artifact = repo / "outputs" / "run.json"
    artifact.parent.mkdir()
    artifact.write_text("{}\n")
    cache = repo / ".venv" / "cache.bin"
    cache.parent.mkdir()
    cache.write_text("cache\n")
    (repo / ".gitignore").write_text(".venv/\n")

    facts = checker.collect_repository("sample", repo, {})
    report = checker.evaluate_report({}, [facts])

    assert facts["untracked"] == [".gitignore", "outputs/"]
    assert report["artifacts"]["suspicious_untracked"] == [
        {
            "repository": "sample",
            "kind": "generated_output",
            "path": "outputs/",
            "rule": "untracked path under outputs/",
        }
    ]
    assert "tests/fixtures/outputs/golden.json" not in json.dumps(report)
    assert ".venv/cache.bin" not in json.dumps(report)


def test_invalid_manifest_is_error_and_missing_registered_path_is_blocked(tmp_path):
    checker = load_checker()
    invalid = tmp_path / "invalid.toml"
    invalid.write_text("[workspace\n")
    error = checker.build_report(invalid)
    assert error["status"] == "ERROR"
    assert [item["code"] for item in error["findings"]] == ["MANIFEST_INVALID"]

    missing_manifest = checker.build_report(tmp_path / "missing.toml")
    assert missing_manifest["status"] == "ERROR"
    assert [item["code"] for item in missing_manifest["findings"]] == [
        "MANIFEST_MISSING"
    ]

    valid_root = tmp_path / "valid"
    runtime = valid_root / "runtime view"
    missing = runtime / "repo" / "missing"
    manifest = write_manifest(valid_root, {"missing": missing})
    blocked = checker.build_report(manifest)
    assert blocked["status"] == "BLOCKED"
    assert "REPOSITORY_PATH_MISSING" in {
        item["code"] for item in blocked["findings"]
    }


def test_unregistered_runtime_directories_are_not_scanned(tmp_path):
    checker = load_checker()
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    ignored_area = runtime / "other worktrees" / "nested" / ".venv"
    ignored_area.mkdir(parents=True)
    (ignored_area / "cache.bin").write_text("cache\n")
    manifest = write_manifest(tmp_path, {"sample": repo})

    report = checker.build_report(manifest)

    assert "other worktrees" not in json.dumps(report)
    assert report["workspace"]["scanned_repositories"] == ["sample"]


def test_cli_human_and_json_have_same_status_and_findings(tmp_path):
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    (repo / "dirty.txt").write_text("dirty\n")

    human = run(sys.executable, str(CHECKER), "--manifest", str(manifest), check=False)
    machine = run(
        sys.executable,
        str(CHECKER),
        "--manifest",
        str(manifest),
        "--json",
        check=False,
    )
    report = json.loads(machine.stdout)

    assert human.returncode == machine.returncode == 1
    assert f"status={report['status']}" in human.stdout
    for finding in report["findings"]:
        assert finding["code"] in human.stdout


def test_cli_exit_codes_are_derived_from_structured_status(tmp_path):
    pass_root = tmp_path / "pass"
    pass_runtime = pass_root / "runtime view"
    pass_repo = init_repo(pass_runtime / "repo" / "sample")
    remote = tmp_path / "pass-remote.git"
    run("git", "init", "--bare", "-q", str(remote))
    git(pass_repo, "remote", "add", "origin", str(remote))
    git(pass_repo, "push", "-qu", "origin", "HEAD")
    pass_manifest = write_manifest(pass_root, {"sample": pass_repo})

    passed = run(
        sys.executable,
        str(CHECKER),
        "--manifest",
        str(pass_manifest),
        "--json",
        check=False,
    )
    assert passed.returncode == 0
    assert json.loads(passed.stdout)["status"] == "PASS"

    (pass_repo / "untracked.txt").write_text("dirty\n")
    warned = run(
        sys.executable,
        str(CHECKER),
        "--manifest",
        str(pass_manifest),
        "--json",
        check=False,
    )
    assert warned.returncode == 1
    assert json.loads(warned.stdout)["status"] == "WARN"

    blocked_root = tmp_path / "blocked"
    blocked_repo = blocked_root / "runtime view" / "repo" / "missing"
    blocked_manifest = write_manifest(blocked_root, {"missing": blocked_repo})
    blocked = run(
        sys.executable,
        str(CHECKER),
        "--manifest",
        str(blocked_manifest),
        "--json",
        check=False,
    )
    assert blocked.returncode == 2
    assert json.loads(blocked.stdout)["status"] == "BLOCKED"

    invalid = tmp_path / "invalid-cli.toml"
    invalid.write_text("[workspace\n")
    errored = run(
        sys.executable,
        str(CHECKER),
        "--manifest",
        str(invalid),
        "--json",
        check=False,
    )
    assert errored.returncode == 3
    assert json.loads(errored.stdout)["status"] == "ERROR"


def test_install_links_is_idempotent_and_never_overwrites(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    first_state = tmp_path / "first-install.json"
    second_state = tmp_path / "second-install.json"

    first = run(str(INSTALL_LINKS), "--target-root", str(target), "--state-file", str(first_state), "--allow-linked-worktree", check=False)
    second = run(str(INSTALL_LINKS), "--target-root", str(target), "--state-file", str(first_state), "--allow-linked-worktree", check=False)

    assert first.returncode == second.returncode == 0
    assert first_state.stat().st_mode & 0o777 == 0o600
    assert (target / "scripts").is_symlink()
    assert (target / "scripts").resolve() == (ROOT / "code-workspace" / "scripts").resolve()
    assert (target / "templates").is_symlink()
    assert (target / "templates").resolve() == (ROOT / "code-workspace" / "templates").resolve()

    preserved_baseline = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(second_state),
        "--allow-linked-worktree",
        check=False,
    )
    assert preserved_baseline.returncode == 0
    original_second_state = second_state.read_bytes()
    changed_baseline = json.loads(second_state.read_text())
    for item in changed_baseline["links"]:
        item["before"] = "absent"
    second_state.write_text(json.dumps(changed_baseline))
    second_state.chmod(0o600)
    rejected_baseline_edit = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(second_state),
        "--allow-linked-worktree",
        "--remove",
        check=False,
    )
    assert rejected_baseline_edit.returncode != 0
    assert (target / "scripts").is_symlink()
    assert (target / "templates").is_symlink()
    second_state.write_bytes(original_second_state)
    second_state.chmod(0o600)

    blocked_target = tmp_path / "blocked"
    (blocked_target / "scripts").mkdir(parents=True)
    marker = blocked_target / "scripts" / "keep.txt"
    marker.write_text("keep\n")
    blocked = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(blocked_target),
        "--state-file",
        str(tmp_path / "blocked-state.json"),
        "--allow-linked-worktree",
        check=False,
    )
    assert blocked.returncode == 2
    assert marker.read_text() == "keep\n"

    external_target = tmp_path / "external-target"
    external_target.mkdir()
    external_link_root = tmp_path / "external-link"
    external_link_root.mkdir()
    (external_link_root / "scripts").symlink_to(external_target)
    external = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(external_link_root),
        "--state-file",
        str(tmp_path / "external-state.json"),
        "--allow-linked-worktree",
        check=False,
    )
    assert external.returncode == 2
    assert (external_link_root / "scripts").readlink() == external_target

    broken_root = tmp_path / "broken-link"
    broken_root.mkdir()
    (broken_root / "scripts").symlink_to("missing-target")
    broken = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(broken_root),
        "--state-file",
        str(tmp_path / "broken-state.json"),
        "--allow-linked-worktree",
        check=False,
    )
    assert broken.returncode == 2
    assert (broken_root / "scripts").readlink() == Path("missing-target")

    template_conflict = tmp_path / "template-conflict"
    (template_conflict / "templates").mkdir(parents=True)
    blocked_before_create = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(template_conflict),
        "--state-file",
        str(tmp_path / "conflict-state.json"),
        "--allow-linked-worktree",
        check=False,
    )
    assert blocked_before_create.returncode == 2
    assert not (template_conflict / "scripts").exists()

    preserved = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(second_state),
        "--allow-linked-worktree",
        "--remove",
        check=False,
    )
    assert preserved.returncode == 0
    assert (target / "scripts").is_symlink()
    assert (target / "templates").is_symlink()

    removed = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(first_state),
        "--allow-linked-worktree",
        "--remove",
        check=False,
    )
    assert removed.returncode == 0
    assert not (target / "scripts").exists()
    assert not (target / "templates").exists()


def test_install_links_rejects_tampered_or_unsafe_state_file(tmp_path):
    target = tmp_path / "target"
    state = tmp_path / "state.json"
    installed = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(state),
        "--allow-linked-worktree",
        check=False,
    )
    assert installed.returncode == 0
    payload = json.loads(state.read_text())
    victim = tmp_path / "victim"
    victim.symlink_to("payload")
    payload["links"].append(
        {"name": str(victim), "before": "absent", "link_text": "payload"}
    )
    state.write_text(json.dumps(payload))
    state.chmod(0o600)

    tampered = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(state),
        "--allow-linked-worktree",
        "--remove",
        check=False,
    )

    assert tampered.returncode != 0
    assert victim.is_symlink()
    assert (target / "scripts").is_symlink()
    assert (target / "templates").is_symlink()

    user_file = tmp_path / "user-file"
    user_file.write_text("keep\n")
    user_file.chmod(0o600)
    other_target = tmp_path / "other-target"
    existing = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(other_target),
        "--state-file",
        str(user_file),
        "--allow-linked-worktree",
        check=False,
    )
    assert existing.returncode != 0
    assert user_file.read_text() == "keep\n"
    assert not (other_target / "scripts").exists()

    unsafe_target = tmp_path / "unsafe-target"
    inside = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(unsafe_target),
        "--state-file",
        str(unsafe_target / "journal.json"),
        "--allow-linked-worktree",
        check=False,
    )
    assert inside.returncode != 0
    assert not (unsafe_target / "scripts").exists()


def test_install_links_canonicalizes_symlink_target_root(tmp_path):
    physical = tmp_path / "physical" / "deep"
    physical.mkdir(parents=True)
    view = tmp_path / "view"
    view.symlink_to(physical, target_is_directory=True)

    result = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(view),
        "--state-file",
        str(tmp_path / "symlink-target-state.json"),
        "--allow-linked-worktree",
        check=False,
    )

    assert result.returncode == 0
    assert (view / "scripts").resolve() == (ROOT / "code-workspace" / "scripts").resolve()
    assert (view / "templates").resolve() == (ROOT / "code-workspace" / "templates").resolve()


def test_install_links_rolls_back_when_second_link_fails(tmp_path):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_ln = fake_bin / "ln"
    fake_ln.write_text(
        "#!/bin/sh\n"
        "case \"$*\" in *templates*) exit 71;; esac\n"
        "exec /bin/ln \"$@\"\n"
    )
    fake_ln.chmod(0o755)
    target = tmp_path / "target"
    environment = dict(os.environ)
    environment["PATH"] = f"{fake_bin}:{environment['PATH']}"

    result = subprocess.run(
        [
            str(INSTALL_LINKS),
            "--target-root",
            str(target),
            "--state-file",
            str(tmp_path / "failed-install-state.json"),
            "--allow-linked-worktree",
        ],
        text=True,
        capture_output=True,
        check=False,
        env=environment,
    )

    assert result.returncode == 71
    assert not (target / "scripts").exists()
    assert not (target / "templates").exists()


def test_install_links_accepts_declared_persistent_source_by_default(tmp_path):
    source = create_install_source(tmp_path)
    target = tmp_path / "runtime view"
    state = tmp_path / "evidence" / "install.json"
    home = tmp_path / "home"
    home.mkdir()
    environment = dict(os.environ, HOME=str(home))

    installed = run(
        str(source / "code-workspace" / "scripts" / "install-links"),
        "--target-root",
        str(target),
        "--state-file",
        str(state),
        check=False,
        env=environment,
    )

    assert installed.returncode == 0
    assert (target / "scripts").resolve() == (
        source / "code-workspace" / "scripts"
    ).resolve()
    assert (target / "templates").resolve() == (
        source / "code-workspace" / "templates"
    ).resolve()
    assert state.is_file()

    removed = run(
        str(source / "code-workspace" / "scripts" / "install-links"),
        "--target-root",
        str(target),
        "--state-file",
        str(state),
        "--remove",
        check=False,
        env=environment,
    )

    assert removed.returncode == 0
    assert not (target / "scripts").exists()
    assert not (target / "templates").exists()
    state.unlink()
    assert not state.exists()


def test_install_links_rejects_explicit_non_persistent_linked_worktree(tmp_path):
    source = create_install_source(tmp_path)
    linked = tmp_path / "linked source"
    git(source, "worktree", "add", "--detach", str(linked), "HEAD")
    target = tmp_path / "runtime view"
    target.mkdir()
    external = tmp_path / "external scripts"
    external.mkdir()
    (target / "scripts").symlink_to(external, target_is_directory=True)
    state = tmp_path / "evidence" / "install.json"
    home = tmp_path / "home"
    home.mkdir()
    environment = dict(os.environ, HOME=str(home))

    result = run(
        str(linked / "code-workspace" / "scripts" / "install-links"),
        "--target-root",
        str(target),
        "--state-file",
        str(state),
        check=False,
        env=environment,
    )

    assert result.returncode == 2
    assert result.stderr.startswith("BLOCKED:")
    assert "linked worktree" in result.stderr
    assert git(source, "rev-parse", "--absolute-git-dir") == str(source / ".git")
    assert git(linked, "rev-parse", "--absolute-git-dir") != str(linked / ".git")
    assert (target / "scripts").is_symlink()
    assert (target / "scripts").readlink() == external
    assert not (target / "templates").exists()
    assert not state.exists()


def test_install_sh_refuses_to_replace_external_symlink(tmp_path):
    home = tmp_path / "home"
    source = home / ".dotfiles"
    (source / "code-workspace" / "scripts").mkdir(parents=True)
    (source / "code-workspace" / "templates").mkdir(parents=True)
    (source / "git").mkdir()
    shutil.copy2(ROOT / "install.sh", source / "install.sh")
    for name in ("install-links", "preflight", "taskctl"):
        shutil.copy2(
            ROOT / "code-workspace" / "scripts" / name,
            source / "code-workspace" / "scripts" / name,
        )
    shutil.copy2(
        ROOT / "code-workspace" / "templates" / "task.md",
        source / "code-workspace" / "templates" / "task.md",
    )
    manifest = (ROOT / "code-workspace" / "workspace.toml").read_text()
    manifest = manifest.replace(
        'source_repository = "/Users/fujie/.dotfiles"',
        f"source_repository = {json.dumps(str(source))}",
    )
    (source / "code-workspace" / "workspace.toml").write_text(manifest)
    (source / "git" / ".gitconfig").write_text("[user]\n")
    git(source, "init", "-q")
    external = tmp_path / "external-gitconfig"
    external.write_text("keep\n")
    home.mkdir(exist_ok=True)
    (home / ".gitconfig").symlink_to(external)
    environment = dict(os.environ)
    environment["HOME"] = str(home)
    environment["PATH"] = f"{Path(sys.executable).parent}:/usr/bin:/bin"

    result = subprocess.run(
        ["/bin/bash", str(source / "install.sh")],
        text=True,
        capture_output=True,
        check=False,
        env=environment,
    )

    assert result.returncode == 2
    assert (home / ".gitconfig").is_symlink()
    assert (home / ".gitconfig").resolve() == external
    assert external.read_text() == "keep\n"


def test_installed_preflight_resolves_implementation_through_symlink(tmp_path):
    runtime = tmp_path / "runtime view"
    repo = init_repo(runtime / "repo" / "sample")
    manifest = write_manifest(tmp_path, {"sample": repo})
    target = tmp_path / "installed view"

    installed = run(
        str(INSTALL_LINKS),
        "--target-root",
        str(target),
        "--state-file",
        str(tmp_path / "installed-state.json"),
        "--allow-linked-worktree",
        check=False,
    )
    result = run(
        str(target / "scripts" / "preflight"),
        "--manifest",
        str(manifest),
        "--json",
        check=False,
    )

    assert installed.returncode == 0
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "WARN"


def fake_shell_path(tmp_path):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    for executable in ("sh", "dirname"):
        source = shutil.which(executable)
        assert source is not None
        (fake_bin / executable).symlink_to(source)
    return fake_bin


def test_preflight_prefers_compatible_path_python_and_preserves_args_and_exit(tmp_path):
    fake_bin = fake_shell_path(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    captured_args = tmp_path / "python-args.txt"
    write_executable(
        fake_bin / "python3",
        'if [ "$1" = "-c" ]; then exit 0; fi\n'
        'printf "%s\n" "$@" > "$CAPTURED_ARGS"\n'
        'exit 37\n',
    )
    environment = dict(os.environ)
    environment.update(
        {
            "HOME": str(home),
            "PATH": str(fake_bin),
            "CAPTURED_ARGS": str(captured_args),
        }
    )

    result = run(
        str(PREFLIGHT),
        "--manifest",
        "custom manifest.toml",
        "--json",
        "--repo",
        "path with spaces",
        cwd=tmp_path,
        check=False,
        env=environment,
    )

    assert result.returncode == 37
    assert captured_args.read_text().splitlines() == [
        str(CHECKER),
        "--manifest",
        str(ROOT / "code-workspace" / "workspace.toml"),
        "--manifest",
        "custom manifest.toml",
        "--json",
        "--repo",
        "path with spaces",
    ]


def test_preflight_uv_fallback_ignores_active_venv_and_preserves_args(tmp_path):
    fake_bin = fake_shell_path(tmp_path)
    home = tmp_path / "home"
    uv_bin = home / ".local" / "bin"
    uv_bin.mkdir(parents=True)
    business_venv = tmp_path / "business project" / ".venv"
    business_venv.mkdir(parents=True)
    managed_python = tmp_path / "managed-python"
    uv_args = tmp_path / "uv-args.txt"
    uv_virtual_env = tmp_path / "uv-virtual-env.txt"
    python_args = tmp_path / "python-args.txt"
    write_executable(
        fake_bin / "python3",
        'if [ "$1" = "-c" ]; then exit 1; fi\n'
        'exit 98\n',
    )
    write_executable(
        fake_bin / "python3.12",
        'if [ "$1" = "-c" ]; then exit 1; fi\n'
        'exit 99\n',
    )
    write_executable(
        managed_python,
        'if [ "$1" = "-c" ]; then exit 0; fi\n'
        'printf "%s\n" "$@" > "$CAPTURED_ARGS"\n'
        'exit 37\n',
    )
    write_executable(
        uv_bin / "uv",
        'printf "%s\n" "$@" > "$UV_ARGS"\n'
        'printf "%s\n" "${VIRTUAL_ENV-}" > "$UV_VIRTUAL_ENV"\n'
        'printf "%s\n" "$UV_INTERPRETER"\n',
    )
    environment = dict(os.environ)
    environment.update(
        {
            "HOME": str(home),
            "PATH": str(fake_bin),
            "VIRTUAL_ENV": str(business_venv),
            "UV_ARGS": str(uv_args),
            "UV_VIRTUAL_ENV": str(uv_virtual_env),
            "UV_INTERPRETER": str(managed_python),
            "CAPTURED_ARGS": str(python_args),
        }
    )

    result = run(
        str(PREFLIGHT),
        "--json",
        "--repo",
        "repo with spaces",
        cwd=business_venv.parent,
        check=False,
        env=environment,
    )

    assert result.returncode == 37
    assert uv_virtual_env.read_text().strip() == str(business_venv)
    uv_argv = uv_args.read_text().splitlines()
    assert uv_argv[:3] == ["--no-cache", "--offline", "--no-config"]
    assert uv_argv[3:5] == ["python", "find"]
    assert "--no-project" in uv_argv
    assert "--system" in uv_argv
    assert "--managed-python" in uv_argv
    assert "--no-python-downloads" in uv_argv
    assert uv_argv[-1] == ">=3.11"
    assert "install" not in uv_argv
    assert python_args.read_text().splitlines() == [
        str(CHECKER),
        "--manifest",
        str(ROOT / "code-workspace" / "workspace.toml"),
        "--json",
        "--repo",
        "repo with spaces",
    ]


def test_preflight_fails_clearly_when_no_suitable_interpreter_is_installed(tmp_path):
    fake_bin = fake_shell_path(tmp_path)
    home = tmp_path / "home"
    uv_bin = home / ".local" / "bin"
    uv_bin.mkdir(parents=True)
    uv_args = tmp_path / "uv-args.txt"
    write_executable(
        fake_bin / "python3",
        'if [ "$1" = "-c" ]; then exit 1; fi\n'
        'exit 98\n',
    )
    write_executable(
        uv_bin / "uv",
        'printf "%s\n" "$@" > "$UV_ARGS"\n'
        'exit 2\n',
    )
    environment = dict(os.environ)
    environment.update(
        {
            "HOME": str(home),
            "PATH": str(fake_bin),
            "UV_ARGS": str(uv_args),
        }
    )

    result = run(str(PREFLIGHT), cwd=tmp_path, check=False, env=environment)

    assert result.returncode == 127
    assert "Python >=3.11 is required" in result.stderr
    uv_argv = uv_args.read_text().splitlines()
    assert "--offline" in uv_argv
    assert "--no-python-downloads" in uv_argv
    assert "install" not in uv_argv
