# 任务：独立评审 ARCH-0001 **rev31**（只读，不跑测试套件）

你是独立评审者。被审对象是 `arch/ARCH-0001.md` 的 **rev31**：一次**只动棘轮基线与 3 个模块 status** 的收口批修订。
你没参与它；你的判定决定它能否 `arch register` 入账。

## 硬约束

- **只读**：不许改文件，不许跑全量套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`。
- 每条判定指到具体字段路径或行号；说不清触发条件的"假设性风险"不要写。

## 必读

1. `arch/ARCH-0001.md`：开头是 **rev31 变更说明**，其下是 rev30…历史说明，中间是 ```codist-arch 机器块。
2. `arch/ratchet.json`（工作基线）与 `arch/ratchet-baselines/ARCH-0001.rev31.json`（本版冻结快照）：
   **两者字节必须相同**。
3. `arch/ratchet-baselines/ARCH-0001.rev30.json`（父基线）：用来算"到底收紧了哪些文件的额度"。
4. `src/codist/arch_ratchet.py`：`_allowance`、`_changes`、`_authorize`、`check_ratchet` 的实际判据。
5. `dispatch/M8/OPS-LOG.md` §21（rev30 落账）与 §24（rev31 的顺序判定）。

## 这一版做了什么（自陈，你要核它是否成立）

rev30 在 ARCH 正文里写下收口条件：**M8 收口前必须①清掉 5 条临时 exception、②把整份基线按实测重新冻结**
（含回收 rev28/rev29 遗留的无 `due` 余量，例如 `arch_impact.py` 1768→实测、`next.py` 658→实测）。
rev31 就是兑现它的一版：

- 3 个模块 `planned` → `existing`（`arch_rubric`、`review_report`、`teaching_cards`）；
- `arch/ratchet.json` 的**每一行** `lines` 改成工作树实测值，**删掉全部 `approval` 与 `due`**；
- 22 行额度发生变化，全部是**收紧**（例如 `arch_impact.py` 1768→1571、`ledger_store.py` 800→499、
  `review_schema.py` 1016→976、`drawing_codes.py` 808→746、`next.py` 658→641）；
- 机器块另改 `revision`（30→31）、`title`（跟版）、`confirmation`，以及 `target_state` 里 M8 那行的
  `statement`（"13 个规划模块…落地" → "13 个模块已全部转正"）；
- 随后追加 `grant.recorded`（seq 407，reason 由 `arch_ratchet._reason` 原样算出，22 处额度变化）。

## 你要回答的问题（逐条，别合并）

1. **R1**：把整份基线按实测重冻、删掉所有 `approval`/`due`，是否**比 rev30 更严**？有没有哪一行
   实际上被**放宽**了（`_allowance` 变大）？请逐行核那 22 行，并明确回答"零放宽"是否成立。
2. **R14**：删掉 `due` 之后，"例外到期"这条机制在 M8 之后还剩什么？会不会出现"基线即实测、
   无人再看"的悬空？如果你认为有风险，指名应在哪个里程碑重开这条机制。
3. **3 个模块转正**：`arch_rubric`、`review_report`、`teaching_cards` 的 `responsibility` 与
   `src/codist/*.py` 的实际内容是否一致？有没有把"还没做的能力"写成 `existing`？
4. **`target_state` 的 M8 行**：改后的 statement 是否与机器块 `modules` 的 status 一致？
   `arch_model` 的 `E_ARCH_MODULE_GHOST`（非 existing 必须在 target_state 里）会不会因此被绕过？
5. **`grant.recorded` 的必要性**：22 处额度变化里，有没有哪一处**本来不需要授权**（比如只是把
   `approval` 折进 `lines` 而额度没变）？如果有，属于"多要了一次授权"，请指出。
6. **与在建图纸的关系**：`DRW-0024` 现在钉 rev30（已注册 rev2）。rev31 落账后它会被判
   `E_ARCH_STALE` 吗？按 `drawing_arch_pin` 的判定链核一遍，并说明"必须再升一版重钉"这个结论是否成立。
7. **有没有本来该在这一版做、却漏掉的**（例如 `components`/`layers`/`wiring` 与实测不符、
   `gaps` 里该关的没关）。

## 输出（JSON，除它以外不要写别的）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这版改了什么、你判它成立的理由",
  "coverage_req_refs": ["REQ-94", "REQ-12", "..."],
  "findings": [
    {"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
     "message": "问题是什么、为什么这样不成立", "fix": "可执行修法"}
  ]
}
```

口径：任何 P0/P1 → `fail`；只有 P2/P3 可 `pass` 但必须列全。没问题就给 `pass` 与空 `findings`。
`coverage_req_refs` 必须覆盖 `REQ-94` 与 16 条 M8 需求（`REQ-12/13/14/16/17`、`REQ-158..168`）。
