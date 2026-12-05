# 独立调查：DRW-0059/T01 三轮 fail 的根因（受审清单生产者）与最小修法（只读）

你是独立调查 worker。**只调查、不改代码、不写账本、不跑全量套件**。产出写进 `-o`。

## 事实

- 图纸 `drawings/DRW-0059.md` rev1 / T01（已注册，`REQ-203`/`AC-229`）：宿主在 worker 自评审请求通过身份/轮次/重放准入后、调用评审前，从本轮基线与**真实变更**确定性生成受审清单，原子发布回读；同请求重放逐字节相同；材料变更判 stale；缺清单硬拒。
- 施工 worker 已交付 `src/codist/supervisor_bundle.py`（新建）并在 `supervisor_wake.py` 挂接（净增 ≤0）；`tests/test_supervisor_bundle.py` 3 个测试当前全绿。
- 自评审连续 **3 轮 fail**，`dispatch/DRW-0059/T01/astra-r3.md` 给出 5 条 P1、7 条 P2。已读到的两条 P1：
  1. `supervisor_bundle.py:272` 用 `ev["object"] == task` 判受管派工，但真实 `dispatch.requested` 的 object 是 `{"kind":"dispatch","id":...}`、任务在 `payload.target` → 本地受管日志缺项时，账本完好也会回退原评审。
  2. `supervisor_bundle.py:335` 的重放记录只校验字段与请求身份，不验证 `at`/`code_facts` 的来源，`snap_key` 也不绑定这些值；记录在 `run/` 下（不属于受保护集合），被改写后可跳过门禁仍生成自洽清单。

## 要你回答（逐条 `file:line` 证据）

1. **真实事件结构**：`dispatch.requested`/`dispatch.started`/`dispatch.ended`/`review.requested` 等在本仓账本里的 object 与 payload 实际形状（给出真实 seq 例），以及 `supervisor_wake`/`worker` 写它们的位置；受管派工的正确识别键是什么。
2. **准入记录的可信根**：`run/` 下的准入/门禁事实应如何取证才不可被工作区改写（宿主受信任根、工作区外路径、账本事件、或把事实源改为账本/受保护文件）？在本仓既有机制里有没有可复用的信任边界（例如 `ledger` 锁内事件、`supervisor_wake` 的已验证 pin）？
3. **重放确定性的正确做法**：同请求逐字节相同 vs 材料变更 stale 的判据应绑哪些字段（基线哈希、真实变更集、请求身份、时间戳来源）；`snap_key` 该包含什么。
4. **最小修法**：逐条给出改哪个函数、加什么断言（测试方法名），并说明是否需要在图纸里补写集（现有写集：`supervisor_bundle.py`、`supervisor_wake.py`、`tests/test_supervisor_bundle.py`）；如果需要改图纸，给出 `drawing amend --reason repair` 的建议任务。
5. **风险**：修完后哪些伪造（改准入记录、伪造 code_facts、跨派发复用、重放旧材料）仍可绕过；必须新增哪些反例。
6. 现有 3 个测试里哪些是实现耦合断言、哪些是 AC 业务断言。

## 交付

结论先行；每条后跟 `file:line`；最后给「T01 立刻可执行的修改清单」。
