<!-- preflight: task=DRW-0025/T04 drawing=DRW-0025 stage=build write=src/codist/supervisor_queue.py,src/codist/supervisor.py,tests/test_supervisor_queue.py,src/codist/codes.py,docs/DRAWING-CODES.md,tests/test_gate_decoupling.py,tests/fixtures/emitted-codes.json -->

# 裁定 R1（T04）：`E_DEPENDS_CYCLE` 按图纸新增，督导收回「不新增错误码」那条

你 `blocked.md` 抓得对：**我的派工单与图纸冲突了**。图纸 `W-05`（`drawings/DRW-0025.md:416/424`）明确要求

> 跨图 `depends_on` 拓扑倒置（前图依赖后图）**或未注册图入队**时当场拒收 **`E_DEPENDS_CYCLE`**

而 `src/codist/codes.py` 里**没有** `E_DEPENDS_CYCLE`（只有 `E_SUPERVISOR_QUEUE_INVALID` / `E_SUPERVISOR_QUEUE_CYCLE`）。
以图纸为准，**准你本轮新增该码**，原硬规矩第 6 条（不新增错误码）**对本轮作废**。

## 错误码口径（按图纸，不许自创细分）

| 场景 | 码 |
|---|---|
| 跨图 `depends_on` 拓扑倒置 / 成环 / **未注册图入队** | `E_DEPENDS_CYCLE` |
| 重复入队 / 损坏或截断 `queue.json` / schema 不符 | `E_SUPERVISOR_QUEUE_INVALID` |

`E_SUPERVISOR_QUEUE_CYCLE` 本轮**不要用**（图纸没给它场景）；在 `report.md` 里说明它仍保留、留给谁用。
两个码都必须带非空 `fix`，并与 `docs/DRAWING-CODES.md` 逐字一致。

## 新增码必须同轮登记（照 T01 的先例）

1. `src/codist/codes.py` 的 `OTHER_CODES` 加 `E_DEPENDS_CYCLE`（`group` 与 M9a 督导码同组）；
2. `docs/DRAWING-CODES.md` §9.9 加同一条（`fix` 文案与 `codes.py` 逐字一致）；
3. `tests/test_gate_decoupling.py` 里 T01 建的 `M9_SUPERVISOR_CODES` 集合加进该码——**只许动这个集合**，
   `PRE_T1_*` 之类既有冻结集合一个字都不许碰；
4. `tests/fixtures/emitted-codes.json` 若因码表变化需要更新，按既有 `EDIT_CANDIDATE` 语义改；
   **不许**放宽 `tests/test_codes_have_fix.py`、`tests/test_drawing_codes_have_fix.py` 的断言。

## 其余不变

原 `prompt.md` 的硬规矩 1–5、六步交付、自评审范围判据、证据落盘路径全部有效。
`blocked.md` 保留不动（它记录了这次裁定的由来）。

判据自检（落 `run/00-codes.out`）：
```
py -X utf8 -m unittest tests.test_codes_have_fix tests.test_drawing_codes_have_fix tests.test_gate_decoupling tests.test_code_registry
```
必须 `exit=0`。
