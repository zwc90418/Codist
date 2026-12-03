# 代码评审：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、调查、PRD 与测试。

## 权威

- `drawings/DRW-0058.md` 的 T04 块：D-15…D-31、C-09…C-11、`must_not`、`done_when`。
- `dispatch/M10/investigation-0058-t02-scope-result.md`：逐项裁决。
- `dispatch/DRW-0058/T02/astra-r2.md`：R2-01…R2-16 原文。
- 写集与行数上限见图纸 T04 `declarations`；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py` 禁改。

## 必须核查

1. **R2-10 主修**：`ledger_store._waiver_tree`、`evidence_waiver`、`closure` 的签发/落账/正式 `_collect`/`confirm` 是否使用同一输入树规则；含 `docs/closure/replay-basis/` 归档的合法豁免是否完整走通；摘要/时序核验是否未放宽；`@3` 兼容与 `@4` 固定；是否有“只在测试里相等”的假修。
2. **R2-01…R2-09、R2-11…R2-16**：逐条对照 astra-r2 的 file:line 与调查裁决，确认修复不是只改测试/注释；重点检查：
   - 显式红步复跑 1、独立绿步 0、无 basis 时是否仍报缺口；
   - 无 basis 已受理 vs 从未受理是否区分，主 `gaps` 与 `confirm` 是否一致；
   - 无 basis 红证是否绑定受理截点、`kind=worker`、正式 `DoneEnvelope` 终态；
   - code artifact `rev` 与图纸 revision 是否分开；
   - 加载/收集错误是否不当断言失败；pytest 参数化/unittest 多用例是否不算单例；
   - 路径别名消费键、pytest 节点路径、`unittest.__main__` 分类；
   - C-05 是否在正式 `_collect` 暂存树执行；
   - mtime 竞争、公开策略同判、红绿执行 ID 交叉复用、畸形 JSON、`run.id` 类型。
3. **C-09/C-10/C-11**：是否真实覆盖，而不是 mock 或只测私有 helper；C-10 是否真的走正式暂存入口。
4. **写集/行数/禁改**：`git diff --name-only`/未跟踪；三张已注册图 full；`arch check` 只允许既知 `review_checks.py` 红；`tests/test_milestone_close.py` 是否拆夹具而非删断言；`test_m10_waiver_archive`/`test_m10_gate_hardening` 是否新建并覆盖。
5. **假绿**：退出 0 但 skip、空输出、只改自报字段、mock 替代真实 `verify_bundle`/`drawing_checks` 是否被判失败。
6. **回退/兼容**：T02 的 C-03…C-05 与 T01 的 c1/c2 断言是否保留；历史 `M9.json` 字节是否未动。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`；有 P0/P1/P2 即 fail。
2. `P0=N P1=N P2=N P3=N`。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. 单列“测试证据范围”，说明每条 R2/C 的测试证明了什么、没证明什么。
5. 静态不可证处明确写「静态不可证」。
