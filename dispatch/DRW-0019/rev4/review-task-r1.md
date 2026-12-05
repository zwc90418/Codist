# DRW-0019 rev4 只读自评审（第 1 轮）

你是本仓的独立评审者。**只读**：不许改任何文件、不许跑测试套件（会挂死）、不许跑
`drawing check`/`amend` 等写账本或写产物的命令。可以读文件、可以读 `src/` 里已实现的
CLI 帮助与代码来判断“命令/旗标是否真实存在”。

工作区：`F:\codist`。Python 3.12，只用标准库，Windows。

## 背景（这次在改什么）

`dispatch/RUN8/compare.md` 实测 `drawings/DRW-0019.md` rev3：16 个入口里 12 个是
`-m unittest` 目标，16 条接线负例里 12 条是 unittest 探针，`e2e.covers` 一条没有。
rev4 要把「测试当入口、探针当负例」改成真实产品入口：

- 入口只保留真实产品面（预计 6–8 条），`invoke`/`e2e.cmd` 里不许有 `-m unittest`；
- 每条入口 `e2e` 带 `covers` 说明它证明哪条 wiring 边；
- 每条 wiring 的 `negative.cmd` 是真 CLI，`expect_exit` 与 `error_code` 是已登记码；
- 步骤里的 red 仍然必须是测试/探针（`-m unittest`、`expect_exit` 非 0、`expect` 点名
  断言），不许改成 CLI 坏输入；
- `file` / `manual` 型 AC（AC-22 与 AC-40/43/46/47）不许挂 CLI 入口；
- 不许动 `scope`（12 AC / 8 REQ）、`milestone`（M6）、任务 id（T01/T02/T03）、
  `traces` 的 AC/REQ 集合；不许动 `drawings/DRW-0016.md`。

rev4 的正文与机器块都在 `drawings/DRW-0019.md`；rev3 的备份在
`dispatch/DRW-0019/rev4/tmp/DRW-0019.rev3.md`（可对照）。

## 必读

1. `drawings/DRW-0019.md`：先读 `## 1`–`## 8` 的正文，再逐字读
   `<!-- codist-drawing:begin -->` 之后的机器块（约 1800 行 JSON）。
2. `prd/PRD-0001.md`：只看 AC-22 / 26 / 27 / 28 / 40 / 41 / 42 / 43 / 46 / 47 / 48 / 73
   的 `verify` 原文，以及 REQ-127 的子命令闭集与 REQ-19 的通道口径。
3. `dispatch/RUN8/compare.md`：rev3 的实测口径。
4. 需要时读 `src/codist/` 的已实现 CLI（`plan.py`、`doctor.py`、`closure.py`、
   `drawing_codes.py`、`code_registry.py`）来判断码与旗标是否真实。
5. `dispatch/DRW-0019/rev4/tmp/DRW-0019.rev3.md`：rev3 机器块，做“被删掉的 EP 还有
   没有残留引用”的对照。

## 只判这六条（逐条给结论）

1. **入口是不是真实产品面**：7 条入口的模块/子命令/旗标，是否都能在
   （a）`src/codist/` 已实现、（b）PRD 原文点名（`codist.findings`、`codist.rules`、
   `codist.review`）、（c）REQ-127 的子命令闭集（run / check / status / request /
   tick / argue / waive）里找到出处？有没有编造子命令或旗标？特别看
   `codist.review run --type --artifact --root` 与 `codist.review tick --root`
   这四个旗标是否有可核出处（正文 §4.1 给了出处，判断这些出处是否成立）。
2. **负例的码**：8 条 `negative.cmd` 是否都是真 CLI（无 `-m unittest`）、
   `expect_exit` 与 `error_code` 是否是 `codist.code_registry.KNOWN_REJECT_CODES`
   里的已登记码、是否可能是这条命令真会返回的码？相邻两条边能否用码 + 命令区分，
   有没有“16 条挤在 1–2 个码上”的退化？
3. **covers**：7 条入口的 `e2e.covers` 是否逐条指向真实存在的 wiring id，是否覆盖全部
   8 条边，有没有指错边 / 漏边 / 多指？
4. **manual / file AC 有没有被硬挂 CLI**：AC-22（file）与 AC-40/43/46/47（manual）是否
   确实没有入口、没有被某个 wiring 边偷偷承载？反过来，`command`/`cases` 型 AC 有没有
   该有入口却没有。
5. **不许动的东西有没有被动**：`scope` 的 12 AC / 8 REQ、`milestone=M6`、任务 id
   T01/T02/T03、各任务 `traces` 的 AC/REQ 集合（与 rev3 对照）；`forbidden`、
   `handover`、`prd` pin、`architecture.arch` pin 是否原样。
6. **步骤与残留引用**：所有步骤的 `expect` 是否只点名**本稿真实存在**的 edge
   （EP-xx / `entrypoint:EP-xx` / `module#symbol`）；rev3 的 EP-03/04/05/06/07/09/11/12/
   14/15/16 等测试态入口被删后，正文与机器块里还有没有残留引用；red 步骤是否仍是
   `-m unittest` + `expect_exit≠0` + 点名断言；每个 `verify.kind=cases` 的 AC 的每个
   case id 是否都被它被认领任务的某一步 `expect` 点名（AC-27/c1…c4、AC-28/c1…c4；
   AC-73 在 PRD rev31 是 `command` 型，没有 case，别按 cases 判）。

## 输出格式

写到 stdout，最后我会原样存成 `dispatch/DRW-0019/rev4/codex-r1.md`。请用：

```
VERDICT: pass | fail
P0: <n>  P1: <n>  P2: <n>  P3: <n>

## P0
- <位置（文件 + §/JSON path）> | <为什么是 P0> | <建议怎么改>

## P1
...
## P2
...
## P3
...
## 已核对但没问题的点
- ...
```

规则：P0 = 会导致注册/验收错误或伪造证据；P1 = 判据实质不成立（例如码对不上、
入口不存在、manual AC 被挂 CLI）；P2 = 语义/可执行性缺口；P3 = 措辞/可读性。
**没有发现就写 0**，不要为了显得严格而编。每条必须给可定位的位置与理由。
