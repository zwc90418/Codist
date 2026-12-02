# 修复：DRW-0058 / T01（按独立调查裁定，撤掉运行时 test-id 采集，修历史坐标）

你是修复 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0058 rev1 / T01**；
上一轮 13 次评审不收敛，督导已派独立调查，裁定见 **`dispatch/M10/investigation-gate-consistency.md`**（先读全文，逐条按它做）。

## 一句话

T01 只交付 **A1（受理钉 basis）+ A2（收口两栏）**。**撤掉**为 c2 历史分支扩出来的运行时 test-id 采集
（`UNITTEST_RUN_SCRIPT`、`-c` 包装执行、`parse_collected_*`、`_legacy_broad_green_pair` 及只为它服务的测试），
把 `evaluate_red_flip` 缩回有依据的规则，修 `extract_task_bases` 的双图号缺陷。**不扩 c3 判据**（c3 归 T02）。

## 必做（按调查「建议的修法」）

1. **删执行器替换**：`src/codist/closure.py` 撤掉记录用临时目录/环境变量/`-c` 替换/ID 回读，恢复原生
   `-m unittest` 收口路径（既有隔离、超时、退出码、收据不变）；`src/codist/closure_policy.py` 删
   `UNITTEST_RUN_SCRIPT`、`_valid_test_tag`、`_valid_collected_ids`、`parse_collected_test_record`、
   `parse_collected_test_ids`、`_legacy_broad_green_pair` 及其专用辅助。**不要**改成按模块名猜包含关系。
2. **留 A1、留双策略分发**：保留 `build_acceptance_basis`/`validate_acceptance_basis`/图纸与收据绑定/账本薄接线，
   以及 `resolve_policy`/`evaluate_two_columns`/`format_two_columns`。
3. **修 `extract_task_bases`**：任务键一律先规范化（裸 `T01` 与 `DRW-0023/T01` 两种历史形状都要正确），
   再核对 object 与 payload 归属；冲突不得当通过证据。用 `ledger/current.jsonl` 里 seq 338 的真实形状做离线回归，
   另测裸号、全号、归属冲突、真正未受理。
4. **缩 `evaluate_red_flip`**：当前栏保既有「同任务同命令」规则 + 永久负例优先拒绝；历史栏只有在能定位
   旧规则与对应受理依据时才按旧规则解释，并标清依据。**单有 `red_refs`、任意绿步、今天的套件包含关系，
   一律不授予「已配对」**。T01 不提前拆 `apply_replay_basis`。
5. **测试按「删实现断言、留业务断言」**：保留 `test_acceptance_pins_basis`/`test_closure_two_columns` 两个方法名与
   真实入口、未知策略、未受理、跨版、永久负例、不可达 AC、旧摘要、JSON/文本断言；删除只检查包装器内部 tag/
   记录格式/绑定恢复的本轮新增断言；把「不相干绿不得让历史栏通过」「零用例不得被包装成绿」保留为**黑盒**断言；
   两栏差异正例改用**可定位的历史受理依据**，不要再用 `python -c pass` 当正例。

## 约束

- 写集：`src/codist/closure_policy.py`、`src/codist/closure.py`、`src/codist/closure_model.py`、
  `src/codist/ledger_shapes.py`、`src/codist/ledger_core.py`、`src/codist/submit.py`、
  `tests/test_m10_gate_consistency.py`、`dispatch/DRW-0058/T01/**`。其它一律不改（`review*.py`、`supervisor*.py`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**` 其它目录）。
- 行数上限（rev68 基线/本图额度）：`closure_policy ≤400`、`closure.py ≤1513`、`closure_model ≤936`、
  `ledger_core ≤1106`、`submit ≤726`、`ledger_shapes ≤605`；测试文件不限但别灌水。
- 不新增事件类型、不写账本、不改图纸、不 git commit、不开宿主 Goal。
- **不许为了让评审绿而删 AC-221 的业务断言**；若你判断某条删改会触碰验收范围，写 `blocked.md` 说明，不要硬改。

## 自证（命令 + 退出码 + 输出贴 report）

```
py -X utf8 -m unittest tests.test_m10_gate_consistency   # C-01/C-02 以及全部业务断言 -> 0
py -X utf8 -m unittest tests.test_closure_replay_basis   # 回归 -> 0
py -X utf8 -m unittest tests.test_closure_idempotent     # 回归 -> 0
py -X utf8 -m unittest tests.test_event_payload_shapes   # 回归 -> 0
py -X utf8 -m unittest tests.test_submit_review_report   # 回归 -> 0
py -X utf8 -m codist.closure check --milestone M10B --now 2026-12-02T09:40:00+08:00   # 仅记录缺口数（施工期预期 >0）
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .   # -> 0
(Get-Content src/codist/closure_policy.py).Count; (Get-Content src/codist/closure.py).Count
git diff --check
```

## 评审与回执

- 自评审：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0058/T01/review-task-r15.md --out dispatch/DRW-0058/T01/astra-r15.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 前只写 `dispatch/DRW-0058/T01/blocked.md`；pass 后写 `report.md`（首行 `STATUS: done`）：
  ①删了什么、留了什么 ②seq 338 回归证据 ③`evaluate_red_flip` 历史栏的新规则 ④行数 ⑤C-01/C-02 与回归退出码 ⑥剩余风险。
