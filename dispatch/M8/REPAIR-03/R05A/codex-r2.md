**R05-A r2 结论：授权写集内的 1 项 P1、3 项 P2、1 项 P3 均已闭环，本轮只读复核未发现新回归。** 写集内计数为 **P0 0 / P1 0 / P2 0 / P3 0**；计入写集外待同步项后，总计 **P0 0 / P1 0 / P2 3 / P3 0**。未运行测试套件，不作全量通过声明。

**修复与边界**
- `src/codist/worker.py:173`：普通根目录在 `_link` 判定处直接返回；若传入的根本身是链接，`path == root` 会短路，不会访问空的 `parts[0]`。三个受保护子树内的目录链接会先记错再剪枝；无关仓内别名只剪枝、不记错。派发前有错即拒绝；进入收尾校验时有错即失败。两阶段链接用例见 `tests/test_worker_entry.py:304`，无关别名用例见 `tests/test_worker_entry.py:543`。
- `src/codist/worker.py:186`：顶层目录名和文件名均按小写匹配，不再依赖宿主 OS；在区分大小写的卷上，异大小写的同名路径也会被保守纳入。普通评审报告不匹配受保护后缀。
- `src/codist/slice_digest.py:235` 不再将数字串转为整数，5000 位回归断言见 `tests/test_slice_digest.py:1490`。`src/codist/drawing_schema.py:76` 限定 ASCII 数字，全角反例见 `tests/test_adr_id_format.py:38`。`tests/change_support.py:119` 的说明已与完整哈希、带时区 `at:` 的要求一致。

**预算与授权**
- 已用文件行数和 Git 增删量交叉核对，均未超预算。`HEAD → 工作区`：`worker` 400→400，`slice_digest` 350→362，`drawing_schema` 1011→1011，`drawing_codes` 746→746，`drawing_relations` 341→356。
- 9 个已跟踪改动和新增的 `tests/test_adr_id_format.py:1` 均在 `dispatch/M8/REPAIR-03/R05A/order.json:10` 的写集内；禁写集未见已跟踪差异。**可见差异合规，但不能据此证明全过程零写入**：未跟踪的 `docs/M8C-CONVERGENCE-DESIGN.md:1` 已列为开工输入，未见可供比对的开工哈希。

**外部阻塞：3 项 P2，仍待单独授权**
1. `docs/DRAWING-CODES.md:71`：同步 `E_ARCH_STALE` 的两类修复提示。
2. `tests/test_artifact_closure.py:512`：干跑夹具已有完整哈希，仍缺带时区的 `at:`。
3. `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md:3` 与 `tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md:3`：两份静态夹具均须将八位前缀换为完整哈希并补 `at:`，合计一项。