# DRW-0055 rev1 干跑记录

drawing_hash: 6414dcad6a4687598e3fa4113d1fcc49109245ddb1038d86aadfa7085cca0047
at: 2026-12-01T02:20:00+08:00

> 本记录只覆盖注册前干跑（图纸校验与既有门禁）。C-01..C-05 是施工后由 worker 实跑的证据，干跑不声称执行过它们。

## 缺口清单与逐条处置

1. M10B 前置 M10A 未收口（E_MILESTONE_NOT_READY）
2. REQ-145 属 M7，不在 M10B 划分（E_TRACE_OUT_OF_SCOPE）
3. step2 认领 AC-170/c1..c4，AC-170 不在本任务（E_STEP_CASE_UNKNOWN）
4. C-02 引用 tests/test_worker_contract.py 未声明覆盖（E_CREATED_COVERAGE）
5. 缺 rev1 评审记录或占位（E_PLACEHOLDER_MISSING）
6. M8 已收口冻结，不能开新图（E_MILESTONE_NOT_READY）

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | M10B 前置未收口 | 本图改判 **M8**（P 是 REQ-167 的实现缺陷、属 M8 范围），M10B 不再参与 |
| 2 | REQ-145 属 M7 | `scope.req_refs` 只留 REQ-167、`ac_refs` 只留 AC-193；REQ-145/AC-170 降为"不在本图范围"的说明 |
| 3 | step2 认领 AC-170 | 删除对 AC-170 的认领，改为"worker 原路径只按既有用例复跑"，C-02 命令移除 worker 套件 |
| 4 | 引用未声明覆盖 | 同上移除引用；D-06 收据条目一并删除 |
| 5 | 缺评审记录 | 已落合法占位 `reviews/DRW-0055.rev1.placeholder.json`（`codist/placeholder@1`，绑定本稿 drawing_hash 6414dcad…） |
| 6 | M8 冻结 | 账本 **seq 1508** `operator.override`，`scope={drawing_id: DRW-0055, revision: 1}`，`capability_ref = operator@2026-12-01T02:27+08:00:m8-override-drw0055`，理由见 `dispatch/M10/operator-authorizations.md` 02:27 条 |

## 预算与写集的干跑核对

- `src/codist/review_channel.py`：ARCH rev56 固定锚 **1402**，已批余量 **0** ⇒ 本图要求 **净增 0**（只改 `legacy` 判据与缺组 fix 文案，不加语句）。
- `src/codist/agents_config.py`：实测 **372**，`arch.line_limit` **400** ⇒ 余 **28** 行。
- 写集：`agents_config.py`、`review_channel.py`、`tests/test_review_channel.py`、`tests/test_agents_config.py`、`tests/test_review_run_path.py`（只读收据）。
- 不写 `reviewers.json`（OPS-LOG 明令禁止手工创建）；不写 `.codist/agents.json`。

## 干跑命令

- `py -X utf8 -m codist.drawing check drawings/DRW-0055.md --root . --stage list` → 处置后 `pass`
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 三条既有棘轮红 + `W_ARCH_BUDGET_UNCALIBRATED`，本图未新增红项
