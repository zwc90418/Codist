CONCLUSION: fail
FINDINGS: 6

| severity | id | path:line | 证据 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P1 | R17-01 | `drawings/DRW-0003.md:436` | W-05 描述要求退 2，机器 `expect_exit` 仍为 3。`closure.confirm` 先调用欠账门，拒绝返回 2（`src/codist/closure.py:1082`、`:980`）。 | F-07 未修完整；真实业务拒绝会被判失败。直接 CLI 命令也未断言“不写事件”。 | 改为期望 2；补收据同时断言拒绝码和账本未变。 |
| P1 | R17-02 | `drawings/DRW-0003.md:1045` | rev16 的 T03/X-01 要求六种情形有码及 fix；rev17 改成单个 malformed P2 场景。机器断言和 `do` 写 `confirm`，收据实际执行 `check`（`dispatch/A1-DRW-0003/tools/test_closure_reject.py:28`）。 | F-02 新增的行为测试是真实的，但同时缩减了原断言，且没有执行机器块声称的入口。 | 保留原六种情形的验收范围，补相应行为证据；统一机器合同与实际执行的入口。 |
| P1 | R17-03 | `drawings/DRW-0003.md:487` | W-09 改成 EP-02（`closure confirm`）→ `drawing#frozen_guard`，e2e 也只跑 confirm。实际冻结判断发生在 drawing 注册路径（`src/codist/drawing.py:941`），读取已写入事件。 | F-08 的层标签已对齐，但把事件的后续消费写成入口调用边，仍是假接线；confirm 成功不能证明后续注册被拒。 | 按真实 drawing 入口及事件消费关系建模，接缝证据覆盖“收口→尝试注册新 revision→冻结拒绝”；同步修正 `resolution_by`。 |
| P1 | R17-04 | `drawings/DRW-0003.md:562` | W-14 声明 EP-03 → `closure_model#evidence_digest`。`ledger verify --full` 实际调用 `ledger_store.verify`（`src/codist/ledger.py:68`），其校验链不调用该摘要函数；负例 `tests.test_ledger_e2e` 也只验证账本。 | EP-03 只有形式上的出边，未满足“真实出边”；新增 `resolution_by:["T02"]` 建立在这条假边上。 | 指向真实账本校验调用链，并正确表达外部符号归属；不要用摘要消费者充当 CLI 下游。 |
| P1 | R17-05 | `dispatch/DRW-0003/dry-run.md:287` | 记录将全量失败归为外部漂移，但原始日志明确包含本图 rev17 的 `E_PLACEHOLDER_MISSING`（`dispatch/A1-DRW-0003/run/dryrun/T07-C-04.out:744`）。T07/C-04 仍为 62 failures / 5 errors，属于必需 evidence。 | F-03 已改成真 discover，但“全部是外部问题”的归因不成立，现有收据不能支持全绿验收。 | 单列本图缺口并完成评审记录流程；逐项提供外部失败的归因依据，在固定输入副本上补验收收据。未满足前保留阻塞状态。 |
| P2 | R17-06 | `dispatch/A1-DRW-0003/run/dryrun/summary.json:200` | C-06/C-07 均为 `exit:null`、`deferred-to-temp-copy`，没有执行输出。干跑结论却写“22 步真仓 exit=0”；原始汇总实际为 20 成功、2 失败、2 未执行，T05 复跑后最多为 21 成功。 | 已说明不在真仓重放，但尚未证明在 `%TEMP%` 副本执行；24 步干跑未完成，成功数也不实。 | 在隔离副本补两步的命令、输入标识、退出码、耗时和输出；保留原始失败及复跑记录，修正汇总计数。 |

NOTES:

- F-01、F-04、F-05、F-06 可确认修复：worker 测试确实断言 `E_CAPABILITY` 和 `capability.denied`；账本收据比较事件条数、HEAD 内容及文件哈希；页首 scope 一致；`must_not` 已与事件契约相容。
- `@7` 结构项齐全：24 步均有 `do/intent/expect`，22 个交付物均有完整 infrastructure，14 条负例码均属于闭集；步骤引用的 `tests/*.py` 有交付物或 created 覆盖。结构完整不能消除上述语义问题。
- PRD rev33／`133accf1…`、ARCH rev19／`9377c816…` 与账本 seq244、245 一致；8 个模块的层归属及本图层集合均与 ARCH rev19 相容。
- EP-03 回钉 rev25 本身可以接受：账本 seq88 有注册事实，且存在归档快照；问题在新增 W-14，不在回钉选择。
- T05 的外部漂移已有具体修复及 `56 tests / OK` 复跑输出，当前测试也已清理降版时的 `@7` 字段；这一项无需单独阻断。但不能据此豁免尚未完成的全量验收。
- 本评审仅作只读检查，未运行测试套件、未使用 Git、未修改文件。