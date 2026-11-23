# 任务：独立评审 ARCH-0001 **rev30**（只读，不跑测试套件）

你是独立评审者。被审对象是 `arch/ARCH-0001.md` 的 **rev30**：一次**只改棘轮基线、不动机器块**的修订。
你没有参与它；你的判定决定它能否 `arch register` 入账。

## 硬约束

- **只读**：不许改文件，不许跑全量套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`。
- 每条判定指到具体字段路径或行号；说不清触发条件的"假设性风险"不要报。

## 必读

1. `arch/ARCH-0001.md`：开头是 **rev30 变更说明**，其下是 rev29…历史说明，中间是 ```codist-arch 机器块。
2. `arch/ratchet.json`（工作基线）与 `arch/ratchet-baselines/ARCH-0001.rev30.json`（本版冻结快照）：
   **两者字节必须相同**。
3. `arch/ratchet-baselines/ARCH-0001.rev25.json`（父基线）：用来算"到底调了哪些文件的额度"。
4. `src/codist/arch_ratchet.py`：`_valid_row` / `_valid_approval` / `check_ratchet` 的实际判据。
5. `docs/MILESTONES.draft.md`：M8/M9 边界。

## 这一版做了什么（自陈，你要核它是否成立）

rev29 的基线把 `review.py`（2038/2052）、`drawing.py`（1473/1473）等文件卡在**当前行数**，
施工期改一行即 `E_ARCH_RATCHET_GROWTH`；`drawing_relations.py`（397）、`impact_points.py`（400）、
`worker.py`（400）又压在 400 行上限，任何真实修复触发 `E_ARCH_RATCHET_NEW`。
rev30 因此：① 新冻结快照；② 三个 ≥400 行文件保持现状行数为基线、另给 `approval`（owner=supervisor，
到期=M8 收口批）；③ 三个 ≤400 行文件以 **401** 为现状上限、`approval` 给真正上限；
④ 机器块一字不改（`arch_hash` 不变，已注册图纸不需要重钉）；⑤ 标记行改指 rev30 快照并附 `grant.recorded`。

## 你要回答的问题（逐条，别合并）

1. 这次 rebaseline 是否违反 **R1**（冻结现状基线 / 新增或恶化阻断 / 例外必须有 owner 与到期日）
   与 **R14**（门禁基础设施必须持续运行）？特别核：**例外真的带 owner 与到期日了吗？到期日可核吗？**
2. 对三个 ≤400 行文件用"401 + approval"的写法，是否只是绕开 `E_ARCH_RATCHET_NEW` 的字面，
   而丢掉了它"新文件不得超过 400 行"的意图？如果是，给出不绕开的替代写法。
3. `approval.lines` 给出的上限是否有依据（不是拍脑袋）？超额使用时会不会至少留下
   `W_ARCH_RATCHET_APPROVED` 痕迹？
4. 机器块一字不改 → `arch_hash` 与消费切片不变 → 已注册图纸（`DRW-0023`/`DRW-0024`）**不需要重钉**。
   这个推论成立吗？请按 `drawing_arch_pin` 的判定链（pin hash / `E_ARCH_STALE` / 消费切片等价）核一遍。
5. 本版是否引入了"基线已放宽、但没有任何后续收紧机制"的悬空风险？如果会，指出到期后必须做什么。

## 输出（JSON，除它以外不要写别的）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这版改了什么、你判它成立的理由",
  "findings": [
    {"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
     "message": "问题是什么、为什么这样不成立", "fix": "可执行修法"}
  ]
}
```

口径：任何 P0/P1 → `fail`；只有 P2/P3 可 `pass` 但必须列全。没问题就给 `pass` 与空 `findings`。


## r1 结论：`fail`，共 6 条

## 上一轮（r1）的五项 P1 与本次处置（**逐条核**，别只看我说改了）

1. `R1_NO_DUE`：5 个保留的例外行现在都带 `due: "M8@2026-12-31"`（双锚格式，`debt_due` 认得），
   与 `owner=supervisor` 一起构成 R1 要求的"owner + 到期日"。请核 `arch/ratchet.json` 每一行。
2. `R1_SILENT_401`：**已删掉四个 ≤400 行文件的预占条目**（`channel_adapter` 400、`drawing_relations` 397、
   `impact_points` 400、`worker` 400）。400 行硬限恢复，第 401 行照旧 `E_ARCH_RATCHET_NEW`。
   现在基线里只有 5 个本就 >400 行的文件带例外。
3. `CAP_BASIS`：文档新增"批准依据"表，逐文件列实测行数、现状基线、批准上限与预计净增依据
   （并按你的要求把实测值改成 2038/616/1371 这类现状数）。
4. `PIN_SCOPE_CHANGED`：删掉"必然 stale"的断言，改成按实际判定：`DRW-0023` 已 `drawing.closed`，
   按收口豁免不重钉；`DRW-0024` 未收口，会被判 `E_ARCH_STALE`，随它的 rev2（`--reason align` 新增重钉任务）
   对齐到 rev30，债务见 `M8B-DRW0024-REV2`。
5. `M8_CLOSE_SKIPS_DEBT`：文档写死收口条件——**M8 收口前必须清掉这 5 条临时 exception**
   （实测已 ≤400 的移出基线、仍超限的按实测收紧并逐项核准），再冻结、授权、注册 rev31。
   这正是让 `due` 真的挡住收口的手段，而不是等 M9 自动撤销。
6. `REGISTER_UNMAPPED`：`review_lenses` 已落盘且由 T02 交付，本版一并转正（共 10 个模块 existing）。

## 请复核的三件事

1. `arch check` 现在退出 0（可只读运行）；`arch/ratchet.json` 与 rev30 快照逐字节相同；标记指向 rev30 快照。
2. 5 条例外与 `grant.recorded#391` 的额度变化一一对应（不再有 401 预占那种静默放行）。
3. 如果仍判 fail，请**只报你确认会误导后续施工或收口的项**，并给出可执行修法；P2/P3 照旧列全。
