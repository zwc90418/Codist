VERDICT: fail
P0: 0  P1: 1  P2: 1  P3: 0

## P0

- 0

## P1

- `drawings/DRW-0019.md` §4.2、§7；`architecture.wiring[id=W-06/W-08].negative.error_code` | **已登记不等于语义匹配**。W-06 把规则块版本过期绑定到 `E_CONFIRMATION_STALE`，但现有登记与实现针对 PRD/图纸的确认投影或确认哈希失效；W-08 把 skill 引用不存在的命令绑定到 `E_TRACE_UNKNOWN`，但 `src/codist/drawing_codes.py:49` 明确定义为引用了 PRD 中不存在的 REQ/AC。未找到这两个 CLI 场景的既有映射依据。§7 的“绑最接近的已登记码”不能证明返回合同成立，未来测试硬断言该码也不能补正语义。 | 先补齐领域拒绝码或合法复用映射的权威合同，再绑定负例；本轮无权登记时提出 repair，不能把近似码作为已解决的负例合同。

## P2

- `drawings/DRW-0019.md` §4.1、§7；`architecture.entrypoints[id=EP-03/EP-04].invoke` 及对应 e2e、W-03/W-04/W-05 | **`run/tick --root` 的出处不完整**。REQ-127 确认了两个子命令；`docs/M6-REVIEW-REQUIREMENTS.md` §12.1 确实给出了 `run --type --artifact`。但该节没有 `--root`，DRW-0016 EP-08 只声明了 `review check --root`；这不能自动证明其他子命令接受相同旗标。当前 `src/codist/review.py` 也不存在，无法从公共参数解析器确认。尤其“artifact 相对仓库、而不相对 root”的组合语义，在引用来源中没有依据。 | 补充可核对的 `run/tick` 参数与路径解析合同，并明确由哪个任务实现、如何验证；无法在本轮范围内补齐时提出合同缺口，不把 `check` 的旗标类推写成既有出处。

## P3

- 0

## 已核对但没问题的点

- **① 入口：部分通过。** 7 条入口及其 e2e 均为产品 CLI，没有 `-m unittest`。findings、rules、plan、doctor 的入口分别有 PRD verify 原文支持；closure 的子命令与旗标有源码支持。review 的子命令、type 值及 `run --type --artifact` 有出处；两个 `--root` 的缺口见 P2。没有把尚待施工的 PRD 入口仅因当前未实现判为不存在。
- **② 负例：部分通过。** 8 条都是 CLI，退出码均声明为 2；7 种符号码全部在登记并集中。只有 W-01/W-03 共用 `E_FIELD_OUT_OF_RANGE`，命令与输入不同；8 条命令互不相同，没有集中到一两个码的退化。W-06/W-08 的语义问题见 P1。另须区分现状与施工目标：当前 `plan.py` 对报告 BOM 导致的不一致返回 `E_PROGRESS_STALE`；W-07 的 `E_DOC_BOM` 属于 T03 已声明要增加的行为，尚非实测事实。
- **③ covers：通过。** EP-01→W-01、EP-02→W-02、EP-03→W-03/W-04、EP-04→W-05、EP-05→W-06、EP-06→W-07、EP-07→W-08。全部边存在，入口与 `from` 对应，相关 e2e 命令一致；8 条边无漏指、多指或错指。
- **④ AC 入口隔离：通过。** AC-22 与 AC-40/43/46/47 没有被入口或 wiring 冒充验收。文件断言、人工记录及机器辅助检查保持区分。5 条 command AC、2 条 cases AC 均有对应产品入口；AC-73 的 PRD unittest 命令另由 T01/C-06 保留。
- **⑤ 不可变项：通过。** 与 rev3 解析结果逐字段比较，scope、M6、T01/T02/T03、各任务完整 traces、forbidden、handover、prd pin、architecture.arch pin 均相同。`git diff HEAD -- drawings/DRW-0016.md` 无差异。
- **⑥ 步骤与残留引用：通过。** 27 步中有 8 条 red，全部保留 unittest、退出码 1、`AssertionError` 与具体测试方法名；expect 中的 EP 和 `module#symbol` 均对应本稿真实接线。旧入口只在历史迁移说明中出现，没有失效引用残留于步骤。AC-27/c1…c4、AC-28/c1…c4 全部由认领任务 T02 的 expect 点名；AC-73 是 command 型，没有虚构 case。

本轮仅做文件读取、源码检查和内存中的 JSON 比对；未运行测试、drawing check/amend 或写入操作。