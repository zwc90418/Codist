# M7B T2-FIX：按 astra r1 修 T2

你是 T2 修复 worker。`dispatch/M7B/T2/review/codex-r1.md` 判 **P0=0 / P1=5 / P2=3**；逐条修复，不碰 T1/T0/PRD/ARCH/图纸/账本/评审/REGISTRY/Git，不调用 codex。T2 的 2 条定向失败是 T0 草稿引起，不算 T2；但 T2 自己的错误放行必须修。

## 必读

- `dispatch/M7B/T2/review/codex-r1.md`
- `dispatch/M7B/T2/prompt.md`、`dispatch/M7B/T2/draft-report.md`
- 设计 §2.3、§3 T2
- 当前 T2 代码/测试：`slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest*`、`tests/fixtures/slice-digest/**`

## 允许写

- T2 写集：`src/codist/slice_digest.py`、`prd_revision.py`（净增 ≤0）、`review_checks.py`（净增 ≤0）、`arch_evidence.py`、`drawing_arch_pin.py`（≤+12）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/**`
- `dispatch/M7B/T2-FIX/**`、`dispatch/M7B/T2/draft-report.md`

**禁区**：T1/T0 文件（`arch_register.py`、`plan_inputs.py`、`closure.py`、`declarations.py`、`drawing_checks.py`、`drawing_registry.py`、`debt_due.py`、`arch_clock.py`、`arch_layers.py`、`arch_review.py` 等）、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`、Git。

## 逐条修复

1. **唯一入口短路（P1-1）**：`review_checks._check_pins` 不能在 `prev == latest` 时直接 clean；`drawing_arch_pin` 不能把“读不到最新 hash”当“不 stale”。保留注册身份/hash 核验，但必须继续订阅/快照判定；缺最新 hash 不得 clean；旧图生效点豁免单独保留。补真实 PRD rev34 + 读不到图纸消费者用例。
2. **残缺切片（P1-2）**：`slice_digest` 必须在散列前分别验证两侧订阅对象及必需引用（关联 AC、所属组件）；缺一项即 `equivalent=False`；按 schema 区分可选字段，不误拒历史版本。补“从 PRD 删订阅 REQ 的 AC”“从 ARCH 删订阅模块的组件”两反例。
3. **跨图导出只走一跳（P1-3）**：`slice_digest` 导出摘要纳入入口的**完整可达解析链**；补“只改第二跳 stale / 只改不可达边仍 clean”对照。
4. **必需 pin 漏跨图（P1-4）**：`review_checks` 从被评图纸的 `ref` 与跨图 `depends_on` 补必需 drawing pin；缺 pin 或目标版本不可核必须拒绝；按旧图生效点保留历史。
5. **里程碑身份丢失（P1-5）**：`review_checks` 先核 `PLAN` 身份（`id`），再按最新确认版严格比 `(rev, plan_digest)`；`slice_digest` 不跳过 payload 残缺的较新确认事件，残缺/冲突即拒；不读工作区计划文件。
6. **P2**：
   - ARCH `tech` 订阅从与登记 hash 匹配的消费图正文取顶层 `tech`，按已选技术名精确匹配，不做任意子串；补真实投影用例。
   - `test_slice_digest_backfill` 的 scope 从被评制品取，不用同一报告的 coverage 自证；取不到明确记拒绝。
   - `draft-report.md` 的 2 条定向失败按 `02-targeted-suite.out` 精确归因：一条是 ARCH25 vs 工作稿 26 的断言，另一条才是 `E_REVIEW_DEBT_COVERAGE`；全量另有 T2 语义失败（`:599/:608/:6164/:6183`），必须如实列出，不得全归 T0。

## 验收

```text
py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill -v
py -3.12 -m unittest tests.test_m6_review tests.test_review_debt_retro tests.test_arch_schema tests.test_arch_register tests.test_prd_revision tests.test_layers -v
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.arch check arch/ARCH-0001.md
```

- 行数：slice_digest ≤350、prd_revision/review_checks 净增 ≤0、drawing_arch_pin ≤+12。
- 全量失败按 T0/T1/T2 归因；T2 自己的失败必须修掉。
- 更新 `dispatch/M7B/T2/draft-report.md`；写 `dispatch/M7B/T2-FIX/fix-report.md`；回复 `T2FIX_DONE` 或 `BLOCKED`。
