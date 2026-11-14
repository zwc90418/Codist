# 只读复审 r2：DRW-0019 / T01（rev4）

你上一轮（r1）给出 **P0 0 / P1 0 / P2 3**。本轮只读复审修复后的工作树，仍然不要改文件、
不要跑测试套件、不要对仓库根跑 `codist.closure check`。

## r1 三条 P2 的处置

1. **P2「red 探针是人为固定失败」**：
   - 两个探针现在都**真实调用**被测符号并做实质断言：
     `tests/review_debt/open_p2.py` 调 `review_debt.open_p2(FIXTURE)` 并断言清单内容与
     `escalate("p2","p3")=="p2"`；`tests/review_debt/closure_gate.py` 调
     `review_debt.closure_gate(FIXTURE)` 并断言 `E_MILESTONE_NOT_READY` 与 p1/p2/p3 三态常量。
   - 末尾的 `self.fail(...)` 是**图里写死的 red 收据**，不是回归断言：
     `drawings/DRW-0019.md` T01 step 1/5 的 `run.expect_exit` 是 **1**，`expect` 要求
     文案逐字含 `AssertionError: test_c1_list_open … 清单查询尚未实现`；派工 prompt §7
     也写「C-01/C-05 两个 red 探针单独跑必须 exit 1」。把它改成绿灯会直接违反已注册图纸
     与本轮派工合同；worker 无权改图。实现后的查询/核销/不降级/三态回归在
     `tests/test_findings.py`（`P2Debt`、`AutoDowngradeProbe`）与
     `tests/test_review_closure.py`（`ClosureGate`、`P2OpenBlocks`）。
   - 请按“这是图纸要求的 red 收据，不是伪装成回归的测试”来判；若仍认为不可接受，请指出
     应由哪一条（图纸 red 合同 / 派工 §7 / 你的标准）让步，以及该由谁 repair。

2. **P2「非文件路径被当成零债务放行」**：已修。`review_debt._read_p2` 先用
   `path.exists()` 区分“真缺失”与“存在但不是文件”；目录/设备文件返回
   `(None, True)`，于是 `validate_p2` 返回 `E_REVIEW_DEBT_SHAPE`，`closure_gate` 拒绝。
   回归测试：`tests/test_findings.py::P2Debt.test_c10_directory_named_like_the_ledger_is_a_shape_error`。

3. **P2「提示词校验不能识别档位口径反转」**：已修。`SEVERITY_POLICY` 每档新增
   `statement` 全句；`prompt_problems` 逐档核对完整句子（不再只查全文标记）。
   `P1` 行被改成“不阻塞继续派工”会缺 `P1：阻塞继续派工；不修完不得进入下一步` 而被判出。
   回归测试：`tests/test_review_policy.py::PolicyDrift.test_c6_swapped_p1_rule_is_reported`。
   另外 r1 指出的 CLI 重复过滤（当时已改）现在由 `review_debt.open_severity` /
   `rows_by_severity` 统一承载，`findings.py` 只调用；新增
   `P2Debt.test_c8_cli_delegates_the_open_filter_to_review_debt` 钉住委托。

## 请重新逐条只读审查（同 r1 的 10 条 + 下面重点）

- r1 三条 P2 是否真的关闭；有没有引入新的第二套口径、降级路径或真实根风险。
- `review_debt.py` 的 `_read_p2` / `validate_p2` / `open_severity` / `closure_gate` /
  `close_p2` 是否仍只有一条判据；`findings.py` 是否仍只做参数+退出码。
- `prompt_problems` 的逐档全句检查与 `review.md` 是否逐字同源（四档 + 三句取高）。
- `closure.check`/`confirm` 是否仍在 `_collect` 前判门；p2-malformed 是否首行
  `E_REVIEW_DEBT_SHAPE`、W-01 是否首行 `E_FIELD_OUT_OF_RANGE`。
- 能力基线是否只追加 4 条、`ratchet.total=359`、冻结摘要仍是
  `37ddf0487aa55b3a40093e248f3bb27085c054d0e8cd1bd711ee69b2f0d33804`。
- 有没有 `skipTest`、空断言、伪造日志、把没跑的写成已跑。

## 输出格式

```
结论：pass / fail
P0 n / P1 n / P2 n / P3 n
- [P?] 具体问题（file:line + 为什么）
...
```
