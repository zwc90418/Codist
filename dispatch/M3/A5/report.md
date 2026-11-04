# A5 报告：`drawing@6` ARCH pin 门 + `check_registration` + OWNERS

## 0 结论

A5 完成。`codist/drawing@6` 已落地：新首次注册必须带
`architecture.arch{arch_id,revision,hash}`，并在 `drawing check --stage full/list` /
`audit`（`@6`）上 fail-closed 核对已注册 ARCH 的三方 hash、stale、模块/层集合；
`@1–@5` 仍按声明版本只读兼容。`check_registration` 的候选稿时序与单图 check
重写全局 `OWNERS.json` 两个 A4 问题已修并有回归测试。全量测试 **1391 OK**；
9 张老图 `check --stage list` / `audit` 全部 exit 0；未写账本、未写 Git、未改
`drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/ARCH-0001.md`。

## 1 交付

### 1.1 `drawing@6`

- `LATEST_SCHEMA=6`；`SCHEMA_VERSIONS` 增加 `codist/drawing@6`。
- `@6` 必填 `architecture.arch{arch_id,revision,hash}`：
  - `arch_id` 为 `ARCH-\d{4}`；
  - `revision` 为正整数；
  - `hash` 为 64 位小写十六进制。
- `@1–@5` 不要求 pin；`@5` 出现 `arch` 仍按 `E_FIELD_UNKNOWN` 拒（旧语义不扩）。
- 首次注册（账本里没有同 `(drawing_id, revision, hash)` 的 `drawing.validated`）
  必须是 `@6`；`@5` 老图仍可 `check --stage list` / `audit`，已注册 `@5` 重放不受影响。
- 注册产物 `drawings/<id>.rev<n>.json` 的 `architecture` 保留 `arch`（`@5` 及更早
  无该键，字节不变）。

### 1.2 ARCH pin 门（`src/codist/drawing_arch_pin.py`）

- `arch.registered` 按 `(arch_id, revision)` 查事件；没有 → `E_ARCH_PIN_UNKNOWN`。
- `pin.hash` = 事件 `arch_hash` = `arch/<id>.md` 正文块重算值（`arch_register` 同口径
  `content_digest`）；任一不符 → `E_ARCH_PIN_HASH`。同一 `(id,rev)` 的多条事件里
  任意一条缺 hash / 非字符串 / 非 64 位小写 hex / 多个不同 hash，同样拒（round1 P1）。
- pin revision 旧于同一 ARCH 的最新已注册 revision → `E_ARCH_STALE`（block）；
  stale 时只核 pin 对旧事件 hash，当前正文对最新事件 hash，不拿今天的正文否定历史 pin。
- 图纸 `modules[].id` 必须在 ARCH `modules[].id` 里 → `E_ARCH_MODULE_UNKNOWN`；
  `layers[].id` / `modules[].layer` 必须在 ARCH 六层闭集 → `E_ARCH_LAYER_UNKNOWN`。
  不要求逐模块 component/layer 与 ARCH 相等（A4 口径）。

### 1.3 `audit` / `prd_revision scan`

- `audit`：`@1–@4` 按 `@5` 体检，`@5` 按 `@5`，`@6` 按 `@6`（跑 pin 门）；
  `as_if_schema` 如实输出。
- `prd_revision scan`：只读增加 `E_ARCH_STALE`（图纸 pin revision < 最新已注册
  ARCH revision），不写盘。

### 1.4 `check_registration` 与 OWNERS

- `ownership.check_registration` 现在把
  `registered=ownership.registered_ids(root)` 传给 `handover_map`。承接图已登记但
  工作树是未注册草稿时，handover 仍生效，不再误报 `E_OWNER_DUPLICATE`。
- `ownership.write_owners` 恒为“读现有全局表 → 按 `path` 用本图条目覆盖 → 只增不减”；
  删除了 `merge=False` 的单块重建公开路径（round1 P2），单图 `drawing check` 不会再把
  全局 `OWNERS.json` 压成一条。

### 1.5 新码 / 新字段

| 新码 | 组 | 含义 |
|---|---|---|
| `E_ARCH_PIN_UNKNOWN` | 8.5 | 缺 pin，或 `(arch_id,revision)` 没有 `arch.registered` |
| `E_ARCH_PIN_HASH` | 8.5 | pin / 事件 / ARCH 正文三方 hash 不一致，或事件 hash 缺失/非法/不唯一 |
| `E_ARCH_STALE` | 8.5 | pin revision 旧于同 ARCH 最新已注册 revision |
| `E_ARCH_MODULE_UNKNOWN` | 8.5 | 图纸模块 id 不在 ARCH modules 里 |
| `E_ARCH_LAYER_UNKNOWN` | 8.5 | 图纸层 id / 模块 layer 不在 ARCH 六层闭集 |

新字段：`architecture.arch{arch_id,revision,hash}`（仅 `@6`）。

依据：REQ-82 / AC-101（ARCH 钉版本；ARCH 变更使图纸失效），见 `prd/PRD-0001.md`。
码已登记进 `docs/DRAWING-CODES.md` §8.5（归属 `A5`）。

## 2 兼容与验证结果

- 9 张老图（`DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010`）：
  - `py -m codist.drawing check drawings/<id>.md --stage list` → exit 0；
  - `py -m codist.drawing audit <id>` → exit 0；
  - 以上全部只读，未写账本/产物。
- `py -m codist.prd_revision scan` → `pass`，exit 0（当前无 `@6` 图纸，不误报）。
- `py -m codist.arch check arch/ARCH-0001.md` → exit 0。
- `ARCH-0001` rev3：`arch_hash=42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`，
  账本 seq 152 `arch.registered`，重算值与事件一致。
- 全量：`py -m unittest discover -s tests -t .` → **1391 tests OK**。

## 3 改动文件

实现：

- `src/codist/arch_schema.py`（`content_digest`，ARCH hash 单一权威）
- `src/codist/arch_register.py`（改用 `arch_schema.content_digest`）
- `src/codist/declarations.py`（`LATEST_SCHEMA=6`、`@6` 登记）
- `src/codist/drawing_schema.py`（`arch` 形状、`is_arch_hash`、`@5` 未定义字段拒）
- `src/codist/drawing_arch_pin.py`（新模块：pin 门）
- `src/codist/drawing_checks.py`（`run_checks` 接入 pin 门）
- `src/codist/drawing_audit.py`（按体检版本动态 `as_if_schema`）
- `src/codist/drawing_registry.py`（产物保留 `arch`）
- `src/codist/drawing_codes.py`（5 个新码）
- `src/codist/ownership.py`（`registered_ids` 传给 `handover_map`；OWNERS 合并）
- `src/codist/prd_revision.py`（`E_ARCH_STALE` 只读扫描）

测试：

- 新增 `tests/test_drawing_arch_pin.py`（schema、真实 ARCH 正例、缺 pin/未注册/错 hash/
  正文篡改/stale/未知模块/层、`@5` 兼容、artifact、`run_checks`/`audit`/scan 接缝）
- 新增 `tests/arch_support.py`（测试 ARCH + 临时账本安装器）
- 扩展 `tests/test_ownership.py`（check_registration 假重复、OWNERS merge）
- 扩展 `tests/test_check_registry.py`（单图 check 前后 OWNERS 不减少）
- 适配 `tests/test_artifact_closure.py`、`tests/test_drawing_contract.py`、
  `tests/test_milestone_frozen.py`、`tests/test_registration_idempotent.py` 的 `@6`
  首次注册夹具
- 契约更新 `tests/test_declaration_model.py`、`tests/test_resolution_chain.py`
  （`@6` 首次注册、audit 最低版本仍为 `@5`）

文档：`docs/DRAWING-CODES.md`（§8.5 五条新码与 `@6` 说明；§8.10/§8.17 文案随 `@6`）。

## 4 codex 只读评审与处置

命令：`codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根>`。

- **round 1**（`dispatch/M3/A5/codex.round1.md`）：`P0=0 / P1=1 / P2=1`。
  - P1：`_distinct_hashes` 忽略缺失/非字符串 `arch_hash`，同版本“一条合法 + 一条缺 hash”
    会被洗成单一 hash 放行。**已修**：改 `_event_hashes`，任一匹配事件 hash 不合法即拒；
    新增 `test_event_without_arch_hash_is_refused`。
  - P2：`write_owners(merge=False)` 留有单块重建全局表的误用面。**已修**：删除
    `merge` 参数，恒为合并；无生产调用方可按单块重建。
  - 其余 `@6` 契约、三方 hash、stale、集合判、`@5` 兼容、`check_registration`、
    边界均通过。round1 的“全量失败”是只读沙箱（无临时目录 + `ledger/.lock` 不可写）
    造成的环境假失败，不是代码失败；施工会话在可写环境跑出 1391 OK。
- **round 2**（`dispatch/M3/A5/codex.md`）：`P0=0 / P1=0 / P2=0`，
  “未发现未处置 P0/P1”。确认 P1/P2 修复、pin 门接入、`@5` 兼容与边界均无问题。

## 5 `git status --porcelain`（实际输出）

```text
 M docs/DRAWING-CODES.md
 M src/codist/arch_register.py
 M src/codist/arch_schema.py
 M src/codist/declarations.py
 M src/codist/drawing_audit.py
 M src/codist/drawing_checks.py
 M src/codist/drawing_codes.py
 M src/codist/drawing_registry.py
 M src/codist/drawing_schema.py
 M src/codist/ownership.py
 M src/codist/prd_revision.py
 M tests/test_artifact_closure.py
 M tests/test_check_registry.py
 M tests/test_declaration_model.py
 M tests/test_drawing_contract.py
 M tests/test_milestone_frozen.py
 M tests/test_ownership.py
 M tests/test_registration_idempotent.py
 M tests/test_resolution_chain.py
?? dispatch/M3/A5/
?? src/codist/drawing_arch_pin.py
?? tests/arch_support.py
?? tests/test_drawing_arch_pin.py
```

无 `drawings/`、`prd/`、`reqdiscuss/`、`ledger/`、`arch/ARCH-0001.md` 改动；本会话
未执行 Git 写操作、未写账本。

## 6 给督导的 B1 提示

M3 新图（`@6`）的 pin 写法：

```json
{
  "schema": "codist/drawing@6",
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 3,
      "hash": "42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab"
    },
    "layers": ["domain", "service", "io", "cli"],
    "modules": ["id 必须逐项出现在 ARCH-0001 rev3 的 72 个 modules 里"]
  }
}
```

- `ARCH-0001` rev3 的 pin hash 必须逐字是
  `42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`；
  改了 ARCH 正文必须 `arch register` 新 revision，图纸再升 revision 重钉。
- 层只能用 `domain / service / io / cli / adapter / agent` 六个 id；模块 id 用
  ARCH §2 的模块名，不要用历史别名或自造名。
- `@6` 图首次注册才能在 `drawing check --stage full` 写入；本地先用
  `check --stage list` 自检 pin。
- 已知文档债：`arch/ARCH-0001.md` §11 第 9 条仍写
  “`LATEST_SCHEMA=5`，A5 才升 `@6`”。A5 按硬边界不改 `arch/ARCH-0001.md`；
  下一次 ARCH 升版（`arch@3`/rev4）时顺手改这一条，并把 A5 的门写进 ARCH 现状。
