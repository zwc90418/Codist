# DRW-0015 T04 收据 — 统一入口与 --help 可发现性

- 图纸：`DRW-0015` rev2（seq188）；任务 T04（build），AC-128 / REQ-104。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。
- 安装测试离线：`tests/test_cli_install.py` 在 `%TEMP%` 复制最小 `src/codist` + `pyproject.toml`，
  建 `venv --system-site-packages`，跑
  `pip install -e . --no-build-isolation --no-index`（`PIP_NO_INDEX=1`），不访问网络。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout |
|---|---|---|---|
| C-01 | `py -3 -m codist --help` | **0** | help 同时列出 `init` / `next` / `prd` / `claims` / `impact` |
| C-02 | `py -3 -m unittest tests.test_cli_entry` | **0** | `Ran 7 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_cli_help` | **0** | `Ran 3 tests … OK` |
| C-04 | `py -3 -m unittest tests.test_cli_install` | **0** | `Ran 2 tests … OK`（清空 `PYTHONPATH`、离开仓库根） |
| C-05 | `py -3 -m unittest tests.test_cli_errors` | **0** | `Ran 9 tests … OK` |

## 2 等价性与退出码

- 子命令表只转发到各模块的 `main(argv)`，退出码原样透传；未复制各模块 argparse。
- `tests/test_cli_entry.py` 对比 `codist <sub>` 与 `-m codist.<module>` 的 stdout/stderr/退出码：
  `next`、`next --preflight --json`、`prd check`、`claims check --strict`、`impact status`、
  `impact prd-candidates`、以及 `prd` 缺子命令的用法错误。
- 未知子命令、缺子命令、`init` 缺项目名、`next --bad-flag` 退 2；
  `prd confirm` 缺文件参数退 2，`prd confirm missing.md` 退 2。
- 安装测试在 venv 外目录、清空 `PYTHONPATH` 后比较 `codist --help` 的**完整 stdout**、
  `codist next`、未知子命令、`prd confirm` 与 `python -m codist …` 的退出码/输出；
  缺 setuptools 时测试 `fail`，不以 skip 代替通过。
- `pyproject.toml` 增加 `[project.scripts] codist = "codist.__main__:main"`。

## 3 改动文件

- 新增 `src/codist/__main__.py`、`tests/test_cli_entry.py`、`tests/test_cli_help.py`、
  `tests/test_cli_install.py`、`tests/test_cli_errors.py`。
- 修改 `pyproject.toml`（仅 `[project.scripts]`）。
