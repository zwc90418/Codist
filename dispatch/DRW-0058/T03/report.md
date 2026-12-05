STATUS: done

# DRW-0058/T03 施工回执

AC-228/c1–c3 全部通过。开工时 `codist.next` 指向 DRW-0058/T03，Git HEAD 为 `3a915c80`。图纸钉住 PRD-0001 rev52 `8b10072b…`。

## 交付

- D-15 [cross_dispatch_prior.py](../../../src/codist/cross_dispatch_prior.py)，197 行。第 147 行按已验证的 worker 派发顺序和派发内轮次选最近正式报告，绑定路径、报告与作答 SHA-256、派发 ID 和轮次。显式指定更早报告会收到 `E_FIELD_OUT_OF_RANGE`，消息包含工具选定的路径。第 78 行校验上一轮和跨派发的前报顺序。
- D-16 [dispatch.py](../../../src/codist/dispatch.py)，791 → 791 行。第 28 行直接导出前报选择入口。
- D-17 [submit.py](../../../src/codist/submit.py)，719 → 720 行。第 174 行接入只读连续性核验，第 699 行是代码受理入口。跨派发沿用现有 delta 报告形状，后续轮次从前报轮次加一。评审 CLI 接线按图纸留给后续任务。
- D-18 [test_m10_cross_dispatch.py](../../../tests/test_m10_cross_dispatch.py)，159 行。第 89、129、146 行分别覆盖三条判据。测试在独立临时根写入正式报告、运行收据和真实账本事件，并逐字节比对报告。c1 还核对三透镜和 `exits[]`。

## 判据命令

```text
{python} -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report
{python} -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report
{python} -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round
```

## 变异与恢复

三个变异分别放进隔离的临时模块目录。每次用上面对应的原命令先跑变异模块，再移除临时目录并对交付代码运行同一命令。

| 判据 | 变异与红测 | 红 / 绿退出码 |
|---|---|---|
| C-06 | 用报告声称的 SHA-256 覆盖实算值。改单字节后，`test_accept_latest_persisted_same_task_report` 因未抛出 `SubmitError` 转红。 | 1 / 0 |
| C-07 | 直接采用调用方指定的路径。`test_reject_explicit_older_report` 因未抛出 `LensError` 转红。 | 1 / 0 |
| C-08 | 删除连续性检查调用。`test_reject_skipped_intermediate_round` 的同派发、跨派发两个子例均因未抛出 `SubmitError` 转红。 | 1 / 0 |

原始输出及 SHA-256

```text
run/C-06-red.out    a4b16bda5d8b05b1bb45f1080aaed3c4b55db15e9f70bcf06ba17c443e16c1a3
run/C-06-green.out  b30e4b186db8fb684a5a4d8466a7844831673b1787887af4572c88ecd4881608
run/C-07-red.out    20fbfccff245229bce68529763b7b1d30c55f73f68cd76e882c7ce5c547248c3
run/C-07-green.out  94e5a3d0a5cb9856ed6339bfed31a1095cfc03327cf67e51714031705063d5e8
run/C-08-red.out    adeee97b098aac0162d370c9619d576d014ba077b4b377803f7de65e1bdc0267
run/C-08-green.out  3e6e5e8ea4bee437d3ece34af547668078a4b6078d6959d864ea7cad41d165f3
```

## 收尾核验

- `{python} -m codist.drawing check drawings/DRW-0058.md --stage full --root .` 输出 `pass`，退出 0。[drawing-check.out](run/drawing-check.out)
- `git diff --check` 退出 0。[diff-check.out](run/diff-check.out)
- `{python} -m codist.arch check arch/ARCH-0001.md --root .` 退出 0。新模块现为 ARCH `planned`，工具提示转正后才能收口。[arch-check.out](run/arch-check.out)
- `{python} -m unittest tests.test_code_bundle tests.test_review_lenses tests.test_worker_contract.Submit tests.test_dispatch_events tests.test_m10_gate_consistency` 共 102 条通过，退出 0。[regression.out](run/regression.out)
- 扩展回归中的 `Activation.test_c5` 与 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged` 在加载 HEAD 的 `dispatch.py` 和 `submit.py` 后均复现失败。[baseline-worker-contract.out](run/baseline-worker-contract.out)

Git 操作均为只读。账本、ARCH、图纸、正式评审及 `src/codist/review*.py` 均未由本轮写入。独立评审结论尚未取得。

STATUS: done
