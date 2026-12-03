STATUS: blocked

# DRW-0056/T02 · R44 收尾阻塞回执

## 1. 结论

图纸 DRW-0056 rev5，ARCH rev70。C-1 至 C-5 均退出 0，文档评审 38 项、M6 66 项、五组回归 93 项全部通过，七文件预算达标。指定 Astra 自评审的两次尝试均超时，完成门仍缺独立评审及 P0/P1/P2 计数。

## 2. 步骤 1 · 真实生产包的拒绝矩阵

每个负例复制生产端生成的 baseline 图纸包，按对象角色重绑更改字节的 SHA、长度、路径和上级引用。表中每个拒绝分支实测均为 0 次签发、0 次规范 `.raw` 读、0 次任意 `.raw` 读、0 次派发，前驱的缺件标志为 false。

| 副本变更 | 独立入口 finding | 前驱入口 finding |
|---|---|---|
| 省略宿主 exec SHA | `/input/doc_receipt/exec` | `/input/prior/trusted_host` |
| 置坏宿主 exec SHA | `/input/doc_receipt/exec` | `/input/prior/trusted_host` |
| 换错宿主 exec SHA | `/input/doc_receipt/exec` | `/input/prior/exec` |
| 宿主实际作者与成功评审通道相同 | `/input/doc_receipt/independence` | 同左 |
| 地址改为相同字节的非规范键 | `/input/doc_receipt/snapshot` | `/input/prior/artifact` |
| 收据顶层 `type` 不符 | `/input/doc_receipt/artifact` | `/input/prior/artifact` |
| 报告、收据、exec 的上游声明共同置空 | `/input/doc_receipt/exec/upstream_materials` | 同左 |
| 显式材料映射与会话证据冲突 | `/input/materials` | 入口无此参数 |

另有同作者叠加缺快照的优先级对照，两入口仍只报 `/input/doc_receipt/independence`，各计数为零。原样包和序列化报告各签发一次、读取规范地址一次。独立入口派发 0 次，前驱各派发 1 次。施工前红测记录 15 个子用例失败，既有焦点实跑记录逐个元组，本轮 C-1 复跑包含该矩阵。 [红测](../../../run/r44/01-red.out) · [逐项实测](../../../run/r44/10-matrix-and-fixtures.out) · [矩阵](../../../tests/test_doc_review_run.py#L6376)

## 3. 步骤 2 · 签发与重放

```python
def seal_prior_bytes(
    *, report: Mapping[str, Any], receipt: CheckedJSON, execution: CheckedJSON,
    host: HostBinding, materials: MaterialEvidence,
    expected_pins: Sequence[Mapping[str, Any]] | None = None,
    expected_materials: Mapping[str, str] | None = None,
) -> SealedBytes | Rejected:
```

- `CheckedJSON` 封装按对象角色取得的字节和逻辑地址。`HostBinding` 来自调用方持有的 exec 摘要、实际作者和候选身份及字节，或指定的前驱身份及历史模式。`MaterialEvidence` 来自候选机器块、同版归档／注册事实、里程碑确认事件和会话已验证的上游整件。显式 pins 和材料映射与这些权威事实一起核对。 [核算入口](../../../src/codist/doc_receipt_binding.py#L212) · [输入适配](../../../src/codist/review_checks.py#L1335) · [取证](../../../src/codist/review_checks.py#L1377)
- 全部事实一致时，唯一构造点生成冻结凭据，固定规范键、摘要、长度、报告／收据／exec 字节、pins、材料映射及逐片答卷元数据。缺少宿主或上游依据、字节或身份绑定冲突、元数据不可读均返回带路径和消息的 `Rejected`，执行重放对外返回 `E_REVIEW_RECORD_STALE`。核算器只接收事实，实际 `.raw` 读取由 `read_prior_bytes` 执行。 [构造](../../../src/codist/doc_receipt_binding.py#L291) · [读点](../../../src/codist/review_checks.py#L932) · [对外拒因](../../../src/codist/review_checks.py#L1483)
- **无上游 PRD**。有效候选机器块确证空 pins，三方清单为空且材料映射恰含候选原文时，在带宿主绑定的无 root 重放中可以通过。 [独立入口](../../../src/codist/review_checks.py#L1446)
- **ARCH**。缺 PRD pin 拒签。没有前版的合法 baseline ARCH 以本版 PRD pin、已验证整件及宿主绑定通过。 [必需 pins](../../../src/codist/doc_receipt_binding.py#L21) · [历史取证](../../../src/codist/review_checks.py#L1398)
- **只有摘录**。`require_execution=False` 重建覆盖，核对显式 pins／材料，零签发、零原文读取。执行模式有非空上游时须提供同版整件。 [摘录对照](../../../tests/test_doc_review_run.py#L6484)
- **规范快照缺失与读故障**。全套预检通过后读规范键一次。前驱只将实际读取的 `FileNotFoundError` 或 `KeyError` 记作缺件，走原可继承项不可验证的分支。独立执行入口在缺件时返回 stale，`PermissionError` 或错字节也返回 stale，前驱不标缺件。已知绑定冲突在读取前拒绝。 [前驱](../../../src/codist/review_checks.py#L1584) · [对照](../../../tests/test_doc_review_run.py#L5957)
- **历史报告**。同版注册、归档或唯一确认事件确证 pins，使逐代节点进入同一签发器。读后核对机器块、注册版或确认投影，以该次 exec 绑定的历史 facts、来源报告和收据摘要、逐片证据及逐跳原文重放。合法多代继承及换包、缺历史 facts 的拒绝继续由既有对照覆盖。 [历史取证](../../../src/codist/review_checks.py#L1398) · [读后重放](../../../src/codist/review_checks.py#L1488) · [历史负例](../../../tests/test_doc_review_run.py#L4501)

## 4. 同批退役

| 旧位置 | 处置 |
|---|---|
| `doc_snapshot.py:42` 的 `seal_prior_bytes` 与 `review_checks.py:940` 的 `_prior_seal` | 旧裸三元组包装与工厂删除。生成端和签发器共用 `snapshot_key`。 |
| `doc_delta.py:63` 的 `same_exec_artifact`、L78 的 `preflight_exec_materials`，`review_checks.py:1377` 的 `_check_exec_binding`、L1454 的 `_check_exec_upstream_bytes` | 两入口的旧宿主、身份和材料检查退出执行路径。`_load_binding` 取首读事实，交给同一函数判定。 |
| `review_checks.py:1670` 的前驱字典 reader 回灌 | 前驱直接把同次签发的凭据及读取结果传给共用读后重放。答卷、题面、引文、rubric 和 coverage 仍在重放中核验。 |

两入口各调用同一绑定适配，再从唯一读点消费签发结果。兼容 CRLF 的分片范围算法移入已有的纯分片模块。 [适配](../../../src/codist/review_checks.py#L1335) · [读点](../../../src/codist/review_checks.py#L932) · [生产命名](../../../src/codist/doc_review.py#L237) · [分片算法](../../../src/codist/doc_delta.py#L358)

## 5. P1-1 · 宿主摘要契约和夹具

`test_nonindependent_reviewer_rejected` 原先两次调用只传 `author_channel`。现在从生产者输出的 exec 文件字节取 SHA，分别传 `trusted_exec_sha256=trusted_exec_sha256`。同作者 `self.assertFalse(out["ok"], out.get("findings"))` 及 `self.assertEqual(out["code"], "E_REVIEW_RECORD_STALE")`、异作者 `self.assertTrue(ok["ok"], ok["findings"])` 的要求照旧。矩阵对同一合法包分别省略、置坏、换错摘要，断言零签发、零规范和任意原文读、零派发以及对应 finding。 [正反例](../../../tests/test_doc_review_run.py#L6834) · [矩阵](../../../tests/test_doc_review_run.py#L6376)

C01 上游错版按生产键和宿主绑定重绑，仍命中 `/input/doc_receipt/exec/upstream_materials`。C04 分片答卷及题面篡改夹具保留对象角色和真实宿主约束，仍命中 `/input/doc_receipt/answers/1`，非法覆盖形状命中 `/coverage/req_refs`。历史空 facts、缺 rubric、ARCH 补造行证据分别实际命中 `/input/doc_receipt/facts_file`、`/rubric`、`/coverage/lines`。 [finding 验证](../../../run/r44/10-matrix-and-fixtures.out)

## 6. 门禁、预算与自评审

命令在指定解释器和 `TEMP/TMP=F:\codist\.tmp`、`PYTHONPATH=F:\codist\src` 下逐项运行。下表的 Python 命令均以 `E:\python\python.exe -X utf8` 开头。

| 门禁 | 命令（Python 部分省去公共前缀） | 退出码与尾部 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | 0，`Ran 38 tests in 18.225s`，`OK` | [11](../../../run/r44/11-close-doc.out) |
| C-2 | `-m unittest tests.test_m6_review` | 0，`Ran 66 tests in 2.297s`，`OK` | [12](../../../run/r44/12-close-m6.out) |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0，`Ran 93 tests in 1.553s`，`OK` | [13](../../../run/r44/13-close-regression.out) |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | 0，`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED` | [14](../../../run/r44/14-close-arch.out) |
| C-5 | `git diff --check -- src/codist tests` | 0，空输出 | [15](../../../run/r44/15-close-diff-check.out) |

| 模块 | 实测／上限 |
|---|---|
| `doc_receipt_binding` | 292／400 |
| `review_checks` | 1803／1817，与收尾前 1803 行持平 |
| `doc_delta` | 369／400 |
| `doc_snapshot` | 370／400 |
| `doc_review` | 399／400 |
| `doc_facts` | 391／400 |
| `doc_materials` | 400／400 |

[七文件复量](../../../run/r44/16-close-budgets.out)

```text
11-close-doc.out         03fc553272d2e954688d410edc870e82bb72e13cf95294333e970af9f6f8263a
12-close-m6.out          08291f17d48794e71630b251a6d6e9929522a6dd788b4c61f9c141aa80da805b
13-close-regression.out  10ebe171c7c5358d2728ea4b6231b30f88792b3dd5061b44171ce27ddf6d84e7
14-close-arch.out        9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4
15-close-diff-check.out  e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
16-close-budgets.out     8697c9e389c41383ee13e9090dc4ac22665b5bed22c89adb200b2dfe6add0eaf
```

指定的 `E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r44.md --out dispatch\DRW-0056\T02\astra-r44.md --model gpt-6.2-astra --effort high --repo .` 已执行。脚本两次尝试均到达 300 秒时限，退出 2，`astra-r44.md` 为 0 字节。P0/P1/P2 无可登记结果。 [尝试 1](astra-r44.attempt1.log) · [尝试 2](astra-r44.attempt2.log)

另用原有三条测试做进程内追踪。两条全 current 负例先在 `/input/doc_receipt/exec` 拒绝，补宿主绑定后到达逐项证据检查。旧题面夹具先在 `/input/doc_receipt` 拒绝，按生产键和摘要重绑后到达 `/input/doc_receipt/prompt_format`。AC-235/c2 的退出码夹具重绑后到达 `/input/doc_receipt/exec` 的收据与执行事实比对。该诊断指向夹具绑定问题，评审等级待定。 [覆盖夹具](../../../tests/test_doc_review_run.py#L2368) · [旧题面夹具](../../../tests/test_doc_review_run.py#L4967) · [AC-235/c2](../../../tests/test_doc_review_run.py#L6852)

`propose(fix-only)`。请督导用能给 Astra 完整评审时间的宿主代起同一只读评审。拿到落盘结果后按 R43 §3 重绑确认为阻断的夹具、复跑门禁并复审，按原合同出完成报告。

## 7. 范围与写入

本收尾轮复跑门禁并生成新证据。本轮工作树的施工代码与测试字节保持原样。 `02`–`10` 历史证据的 SHA-256 与收尾前一致。未修改账本、图纸、ARCH、`reviews/`、`arch/REGISTRY.json` 或 0058 的三个文件 `dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`，未运行 `arch register`，未暂存或提交。模块保留 planned。第 3 步留给下一轮。

## 8. R44 结构断言的四处原文对照

1. 扫描范围由 `for module in ("doc_snapshot", "doc_materials", "review_checks", "doc_review")` 改为 `for path in sorted(_SRC_CODIST.rglob("*.py")):`。生产 Python 文件全部进入扫描，覆盖新所有者及其他模块。
2. 精确计数由 `self.assertEqual(construction_sites, ["doc_snapshot.seal_prior_bytes"], …)` 改为 `self.assertEqual(construction_sites, [("doc_receipt_binding.py", "seal_prior_bytes")], …)`。保留长度恰为 1 的判断，且将模块级直接构造也计入。
3. 归属记录由 `f"{module}.{func.name}"` 改为 `(path.relative_to(_SRC_CODIST).as_posix(), getattr(owner, "name", None))`。唯一调用须位于 `doc_receipt_binding.py` 的 `seal_prior_bytes`，在旧模块或模块级构造都会使断言失败。
4. 旧版无此检查。新版对 `doc_snapshot` 的 AST 执行 `self.assertEqual([...], [], "doc_snapshot 不得保留原文凭据类型引用、构造或转发工厂")`。扫描 `ast.Name`、`ast.Attribute`、`ast.alias`、函数和类声明，拦住 `{"SealedBytes", "seal_prior_bytes", "_prior_seal"}` 的引用或声明。

[断言原文](../../../tests/test_doc_review_run.py#L6225)

## 上一轮 blocked 的归因

- **66 项中的三个失败**。`ReviewArgue.test_cli_requires_evidence_ref` 发布 pending 反证时，`os.replace` 遇到 WinError 5。`ReviewEntry.test_c2` 的发布预检在同卷 `os.link` 遇到 WinError 5。`ReviewEntry.test_c3` 的旧日志只记录 `swapped["done"] == False`，从用例和发布预检顺序看，同类发布能力阻断发生在受控目录替换回调之前。C-2 的 66 项全部通过覆盖上述路径。 [旧日志](../../../run/r44/03-m6.out) · [本轮 C-2](../../../run/r44/12-close-m6.out)
- **66 项中的 `ReviewInput.test_c4` 错误**。旧日志报 `ARCH-0001 rev70` 无注册记录。督导以 `arch rebuild` 从已验证账本和 ARCH 快照重建注册投影。本轮只读核到 68 条记录，最高 rev70 对应 `arch.registered` 事件 seq=1683，登记的快照 SHA 与文件字节一致，`arch_hash=c5d1cf63b6aba9d22083c42c2a3bf6575d8145c849d18c2b9a262feec2b249f9`。C-2 中该用例已通过注册哈希校验。 [注册投影](../../../arch/REGISTRY.json#L1537) · [本轮 C-2](../../../run/r44/12-close-m6.out)
- **93 项中的十五个失败**。十四个失败直接记录同卷 `os.link` 发布预检的 WinError 5，覆盖通道、配置错误首行、回退、复用和入口的子用例。第十五个是 `test_c_agents_group_probe_mismatch_still_rejected` 的探针调用数 0，按入口次序是发布预检提前返回的连带结果。三个错误发生在夹具创建阶段，两处 `os.link` 抛 WinError 5，一处 `mklink /J` 返回 1。旧错误累计为 15 failures、3 errors，C-3 现为 93 项全部通过。 [旧日志](../../../run/r44/04-regressions.out) · [本轮 C-3](../../../run/r44/13-close-regression.out)
