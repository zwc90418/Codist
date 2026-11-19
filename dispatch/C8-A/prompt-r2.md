# C8-A r2：修 astra r1 的 P1/P2（P1-3 除外，见末尾）

r1 评审在 `dispatch/C8-A/codex-r1.md`，先读它。本轮只修下面四条，**不要**动 P1-3。

## P1-1 永久时钟例外必须有代码级闸门

现状问题：`due` 省略即永久，任何判定读钟都能这样绕过 R22。

改法：
- `arch_clock.scan/_calls` 额外带出**所在顶层函数名**（AST 向上找最近的 `FunctionDef`）。
- 在 `arch_clock.py` 顶部加一个显式常量，只列本轮核准的 4 个写时间戳位置：
  `PERMANENT_TIMESTAMPS = {(path, enclosing_function, call_text), ...}`，值取自
  `src/codist/ledger_store.py:26`、`src/codist/ledger_store.py:32`、`src/codist/prd.py:641`、`src/codist/dsh_bridge.py:81` 现在的实际形态（自己读源码确认真实函数名与调用文本）。
- 无 `due` 的清单条目**只有**当命中位置 `(path, 函数名, 调用文本)` 在 `PERMANENT_TIMESTAMPS` 里才放行；否则报 `E_ARCH_CLOCK_READ`，文案写明「无到期日只允许时间戳写入的已核准位置」。
- 新增负例测试：把 `checklist.py:1209` 的条目删掉 `due` → 必须报错；4 个写入点跨修订放行；把写入点挪进另一个函数（改夹具）→ 必须报错。

## P1-2 本版丢失归属的 REQ 要进评审范围

`arch_register._review_scope`：范围再加一项 `上一版有组件承载、本版已无任何组件承载` 的 REQ（即 `previous_refs - current_refs`）。注意：仍被其它组件承载的 REQ **不算**丢失（去重不该触发评审）。
- 新测试：删除组件并重分配模块、报告只覆盖 `REQ-94` → 必须因缺被删组件的 REQ 而拒，且账本不追加事件；补一份覆盖齐全的报告 → 通过。

## P2-1 旧格式基线不得因为字段而阻塞

`arch_ratchet.check_repository`：兼容仍带 `due` 的旧条目（`due` 只接受不参与判定），即合法形状允许 `{owner,lines[,due][,approval]}`。别把 `due` 塞回 `ratchet.json`。
- 测试：旧格式 `{owner, lines: 401, due: 20}`、实际 401 行、`current_rev=21` → 无 finding；涨到 402 → `E_ARCH_RATCHET_GROWTH`。

## P2-2 `REQ-94` 必须回指钉住的 PRD

`arch_register`：只有钉住的 PRD（`block["prd"]` 的 id/rev）里确实存在 `REQ-94` 时，才把 `REQ-94` 并入范围；不存在时不并入，并给一条 **warn**（`W_ARCH_SCOPE_UNRESOLVED` 之类，别新增 error）说明「层/模块变更但钉住的 PRD 无 REQ-94，评审范围无法确定」。
- 测试：PRD 无 REQ-94 时层变更 → 范围为空 + warn；PRD 有 REQ-94 时 → 范围含 REQ-94。
- 现有正例夹具（`tests/design_chain_support.py` 默认 PRD 只有 REQ-01/02）要真实声明 REQ-94，不能靠字符串通过。

## P2-3 退役错误码清干净

`E_ARCH_RATCHET_OVERDUE` 已不可能再发出：从 `src/codist/drawing_codes.py` 的新图纸可用码集合与 `docs/DRAWING-CODES.md` 的现行码表移除（历史记录如需展示旧码，只留历史解码），补一条「新图纸引用该码被拒」的测试。`arch/ratchet.json` 与 `arch/clock-allowlist.json` 的其他内容别动。

## 不做：P1-3（基线自改）

「候选同时抬高 `lines` 与源码即可无告警增长」是**本轮之前就存在**的洞（旧门同样如此），不是本轮引入。督导已把它登记为债，本轮不修。你在报告里只写一句确认：这条不是本轮回归、旧门同样成立。

## 硬规矩（与 r1 相同）

- 只改：`src/codist/arch_clock.py`、`src/codist/arch_ratchet.py`、`src/codist/arch_register.py`、`src/codist/drawing_codes.py`、`docs/DRAWING-CODES.md`、`arch/clock-allowlist.json` 及对应测试；**别碰** `arch/ARCH-0001.md`、`arch/ratchet.json` 的其余行、`ledger/`、`prd/`、`reviews/`、`milestones/`、`drawings/`。
- 不写 Git；不跑全量套件；不 nest codex。
- 行数只减不增（`arch_clock` 121、`arch_ratchet` 54、`arch_register` 478、`drawing_codes` 808 上限）；新文件 <400 行。
- 证据命令同 r1；另加 `& $py -m codist.arch check arch/ARCH-0001.md` 与受影响测试模块。
- 报告写 `dispatch/C8-A/report-r2.md`，首行 `STATUS: done|blocked`，逐条对应上面四个编号给「改了什么/证据/新增测试」。
