# DRW-0048/T05（repair）只读评审（gpt-6.2-astra）

对象：`DRW-0048` rev8 / **T05（kind: repair）**，修 `astra-r5.md` 的唯一 P1。
**不跑测试、不改文件、不写 Git。**

## 事实

- 图纸 rev8；T05 交付物 `D-01 src/codist/doctor.py`、`D-02 tests/test_m10_preflight_margin.py`（新建）。
- 候选：`dispatch/DRW-0048/T05/code.diff`（3 绑定，`diff_hash d5537a89…`）+ `code-bundle.json`。
- 督导实测：`tests.test_m10_preflight_margin` **1/1**、`tests.test_m10_preflight` **28/28**、`tests.test_worker_entry` **27/27**、`tests.test_channel_adapter` **11/11**、`drawing check` pass；写集恰为两条声明路径。

## 必答问题

1. **缺失的 `modified` 源文件是否真的被拒**：写集里声明为 `modified` 的 `src/codist/*.py` 若不存在/不可读，`write-set-margin` 是否失败、码是否 `E_FIELD_OUT_OF_RANGE`、detail 是否点名该路径？
2. **`created` 语义未被误伤**：声明为 `created` 的缺失文件是否仍按 0 行、不阻断？（否则 T04 的既有 28 例不会全绿——请核这两条语义确实分开。）
3. **治理范围未变**：测试文件是否仍只报告实测行数、不参与判定？
4. **用例有效**：`tests/test_m10_preflight_margin.py` 是否真的构造「声明 modified 但不落盘」并断言拒绝，另断言补回后通过（不是恒红/恒绿）？有没有把既有断言改弱？
5. **副作用**：`doctor.py` 的其它七项判据、文案、返回结构有没有被顺手改？

## 输出

```
P0: n
P1: n
P2: n

## 五问裁定
1.
2.
3.
4.
5.

## Findings
- [P?] `file:line` — 问题、证据

## 结论
pass / fail
```
