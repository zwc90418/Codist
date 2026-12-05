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


## 上一轮（r2）的 2 项 P1 + 3 项 P2 与本次处置

1. `PIN_EFFECTIVE_SEQ`：我**撤回**了"两图必然 stale"的说法。文档现在的口径是：
   `drawing_arch_pin._registered_before_latest_arch` 对**注册早于 rev30** 的图豁免，
   所以 `DRW-0023`（已 `drawing.closed`）与 `DRW-0024` rev1（#381）**都不会因本版报 `E_ARCH_STALE`**；
   它们**下一次升版**时才必须对齐 rev30。请你按判定链核这条是不是事实。
2. `ALIGN_MIXES_REPAIR`：采纳。文档把 DRW-0024 拆成**两次升版**：
   **rev2 = align**（只新增重钉任务、只换 pin，普通任务一字不动）；**rev3 = repair**（consumes 等债务）。
   不再把 repairs 塞进 align 版。
3. `GRANT_REF_MISMATCH`：采纳。`approval.capability_ref` 与 `confirmation.capability_ref` 现在统一是
   `#ratchet-rebaseline-rev30b`，与 `grant.recorded#392` 的 `authorization` 逐字相同。
4. `CAP_BASIS_GAP`：采纳。上限按工作树实测收紧为：`drawing.py` 1473→**1560**、`review.py` 2052→**2160**、
   `review_model.py` 617→**660**、`review_schema.py` 976→**1030**、`review_channel.py` 1373→**1430**；
   文档的"批准依据"表逐文件写实测 / 基线 / 上限 / 净增 / 可量化依据（不再有 348 行这种拍脑袋余量）。
5. `REV_NOTE_ORDER`：采纳。`rev30 变更说明` 现在在**文件开头第 3 行**、`rev29` 之前；
   全文换行统一为 CRLF（`arch check` 按字节比对注册快照）。

## 请复核

1. `arch check` 退出 0；`arch/ratchet.json` 与 rev30 快照逐字节相同；标记指向 rev30 快照；
   5 条例外与 `grant.recorded#392` 的额度差额一一对应。
2. 文档对图纸的结论（豁免 + 两次升版拆分）是否与 `drawing_arch_pin` / `alignment` 的实际判定一致。
3. 若仍判 fail，只报**会误导后续施工或收口**的项，并给可执行修法；P2/P3 照旧列全。
