# C3A：清三条技术债（测试豁免 / created 覆盖文案 / flow+note 码表）

你是本仓（`F:\codist`，codist 施工链工具）的施工 worker，走 codex 通道。这是**代码 + 测试**任务，
不涉及任何图纸。读完再动手，全程**不写 Git**（`git show`/`git status`/`git diff` 只读可以）。

## 背景（为什么现在做）

A① 十二张历史图纸已全部迁到 `codist/drawing@7` 并注册完毕。过程中留下三处「临时妥协」，
现在要清掉，否则下一个施工会话会继续踩：

1. `DRW-0014 rev2` 已经把 `ledger#main` 的双属主解掉了（T08 的错误声明移除，交给 T07），
   但测试里还留着当时为了让红灯变绿的**放行豁免**；它们是惰性豁免，留着会误导。
2. `E_CREATED_COVERAGE` 的提示文案写「工作树里不存在这个既有文件」，而实际判据是
   「本图没有声明覆盖」——文件往往存在。施工会话被这句话误导过两次。
3. `flow_model` 的真实拒绝码（`E_FLOW_DEAD_END`、`E_BLOCK_CODE_INVALID` 等）与 `note` 的码表
   没有进 `code_registry`，导致图纸的 wiring 负例只能写「已登记同义码」、真码塞进文字。

## 任务一：删掉两处惰性豁免

- `tests/test_cli_exit.py`：干净副本用例现在断言 `codes == {"E_OWNER_DUPLICATE"}`（约 L99–L105，
  有一句注释说「同时出现别的 E_* 一律失败」）。冲突已不存在 → 改成**期望空集合**
  （`self.assertEqual(codes, set(), ...)`），注释改成「干净副本不应有任何 finding；A①-11 解掉
  `ledger#main` 双属主后这条放行已撤掉」。
- `tests/test_decision_record.py`：找到按 `E_DECISION*` 过滤的那个 helper/断言（用它来忽略别的码），
  把过滤去掉，让它对**全部** codes 做断言。若去掉后测试红，说明还有真实冲突——**不要**改回过滤，
  先写进 `report.md` 说明卡在哪。

复跑并留证据：

```
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.test_cli_exit -v          > dispatch\C3A\run\01-cli-exit.out 2>&1
py -m unittest tests.test_decision_record -v   > dispatch\C3A\run\02-decision-record.out 2>&1
```

## 任务二：改 `E_CREATED_COVERAGE` 的文案

- 代码在 `src/codist/drawing_checks.py`（`check_created_coverage` 里，「没有本图 created 覆盖，
  且工作树里不存在这个既有文件」那句，约 L1156–L1162）。改成不能误读的表述，例如：
  「{ref} 既没有本图 `created` 覆盖，也不属于本图声明且已存在的既有文件/目录（判据是声明，不是文件在不在）」。
- 同步 `src/codist/drawing_codes.py` 里该码的说明（约 L484）。
- 改文案会让断言这句话的测试变红：`tests/test_m5b_checks.py`（L60、L1067、L1079、L1094、L1107 附近）
  与其它 grep 到该文案的地方。**逐处改成新文案**（这是文案同步，不是放宽断言）。
- 全仓再 grep 一次旧文案，确保没有漏（`docs/` 里的说明也要同步，若有）。

复跑：`py -m unittest tests.test_m5b_checks -v > dispatch\C3A\run\03-m5b.out 2>&1`

## 任务三：把 flow/note 的真实拒绝码并入 `code_registry`

- `src/codist/code_registry.py` 的 `KNOWN_REJECT_CODES` 是由若干**表**并起来的（L41 起，
  注释说「任何一张表新增码都会自动进入」）。先读清结构，再看：
  - `src/codist/flow_model.py`、`src/codist/flow.py` 实际 `raise`/返回的 `E_*` 码；
  - `src/codist/note.py` 有哪些拒绝路径、码是什么（可能一个都没有 → 那就如实说明「note 无码」，
    不要新造码）。
- 把**真实存在**的码加进对应的表（不要发明新码，不要改行为），并加一条测试证明
  「注册集合 ⊇ 源码里出现的拒绝码」——最省事的形式：在 `tests/test_codes_have_fix.py` 或
  `tests/test_ledger_codes.py` 旁边加一个 `tests/test_flow_note_codes.py`，
  扫描 `flow.py`/`flow_model.py`/`note.py` 源码里 `E_[A-Z_]+` 字面量，断言它们都在
  `KNOWN_REJECT_CODES` 里（若有明确的非拒绝码例外，写进白名单并注明原因）。
- 复跑：`py -m unittest tests.test_codes_have_fix tests.test_ledger_codes tests.test_flow_note_codes -v > dispatch\C3A\run\04-codes.out 2>&1`
  以及 `py -m codist.code check` 若存在该子命令。

## 硬规矩

1. **可写范围**：`src/codist/code_registry.py`、`src/codist/drawing_checks.py`、
   `src/codist/drawing_codes.py`、`src/codist/flow_model.py`（仅当必须，且只加码表不改行为）、
   `tests/test_cli_exit.py`、`tests/test_decision_record.py`、`tests/test_m5b_checks.py`、
   `tests/test_flow_note_codes.py`（新建），以及三处 `docs/` 文案。
   **不许**动 `drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`docs/PROGRESS.md`。
2. **不写 Git**（任何 `git add/commit/checkout/restore/stash` 都禁止）。
3. **不许跑全量套件**（`unittest discover`）；只跑上面点名的模块。全量由督导跑。
4. 不许删断言、不许把断言改弱、不许 skip；文案改动要**同步断言的新文案**，不是删掉断言。
5. 不许新增拒绝码；只登记已存在的。
6. 如果某一项做不下去（比如去掉过滤后真的红了），**不要硬改测试**：在 `report.md` 里写清
   卡在哪条、报什么码、你建议怎么修，其余两项照做。

## 产出

- 证据目录 `dispatch/C3A/run/`（上面每条命令的输出）。
- `dispatch/C3A/report.md`，结构：
  - `STATUS: done` 或 `STATUS: partial`（哪项没做完、为什么）
  - 三项逐条：改了什么文件、改前改后断言是什么、复跑结果（`Ran N` + OK/FAILED）
  - 新增的码清单（任务三），以及源码里「不是拒绝码」而被排除的 `E_*` 白名单与理由
  - 你**没有**做但认为下一步该做的事（≤5 条）
- `dispatch/C3A/receipt.md`：逐文件 diff 摘要（文件 → 改了什么，一行一个）。

## 收尾自查

```
py -m unittest tests.test_cli_exit tests.test_decision_record tests.test_m5b_checks -v > dispatch\C3A\run\90-all-targeted.out 2>&1
py -m codist.drawing check --stage list drawings/DRW-0001.md
py -m codist.review check --type drawing --root .
```

最后一条若红，说明你动到了不该动的东西——立刻回退并写进 `report.md`。
