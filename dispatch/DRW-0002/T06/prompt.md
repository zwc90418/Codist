# 派工：DRW-0002 / T06「doctor 环境判定与可移植性」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册合同完成 **T06**，逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**（`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60），钉 PRD-0001 **rev11**。
> 前置：T01–T05 全部复核通过（**653 tests OK / 0 skip**，派工时 HEAD 见 §0 自记）。必读 `dispatch/DRW-0002/T05/review.md` §6（对 T06 的约束）与 `dispatch/M1-CLOSE/secret-rotation.md`。

## 0. 环境

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）。不重启 DSH、不建会话、不联网。
- **自审基线 = 开工时 `git rev-parse HEAD`**（自己记，写进收据）。
- 机密红线：**任何输出、测试夹具、日志、提交信息里都不许出现凭据值**；只许 `set` / `unset`。

## 1. 你在造什么

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/doctor.py`（`{python} -m codist.doctor`） | `[--json] [--credentials PATH]`；逐项判**解释器、包可导入（`codist` 自身）、仓库布局（`src/`、`prd/`、`drawings/`、`ledger/`、`docs/`）、DSH 凭据存在性**；缺项退 **2** 并报 `E_DOCTOR_MISSING`（点名缺什么）；成功打印**固定键序**摘要；凭据只报 `set`/`unset` |
| D-02 | `dsh_bridge.credential_state` | 只**新增**一个只读符号：给路径返回 `set`/`unset`（文件有记录键但不可解析也不许吐值）；**不改任何既有签名与投递路径**（`dsh_bridge` 已按 `HANDOVER` 移交给 T06，见 §4） |
| D-03 | `src/codist/portability.py`（`{python} -m codist.portability check`） | `--all [--root PATH] [--paths-from FILE]`；文件集 = `git ls-files`（或显式路径表）；命中盘符 / 绝对路径 / 主机名 / 明文凭据 → `E_PORT_PATH` / `E_PORT_HOSTNAME` / `E_PORT_SECRET`，**点名文件与行号**，退 2；豁免只认 `docs/PORTABILITY-EXEMPTIONS.json` 里带 `reason` 与 `due` 的条目；输出**分开报**「清理 n 处」与「冻结 m 处」 |
| D-04 | 文档清理 + 豁免表 | `AGENTS.md` **只改第 10 行**（`modified` 声明）；`docs/` 的 **8 份**文档（`writes` 声明：`DSH-BRIDGE.md`、`HANDOFF-REV18.md`、`HANDOFF-REV21.md`、`HANDOFF-SUPERVISOR.md`、`HANDOFF.md`、`HANDOFF_TWO_MACHINES.md`、`KICKOFF_PROMPT.txt`、`M1-CLOSE-BRIEF.md`）里的盘符路径改成仓库相对描述；代码与夹具里的**必要字面量**（检测规则、fix 文案、反例夹具）冻结进豁免表 |
| D-05 | 夹具与两份测试 | `tests/fixtures/portability/{leaky/,tracked.txt,tracked-leaky.txt}`、`tests/fixtures/dsh/credentials-no-record.yaml`、`docs/PORTABILITY-EXEMPTIONS.json`；`tests/test_doctor.py`（AC-08）、`tests/test_portability.py`（AC-09） |

## 2. 步骤

| C | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_doctor` | 0 |
| C-02 | `{python} -m unittest tests.test_portability` | 0 |
| C-03 | `{python} -m unittest tests.test_doctor` | 0 |
| C-04 | `{python} -m codist.portability check --all` | 0 |
| C-05 | `{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky` | 2 |
| C-06 | `{python} -m unittest tests.test_portability tests.test_doctor` | 0 |

## 3. 写权限

- `authority_of` → `doctor#main`、`portability#check`、`dsh_bridge#credential_state`：新建 `src/codist/doctor.py`、`src/codist/portability.py`；在 `dsh_bridge.py` 里**只加** `credential_state`。
- `writes` → 上面 8 份文档；`modified` → `AGENTS.md` 第 10 行**一行**。
- `created` → `docs/PORTABILITY-EXEMPTIONS.json`、`tests/fixtures/portability/tracked.txt`、`tests/fixtures/portability/tracked-leaky.txt`、`tests/fixtures/dsh/credentials-no-record.yaml`、`tests/fixtures/portability/leaky/`，以及 `tests/test_doctor.py`、`tests/test_portability.py`。
- **禁止**：`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/DRAWING-CODES.md`、`drawing.py`、`ownership.py`、`prd_revision.py`、共享夹具 `tests/support.py` 与 `tests/drawing_support.py`、别的任务的模块与测试。
- 合同缺口 → 写 `dispatch/DRW-0002/T06/proposal-<n>.md`（gap / options / 影响 / 建议）并**停下等裁**。

## 4. 六条硬约束

1. **`dsh_bridge` 是移交模块**（`ownership.HANDOVER`：`dsh_bridge → (DRW-0002, T06)`）。只许**新增** `credential_state`，不改既有函数签名、返回结构与投递行为；`tests/test_dsh_bridge*.py` 必须继续全绿。
2. **凭据红线**：`doctor`/`credential_state`/测试/日志里**任何情况下都不打印值**（包括异常消息、`--json`、拼字符串）。三态夹具用 `tests/fixtures/dsh/credentials-no-record.yaml` 与 `--credentials PATH`，**不看真实宿主**（真实自检归 REQ-59 / M2）。
3. **离线**：`doctor` 不得联网、不得建会话、不得重启 DSH、不得写状态文件或缓存；`portability` 只读文件与 `git ls-files`。
4. **退出码**：`E_DOCTOR_MISSING` 与 `E_PORT_*` 都退 2；参数错误退 3；不要把"缺项"和"输入错误"混成一个码。
5. **豁免表不许吃文档问题**：豁免只认「代码/夹具里的必要字面量」（检测正则、fix 文案、反例夹具、测试里用来构造坏输入的字符串）。文档里的路径**一律清理**，不进豁免表；每条豁免必须有 `reason` 与 `due`，缺一即拒（X-03 要求清理后判据面 0 命中、冻结计数不是 0）。
6. **收据带 `scope_drift` 自审**（基线 = 开工 HEAD），命令见 §6。`writes` 覆盖 8 份文档、`modified` 只覆盖 `AGENTS.md:10`；越过就是越界，别自裁。

## 5. 判定口径（钉死，别自创）

- **盘符/绝对路径**：`[A-Za-z]:[\\/]`、`\\\\server\\share`、`/mnt/`、`/home/`、`/Users/` 都是命中；仓库相对 POSIX 路径不是。
- **主机名**：`DESKTOP-…`、`*.local`、`*.lan`、`*.internal`、`localhost` 之外的真实主机名形态；白名单只有 `localhost`、`127.0.0.1`、`::1`（回环不算泄漏）。
- **明文凭据**：`password=`、`token=`、`secret=`、`api_key=` 后跟非空值、`Authorization: Bearer …`、以及 `-----BEGIN … PRIVATE KEY-----`；命中即 `E_PORT_SECRET`。`set`/`unset` 这两个词本身不是。
- **豁免表**：`{"schema": "codist/portability-exemptions@1", "entries": [{"path": "...", "reason": "...", "due": "2026-12-31"}]}`；`path` 是仓库相对 POSIX 路径（目录以 `/` 结尾），同一路径不许重复，`due` 必须是 `YYYY-MM-DD` 且不早于今天（过期即拒）。
- **文件集**：`--all` 用 `git ls-files`（排除 `dispatch/**`、`reqdiscuss/**` 按 D-03 原文；`--paths-from` 时按表里的相对路径解析到 `--root`）。
- **`.tmp-secret.txt`**：未跟踪文件，**不在判据里**；**不许删**（删除与轮换是 operator 的动作，DEC-05）。

## 6. 自审配方（写进收据）

```powershell
$base = git rev-parse HEAD          # 开工先记
git worktree add F:\codist-t06-base $base
git diff $base HEAD > F:\codist-t06-base\t06.diff
cd F:\codist-t06-base
{python} -m codist.scope_drift check --diff t06.diff --drawing drawings/DRW-0002.md --task T06 --root .
git worktree remove F:\codist-t06-base --force
```

期望 0 条。若出现只来自我并发提交的条目，点名分开列；越界条目一律先停下报告。

## 7. 测试要求

- `tests/test_doctor.py`（AC-08）：三态（`set` / `unset` / 文件缺失）、缺项路径报 `E_DOCTOR_MISSING` 且退 2、固定键序、`--json` 输出可解析、**断言输出里不含任何夹具里的假凭据值**、不联网（不 mock 网络就直接没网调用）、不写盘（跑前跑后目录快照一致）。
- `tests/test_portability.py`（AC-09）：五种命中各一条（绝对路径、盘符、主机名、明文凭据、未登记豁免）、豁免缺 `reason`/`due` 各一条、过期 `due` 一条、`--paths-from` 与 `--root` 组合、`leaky` 夹具退 2 且点名文件+行号、清理/冻结计数分开、`git ls-files` 不可用时退 3。
- 全量：`{python} -m unittest discover -s tests -t .`，报修前（653）/修后条数。

## 8. 收据

`dispatch/DRW-0002/T06/receipt.md`：结论、C-01…C-06 表（命令/退出码/关键输出）、修前修后条数、改动文件与行数、**逐条豁免清单**（path/reason/due 与它为什么是"必要字面量"）、清理了多少处文档路径、`scope_drift` 自审结果、风险与债务、最后一行 `T06 回执结束。`

## 9. 不许做

- 不删 `.tmp-secret.txt`、不轮换凭据、不碰 `F:\_df_agent_home\dsh` 下的真实凭据。
- 不用豁免表把文档命中的真问题消掉；不让 `doctor` 打印解释器完整路径之外的宿主信息（主机名、用户名、环境变量值）。
- 不改 `CHECK_MODULES`、不新增错误码（码表已给 `E_PORT_PATH`/`E_PORT_HOSTNAME`/`E_PORT_SECRET`/`E_DOCTOR_MISSING`）。
- 不顺手做 T07–T10。

## 10. 停下来的条件

需要新错误码；需要改 `drawings/**`/PRD/码表；`dsh_bridge` 的既有测试因这次改动变红而修法要动别的模块；豁免表需要吃掉文档命中才能让 C-04 变绿（那说明清理没做完，不是豁免该扩）。
