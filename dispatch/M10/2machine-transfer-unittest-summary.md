# 2machine-transfer 全量 unittest 摘要

> 执行时间：2026-12-07 23:20–2026-12-08 00:06（America/New_York）
> 分支：`2machine-transfer`
> 性质：交接前验证记录；不是修复完成证明

## 命令与环境

```powershell
$env:PYTHONPATH='<repo-root>\src;<repo-root>'
$env:PYTHONDONTWRITEBYTECODE='1'
& '<python>' -X utf8 -B -m unittest discover -s tests -t .
```

执行器使用本机已配置 Python；具体盘符与绝对路径不入库。完整原始输出：本机 ignored 文件 `run/2machine-transfer-unittest.out`。该文件不进入 PR，第二台机器以本摘要和交接记录为准。

## 结果

- 收集并执行：**4689** 项
- failures：**248**
- errors：**41**
- skipped：**3**
- 耗时：**2763.918 秒**（约 46 分 4 秒）
- 退出码：**1**
- 结论：**未通过**

## 已观察到的失败簇

以下仅为代表性样本，不是完整清单，也不代表已确认根因：

- 评审宿主与督导唤醒：`E_REVIEW_RECORD_STALE`、`existing bundle unaccounted for by host admission state`，涉及 `tests.test_review_bridge`、`tests.test_supervisor_wake`、`tests.test_m10_dispatch_wiring`。
- 评审桥接夹具：`E_FIELD_OUT_OF_RANGE` / `managed dispatch evidence conflict or missing`，涉及 `tests.test_review_bridge`。
- 隔离注册夹具：缺少 `arch/ARCH-0001.rev57.md`，涉及 `tests.test_declaration_at2`、`tests.test_ledger_head`、`tests.test_gitignore_lock_rule` 等。
- 注册/债务门禁：`E_REVIEW_DEBT_COVERAGE`、`E_FIELD_MISSING`、`E_DRAWING_NOT_ACTIVE` 等，涉及 `tests.test_review_debt`、`tests.test_review_record_gate`、`tests.test_registration_r4` 等。
- 仓库级检查：`portability check --all` 被既有非 UTF-8 文件 `run/investigations/ch-full-suite.out` 阻断；capability/claims/clock/layer 等仓库级断言亦失败。
- 运行环境相关：Windows 路径、只读快照、临时目录与时间契约相关失败；需在 base 对照和隔离复现后区分环境因素、存量债与真实回归。

## 判定边界

- **未执行 base 全量对照**，因此不得把 248 failures + 41 errors 整体表述为“既有债”或“本包引入”。
- 本包承接 T01 WIP，未新增修复性生产代码；失败结果不证明 T01 的 4 P1 + 2 P2 已修复。
- 按操作员指令，本交接包记录 B74 后继续推送 PR；不修复测试、不派工、不绕过 P0/P1 合并门。

## 后续验收建议

1. 在操作员重新授权施工后，用同一 Python 与命令对 base 做全量或分批对照，保存失败测试 ID 集合。
2. 先修评审/注册/督导主链，再处理仓库级棘轮、便携性与平台隔离问题。
3. 每个修复批次附定向测试、失败→通过证据与未决清单；不得以删断言、改阈值或跳过失败求绿。

## 2026-12-09 base/head 全量对照

- base：`origin/main=edf9dd088ea935b9ec1a4dcf5e2c479d08e4a1d0`，4689 项，244 failures / 44 errors / 3 skipped，exit 1。
- head：`16b4efb506d9010abc105312e14de8f77b075a59` 加本轮冻结文档/配置，4689 项，241 failures / 45 errors / 3 skipped，exit 1。
- 失败 ID 差集：新增 8 个 failure ID、5 个 error ID；消失 11 个 failure ID、4 个 error ID。
- `tests.test_entrypoint_reference.ReferenceFixtureCliTest` 的 7 个 failure 在 head 稳定复现、base 全绿，判为当前仓库状态相关新增红；`test_install_clean_env`、`test_negative_cli` 与 `test_prd_revision.ReadOnlyTest` 的红由既有不可读 `run/` 临时目录 ACL 触发；`test_supervisor_handover` 未复现；`test_t12fix2_write_isolation` 仅为 failure→error 类别变化。
- 完整机器可读差集：ignored `run/full-suite-comparison-20261209.json`。本轮 T01 只关闭六项授权 finding，B74 清理另排批次，不把新增红冒充已修。
