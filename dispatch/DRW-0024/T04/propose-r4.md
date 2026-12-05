# DRW-0024/T04 rev1 — propose(repair)

**结论：不申请验收。** C-01 真红、C-02 至 C-07 全绿，架构门通过；只读复审 R2 仍有 8 项 P1，且裁定二指定回归有 3 项失败。改动未验收，不应用于放行。保留原 `report.md` 和完成标记不动；本文件仅是裁定申请，不是完成回执。

## 申请裁定

1. **正式报告的静态兼容与写权限。** 请确认运行报告默认要求完整收据时，哪些静态报告可例外、可信身份从哪里来。建议固定 AC-23 的夹具路径与束绑定，让同一束的正、负例都可测；已发布历史仅按路径与原字节摘要走兼容，不从报告自述推断豁免。`review_schema` 仍净 0 时，建议 `check --view` 只输出派生字节、由操作员保存，或请授权单独登记派生写入口。不能保留只读角色经 `check --view` 写盘的现状。
2. **收据与路径修补。** R2 要求：以本次提交的可信派发绑定报告；第二轮及以后不许删掉前报冒充 baseline；不能靠改 `run_report` 后缀跳过通道核验；两入口共同拒绝 `reviews/` 子目录。按上述裁定补齐后重跑双入口对照并复审。
3. **旧产物消费者的最小写集。** 请授权迁移 `tests/test_review_channel.py`、`tests/test_code_bundle.py`、`tests/test_review_lenses.py` 的报告读取与产物断言，以及 `tests/test_arch_rubric.py:208` 的冻结路径断言。旧通道测试要求新产物是 `.report.md` 并解析围栏，与 AC-20 的正式 JSON 发布冲突；历史断言要求路径仍是 `reviews/RV-0007.json`，与裁定三迁址冲突。不建议恢复 Markdown 双写或修改历史摘要。

## 七步证据

以下命令均使用 `py -X utf8` 前缀。

| 步骤 | 命令（省略前缀） | 退出码 |
|---|---|---:|
| C-01 | `-m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth`（临时覆盖为 HEAD 旧 CLI） | 1 |
| C-02 | `-m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth` | 0 |
| C-03 | `-m unittest tests.test_review_report.ReviewReport.test_derived_view_regenerates_identically` | 0 |
| C-04 | `-m codist.review check reviews/RV-0007 --blast` | 0 |
| C-05 | `-m unittest tests.test_review_report.ReviewReport.test_block_codes_code_only_allowlist_and_history_compat` | 0 |
| C-06 | `-m unittest tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts` | 0 |
| C-07 | `-m unittest tests.test_review_report.ReviewReport.test_cli_blast_rejects_unreported` | 0 |

C-01 原红由裁定二确认。另在临时模块目录覆盖 HEAD 的 CLI，用当前同一测试复现：`AssertionError: 2 != 0 : E_FIELD_MISSING: /argv: the following arguments are required: --type`。CLI 退出 2，unittest 退出 1；不是导入失败。

- **AC-20/21**：新 `run` 发布单文件 JSON；只留派生 Markdown 时 `accept_code` 拒绝，独立声明等原放行门保留。两个报告的视图可共存，删后重建逐字节相同；视图写权限未核销。
- **AC-23**：不带 `--type` 的真实命令输出 `review check: type=code root=. records=ok`。独立计算 `declared=[]`，`changed − declared` 为 `dispatch/DRW-9997/T01/sample.py`，正式 break finding 覆盖该文件；束 694 字节，SHA-256 `19accbd94152348da8592396219f4820da8a1a927e8c8420d10e5948f8f5b1ed`。同束移除覆盖、仅在 biz 栏不引用、或仅内嵌虚报，退出 2，首码 `E_REVIEW_BLAST_UNREPORTED`；break 显式引用的对应正式 finding 可通过。
- **AC-24**：17 个 block 码及其 fix 已断言。代码闭集外 `P2-JOINT-AC` 拒绝，非 code 沿用原规则。rev34 SHA-256 `57442f4cc5871676fc42fc8fd3cce6ef1a98ec741e0d8c193085561f1d8d7142`，与 HEAD 字节完全相同；按 `--type prd` 回放旧/新入口的退出码、stdout、stderr 均逐字节一致，原判 `pass`。
- **AC-25**：C-04 两次输出均为 42 字节，SHA-256 均为 `25252b47577aea2e6f55189611db44102eda55dd1581a399c7d6fb49e70c6e57`，用 Python `hashlib` 和 `certutil` 交叉核对；失败双跑输出相同且未新增文件。首次发布目标冲突的锁文件另见 R2 P2。

## 共用链、额度和历史

- `review_schema.py` 仍是纯 domain 校验，976 行，净 0。共享闭集、束/活材料、作答、轮次快照和前报重验、blast 以及派生视图落在 `review_report.py`；`review.py` 做运行发布及 CLI 接线，`submit.py` 复用检查并保留独立放行门。
- `tests.test_submit_review_report` 与 `tests.test_worker_contract.Lifecycle` 共 16 项通过。以同一束和报告字节对照：合格独立报告 `check=0 / accept_code=accepted`；未知码、作答或源文件/diff 漂移、跨派发**前报**两处均拒。R2 指出**报告自身**和本次提交的派发仍未绑定，不能把这组对照解释为完全等价。
- `arch check arch/ARCH-0001.md` 与 `src_slack.py` 均退出 0，无 `E_ARCH_RATCHET*`。行数：`review.py` 2061/2102，`review_report.py` 245/400，`review_schema.py` 976/1016（余量 40），`codes.py` 245（+30），`submit.py` 699/800。用行终止符计数交叉校验。
- 冻结记录 `reviews/RV-0007.json` → `tests/fixtures/arch-history/RV-0007.json`，旧字节 1610 字节，SHA-256 `dd1734fa56b63380d1328bf240ad949e15cdef68b988e6edb6c91d9b4a39aadb` 不变。直接驱动生产回放校验器核对了 49 条原哈希与原判；原 T03 测试仍因硬编码旧路径提前失败。
- 裁定二指定的 85 项中 82 项通过、3 项失败，均为通道测试仍读取 Markdown。另跑 T01/T02/T03 邻接测试 17 项，6 项错误、2 项失败；旧报告输出契约与旧冻结路径未迁移。未跑 `--stage full`，未写 Git、账本、图纸、`review_schema.py` 或棘轮。

## 独立复审

- R1：0 P0 / 7 P1 / 4 P2，`review-r1.json`。
- R2：固定脚本 `gpt-6.2-astra` / `high` 首次执行退出 0（评审已落盘，不是评审通过）。`review-r2.json` 判 fail：0 P0 / 8 P1 / 2 P2。P1 涵盖静态降级、报告与提交派发、轮次降级、通道后缀降级、视图写权限、两入口路径边界、旧通道/透镜读取、旧路径测试。
- 未核销 P2：首次发布被冲突阻断可能留下 `.publish.lock`；自定义 JSON 名称可能不被 `check --type` 扫描。前者涉及写集外 `review_channel.py`，后者随正式命名/发现合同裁定收口。

STATUS: propose
