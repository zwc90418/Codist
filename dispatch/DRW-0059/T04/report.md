# DRW-0059 rev2 / T04 最终回执

## 结论

`DRW-0059/T04` 以 R2 修复 + R3 独立评审通过收口，验收证据如下。

## 评审链

- R1：`astra-r1.md`，fail，P0=0 / P1=12 / P2=4（12 条写集内已修，4 条边界转 blocked）。
- R2：`astra-r2.md`，fail，P0=0 / P1=7 / P2=4（F02/F04/F05/F08/F10/F11/F12 + F13/F14/POSIX；全部写集内）。
- R2 修复回执：`report-r2.md`。
- R3：`astra-r3.md`，**pass，P0=0 / P1=0 / P2=1 / P3=0**。唯一 P2 为 F16：`tests/test_supervisor_bundle.py` 未登记在 rev2 `declarations.writes`，按督导裁定留待下一次图纸修订补登，不阻断本轮。

## 督导复跑

| 检查 | 结果 |
| --- | --- |
| `tests.test_supervisor_bundle_state`（C-12…C-17 + R2 回归） | 6/6 OK，exit 0（5.6s） |
| `tests.test_supervisor_bundle`（三条原 AC-229 业务断言） | 3/3 OK，exit 0（51.2s） |
| 行数 | `supervisor_bundle.py` 399、`supervisor_bundle_state.py` 399、`supervisor_wake.py` 400（净增 0） |
| `git diff --check` | exit 0 |
| `arch check arch/ARCH-0001.md --root .` | 仅既知 `review_checks.py 1817→1893`（DRW-0056/T02 WIP）与 planned/budget 告警 |
| `tests.test_supervisor_wake` | 25 fail / 2 error，HEAD 上同样红（旧 M9 `DirectDispatch` 夹具），非本轮新增 |

## 明确边界（不冒充已证）

- **F03/F06**：worker/门禁与宿主密钥的强 OS 身份隔离、同属主撤销 ACL/权限的防护，属 T04 `must_not` 禁写文件（`worker.py`、`process_tree.py`）与部署身份范围；静态不可证，留给后续隔离任务。
- **F09**：消费者首次打开清单后的路径替换窗口，受 `review*.py` 禁写和 `done_when.fail` 明确排除；T04 只保证宿主在交付前校验预期摘要。
- **F16**：测试文件登记遗漏，P2 记账，下一次图纸修订补登。

## 工作树与提交

- 写集：三个源文件 + `tests/test_supervisor_bundle_state.py`（新建）+ `tests/test_supervisor_bundle.py`（测试适配）。
- 未改 `review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py`；未新增账本事件类型/队列 schema。
- 未改图纸/账本/PRD/ARCH。
