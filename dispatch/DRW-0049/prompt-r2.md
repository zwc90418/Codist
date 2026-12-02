# DRW-0049 第二轮：按督导裁决修候选（不改任务切分）

你上一轮的回执我读了，五条阻断里有一条是**真缺口**（载体），其余四条是修法问题。裁决如下，照做，不要再问。

## 一、已生效的上游事实（直接用，别再核）

- **ARCH rev54 已登记**：`arch.registered` seq **1396**，`hash = 0593bc1cf3de009c1dbbd08c3a609db92f769c21953d74b2a081aa7b3e001ffb`。`arch_headroom` 已在 `modules`（component `spec-arch`、layer `service`、status `planned`）与 `target_state.M10` 落点里。
- 图纸 `architecture.arch` 一律**重钉到 rev54 + 上面的 hash**；`E_ARCH_STALE` 就消。
- PRD 仍是 rev51，canonical `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`，不动。

## 二、裁决 1：`ratchet.allocated` 就是额度载体，必须实现（你判断对了，但结论要反过来做）

`grant.recorded` 的 `ratchet_headroom@1` scope 被 `ledger_shapes.GRANT_SCOPE_FIELDS` 限死为 `{kind, milestone?}`，**装不下逐文件额度**；而 `arch_ratchet.allocation_valid(events, allocation, now)` 已经在等一个 `{grant_seq, file, from, to}` 形状的分配。所以本图必须交付这个载体：

1. **新事件类型 `ratchet.allocated`**（写者只有 `supervisor`）。payload：

   ```json
   {"file": "src/codist/agents_config.py", "from": 400, "to": 420,
    "grant_seq": 1397, "milestone": "M10A"}
   ```

   `file` 必须是 `src/codist/<module>.py` 形态的仓内相对 posix 路径；`from` / `to` 必须是非负整数且 `to > from`；`grant_seq` 必须是正整数（指向一条 `grant.recorded`）；`milestone` 可选、形如 `M10A`。
2. 落点：`ledger_core`（事件闭集 + 允许角色 + payload 校验）、`ledger_shapes`（深校验形状）、`arch_ratchet`（把 `ratchet.allocated` 的分配喂给现成的 `allocation_valid`；超 400 行的文件只有在存在**有效且未过期**的分配时才不报 `E_ARCH_RATCHET_GROWTH`，且实际行数不得超过 `to`）。
3. **不要**再新造第四种事件，也不要动 `grant.recorded` 的 scope 闭集。

## 三、裁决 2：三个任务都要 `traces`（这四条是纯修法）

1. `E_TRACE_EMPTY`：T01/T02/T03 **每个**任务都要写 `traces{prd:{id,rev,hash}, req_refs:["REQ-184"], ac_refs:["AC-210"]}`。别把 AC 拆成"只有 T03 才验"，本图唯一的 AC 就是 AC-210。
2. `E_ARCH_MODULE_UNKNOWN: tests`：**把 `tests` 从 `architecture.modules` 里删掉**。测试文件只进任务 `declarations.created`（照 `DRW-0048.rev12.json` 的 T03：`created` 里有 `tests/test_m10_redispatch.py`，而 `architecture.modules` 里没有 `tests`）。T03 的 `authority_of` 要用**真实模块符号**，例如 `arch_ratchet#allocation_valid`（T03 红用例钉住复用契约），并让它被一条 wiring 的 `to` 消费。
3. `E_PLACEHOLDER_MISSING`：占位/评审记录是**督导侧产物**（我按最终 `drawing_hash` 生成 `reviews/DRW-0049.rev1.placeholder.json`），你**不要**写它；这一条在你的 check 输出里保留为已知项并在回执里写明。
4. 独立评审：**你不要再跑 `scripts/review.py`**（你在 codex 里再套 codex，app-server 初始化 `os error 5`，这一轮已经证实跑不通）。评审由我起。你只保留 `self-review.md` 的本地自评。

## 四、裁决 3：额度分配由我在 T01 落地后逐笔批，图里写事实不写授权号

`ledger_core.py`（914 行）、`ledger_shapes.py`（517 行）、`agents_config.py`（400 行）都在 R1 基线里，本图要让它们增长，所以：

- 图里在对应任务的 `declarations.modified` 的 `reason` 里**明确写出**"本图落地后由督导按 `ratchet_headroom@1` 记一笔 `ratchet.allocated`（`from`=现状、`to`=目标）"，并给出**目标行数**（`ledger_core` 预计 +15、`ledger_shapes` 预计 +12、`agents_config` 预计 +5，取整到你的实现预估）。
- **不要**在图纸里编造授权号或账本 seq。
- 这三个文件的增长必须**单一变更理由**：`ratchet.allocated` 这一个契约的两半（事件闭集 / 形状）与配置段解析，不得夹带别的改动。

## 五、交付与证据

沿用上一轮的路径与生成器（`run/m11/build_drw0049.py` → `dispatch/DRW-0049/draft/DRAW-0049.md` + `drawings/DRW-0049.rev1.json`）。改完必须跑：

```
py -X utf8 run/m11/build_drw0049.py
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0049/draft/DRAW-0049.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0049/draft/DRAW-0049.md
```

**判据：只剩 `E_PLACEHOLDER_MISSING` 一条**（那是我的产物），其余全绿。多一条就继续修，不许把已知项写成"已修"。

回执覆盖写 `dispatch/DRW-0049/report-r2.md`：结论一句、改动清单（路径+行数）、三条命令与退出码原样、剩余已知项、交督导的两三件事。写完回 idle，不要开宿主 Goal。
