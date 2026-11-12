**结论：fail；新增 p0=0、p1=0、p2=1。** pin 与派生产物核对通过，但新增辅助脚本写死机器路径，未满足本轮 p2 清零要求。另记录 title 残留 p3 一条。

**未落盘**：当前沙箱只读，以下为 `dispatch/PIN-REV31/codex-r2.md` 全文。未修改文件、写账本或提交 Git，未运行测试套件。

1. **占位口径：通过。** ARCH 重算 `content_digest` 为 `aa524085…ffa77c`；MILESTONES 重算 `content_hash(plan_document(block))` 为 `14577f45…15e3df`，均与占位一致。原始里程碑机器块 hash 为 `a4586ec8…5909`，确实采用了正确口径。两个 `prompt` 与模板渲染结果 UTF-8 字节完全一致，`created_by=supervisor` 合法。目标 M6 承担四类制品评审，合理。证据：[ARCH 占位](/F:/codist/reviews/ARCH-0001.rev17.placeholder.json:3)、[里程碑占位](/F:/codist/reviews/MILESTONES.rev22.placeholder.json:3)、[模板](/F:/codist/src/codist/review_placeholder.py:68)、[M6](/F:/codist/docs/MILESTONES.draft.md:231)。

2. **rev22 来源：通过。** 机器块无 `revision`。前一次确认为 seq225/rev21；对 seq235 之前的事件调用 `next_rev` 得到 22，seq235 的 `object.rev` 正是 22。包含 seq235 后再调用则得到 23。证据：[前次确认](/F:/codist/ledger/current.jsonl:225)、[本次确认](/F:/codist/ledger/current.jsonl:235)、[版本推导](/F:/codist/src/codist/milestones.py:669)。

3. **影响面记录：通过。** 从 rev16/rev17 正文及已验证账本重算，diff 完全相等，摘要为 `575a3b8b…794ad4`；`verify_content` 返回空问题列表，`verified_content=true` 有依据。`affected` 与旧记录完全相等，并覆盖 PRD 候选下界，四类集合均无缺项。结构变化数组和 flags 均为空，`minor` 成立。证据：[新记录](/F:/codist/arch/impacts/PRD-0001.rev31__ARCH-0001.rev17.json:51)、[旧集合](/F:/codist/arch/impacts/PRD-0001.rev31__ARCH-0001.rev16.json:2)、[复算逻辑](/F:/codist/src/codist/arch_impact.py:517)。

4. **PROGRESS：通过，但需准确表述。** `plan --check` 因无法打开 `ledger/.lock` 失败；直接调用同一 `derive/render` 后，与文件逐字节一致，DRW-0016 恰好一行。因此删除旧重复行符合当前派生结果，不构成问题。**代码没有图纸行去重逻辑**，不能称为“生成器主动去重”，也不能单凭结果证明历史编辑方式。证据：[当前行](/F:/codist/docs/PROGRESS.md:189)、[输入读取](/F:/codist/src/codist/plan_model.py:37)、[逐行渲染](/F:/codist/src/codist/plan_render.py:123)。

5. **ARCH title：p3。** title 仍描述 rev15/PRD rev29；机器版本与上游判据读取独立字段，不解析 title 中的版本文字。`arch check --placeholder`、`milestones check` 均退出 0，快照校验也通过。需注意：**title 参与内容 hash 和快照 hash**，只是当前各处记录一致，没有误判；后续修正文案应随新 revision 注册，不能原地改已注册快照。证据：[残留 title](/F:/codist/arch/ARCH-0001.md:538)、[内容摘要](/F:/codist/src/codist/arch_schema.py:294)、[快照校验](/F:/codist/src/codist/arch_snapshot.py:104)。

6. **账本事件：通过。** `ledger verify --schema`、`--full` 均退出 0，共 235 条事件。旧账本前缀完全不变，仅追加 seq234/235；payload 与注册/确认出口一致，未发现夹带其他施工内容。ARCH 快照字节及内容摘要均通过核对。证据：[seq234](/F:/codist/ledger/current.jsonl:234)、[seq235](/F:/codist/ledger/current.jsonl:235)、[确认 payload](/F:/codist/src/codist/milestones.py:830)。

7. **越权与断言：目录范围通过；另发现辅助脚本 p2。** `git status --porcelain --untracked-files=all`、`git diff HEAD --stat` 对 `prd/`、`drawings/`、`src/codist/`、`tests/` 均为空，`git diff -- tests/` 为空，没有修改断言或版本字面量。三条断言转绿与本次门禁、派生复算及现有套件日志一致；本评审未重跑测试。证据：[门禁断言](/F:/codist/tests/test_m5_gates.py:41)、[派生断言](/F:/codist/tests/test_m5_progress.py:65)、[套件结果](/F:/codist/dispatch/PIN-REV31/full-suite.log:130)。

新增 p2 的具体依据：四个新增脚本均硬编码根目录，其中两个直接向该目录写占位。换到另一 checkout 执行时，仍会读取或写入原目录，违反 [AGENTS.md:100](/F:/codist/AGENTS.md:100)。最小修复是从脚本位置推导仓库根，或接收显式 `--root`。

```json
{
  "conclusion": "fail",
  "summary": "pin、占位、影响记录、账本及派生产物核对通过；新增辅助脚本硬编码机器路径，尚有一条 p2 未清零。",
  "issues": [
    {
      "id": "R2-01",
      "severity": "p2",
      "target": "dispatch/PIN-REV31/arch_placeholder.py:16",
      "note": "新增脚本写死机器根目录，且第38行据此写占位；ms_placeholder.py:18/43 同样如此，assert_scope.py:18、tail.py:10 也绑定该目录。另一 checkout 执行会访问原仓库，违反 AGENTS.md:100。最小修复：四处统一从 pathlib.Path(__file__).resolve().parents[2] 推导根目录，或显式接收 --root。"
    },
    {
      "id": "R2-02",
      "severity": "p3",
      "target": "arch/ARCH-0001.md:538",
      "note": "title 残留 rev15/PRD rev29，与 revision=17、prd.rev=31 不一致。机器门不解析标题中的版本文字，当前内容摘要、占位和快照一致，未造成误判。最小修复：下一次合法升版时改为无版本号标题并同步注册，避免原地修改已注册内容。"
    }
  ]
}
```

结论：**fail；新增 p0/p1/p2 共 1 条（0/0/1）**。