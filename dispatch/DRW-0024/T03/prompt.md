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

## 督导裁定一（先读 dispatch/DRW-0024/T03/ruling-1.md）——45 份回放的口径

1. **清单口径**：`tests/fixtures/arch-history-45.json` 收录 `at ≤ DRW-0024 rev1 注册(seq 381, 2026-11-23T22:46:48+08:00)`
   的全部 `codist/review@2` 报告 → 实测 **47** 份（`count: 47`，`ac_reference: 45`，`source` 写 seq/at）。
   **不要为凑 45 挑条目**；回执写明 47 = 45 + 2（哪两份、何时加）。
2. **不追溯**：`pre_gate` 列 `reviews/RV-0007.json` 与 `reviews/ARCH-0001.rev30.review.json`（门禁前已注册）——
   只回放字节，不要求 `rubric.lenses.arch`；新 arch 报告才要求三栏。不许用报告自填 `at` 或"缺栏"认定历史。
3. **权威**：账本没有 review 注册事件，权威就是这份清单（我签发、`capability_ref` 可核），检查器每次重算 sha256 比对。
4. **一个入口**：`arch_rubric.history()`，检查器与 `review_record_gate.py` 共用。
5. 回放逐条：字节 sha256 一致 + 旧 conclusion/findings 原样回放；8 份无 lenses.arch 的历史 arch 报告照旧通过。
6. 额度：`review_rubric.py` 余量 0 → 净额搬迁；`review_checks.py` +6 够接线；C-01 先红再绿；自评审到 0 P1；`arch check` exit 0。

## 督导裁定二（先读 dispatch/DRW-0024/T03/ruling-2.md）

1. **实测 9 份不是 8 份**：清单写 `"arch_without_lenses": 9`，**按实测写**，回执说明"AC 写 8、实测 9"的差异；
   测试断言 `>= 8` 且这 9 份逐条按原字节回放、结论不变。
2. **写集增加 `src/codist/review_record_gate.py`**（229/400，余量 171）：允许在**同一次读取**里把 `(path, sha256)`
   与解析对象一起下传，不重读、不靠内容相同去猜字节相同；与 `arch_rubric.history()` 共用同一入口，别复制清单逻辑。
3. **授权写 `dispatch/DRW-0024/T03/**`**（回执、自评审 JSON、中间证据）；`dispatch/` 其它部分仍禁写。
4. 其余不变：C-01 先红再绿、六步全跑、`review_rubric.py` 净额搬迁、`review_checks.py` +6、自评审 0 P1、`arch check` exit 0。

## 督导裁定三（先读 dispatch/DRW-0024/T03/ruling-3.md）——旧 ARCH 夹具按**范围**授权迁移

1. **范围授权**：凡是为 `type=arch` 评审记录构造夹具的测试工厂，都可迁移——只允许**在夹具建立处补数据**
   （新题面块 `rubric.lenses.arch` 或等价结构）与**为新行为新增断言**。
2. **不许**删用例、改 `skip`、放宽门禁判据、改被测语义、改 `tests/fixtures/arch-history-45.json` 的字节。
   13 项回归必须在**真实文件**上转绿，不许用内存补丁交差。
3. 回执必须给：逐条 `文件:行` + 旧夹具缺什么 + 补了什么 + 为什么不是放宽；13 项失败迁移前后同名命令对照；
   `review_rubric.py` 净减与搬迁清单（旧行段 → `arch_rubric.py`）；自评审最新结论。
4. 写集 = T03 的 created/modified + 上述夹具工厂 + `dispatch/DRW-0024/T03/**`；
   仍禁写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`arch/ratchet.json`。
5. `arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。
