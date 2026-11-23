<!-- preflight: task=DRW-0024/T03 drawing=DRW-0024 stage=build write=src/codist/arch_rubric.py,tests/test_arch_rubric.py,tests/fixtures/arch-history-45.json,src/codist/review_rubric.py,src/codist/review_checks.py -->

# T03：arch_rubric —— 落地 AC-184（五条护城河 + 历史 45 份回放）

你是施工 worker。按 `drawings/DRW-0024.md`（**rev1**）的 **T03** 施工，交付 `AC-184/c1–c5`。

## 派工前置（先自查）

- `DRW-0024` rev1 已激活，`current_task = DRW-0024/T03`（`py -m codist.next --json` 应给「派工 DRW-0024/T03」）。
- T01/T02 已验收。T02 的 `review_lenses` 已有三透镜；**本任务不要改它**。

## 硬规矩

1. **只申请不自裁**：图里说不清就 `propose(repair|fix-only|continue)` + 理由并停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、`dispatch/**`、`arch/ratchet.json`。
3. **不许写 Git、不写账本、不跑 `--stage full`**。
4. **先红后绿**：C-01 必须是真失败（测试存在、调用真实接缝、因指定断言失败，**不是** ImportError）。
5. **越界即报**：写集 = `created` `src/codist/arch_rubric.py` + `tests/test_arch_rubric.py` +
   `tests/fixtures/arch-history-45.json`；`modified` `src/codist/review_rubric.py`、`src/codist/review_checks.py`。

## 额度（这是本任务的硬约束，和功能同等重要）

`src/codist/review_rubric.py` 现在是 **1658/1658（余量 0）**。你要在里面接线，就**必须搬走至少等量的代码**：

- 把 ARCH 专属的判据（五条护城河题面、证据下限判定）搬进新的 `arch_rubric.py`；
- `review_rubric.py` 只留调用/转发，**净行数必须 ≤ 0**（搬走多少、加回多少，自己记在回执里）；
- `review_checks.py` 余量 +6，够接线就行；超了也按同样办法搬。
- **不许**删文档字符串/空行凑数，**不许**改 `arch/ratchet.json`。`py -X utf8 dispatch/M8/tools/src_slack.py`
  可以随时看余量；`py -X utf8 -m codist.arch check arch/ARCH-0001.md` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。

这不是"为了过门禁"，而是 R16：按共同变更理由切分模块。搬迁清单要进回执（旧位置 → 新位置）。

## 交付

1. `src/codist/arch_rubric.py`（新，**domain**，纯判定）：
   - 五条判据（真实入口 E2E 冒烟 / 集中配置与启动校验 / 窄口平铺不过度抽象 / 主流简洁栈不并存重叠库 /
     按 concurrency 与共享写风险配事务或锁），从**报告的 `rubric.lenses.arch`** 读，不从散文猜；
   - 证据下限：P1 必须带**模块或设计点**证据；缺证据的 P1、仅凭假设要求新增抽象层 → 不接收；
   - 只约束 `type=arch` 报告；`type=code` 一律不要求作答（c3）。
2. `src/codist/review_rubric.py` / `src/codist/review_checks.py`（改）：把 ARCH 判据接进既有 macro/micro，
   并让注册门对"缺证据 P1"与"新 ARCH 报告省略 `rubric.lenses.arch`"拒收。**不另产判决**（判决仍归 review_rubric）。
3. `tests/fixtures/arch-history-45.json`：45 份历史 @2 报告的静态清单（path + sha256 + 旧判），
   **静态清单，不许运行时 glob 重收**；8 份无 `rubric.lenses.arch` 的历史 ARCH 报告按原字节回放，结论不变。
4. `tests/test_arch_rubric.py`：类 `ArchRubric`，六个方法名逐字：
   `test_arch_lenses_read_from_report_and_evidenced_p1`（C-01 红 / C-02 绿）、
   `test_arch_rejects_unsupported_escalation`、`test_code_review_not_required_five_guards`、
   `test_overlapping_libraries_and_p1_triggers`、`test_unprotected_concurrent_write_is_p0_or_p1`。

## 反例要求（成对，别只测好的那边）

- c2：缺证据的 P1 被拒 + 有证据的 P1 通过；仅凭"低概率假设"要求加抽象层被拒。
- c4：两组反例（同职责并存两套库；二十行内可解却自研、单机低并发却上分布式锁/队列/微服务）
  各出一条带证据 P1；**只报 P2 不通过**。
- c5：共享并发写缺事务/锁/CAS → P0 或 P1；**降为 P2 不通过**。
- c3：type=code 报告不因五条被判缺栏。

## 证据

```
py -X utf8 -m unittest tests.test_arch_rubric.ArchRubric
py -X utf8 -m unittest tests.test_review_rubric tests.test_review_checks
py -X utf8 -m codist.arch check arch/ARCH-0001.md        # exit 0，无新增 E_ARCH_RATCHET*
py -X utf8 dispatch/M8/tools/src_slack.py                 # review_rubric.py 余量必须 ≥ 0
```

## 自评审（P0/P1/P2 清零才写回执）

`py scripts/review.py --prompt-file <评审任务书> --out dispatch/DRW-0024/T03/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`

## 回执 `dispatch/DRW-0024/T03/report.md`

结论 → 六步 C-01..C-06 的命令+退出码（C-01 先红后绿，贴红的那次）→ 搬迁清单（旧文件行段 → 新文件）与
`review_rubric.py` 净行数 → 五条判据各自的成对反例 → 45 份回放的字节校验方式（sha256 从哪来、怎么比对）→
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。
