import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def run_cli(*args, cwd):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "-m", "asset_handoffer", *map(str, args)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def run_git(*args, cwd):
    return subprocess.run(
        ["git", *map(str, args)],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


def make_remote(tmp_path):
    seed = tmp_path / "seed"
    remote = tmp_path / "remote.git"
    seed.mkdir()
    run_git("init", "-b", "main", seed, cwd=tmp_path)
    run_git("-C", seed, "config", "user.name", "Test User", cwd=tmp_path)
    run_git("-C", seed, "config", "user.email", "test@example.com", cwd=tmp_path)
    (seed / ".gitkeep").write_text("", encoding="utf-8")
    run_git("-C", seed, "add", ".gitkeep", cwd=tmp_path)
    run_git("-C", seed, "commit", "-m", "seed", cwd=tmp_path)
    run_git("init", "--bare", remote, cwd=tmp_path)
    run_git("-C", seed, "remote", "add", "origin", remote, cwd=tmp_path)
    run_git("-C", seed, "push", "-u", "origin", "main", cwd=tmp_path)
    return remote


def write_config(config_file, remote, path_template="{type}/{category}/{name}.{ext}"):
    data = {
        "workspace": "./",
        "git": {
            "repository": remote.as_posix(),
            "branch": "main",
            "commit_message": "Update {type}: {name}",
            "user": {"name": "Test User", "email": "test@example.com"},
        },
        "asset_root": "Assets/GameRes/",
        "path_template": path_template,
        "naming": {
            "pattern": r"^(?P<type>[^_]+)_(?P<category>[^_]+)_(?P<name>[^_]+)(_(?P<variant>[^.]+))?\.(?P<ext>\w+)$",
            "example": "Character_Hero_Run.fbx",
        },
        "language": "en-US",
    }
    config_file.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )


def output_text(result):
    return result.stdout + result.stderr


def test_version_and_init_cli_e2e(tmp_path):
    version = run_cli("--version", cwd=tmp_path)
    assert version.returncode == 0, output_text(version)
    assert version.stdout.strip() == "0.12.2"

    config_file = tmp_path / "project.yaml"
    result = run_cli(
        "init",
        "--git-url",
        "https://github.com/example/project.git",
        "--asset-root",
        "Assets/GameRes/",
        "--branch",
        "main",
        "--token",
        "",
        "--user-name",
        "Test User",
        "--user-email",
        "test@example.com",
        "-o",
        config_file,
        cwd=tmp_path,
    )
    assert result.returncode == 0, output_text(result)
    data = yaml.safe_load(config_file.read_text(encoding="utf-8"))
    assert data["git"]["repository"] == "https://github.com/example/project.git"
    assert data["git"]["user"]["email"] == "test@example.com"
    assert data["asset_root"] == "Assets/GameRes/"


def test_setup_process_push_and_reject_escape_cli_e2e(tmp_path):
    remote = make_remote(tmp_path)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    config_file = workspace / "project.yaml"
    write_config(config_file, remote)

    setup = run_cli("setup", config_file, "-y", cwd=workspace)
    assert setup.returncode == 0, output_text(setup)
    assert (workspace / ".repo" / ".git").exists()
    assert (workspace / "inbox" / "handoff.bat").exists()
    assert (workspace / "failed").is_dir()

    source = workspace / "inbox" / "Character_Hero_Run.fbx"
    source.write_bytes(b"deterministic fixture")
    accepted = run_cli("process", config_file, "-y", cwd=workspace)
    assert accepted.returncode == 0, output_text(accepted)
    target = (
        workspace / ".repo" / "Assets" / "GameRes" / "Character" / "Hero" / "Run.fbx"
    )
    assert target.read_bytes() == b"deterministic fixture"
    assert (workspace / "inbox" / "handoff.bat").exists()

    show = subprocess.run(
        [
            "git",
            "--git-dir",
            str(remote),
            "show",
            "main:Assets/GameRes/Character/Hero/Run.fbx",
        ],
        capture_output=True,
    )
    assert show.returncode == 0
    assert show.stdout == b"deterministic fixture"

    write_config(config_file, remote, "../{name}.{ext}")
    escaping = workspace / "inbox" / "Character_Hero_Escape.fbx"
    escaping.write_bytes(b"must not escape")
    rejected = run_cli("process", config_file, "-y", cwd=workspace)
    assert rejected.returncode == 1, output_text(rejected)
    assert not (workspace / ".repo" / "Assets" / "Escape.fbx").exists()
    assert (workspace / "failed" / "Character_Hero_Escape.fbx").exists()
