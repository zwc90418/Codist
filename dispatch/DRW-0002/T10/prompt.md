# 派工：DRW-0002 / T10「收口」

> 你是施工 worker。工作区 = 本仓库根（Windows，PowerShell 7）。只做这一件事：完成 **T10**，交回收据。
> 合同：`drawings/DRW-0002.md` rev15（`3e0cc28c…`，seq 61）。前置：T01–T09 已收口，**827 tests OK / 0 skip**；账本 **63 事件**；PRD **rev12**。
> T10 是**集成/收口**任务：不写生产代码，只补三件交付 + 把 17 条 C 跑绿。

## 0. 环境

- `{python}` = `py -3.12`；`PYTHONPATH=<仓库根>/src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）。不重启 DSH、不联网（除非 §7 允许的安装探针）。
- 自审基线 = 开工时 `git rev-parse HEAD`。

## 1. 交付物

| id | 交付 | 要求 |
|---|---|---|
| D-01 | `tests/test_contract_e2e.py` | 端到端：真仓库跑 `plan --check`、两图 `drawing check`、`prd check`、`sources check --prd`、`ledger verify --full`，断言退出码与关键字；不联网、不改仓库 |
| D-02 | `dispatch/DRW-0002/receipt.md` | C-01…C-17 的命令 → 退出码 → 关键输出；每条的“为什么这是证据”一句 |
| D-03 | `tests/test_install_clean_env.py` | 真仓库跑字面 `plan --check`；另一段在**临时副本**建 venv、`pip install -e . --no-build-isolation`、清空 `PYTHONPATH`、先 `plan --write` 再 `plan --check` |

## 2. C 表（合同原文，命令不要改）

| C | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m codist.plan --write` | 0 |
| C-02 | `{python} -m codist.plan --check` | 0 |
| C-03 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-04 | `{python} -m codist.prd_revision scan --root .` | 0 |
| C-05 | `{python} -m unittest tests.test_doctor` | 0 |
| C-06 | `{python} -m codist.portability check --all` | 0 |
| C-07 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 |
| C-08 | `{python} -m codist.ledger verify --schema` | 0 |
| C-09 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 |
| C-10 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 |
| C-11 | `{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` | 0 |
| C-12 | `{python} -m unittest tests.test_contract_e2e` | 0 |
| C-13 | `{python} -m unittest tests.test_declaration_model tests.test_declaration_at2 tests.test_ownership tests.test_decision_record tests.test_contract_checklist` | 0 |
| C-14 | `{python} -m unittest tests.test_prd_revision tests.test_drawing_relations tests.test_doctor tests.test_portability` | 0 |
| C-15 | `{python} -m unittest tests.test_ledger_schema tests.test_ledger_head tests.test_prd_checks tests.test_sources tests.test_anchor_baseline` | 0 |
| C-16 | `{python} -m unittest tests.test_install_clean_env` | 0 |
| C-17 | `{python} -m unittest discover -s tests -t .` | 0 |

## 3. 写权限

- `created`：`tests/test_contract_e2e.py`、`tests/test_install_clean_env.py`、`dispatch/DRW-0002/receipt.md`、`tests/fixtures/**`（只准新增本任务需要的夹具；不覆盖既有）。
- `writes`：`docs/PROGRESS.md`（C-01 的 `plan --write` 会重生成它）。
- **禁止**：`src/**`（T10 不写生产代码）、`prd/**`、`drawings/**`、`reqdiscuss/**`、`ledger/**`、`dispatch/DRW-0002/dry-run.md`、别的任务的测试与夹具。

## 4. 硬约束

1. **不放宽任何校验**：C 表任何一条变红，先定位是实现/文档问题，不许改断言、不许跳过。
2. **干净环境段**：venv 建在临时目录；安装失败先如实报错，再判断是“环境无网/无 setuptools”还是“包本身装不上”。若只是本机无网，允许把该段标成 `skipUnless` 并在收据里写明**未证明**——但不许假装通过。
3. **不在副本里写 `docs/PROGRESS.md` 冒充真仓库进度**。
4. 收口提交只含本任务文件；`plan --write` 的产物 `docs/PROGRESS.md` 若变化，单独说明。

## 5. 自审

```powershell
$base = git rev-parse HEAD
git worktree add <仓库根>-t10-base $base
git diff $base HEAD > <仓库根>-t10-base\t10.diff
cd <仓库根>-t10-base
{python} -m codist.scope_drift check --diff t10.diff --drawing drawings/DRW-0002.md --task T10 --root .
git worktree remove <仓库根>-t10-base --force
```

期望 0 条；越界先停。

## 6. 收据

`dispatch/DRW-0002/receipt.md`（注意：这是图级收口收据，不是 T10 目录里的回执）：C 表 17 行、干净环境段的实际结论（通过/跳过+原因）、改动文件与行数、`scope_drift` 结论、剩余风险、最后一行 `T10 回执结束。`

## 7. 停下来的条件

需要改 `src/**` 才能让 C 绿；C-16 必须联网才能证明且你不确定是否允许；C-09 的夹具与判定口径冲突 → 写 `dispatch/DRW-0002/T10/proposal-<n>.md` 停下等裁。
