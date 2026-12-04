STATUS: done

# DRW-0056/T02 · R51 修复轮回执

本班完成 `dispatch/DRW-0056/T02/astra-r50.md` 的全部 **2 条 P1**（均在注册门 `src/codist/review_checks.py`，未碰签发器与 `review_record_gate.py`），补充了收据可读且一致时的正向用例，F1–F10 已过项与既有回归全部保持通过，`review_checks.py` 净减 2 行（1807 → 1805），其余 6 个预算文件 `Δ0`，并顺手修复了 `dispatch/DRW-0056/T02/report-r50.md:41` 处 SHA-256 末尾漏字；**未执行 Git 提交**。

## 1. 两条 P1 修复对照

| R50 编号 | 旧行为 | 修法（函数:行） | 新用例名 | 目标 finding 路径 | 红证据 |
|---|---|---|---|---|---|
| P1-1 | 报告声明 `doc_receipt` 且走默认注册参数（`file_reader=None`、`need_exec=False`）时，`_check_doc_receipt_gate` 遇到 `FileNotFoundError`/`KeyError` 走“只比 `brief` 前缀”兜底直接返回；篡改 `independence.note` 或 `summary.inherited_count` 重绑收据后若收据不可读，默认注册门与 `review_record_gate.gate` 均返回 `verdict="pass"`、`findings=[]`；收据可读但 `exec` 不可读时也放行 | 删除 `review_checks._check_doc_receipt_gate:1005-1026` 中 `cached` 预读与 `FileNotFoundError` 的 `brief` 前缀兜底，始终通过 `verify_document_receipt` 实读收据；并在 `ver.get("ok") is True and not need_exec` 时追加 `doc_review.read_checked_json` 校验 `exec_path`/`exec_sha256`/`exec_bytes_len`（`:1024-1026`），收据或 `exec` 不可读一律 fail-closed 返回 `/input/doc_receipt` 阻断 finding | `test_r51_p11_default_gate_fail_closed_when_receipt_or_exec_unreadable`（另补正向用例 `test_r51_positive_default_gate_passes_when_receipt_and_exec_readable_and_consistent`） | `/input/doc_receipt`（`E_REVIEW_RECORD_STALE`，`severity="block"`） | `run/r51/10-red-p11.out` |
| P1-2 | 复核结果未绑定被复核主报告摘要，且 `_check_doc_receipt_gate` 消费显式 `doc_receipt_check` 时只核对收据字节后便拿主报告自报的 `ref["covered_count"]`/`ref["missing_count"]`/`ref["shard_count"]` 复算 `brief`；把干净 4/4 的 `ok=True` 结果复用于已改 `covered_count=0, missing_count=4, brief="covered=0/4"` 的主报告时注册门 `pass` | 新增 `review_checks._report_sha256:999-1003`；在 `_replay_failure:1457-1459` 与 `_replay_document_receipt:1466-1467` 将成功复核结果绑定为 `report_sha256`（主报告 canonical bytes 的 SHA-256，执行重放复用 `bound.report`）；在 `_check_doc_receipt_gate:1034-1045` 强制核对 `ver["report_sha256"] == _report_sha256(report)`，不符即拒于 `/input/doc_receipt`（消息 `复核结果与当前报告不一致`）；并在 `doc_receipt_check is not None` 分支用已验 `ver["items"]` 与 `rec["evidence_shards"]`（绝不取 `ref` 自报）执行 `check_evidence_shards` 与 `_check_derived_receipt` | `test_r51_p12_explicit_doc_receipt_check_bound_to_report_digest_and_verified_counts` | `/input/doc_receipt`（消息含 `复核结果与当前报告不一致`）；纵深防御伪造摘要时落 `/brief` 与 `/input/doc_receipt/covered_count` | `run/r51/11-red-p12.out` |

## 2. 默认注册入口在收据缺失时 fail-closed 的证据位置

- **实现位置**：
  - `src/codist/review_checks.py:1015-1031`（`_check_doc_receipt_gate`）：不再有 `FileNotFoundError`/`KeyError` 退回 `brief` 前缀分支；正式注册入口 `src/codist/review_record_gate.py:187` 以默认参数调用 `review_checks.gates(...)`（`:1047` → `:1072`）时，若报告声明 `doc_receipt`，必经 `verify_document_receipt` 实读收据与分片并经 `:1024-1026` 实读 `exec`，任一缺失/损坏/不匹配均落 `/input/doc_receipt` 阻断 finding。
  - 显式 `doc_receipt_check` 路径：`src/codist/review_checks.py:1034-1045` 同时核对收据字节哈希与 `report_sha256 == _report_sha256(report)`，并从已验收据/重建行复算计数与 `brief`。
- **测试与红绿证据位置**：
  - 红证据：`run/r51/10-red-p11.out`（4/4 子例均 `'pass' != 'fail'`：`independence.note`、`summary.inherited_count`、干净报告缺收据、缺 `exec`）；`run/r51/11-red-p12.out`（3/3 子例均失败：复用旧 `clean_ver` 得 `'pass'`、`report_sha256` 为 `None`、伪造摘要仍用主报告计数得 `'pass'`）。
  - 绿证据：`run/r51/01-doc.out`（69/69 OK），包含：
    - `tests/test_doc_review_run.py:8573`（`test_r51_p11_default_gate_fail_closed_when_receipt_or_exec_unreadable`，覆盖 `review_checks.gates` 与 `review_record_gate.gate` 两条默认入口）；
    - `tests/test_doc_review_run.py:8614`（`test_r51_p12_explicit_doc_receipt_check_bound_to_report_digest_and_verified_counts`）；
    - `tests/test_doc_review_run.py:8654`（正向用例 `test_r51_positive_default_gate_passes_when_receipt_and_exec_readable_and_consistent`，盘上收据/exec/分片完整一致时 `review_checks.gates` 与 `review_record_gate.gate` 均 `pass`）。
  - 既有测试夹具同步（仅测试文件 `tests/test_doc_review_run.py`，未放松任何生产校验）：
    - `test_delta_confirmed_milestone_round_trip`（`:2514`）：补落 `ms1_res.files`，使基线 `rev1` 直接通过真实 fail-closed 的 `milestones confirm`；`rev2`/`rev3`（`:3286-3316`）为含 `source="inherited"` 的 delta 报告，按 R15 P1-1 与 R51 P1-1 裸 `milestones confirm` 必然 fail-closed（已断言非 0），测试夹具落盘证据并注入经 `verify_document_receipt` 实算的 `ms2_ver`/`ms3_ver`（CLI 透传 `doc_receipt_check` 属 T03 范围，本轮不改 `review_record_gate.py`/`milestones.py`）。
    - `test_r50_p13_derived_fields_tamper_rejected_in_verify_and_gates`（`:8535-8539`）：删除 R50 的 `FileNotFoundError` 兜底后，无证据目录的默认调用现在按 P1-1 拒于 `/input/doc_receipt`（`# 2` 中有证据时的 4 组 `/brief` 断言全部原样保留）。

## 3. 七文件行数与增删对照

| 文件 | 旧行数 | 现行数 | 上限 | 净变 | 加/删行数（`git diff --numstat`） | 变更说明 |
|---|---:|---:|---:|---:|---|---|
| `doc_receipt_binding.py` | 394 | **394** | =394（Δ0） | 0 | 未改动 | — |
| `doc_delta.py` | 399 | **399** | =399（Δ0） | 0 | 未改动 | — |
| `doc_materials.py` | 398 | **398** | =398（Δ0） | 0 | 未改动 | — |
| `doc_snapshot.py` | 393 | **393** | =393（Δ0） | 0 | 未改动 | — |
| `review_checks.py` | 1807 | **1805** | ≤1807（硬顶 1817） | **-2** | `+27 / -29` | 删 `_check_doc_receipt_gate` 的 `json_key_matches` 重复预检（`read_checked_json` 内已检）、`cached` 预读与 `FileNotFoundError` 的 `brief` 前缀兜底（-17 行）及冗长 `art_raw` 分支（-2 行）；新增 `_report_sha256`、`exec` 必读校验、`report_sha256` 绑定与已验收据计数复算。AST 复查：本轮新增/改动行 **0 行一行多语句、0 个分号、0 删文档串或注释**（文档串 `55→55`，注释 `17→17`） |
| `doc_review.py` | 400 | **400** | =400（Δ0） | 0 | 未改动 | — |
| `doc_facts.py` | 396 | **396** | =396（Δ0） | 0 | 未改动 | — |

## 4. 验收门禁证据（`run/r51/`）

| 编号 | 阶段 | 命令 | 退出码 | 证据文件 | SHA-256 | 关键尾部输出 |
|---|---|---|---|---|---|---|
| Red P1-1 | red | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r51_p11_default_gate_fail_closed_when_receipt_or_exec_unreadable` | 1 | `run/r51/10-red-p11.out` | `0bc583191acd4beeb18180be43f6d2250a633c1a402909272c10edf2fd244494` | `FAILED (failures=4)`：4 组缺收据/缺 exec 用例均返回 `'pass' != 'fail'` |
| Red P1-2 | red | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r51_p12_explicit_doc_receipt_check_bound_to_report_digest_and_verified_counts` | 1 | `run/r51/11-red-p12.out` | `cd94da88419afd3bc5cb740a5065640ef2cb6b843f014f451ee3737b30d0d3f7` | `FAILED (failures=3)`：复用旧 `clean_ver` 得 `'pass' != 'fail'`、`report_sha256` 为 `None`、伪造摘要得 `'pass' != 'fail'` |
| C-1 | green | `py -X utf8 -m unittest tests.test_doc_review_run` | 0 | `run/r51/01-doc.out` | `769c98c46fd82cfe873e0c24d9598504b88b271056231bf57a4f46b9d925429b` | `Ran 69 tests in 22.944s` / `OK`（66 既有 + 3 新增） |
| C-2 | green | `py -X utf8 -m unittest tests.test_m6_review` | 0 | `run/r51/02-m6.out` | `b735bcb57d022522113e61af5db80b3d3efe23b34d3a836aa0d2dc76d18fc916` | `Ran 66 tests in 2.413s` / `OK` |
| C-3 | green | `py -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0 | `run/r51/03-regression.out` | `807a319ef91833f0ea0cc9363d3ef3854f8ab50fb2ae2638bf7c1f3cc4112e22` | `Ran 93 tests in 1.901s` / `OK` |
| C-4 | green | `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `run/r51/04-arch.out` | `9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4` | `arch.line_limit: 400` + 仅 2 条预期告警（`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED`） |
| C-5 | green | `git diff --check -- src/codist tests` | 0 | `run/r51/05-diff-check.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 空输出（无空白/冲突标记错误） |
| C-6 | green | 七文件行数检查 | 0 | `run/r51/06-budgets.out` | `442ffb7a99a9b60324fc38d5468722fe764a9192ca4a55a348cd4079c0fee1a8` | 7/7 `OK`（394 / 399 / 398 / 393 / 1805 / 400 / 396） |

## 5. 附项与红线核对

- **笔误修复**：已修正 `dispatch/DRW-0056/T02/report-r50.md:41` 中 `run/r50/11-red-p12.out` 的 SHA-256 末尾补齐 `4`（实测 `dd88d35b137b6452dd5fe789e7d72efcffa85ed186ccf6f156ca82b9a8c917b4`）。
- **改动文件**：仅 `src/codist/review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/report-r50.md`（另写证据 `run/r51/*.out` 与本回执 `dispatch/DRW-0056/T02/report-r51.md`）。
- **明确未碰**：`src/codist/review_record_gate.py`、`src/codist/doc_receipt_binding.py`、`src/codist/doc_delta.py`、`src/codist/doc_materials.py`、`src/codist/doc_snapshot.py`、`src/codist/doc_review.py`、`src/codist/doc_facts.py`、`src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`、`ledger/**`、`drawings/**`、`arch/**`（含 `arch/REGISTRY.json`）、`reviews/**`；未运行 `arch register`、未运行评审、未开宿主 Goal。
- **没 Git**：未执行任何 `git add`/`git commit`/`git reset` 写操作。
