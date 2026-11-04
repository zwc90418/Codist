# 第 11 轮 blocked（`fix-round-2026-11-04d`）：`DRW-0002` EP-11 需要第 3 条 override（或改口径）

> **结论先行**：round10 P1-1 的四个入口里，**三个已关闭**（`DRW-0002` EP-09/EP-10 → `ref{DRW-0001,25,EP-04}`，
> `DRW-0003` EP-03 → `ref{DRW-0001,25,EP-02}`，各写 `ref.reason`；新码 `E_ENTRY_RELABELED` 进 8.16 闭集，
> 两图 audit 各 1 → 0）。**第四个 `DRW-0002` EP-11 在本轮授权内无法关闭**：它不是“逐字同签名”的换属主，
> 而是“同一 CLI 的另一个子命令”（`codist.milestones check` vs 已登记的 `milestones confirm
> docs/MILESTONES.draft.md`）；**84 个已登记 revision 里找不到可引用的孪生入口**，而唯一同 CLI 的
> `EP-09` 一旦被引用，会把本图的最终 `invoke` 变成**写账本**的 `confirm`，并当场打断 AC-30/AC-62。
> 请从 §3 的 A/B/C 里选一条（推荐 A）。

## 1. 事实（本轮实测）

| 项 | 值 |
|---|---|
| `DRW-0002` EP-11 | `created_by:"T05"`、`invoke:"{python} -m codist.milestones check"`、`e2e` 同串、**无 wiring** |
| 已注册孪生入口 | **没有**。扫遍 `drawings/REGISTRY.json` 的 84 个 revision，逐字同签名的入口只有 `DRW-0002` rev22 自己的 EP-11（自引用被 `E_ENTRY_REF_SELF` 拒） |
| 同 CLI 的既有入口 | `DRW-0001` rev25 EP-09 = `{python} -m codist.milestones confirm docs/MILESTONES.draft.md`（`created_by` T06）；`DRW-0004` rev3 EP-03 = `{python} -m codist.milestones check docs/MILESTONES.draft.md [--json]`（`created_by` T04，`DRW-0004` 是 `milestones` 的现属主） |
| EP-11 的用途 | ① `T05/C-08` 跑的就是这条命令，`AC-30`/`AC-62` 的 `verify.cmd` **也是这条**；② `T10/C-19` 是 EP-11 的 e2e（`E_INTEGRATION_NOT_LAST` 要求集成任务原样执行每条入口的 e2e） |

## 2. 为什么“照 A 的字面改成 ref”做不到（实跑复现）

把 EP-11 写成 `ref{DRW-0001,25,EP-09}` 后，`drawing check --stage full` 立刻出三条 block（本轮实测，未注册、未落账本）：

| 码 | 位置 | 原因 |
|---|---|---|
| `E_AC_NOT_EXECUTED` ×2 | `T05` 认领的 `AC-30`、`AC-62` | 两条 AC 的验收命令是 `codist.milestones check`；引用链最终 `invoke` 变成 `confirm docs/MILESTONES.draft.md`，字面不同、`_covers` 不放行（这是 AC 证据口径，不是可放宽项） |
| `E_STEP_CMD_UNRESOLVED` | `T05/C-08` | 同上：`codist.milestones check` 不再是任何入口的 `invoke`，也不在本图已声明模块下（本图没有 `milestones` 模块） |
| （连带）`T10/C-19` 必须改成 `confirm …` | `E_INTEGRATION_NOT_LAST` | 集成自检会**写一条 `milestone.closed` 事件**——自检不能有这种副作用 |

换成 `ref{DRW-0004,25? → rev3,EP-03}` 也不成立：目标是 `check docs/MILESTONES.draft.md`，与 AC 的
`check`（无参，靠默认文件）**字面不同**，`E_AC_NOT_EXECUTED` 照样报；`_covers` 是逐参数相等，不认“默认参数等价”。

`codist.milestones check` 要能被本图解析，只有两条路：本图声明 `milestones` 模块（属主已在 `DRW-0004`，
`E_OWNER_DUPLICATE`），或有入口声明这条 `invoke`。后者的干净落点是 `DRW-0004`（现属主）——但那是
**第 3 个改动的图 + 第 3 条 override**，超出本轮“两图各升一版、2 条 override”的授权。

## 3. 请选

- **A（推荐，1 条额外 override + 2 条事件）**：授权 **`DRW-0004` rev4** 补一条
  `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`，`kind:"cli"`，`e2e` 同串，不新增 wiring），
  然后 **`DRW-0002` rev24** 把 EP-11 改成 `ref{DRW-0004,4,EP-05}` + `ref.reason`。
  代价：`DRW-0004` 是 M2 图，需 `operator.override`（第 3 条）+ `drawing.validated`；`DRW-0002` 再升一版
  （第 4 条 override + 第 4 条 validated），M2 重收口会因 `DRW-0002` 的 step 变化而产生**新的证据摘要**
  → 需要第 3 条 `milestone.closed`。账本约 138 → 143。这是唯一能让 P1-1 **四条全关**且 AC 不破的路。
- **B（0 条 override，保留残留）**：接受 EP-11 现状（`created_by:"T05"` 声明“本图创建 `milestones check`
  这条调用形态”），把它作为**已知残留**记在 `docs/TODO.md`（已记），下一轮再关。
  代价：codex round11 会（合理地）继续把这 1 条算成 P1-1 残留，本轮不能声称“P1-1 全关”。
- **C（改口径，0 条 override）**：operator 明确接受“**同一 CLI 的不同子命令/旗标**也算换属主，但允许
  以 `created_by` 声明一条**本图实际执行**的只读调用形态”，并写进 `docs/DRAWING-CODES.md` §8.16。
  代价：改变 REQ-58 的 `created_by` 语义（需求级确认），且与已关闭的 `DRW-0005` EP-05 判例不完全一致。

## 4. 本轮已经做完、不受这条影响的

- 契约：`@5` 的 `ref.reason`、无 handover 边的更早/同里程碑引用、纯消费引用不要求 `resolution_by`（`@4` 不变）。
- 新码 `E_ENTRY_RELABELED` + `tests/test_entry_relabel.py` 15 条 + `docs/DRAWING-CODES.md` §8.16。
- `DRW-0002` rev23（`7da7d75e…`，override 135 / validated 137）、`DRW-0003` rev15（`a54df381…`，136/138）。
- M2 第 2 次重收口复跑：`ok:true`、`gaps:[]`、`event_digest_matches:true`；`confirm` 幂等（证据摘要与
  seq 134 逐字相同，未追加重复事件）。旧 seq 108 / seq 134 都保留为历史。
- 全量 **1261 tests OK**；`ledger verify --full`、`plan --check`、`claims check`、`sources check --prd`、
  `portability check --all`、9 张图 `--stage list` 全 exit 0。
