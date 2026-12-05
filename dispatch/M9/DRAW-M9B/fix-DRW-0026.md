# DRW-0026 修订轮：重钉 ARCH rev42 + 把 `ledger_query` 落进模块表

你在上一轮已经把 `DRW-0026` 草稿写到「`--stage list` 只剩 `E_DRY_RUN_MISSING` / `E_PLACEHOLDER_MISSING`」的干净状态，
`report-DRW-0026.md` 我也看过了。**这一轮只修两个结构问题，不动任务语义、不改 AC 绑定、不新增任务。**

## 1. 你的判断是对的，ARCH 已经按它落地了

你报的两点我都采纳：

1. **ARCH pin 落后**：本轮已出 **ARCH rev42**（新增 `ledger_query`，`component=ledger`、`layer=service`、`status=planned`），
   草稿现在钉的是 rev41，需重钉到 **rev42**。
2. **`ledger_view.py` 400/400 零余量**：确实无处安放，所以按你的建议新增了 `ledger_query` 承接 L3/L4 投影实现。

现行钉值从注册表取（**别抄旧值**）：

```powershell
py -X utf8 -c "import json;r=json.load(open('arch/REGISTRY.json',encoding='utf-8'))['archs'];a=max(r,key=lambda x:x['revision']);print(a['revision'],a['arch_hash'])"
```

## 2. 要改的两处

| 位置 | 改法 |
|---|---|
| `architecture.arch` | `revision`/`hash` 改为注册表最新一条（应为 42 与 `faddc8a8…` 之后的值）；正文 §1 范围表里提到 ARCH rev 的那一行同步 |
| `architecture.modules[]` + 任务的 `touches`/`deliverables` | 追加 `ledger_query`（`layer: "service"`、`path_prefix: "src/codist/ledger_query.py"`、`responsibility` 写清「`ledger query` 的四项过滤、紧凑事件摘要与归档收据路径、L3 历史投影、L4 收口清债投影；不加载/整扫归档正文」、`change_reason` 写「`ledger_view.py` 已 400/400，`REQ-169` 的查询与两级投影需要独立域边界」）；把 T01/T02 里属于「过滤 + 摘要 + 投影计算」的交付从 `ledger_view` 挪到 `ledger_query`，**`ledger_view` 只保留 `--tier` 投影入口与渲染** |

**不要**把三个任务全挪走：`ledger view --tier 3|4` 的 CLI 入口仍在 `ledger`（cli）与 `ledger_view`（service）。
挪完之后 `ledger_view` 的剩余交付必须是「能在不增行的前提下完成」的（它当前 400/400，施工时按「等量替换或先腾再增」处理，写进 `order_reason`）。

## 3. 不许

- 不改任务数（仍 3 个）、不改 `task_id`、不改 `steps[].run.cmd`（那三条命令与 PRD 的 `AC-195` case 逐字对齐）。
- 不改 `scope.req_refs`（仍只有 `REQ-169`）、不改禁写集。
- 不写 `drawings/`（草稿留在 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`）、不注册、不 `--stage full`、不跑全量套件、不写 Git。

## 4. 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0026.draft.md --json
```

期望：**仍只剩 `E_DRY_RUN_MISSING` 与 `E_PLACEHOLDER_MISSING` 两个督导侧 block**，其余全 0（尤其不得出现
`E_ARCH_PIN_HASH`、`E_ARCH_MODULE_UNMAPPED`、`E_AC_NOT_EXECUTED`、`E_LINE_BUDGET`）。

## 5. 产物

- `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（就地改）
- `dispatch/M9/DRAW-M9B/report-DRW-0026-fix.md`：首行 `STATUS: done`，写清改了哪几处、新的 pin 值、
  `--stage list` 的 finding 代码计数、以及「`ledger_view` 剩余交付如何做到不增行」。
