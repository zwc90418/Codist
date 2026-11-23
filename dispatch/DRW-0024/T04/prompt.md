<!-- preflight: task=DRW-0024/T04 drawing=DRW-0024 stage=build write=src/codist/review_report.py,tests/test_review_report.py,src/codist/review.py,src/codist/review_schema.py,src/codist/codes.py -->

# T04：review_report —— 落地 AC-20、AC-21、AC-23、AC-24、AC-25

你是施工 worker。按 `drawings/DRW-0024.md`（**rev1**）的 **T04** 施工。

## 派工前置（先自查）

- `DRW-0024` rev1 已激活，`current_task = DRW-0024/T04`（`py -m codist.next --json` 应给「派工 DRW-0024/T04」）。
- T01/T02/T03 已验收：`code_bundle`（束与重验）、`review_lenses`（三透镜 + delta）、`arch_rubric`（五条护城河）都在。
- **AC-23 的仓库夹具我已造好**：`reviews/RV-0007.json`（type=code 的 @2 报告）+ 它绑定的
  `dispatch/DRW-9997/T01/code-bundle.json`。`verify_bundle` 已验过。**不要改 `reviews/**` 与那个束**；
  你的 `check reviews/RV-0007 --blast` 必须直接过。

## 硬规矩

1. **只申请不自裁**：图里说不清就 `propose(repair|fix-only|continue)` + 理由并停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、`dispatch/**`、`arch/ratchet.json`。
3. **不许写 Git、不写账本、不跑 `--stage full`**。
4. **先红后绿**：C-01 必须真失败（测试存在、调真实接缝、因指定断言失败）。
5. **越界即报**：`created` `src/codist/review_report.py` + `tests/test_review_report.py`；
   `modified` `src/codist/review.py`、`src/codist/review_schema.py`、`src/codist/codes.py`。

## 额度（硬约束）

| 文件 | 现状 | 余量 | 怎么办 |
|---|---|---|---|
| `src/codist/review.py` | 2038 | +14 | 只加 CLI 接线 |
| `src/codist/review_schema.py` | 976 | **0** | **必须净 ≤ 0**：把报告校验/派生视图的实现搬进 `review_report.py`，这里只留 schema 常量与转发 |
| `src/codist/codes.py` | 215 | +185 | 码表可扩，每条带可执行 fix |
| `src/codist/review_report.py` | 新 | ≤400 | 报告校验、派生视图、blast、码表装配全放这里 |

**不许**删文档字符串/空行凑行数，**不许**改 `arch/ratchet.json`。随时用
`py -X utf8 dispatch/M8/tools/src_slack.py` 看余量；`py -X utf8 -m codist.arch check arch/ARCH-0001.md`
必须 exit 0 且不新增 `E_ARCH_RATCHET*`。

## 交付

1. **`review_report.py`（新，service）**：
   - 单文件 JSON 报告 = 唯一真值（AC-20）：`reviews/` 下**不得**出现 `review.jsonl`；校验器要能对"存在 jsonl"报错；
   - 人类可读视图**从报告派生**（AC-21）：删除后可重生成、逐字节一致；
   - **blast**（AC-23）：`undeclared = changed − declared`（从 code 束来，不重算 diff）；非空时必须有 break 栏 finding
     覆盖每条 undeclared 路径，否则 `E_REVIEW_BLAST_UNREPORTED`；
   - 码表（AC-24）：17 个 block 码保留 block 语义、每条带可执行 `fix`；**finding code 闭集只约束 `type=code`**，
     闭集外码即拒；非 code 报告沿用原规则；`PRD-0001.rev34.review.json` 里的 `P2-JOINT-AC` 按原字节回放仍保持原判；
   - 确定性（AC-25）：同一报告校验两次输出逐字节一致；失败**不写任何产物**。
2. **`review.py`（改，≤+14 行）**：`check` 子命令接受**位置参数报告路径**（如 `reviews/RV-0007`）、
   `--blast`、并从报告里**推断 `--type`**（不给 `--type` 时不再报 `E_FIELD_MISSING`）。
   这是 AC-23/AC-24 的命令硬合同：`{python} -m codist.review check reviews/RV-0007 --blast` 必须退出 0。
3. **`review_schema.py`（改，净 ≤ 0）**：只留 schema 常量与转发，实现搬进 `review_report.py`。
4. **`codes.py`（改）**：新增 `E_REVIEW_BLAST_UNREPORTED` 与需要的码，**每条带可执行 fix**。
5. **`tests/test_review_report.py`**：类 `ReviewReport`，七个方法名逐字：
   `test_single_json_source_of_truth`（C-01 红 / C-02 绿）、`test_derived_view_regenerates_identically`、
   `test_block_codes_code_only_allowlist_and_history_compat`、`test_deterministic_check_and_no_failed_artifacts`、
   `test_cli_blast_rejects_unreported`。

## 证据

```
py -X utf8 -m unittest tests.test_review_report.ReviewReport
py -X utf8 -m codist.review check reviews/RV-0007 --blast        # 必须 exit 0，且不给 --type
py -X utf8 -m unittest tests.test_review_schema tests.test_review_checks
py -X utf8 -m codist.arch check arch/ARCH-0001.md                # exit 0，无新增 E_ARCH_RATCHET*
py -X utf8 dispatch/M8/tools/src_slack.py                        # review_schema.py 余量 ≥ 0
```

## 自评审（P0/P1/P2 清零才写回执）

`py scripts/review.py --prompt-file <评审任务书> --out dispatch/DRW-0024/T04/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`

## 回执 `dispatch/DRW-0024/T04/report.md`

结论 → 七步命令+退出码（C-01 贴红的那次）→ 搬迁清单与 `review_schema.py` 净行数 → AC-23 真实命令的输出 →
AC-24 的三条（闭集外码被拒 / 非 code 沿用 / rev34 回放原判逐字节）→ AC-25 两次校验的 sha256 →
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。
