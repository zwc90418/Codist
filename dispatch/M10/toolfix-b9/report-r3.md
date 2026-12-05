STATUS: done

# toolfix-b9 r3

ARCH 和 PRD 的新注册已接入持锁事务。四类注册事件都须通过账本许可检查。C-1 至 C-10 通过，八个生产代码变异触发了预期断言失败。drawing/milestones 迁移留给 r4，期间这两条生产路径的新注册由账本拒绝。

## A · 日期与签稿

| 位置 | r2 | r3 |
|---|---|---|
| `drawing.py` 的 `validate_machine`、`amend_findings` 和 `drawing_checks.py` 的 `run_checks` | `today or verdict_day(now, None)` 让 `today` 绕过一致性检查 | 三处均用 `verdict_day(now, today)`。只读接受单独的历史 `today`，两个参数都给时核对本地日。注册和 amend 按锁内时刻判定，历史 `today` 冲突时报错。 |
| `supervisor_queue.py` 的图纸签稿 | 默认文本写入会在 Windows 将块外的 CRLF 翻译为 `\r\r\n` | 用 `keepends=True` 定位围栏，将签名后的 JSON 作为字节拼回原始前缀、后缀，以 `write_bytes` 暂存。E7 比对归档前缀、后缀和末行。 |

## B · 注册许可

`registration_transaction.begin(root, ledger)` 取得 writer lock 后取一次 `tx.moment`，并读取已验证事件和链尾。调用签名不接受 `at`。

```python
with registration_transaction.begin(root, ledger) as tx:
    findings = tx.verify_receipt(
        kind=kind, artifact_id=owner, revision=revision, digest=digest,
        path=path, snapshot=raw, pins=pins, scope=scope,
    )
    # 业务校验通过且无阻断 findings 时才提交。
    event = tx.append(event_type, actor, obj, payload)
```

`verify_receipt` 要求项目内实际候选路径和原文字节，复用文档收据门与 `review_inputs.document_review_effective`。它检查原文与提交身份，成功后才允许生成一次性许可。`tx.append` 核对事件类型、对象、版本和摘要。账本另核同一 Ledger 实例、锁内许可、原链尾和实际追加参数。退出事务或消费许可即失效。裸追加报 `E_CAPABILITY /registration`，链尾变化报 `E_HEAD_MISMATCH`。

直接造历史的既有测试调用 `tests/registration_support.py` 的显式 `fixture_append`，事件记 `actor.registration_fixture`。C-1、C-5、E7 中需要真实执行图纸或计划旧链路的正例，在测试局部仅为最终追加安装该夹具，候选、收据、旧校验和投影照常执行。生产调用没有此夹具入口。

## C · 写路径

- **ARCH** 在事务内校验路径、读取原稿、签署、核收据并按快照先于事件的顺序提交。签名、棘轮授权及事件使用同一 `moment`。精确重放复核原快照并返回原 `seq` 和 `at`。督导仍复核锁内原 grant，无路径的 bundle 预览仍使用只读 `load_text`。
- **PRD** 的 `_ensure_event` 只查已注册事实，缺项直接拒绝。注册入口对新版检查覆盖、锚点基线和文档收据后，才通过事务追加。投影使用已提交事件的原始 `at`。文档收据生效判据独立于 ARCH 采用状态。

## 反例与变异

| 反例 | 实际断言 |
|---|---|
| E1 | 四种裸追加均返回 `E_CAPABILITY /registration`，包括显式 `locked=True`，注册事件新增零条。 |
| E2 | ARCH `path=None` 返回 `E_FIELD_MISSING /artifact/path`，快照与追加调用均为零。 |
| E3 | ARCH `--no-placeholder` 在切点及之后返回 `E_REVIEW_RECORD_MISSING /review`，无快照。切点前成功并发出 `W_ARCH_PRE_EFFECTIVE_FIXTURE /review`。 |
| E4 | PRD 无 `arch@3` 时仍受文档切点约束，缺收据得到 `E_REVIEW_RECORD_STALE /input/doc_receipt`，新增事件为零。 |
| E5 | `_ensure_event` 缺项拒绝，命中时只读返回原 `seq` 和 `at`。 |
| E6 | 图纸 register/amend 拒绝会改写判定日的历史 `today`，只读单独提供历史 `today` 仍可用，冲突的日期组合被拒。 |
| E7 | 图纸代签归档保留含中文的块外原字节、CRLF 和无换行末行，无 `\r\r\n`。 |

另外核实了未验收据、缺路径或字节、对象或摘要错配、跨 Ledger 实例、已消费、已退出锁和链尾变化的拒绝行为。变异在临时源码副本中逐个执行。新模块五条分别撤弱收据前置、候选字节、对象和摘要、PRD 切点、链尾绑定。另三条撤弱存储检查、日期一致性和 Windows 签稿字节写入。八条均为 `expected_red=True`。[变异脚本](../../../run/toolfix-b9-r3/mutations.py) · [C-4 原始输出](../../../run/toolfix-b9-r3/c04.out)

## 行数

| 文件 | r2 | r3 | 上限 |
|---|---:|---:|---:|
| `drawing.py` | 1651 | 1651 | 1676 |
| `drawing_checks.py` | 2359 | 2359 | 2359 |
| `arch_register.py` | 483 | 474 | 489 |
| `prd.py` | 804 | 792 | 816 |
| `supervisor_queue.py` | 388 | 391 | 400 |
| `ledger_store.py` | 422 | 422 | 422 |
| `registration_transaction.py` | 新增 | 170 | 400 |

为了保持 `ledger_store.py` 的净行数为零，原追加时间戳校验完整移至 `ledger_codes.py`。账本异常类型由 `ledger_core.py` 继续导出。

## 验收

Python 命令使用 `python -X utf8`。下列命令退出码均为 0。原始输出和退出码位于 `run/toolfix-b9-r3/`，摘要见 [sha256.txt](../../../run/toolfix-b9-r3/sha256.txt)。

| 门禁 | 结果 | 原始输出 |
|---|---|---|
| C-1 | `test_document_registration_cutover`，16/16 | [c01.out](../../../run/toolfix-b9-r3/c01.out) |
| C-2 | `test_arch_register`、`test_prd_registration`、`test_prd_register`、`test_prd_register_review_gate`，49/49 | [c02.out](../../../run/toolfix-b9-r3/c02.out) |
| C-3 | `test_registration_transaction`，13/13，含 E1–E7 | [c03.out](../../../run/toolfix-b9-r3/c03.out) |
| C-4 | `mutations.py`，预期红 8/8，其中新模块 5 条 | [c04.out](../../../run/toolfix-b9-r3/c04.out) |
| C-5 | `test_doc_review_run`、`test_m6_review`、`test_review_channel`、`test_review_model`，203/203 | [c05.out](../../../run/toolfix-b9-r3/c05.out) |
| C-6 | `codist.arch check arch/ARCH-0001.md --root .`，rev72 通过，有 planned 落盘及预算未校准两类告警 | [c06.out](../../../run/toolfix-b9-r3/c06.out) |
| C-7 | `codist.drawing check drawings/DRW-0056.md --stage full --root .`，`pass` | [c07.out](../../../run/toolfix-b9-r3/c07.out) |
| C-8 | `git diff --check` 退出 0 | [c08.out](../../../run/toolfix-b9-r3/c08.out) |
| C-9 | 七项行数预算均满足 | [c09.out](../../../run/toolfix-b9-r3/c09.out) |
| C-10 | `git status --porcelain` 禁写路径命中 0，暂存区为空 | [c10.out](../../../run/toolfix-b9-r3/c10.out) |

当前 HEAD 的独立源码副本中，`test_arch_ratchet_anchor` 为 19/19。工作树为 19/19，因此本轮无需按 B18 排除该套件。棘轮夹具使用生效前合法占位，并在锁前同步并发测试，继续覆盖授权过期、撤销、父版本变化、快照防改写和并发单写。补充的 RUN-DEBT、账本和 ARCH 回滚共 54/54。[HEAD 对照](../../../run/toolfix-b9-r3/b18-head.out) · [棘轮复跑](../../../run/toolfix-b9-r3/ratchet-anchor.out) · [补充回归](../../../run/toolfix-b9-r3/extra-green.out)

## 未做项

drawing/milestones 迁移留给 r4。图纸 register、amend、apply、代签和里程碑 confirm 的既有生产追加在迁移前会被许可检查拒绝。图纸与计划的候选收据与代签授权接线，以及 PRD 代签迁移，继续留给 r4。真实账本、注册索引、图纸、已注册 ARCH/PRD、评审记录、OWNERS 和通道配置的 Git 状态均未变化。未提交、暂存或切换工作树。
