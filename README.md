# asset-handoffer

`asset-handoffer` is a Python 3.10+ CLI for Windows game teams that deterministically moves convention-named art assets from an inbox into a Git-managed Unity asset tree, commits each accepted file, and pushes the result.
## Requirements
- Python 3.10+ and Git on `PATH`
- Windows for `scripts/install.bat` and generated `inbox/handoff.bat`; the Python CLI is cross-platform
- A Git remote that the current user can clone, pull, and push
## Install
```sh
pip install asset-handoffer
```
Windows artists can run `scripts/install.bat` from a source checkout to create an embedded Python environment and install the CLI locally.
## Commands
```sh
asset-handoffer init --git-url https://github.com/example/project.git -o project.yaml
asset-handoffer setup project.yaml
asset-handoffer status project.yaml
asset-handoffer process project.yaml
asset-handoffer delete "*.fbx" project.yaml
```
`setup` clones the remote into `.repo`, creates `inbox` and `failed`, and writes `inbox/handoff.bat`. `process` pulls, previews targets, confirms unless `-y` is passed, moves accepted files, commits them, and pushes once. `delete` is restricted to the configured asset root.
## Configuration
```yaml
workspace: "./"
git:
  repository: "https://github.com/example/project.git"
  branch: "main"
  commit_message: "Update {type}: {name}"
asset_root: "Assets/GameRes/"
path_template: "{type}/{category}/{name}.{ext}"
naming:
  pattern: "^(?P<type>[^_]+)_(?P<category>[^_]+)_(?P<name>[^_]+)(_(?P<variant>[^.]+))?\\.(?P<ext>\\w+)$"
  example: "Character_Hero_Run.fbx"
language: "en-US"
```
The default rule delivers `Character_Hero_Run.fbx` to `Assets/GameRes/Character/Hero/Run.fbx`. Every regex rule needs an `ext` or `extension` named group. Absolute paths and `..` escapes are rejected before files move.
## Failure behavior
Non-matching files move to `failed`. If Git add or commit fails, files are moved back when recovery is possible and otherwise preserved in `failed`. Credentials, tokens, network access, and repository permissions remain operator responsibilities.
## Verify
```sh
python -m pip install -e . pytest
python -m pytest -v
```
The tests drive the CLI as a subprocess against temporary local Git remotes without mocks.
