# FIX-SIG-MERGE：E_STEP_USES_LATER_ENTRYPOINT 不再把不同旗标当成同一条边

你是本仓施工 worker。只修 `drawing_relations` 的签名归并；不跑冷启动、不改图纸、不写 Git。
修完写 `dispatch/FIX-SIG-MERGE/report.md` 与 `receipt.md`，停下等 astra 复审。

## 事实（可复核）

- RUN10B 首轮 76 条里 11 条是 `E_STEP_USES_LATER_ENTRYPOINT`：10 条 `ledger verify` 家族
  + 1 条 `plan --stdout`（`dispatch/RUN10B/report.md` §2、`docs/progress.md` 的 RUN10B 段）。
- 根因：`src/codist/drawing_relations.py:79` 的 `_command_signature` 只取“模块 + 第一个
  非旗标 token”，于是 `codist.ledger verify --schema`、`--payload-limit`、`--full` 同签名；
  早期任务跑任一 `verify` 都会撞上后置任务创建的入口。
- 现有测试：`tests/test_drawing_relations.py:130` 要求可选段 `[...]` 仍被剥掉；
  `:136` 要求不同子命令不匹配。

## 目标

`E_STEP_USES_LATER_ENTRYPOINT` 只在该步骤**真的命中**某个入口时才判：
签名按“模块 + 子命令 + 其余 token（含旗标）”逐字比较；`[...]` 可选段仍剥掉；
同一子命令但不同旗标不再算同一条边。

## 合同

### 1. 实现

只改 `src/codist/drawing_relations.py` 的 `_command_signature`：

- 去掉 `{python}` 与 `-m`、去掉 `[...]` 之后，**保留模块后的全部 token 及顺序**
  （不再只取第一个非旗标 token）。
- 返回 `tuple(tokens)`；空命令仍返回 `()`。
- 不改变 `_check_steps`、`_closure`、`E_ENTRY_CREATED_TWICE` 或其它判定。
- docstring 写清：同一子命令不同旗标不是同一条边；可选段仍剥掉。

### 2. 测试（`tests/test_drawing_relations.py`）

新增至少两条：

1. `test_same_subcommand_different_flags_does_not_match`：把 fixture 的 EP-02 改成
   `{python} -m codist.demo_t07 follow --json`，T01 步骤仍是 `follow`；
   断言 **不出现** `E_STEP_USES_LATER_ENTRYPOINT`。
2. `test_same_subcommand_same_flags_still_matches`：EP-02 与 T01 步骤都用
   `follow --json`；断言 **出现** `E_STEP_USES_LATER_ENTRYPOINT`。

再保留/复跑：
- `test_command_signature_strips_optional_segments` 仍通过（`follow [--json]` 对 `follow`）；
- `test_different_subcommand_does_not_match` 仍通过。

### 3. 文档

`docs/DRAWING-CODES.md` 的 `E_STEP_USES_LATER_ENTRYPOINT` 行（约 :192）把 fix 补一句：
“签名按模块 + 子命令 + 旗标逐字比较；同一子命令不同旗标不是同一条边。”
不改其它行、不改章节标题。

### 4. 验证（证据落 `dispatch/FIX-SIG-MERGE/run/`）

1. `py -m unittest tests.test_drawing_relations -v` → `01-relations.out`
2. `py -m unittest tests.test_drawing_selfproof -v` → `02-selfproof.out`
3. `py -m unittest tests.test_contract_e2e -v` → `03-contract-e2e.out`
4. `py -m unittest tests.test_negative_cli -v` → `04-negative-cli.out`

`py` 不可用时用已安装的 Python 3.12，`PYTHONPATH=src`，并在收据写明。

## 边界

- 只改 `src/codist/drawing_relations.py`、`tests/test_drawing_relations.py`、
  `docs/DRAWING-CODES.md`、`dispatch/FIX-SIG-MERGE/**`。
- 不改 `teaching.py`、`skills/`、图纸、ledger、PRD/ARCH。
- 不写 Git；不跑全量套件（督导跑）；不嵌套 codex；不发起评审。

## 报告与收据

- `report.md`：首行 `STATUS: done`；≤1 屏；写清签名新规则、两条新测试、4 条命令退出码、
  对已注册图的潜在影响（只影响 `E_STEP_USES_LATER_ENTRYPOINT`，不回溯已注册图）。
- `receipt.md`：逐条命令 + 退出码 + 摘要；给出修改行号。
