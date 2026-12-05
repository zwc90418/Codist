# 派工：DRW-0049 / T01 施工（棘轮额度引擎与 `ratchet.allocated` 载体）

你是本班施工 worker（codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`）。图纸 `DRW-0049` rev1 已注册（seq 1397），T01 已激活（seq 1398）。

## 先读（按顺序，别跳）

1. `drawings/DRW-0049.md` —— 本图正本。**T01 的 `deliverables`、`declarations`、`steps` 就是你的合同**，逐条兑现。
2. `prd/PRD-0001.rev51.json` 的 `REQ-184` 与 `AC-210`（`machine.requirements` / `machine.acceptance`）。
3. `src/codist/arch_ratchet.py`（345 行）：`allocation_valid`、`_authorize`、`check_repository`、`check`、`_valid_row`。
4. `src/codist/ledger_core.py`：事件闭集、`EVENT_ROLES`、payload 校验器的写法。
5. `src/codist/ledger_shapes.py`：`Shape` 表的写法与 `GRANT_SCOPE_FIELDS`。
6. `src/codist/grant.py`：`project_grants` / `_active_grant` 的时间语义（过期、撤销）。
7. `arch/ARCH-0001.md` 机器块：`arch_headroom` 已在 `modules`（`service` / `spec-arch` / `planned`）。

## 该做什么（只有这些）

### 1) 新模块 `src/codist/arch_headroom.py`（≤400 行，layer `service`）

纯算术与判定，**不读文件、不读账本、不写事件**，全部输入由调用方注入：

- `resolve_limit(section)`：从 `arch` 配置段读 `line_limit`，缺省 **400**；非整数、负数、0 一律拒并给可执行的 `fix` 文案；显式配置低于"非豁免存量最大值"也拒（该最大值由调用方传入，不在本模块读文件）。
- `ceiling(limit, granted=None)`：默认上限 = `limit + limit // 2`（400 → 600，即 +50%=200 行）；有单次授权时封顶 `limit * 2`（100%），超过一律拒。
- `headroom(limit, current, to=None)`：按**生效 `arch.line_limit`** 算，不按文件当前行数算。
- `grandfathered(baseline_rows, limit)`：已登记的历史超限基线不纳入下界（它们由 ratchet 基线管，不从"存量最大值"里再算一次）。
- `allocation_for(events, file, now)`：从事件流投影出该文件当前的 `ratchet.allocated`，并**调用 `arch_ratchet.allocation_valid`** 复核（唯一判据，不许复制一份）。

### 2) `ratchet.allocated` 事件（新增，写者只有 `supervisor`）

payload 固定四键 + 一个可选：

```json
{"file": "src/codist/agents_config.py", "from": 400, "to": 405, "grant_seq": 1397, "milestone": "M10A"}
```

- `file`：`src/codist/<module>.py` 形态的仓内相对 posix 路径，必填。
- `from` / `to`：非负整数，`to > from`，必填。
- `grant_seq`：正整数，指向一条 `grant.recorded`（`scope.kind = ratchet_headroom@1`），必填。
- `milestone`：可选，`M<数字>[字母]`。

落三处：

- `ledger_core`：事件闭集 + 角色表（`supervisor`）+ payload 校验（错误码风格照既有 `_validate_*`）。
- `ledger_shapes`：给 `ratchet.allocated` 一条 `Shape` 深校验。
- `arch_ratchet`：`check_repository` / `check` 在判 `E_ARCH_RATCHET_GROWTH` 时，先找该文件的有效分配：有则允许到 `to`（且实际行数不得超 `to`），无则照旧报红；`arch/ratchet.json` 的**行号仍是实测口径**，不因分配改写基线。

### 3) `tests/test_m10_ratchet_engine.py`

至少三个方法，名字逐字：

- `tests.test_m10_ratchet_engine.Engine.test_allocation_replay`
- `tests.test_m10_ratchet_engine.Engine.test_allocation_requires_supervisor`
- `tests.test_m10_ratchet_engine.Engine.test_allocation_rejects_malformed_payload`

要求：离线、注入固定时钟、用假账本（照 `tests/test_m10_grant.py` 的夹具套路），覆盖额度内通过 / 超 `to` 报红 / 非 supervisor 写被拒 / payload 不合法被拒。

## 写集（一个字都不许多写）

允许改/建：`src/codist/arch_headroom.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/arch_ratchet.py`、`tests/test_m10_ratchet_engine.py`、`dispatch/DRW-0049/T01/**`。

禁止：`ledger/**`、`arch/**`（含 `arch/ratchet.json`）、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、其他任何 `src/` 或 `tests/` 文件、Git 写操作。

## 行数硬上限（R1，超了整轮退回）

| 文件 | 上限 | 现状 |
|---|---|---|
| `src/codist/arch_headroom.py` | 400 | 新文件 |
| `src/codist/ledger_core.py` | **994** | 979 |
| `src/codist/ledger_shapes.py` | **552** | 540 |
| `src/codist/arch_ratchet.py` | **400** | 345 |

`arch check` 在你落地后会因为这三个文件的增长报 `E_ARCH_RATCHET_GROWTH`——**这是预期**，额度由我在你交付后逐文件记 `ratchet.allocated`。**你不许**自己写账本、不许改 `arch/ratchet.json`、不许碰 `arch/`。

## 证据（原样贴进回执）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_m10_grant          # 复用判据没被改坏的旁证
py -X utf8 -c "..."   # 四个文件的行数
```

（`PYTHONPATH=F:\codist\src`、`PYTHONIOENCODING=utf-8`、`py -X utf8`。）

## 回执

`dispatch/DRW-0049/T01/report.md`：结论一句 / 改动清单（路径+行数）/ 证据命令与退出码 / 与图纸 T01 合同的逐条对照 / 已知项。**不要**写 "目标" 句式，不要开宿主 Goal，写完回 idle。评审由督导起，你不要跑 `scripts/review.py`。
