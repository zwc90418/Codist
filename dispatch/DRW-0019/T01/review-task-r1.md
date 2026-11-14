# 只读评审：DRW-0019 / T01（rev4）

你是独立评审者。**只读**审查仓库 `F:\codist` 的当前工作树，不要改任何文件、不要跑测试套件
（`unittest discover` 会跑很久并可能挂死）、不要跑 `codist.closure check` 对仓库根。

## 任务与允许的改动面

T01 认领 AC-22 / AC-26 / AC-73（REQ-15 / REQ-18 / REQ-57），交付：

- `src/codist/prompts/review.md`（D-01，AC-22 的 `file` 判据：含「跨门槛」）
- `src/codist/findings.py`（D-02，`codist.findings` 薄 CLI）
- `src/codist/review_debt.py`（D-03，p2 清单读取/核销、无自动降级、`closure_gate`、策略常量）
- `src/codist/closure.py`（把 `closure_gate` 接在收口判定入口、执行证据之前）
- `tests/test_findings.py`、`tests/test_review_policy.py`、`tests/test_review_closure.py`
- `tests/fixtures/review/p2-debt/{p2-open,p2-closed,p3-prose-only,closed,p2-malformed}`
- `tests/review_debt/{__init__,open_p2,closure_gate}.py`（C-01/C-05 的 red 探针）
- `docs/capability-baseline.json` 追加 `codist.findings` 的 4 条能力；
  `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST` 显式更新；
  `tests/test_capability_claim_binding.py` 的清单计数 355→359。
- `src/codist/__main__.py` 的 `FORWARD` 加 `findings` 一行（仅转发，不改参数语义）。

**禁区**：没有改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、Git；没有把
`codist.closure check` 对仓库根跑过。

## 请逐条只读审查（每条给 P0/P1/P2/P3 与 file:line 证据）

1. **p2 清单是否真从 `review_debt` 读、有没有第二套口径**：`findings.py` 是否只做参数与退出码；
   severity 闭集、未关闭过滤、形状判定是否都委托 `review_debt`，没有在 CLI 里重写规则。
2. **有没有 p2→p3 自动降级路径**：`review_debt` / `findings` / `closure` 里是否任何代码会把
   `severity=p2` 改写成 `p3`（或把 p2 当 p3 放行）；`escalate` 的取高方向是否正确。
3. **`closure_gate` 是否真拒**：p1/p2 未关闭、p3 未转 `status=debt`（owner+due）→ 拒；
   `review.md` 里只写说明不算；形状坏（缺 owner/due）是否返回 `E_REVIEW_DEBT_SHAPE`。
   `closure.check`/`confirm` 是否在跑证据**之前**判门（`_run_command` 未执行）。
4. **提示词是否含「跨门槛取高」原文且与策略常量同源**：`prompt_problems` 是否逐字核对
   `SEVERITY_POLICY` / `ESCALATION_RULES`，不是测试里另写一份；P0/P1→P0、P1/P2→P1、
   P2/P3→P2 三句是否都在。
5. **W-01 / W-02 的码是否字面成立**：`codist.findings --severity p9 --open` 退 2 且首行
   `E_FIELD_OUT_OF_RANGE`；`codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/p2-malformed`
   退 2 且首行 `E_REVIEW_DEBT_SHAPE`。两个码是否都在 `KNOWN_REJECT_CODES` 闭集。
6. **能力表只追加没删改、冻结摘要显式更新**：`docs/capability-baseline.json` 的 355 条旧条目
   是否逐字未动、只追加 4 条、`ratchet.total` 是否 359；`FROZEN_BASELINE_DIGEST` 是否等于
   当前 `content_hash(items)`；测试计数改动是否只是随清单增长（没有删断言/放宽方向）。
7. **有没有跳过真实根跑 closure**：证据与测试是否只对 `tests/fixtures/review/p2-debt/` 下的
   夹具根跑 `codist.closure check`；有没有对仓库根或别的真实根跑过、有没有改真实 `ledger/`。
8. **red 探针的合同**：C-01/C-05 是否单独跑退 1 且 `AssertionError` 文案与图里的 `expect` 一致；
   探针文件名是否不匹配 `test*.py`、因此不污染全量 `unittest discover`。
9. **夹具可跑性**：`tests/fixtures/review/p2-debt/closed` 是否能被 `codist.closure check
   --milestone M6 --root …` 真正跑过（不是只写 JSON）；`p2-malformed` 是否在形状层被拒。
10. **有没有伪造/凑绿**：是否存在 `skipTest`、空断言、只改测试断言方向、把没跑的写成已跑。

## 输出格式

```
结论：pass / fail
P0 n / P1 n / P2 n / P3 n
- [P?] 具体问题（file:line + 为什么）
...
```

P0/P1/P2 必须逐条可定位；P3 记录但不阻塞。不要给“整体不错”这类无法复核的结论。
