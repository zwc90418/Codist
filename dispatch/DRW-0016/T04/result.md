# DRW-0016 / T04 施工结果：AC 可解析门 fail-closed + 入口生产者

> worker 自留结果，不是验收结论。权威合同：`drawings/DRW-0016.md` T04（REQ-112/REQ-113，AC-136/AC-137）；
> 逐条证据与判定路径见同目录 `receipt.md`，原始输出见 `step-*.txt` / `out-*.txt`。

## 1 结论

REQ-112 与 REQ-113 的实现、断言、夹具都已落地；**退出条件四条全部符合**（前两组绿，后两条 exit 0）。

- **REQ-112（AC 可解析门 fail-closed）**：`drawing.py` 里 `if not (root/"src").is_dir(): return []` 已删除；
  改按「**磁盘上存在 或 本图声明了该模块/产物**」判可解析性，判不了就 block 并点名 AC。
  声明面取 `modules[].path_prefix` + `deliverables[].name` + `declarations.created[].path`。
- **REQ-113（入口必须有生产者）**：新增 `drawing_selfproof.check_entry_producers`（`@6` 起）：入口模块
  必须**既有本图 `modules` 声明**（或已声明的承载模块）**又有任务 `created`/`authority_of` 覆盖**，
  缺任一半即拒；引用形式 `ref` 不判。`ownership.judge_file` 的 `is_new` 整段放行已删除，新建文件
  照走完整属主派生。

## 2 退出条件实测

```
$env:PYTHONPATH='F:\codist\src'
```

### 2.1 前两组（必须绿）

```
py -3 -m unittest tests.test_audit_fixes.AcResolvability tests.test_audit_fixes.EntryProducer -v
```
```
test_c1_declared_module_suffices (tests.test_audit_fixes.AcResolvability...) ... ok
test_c2_unresolvable_rejected (tests.test_audit_fixes.AcResolvability...) ... ok
test_c1_declared_owner_ok (tests.test_audit_fixes.EntryProducer...) ... ok
test_c2_covered_but_not_declared (tests.test_audit_fixes.EntryProducer...) ... ok
test_c3_declared_but_not_covered (tests.test_audit_fixes.EntryProducer...) ... ok
test_c4_is_new_not_bypass (tests.test_audit_fixes.EntryProducer...) ... ok
----------------------------------------------------------------------
Ran 6 tests in 1.086s
OK
```
```
py -3 -m unittest tests.test_drawing_contract tests.test_strict_gate tests.test_ownership tests.test_entrypoint_reference
```
```
Ran 134 tests in 3.325s
OK
```

### 2.2 后两条（必须 exit 0）

```
py -3 -m codist.drawing check drawings/DRW-0016.md --stage list
```
```
pass
```
（exit 0）

```
py -3 -m codist.prd check prd/PRD-0001.md
```
exit 0，10 条 finding 全是既有 `E_AC_UNREACHABLE` **warn**（0 条 block）；本轮的改动没有增加或改变
注册侧的 warn 集合，只是在传了图纸声明时多一句“本图也没有声明该模块”。

### 2.3 图纸 steps 的 C-01…C-04

| 步骤 | 命令 | 期望 | 实际 |
|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_audit_fixes.AcResolvability` | 0 | **0** |
| C-02 | `py -3 -m unittest tests.test_audit_fixes.EntryProducer` | 0 | **0** |
| C-03 | `py -3 -m codist.drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list` | 2 | **2** |
| C-04 | `py -3 -m codist.drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list` | 2 | **2** |

**偏差（如实报）**：C-03/C-04 的命令**没有 `--root`**，CLI 按合同以当前目录（真实仓库）为根，于是先因
读不到夹具自己的 `prd/PRD-900{1,2}.md` 退 2（`E_TRACE_UNKNOWN`），没走到本轮判定面。
判定面证据用 `--root` 复跑（C-03′/C-04′，exit 2）：

- 无源码树 + 声明不到 → `E_AC_UNREACHABLE` @ `/acceptance/0/verify/cmd`，点名 `AC-01`；
- 有覆盖没声明 / 声明了没覆盖 → `E_ARTIFACT_UNPRODUCED` @ `/architecture/entrypoints/0/invoke`，点名 `EP-01`。

修 C-03/C-04 的 `--root` 要改 `drawings/`，不在本图写权内——已记进 `receipt.md` §1 末与 §5，请督导定夺。

## 3 两个方向各有的证据

- **AC 门 c1（放行）**：同一个**没有 `src/`** 的临时根上，`modules[].path_prefix = src/codist/demo`
  使 `-m codist.demo` 解析得到 → 无 `E_AC_UNREACHABLE`；把声明换成别的模块，同一根立刻报并点名
  `AC-01`（`AcResolvability.test_c1` 的对照断言）。
- **AC 门 c2（拒）**：`tests/fixtures/audit/no-src/`（自带 PRD、无 `src/`）→ CLI exit 2 +
  `E_AC_UNREACHABLE`；同一份 AC 补一条模块声明后 `unreachable_acs` 返回空（`test_c2` 断言）。
- **入口 c1（放行）**：真实图 `drawings/DRW-0016.md` 退 0 且无 `E_ARTIFACT_UNPRODUCED`；把 T03 的
  `ledger_core#validate_payload` 删掉后只报 EP-05 一条（证明不是空断言）。
- **入口 c2（有覆盖没声明）**：`ghost-entry/DRW-0001.md` → exit 2 + `E_ARTIFACT_UNPRODUCED`，点名
  `EP-01`/`codist.ghost_entry`；夹具里 T01 确实有 `authority_of:["ghost_entry#run"]`。
- **入口 c3（声明了没覆盖）**：`ghost-entry/DRW-0002.md` → exit 2 + `E_ARTIFACT_UNPRODUCED`；
  夹具里 `modules` 确实声明了 `src/codist/ghost_entry.py`，而没有任何任务覆盖它。
- **c4（is_new 不豁免）**：非属主任务新建别人模块下的文件 → `E_SCOPE_DRIFT`；无主新路径 + `repo` →
  `E_OWNER_UNKNOWN`；模块属主自己写同一新文件 → 放行；本任务 `created` 声明过的新建路径 → 放行。

## 4 改动

`src/codist/drawing.py`、`src/codist/prd_consistency.py`、`src/codist/drawing_selfproof.py`、
`src/codist/ownership.py`；`tests/test_audit_fixes.py`（我的两组换成真断言）；新增夹具
`tests/fixtures/audit/no-src/`、`tests/fixtures/audit/ghost-entry/`（生成器 `make_fixtures.py`）；
另按 REQ-113 口径更新了三处**写着“新文件直接放行”**的旧断言，并给四个用“无 src 副本根”的既有测试补
上 AC 解析目标（明细与理由见 `receipt.md` §3.3/§4）。

## 5 需要督导/评审定的两件事

1. **CLI 薄壳的承载模块解释**：真实图纸 EP-05（`codist.ledger`）/EP-07（`codist.impact`）的 `-m` 模块
   不在本图 `modules` 里（声明的是实现模块 `ledger_core`/`arch_impact`）。本轮把「入口 `wiring.to`
   落点所属的已声明模块」也当承载模块，否则这张已注册的真图会因 REQ-113 判红；ghost 的两个反向与
   这个解释无关。若督导要求严格按 `-m` 模块判，需要图纸下一版补 `ledger`/`impact` 两个 `modules`
   条目（`drawings/` 不在我写权内）——请裁。
2. **C-03/C-04 缺 `--root`**：见 §2.3；建议下一版图纸给这两条步骤补 `--root`。

另记一条**不属于本轮改动**的失败面（供督导排查）：全量跑 `tests.test_contract_e2e` 的 EP-04
（`codist.portability check --all`）会因 `tests/test_audit_fixes.py` 里 `CasesContract` 的不可移植命令夹具
（`C:\Python312\python.exe ...`，本轮 T01 新增的那条，HEAD 版本没有）报 `E_PORT_PATH`；该文件的那一段
不是 T04 改的，我没有动它。

## 6 落盘的白名单自查

只写了 `src/codist/`（4 个模块）、`tests/`（1 个测试文件 + 2 个夹具目录 + 4 处既有夹具口径）、
`dispatch/DRW-0016/T04/`；没有动 `prd/`、`arch/`、`docs/`、`drawings/`、真实 `ledger/`、`reviews/`、
`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01|T02|T03/`；没有 `git add`/`git commit`。
