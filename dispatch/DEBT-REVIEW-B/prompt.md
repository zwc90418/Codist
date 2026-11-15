# 历史图纸补审：给 M4–M6 的 6 张图落真实 codex 评审记录

你是本仓施工 worker。这一轮**只做评审记录**：对下面点名的图纸（已注册、只读）用 codex `gpt-6-astra` / `reasoning_effort=high` 各跑一次独立评审，把结论落成 `codist/review@2` 记录 + 原始评审报告。**不改图纸一个字、不改实现、不注册、不 Git。**

## 为什么做

这些图注册时没有正式评审（`reviews/REVIEW-DEBT.json` 登记为 `unreviewed`/`placeholder`）。它们是已收口的只读历史制品，图纸内容不许改（改了就换 rev，等于重开图纸，A5 D4 明确不做）。所以这一轮的目标是**把缺的评审补上，并把评审发现如实登记**，不是修图。

## 本轮清单（B 组，都是 M4–M6 的近期图，含两张当前 head）

| 图纸 | 当前 rev | 正文 |
|---|---|---|
| DRW-0013 | 1 | `drawings/DRW-0013.md` |
| DRW-0014 | 1 | `drawings/DRW-0014.md` |
| DRW-0015 | 2 | `drawings/DRW-0015.md` |
| DRW-0016 | 4 | `drawings/DRW-0016.md` |
| DRW-0018 | 3 | `drawings/DRW-0018.md` |
| DRW-0019 | 4 | `drawings/DRW-0019.md` |

## 每张图的步骤（逐张做，别合并成一次）

1. 读 `drawings/<ID>.md`：机器块（`codist-drawing`）+ 正文。记录 `revision`、`traces`（REQ/AC）、任务数与 `architecture.modules[]`。
2. 写评审题目 `dispatch/DEBT-REVIEW-B/prompts/<ID>.r1.md`，内容要求评审者（只读）回答五问：
   - 机器块与正文是否一致（任务、判据、产出物、依赖有没有对不上的地方）；
   - 每条任务的判据是否**可执行**（命令能跑、断言能红能绿、没有"人工看一眼"冒充机器判据）；
   - 追溯是否成立（`traces.req_refs/ac_refs` 覆盖该图声明范围的每条 REQ/AC，且没有把不属于本图的需求挂上来）；
   - 与当前 `arch/ARCH-0001.md` 的模块/层声明是否一致（引用的模块都已登记）；
   - 该图正文里是否有与本轮 PRD rev32 / ARCH rev18 已改变的口径**直接冲突**的表述（历史口径不算冲突，只有「按当前契约会被判错」才算）；DRW-0016/0019 还要检查它们声明的评审与收口链路是否与 PRD rev32 的 REQ-142/143 一致。
   题目里点名：P0 = 图不可实现/判据不可执行且无替代；P1 = 追溯缺失或判据会假绿/假红；P2 = 文档口径漂移、表述不清但可执行；P3 = 措辞。要求逐条给 `file:line` 与理由，并给出 `p0/p1/p2/p3` 计数与结论（`pass` / `pass-with-notes` / `fail`）。
3. 跑（**必须真跑**，输出落盘）：

```bat
Get-Content dispatch/DEBT-REVIEW-B/prompts/<ID>.r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DEBT-REVIEW-B/reviews/<ID>.rev<N>.r1.md -
```

4. 把评审结论落成 `reviews/<ID>.rev<N>.review.json`（`codist/review@2`，schema 以 `reviews/PRD-0001.rev32.review.json` 为准）：
   - `input.artifact`：`{kind:"drawing", id:"<ID>", rev:<N>, label:<图标题>, path:"drawings/<ID>.md", sha256:<该文件**当前字节**的 sha256>, bytes_len}`。
   - `input.pins`：`{"prd":{"id":"PRD-0001","rev":32,"hash":"ce1a577a…"},"arch":{"id":"ARCH-0001","rev":18}}`——ARCH rev18 若还没注册（`arch/ARCH-0001.md` 的 `revision` 一旦是 18 就用 18，否则用当时的实际 rev，并在记录 `brief` 里写明「评审时 ARCH 尚为 rev17」）。
   - `input.materials`：题目里引用的文件 → sha256（含图纸本身与 `arch/ARCH-0001.md`）。
   - `coverage`：`anchors` 用 `reqdiscuss/codist/…#NN` 里与该图相关的（没有就空数组），`req_refs`/`ac_refs` 从该图 `traces` 真实抄，`tasks` 用该图任务 id。
   - `mode`/`stage`**不要猜**：`py -c "from codist import review_model; print(review_model.axes('.', 'drawing', 'drawings/<ID>.md'))"`（`PYTHONPATH=src`）打印实际值再填。
   - `exits`：把上面 codex 命令的退出码写进去；`findings`：逐条 `{id,severity,summary,path}` 或 `{}`；`conclusion` 必须与评审报告逐字一致（**不许**把 fail 写成 pass-with-notes）。
   - `reviewer`：`{by:"codex-gpt-6-astra", role:"独立评审", independence_declared:true}`；`at` 用真实时间带 `+08:00`。
   - `brief` ≤600 字：写清结论、计数、以及「该图只读，findings 登记不修」。
5. 落盘后自检：用 `review_checks.gates` 跑一遍该记录，确认 `registration` 判定的实际值，或如实是 `fail`（fail 也要落，不许为了好看改写结论）。报文字节 sha256 必须与记录里的 `sha256` 一致。
6. **同名占位的退役**：若 `reviews/<ID>.rev<N>.placeholder.json` 与本次评审的 rev 相同（`DRW-0014` rev1、`DRW-0015` rev2、`DRW-0018` rev3、`DRW-0019` rev4），评审记录落盘后**删掉该占位**——占位是「未评审」的债据，真实评审已到就该退役；git 历史留痕。**不同 rev 的占位一律不许动**（例如 `DRW-0016.rev1.placeholder.json` 与本次评审的 rev4 不同，保留）。删了哪几个写进 `report.md`。

## findings 汇总（必交，供督导并入 `reviews/P2-DEBT.json`）

写 `dispatch/DEBT-REVIEW-B/findings.json`：

```json
{"schema":"codist/debt-sweep@1","group":"B","items":[
  {"drawing":"DRW-0016","rev":4,"review":"reviews/DRW-0016.rev4.review.json",
   "counts":{"p0":0,"p1":0,"p2":2,"p3":1},"conclusion":"pass-with-notes",
   "findings":[{"severity":"p2","summary":"…","path":"drawings/DRW-0016.md:123","owner":"supervisor","due":"2026-12-31"}]}
]}
```

P0/P1 一律带 `owner:"supervisor"`、`due:"2026-12-31"`，并在 `report.md` 单独列一节；**不许**自己降级或删条目。

## 硬规矩

1. 只写 `dispatch/DEBT-REVIEW-B/**` 与 `reviews/DRW-000X.revN.review.json`（点名的 6 个）。不碰 `drawings/`、`prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`reviews/P2-DEBT.json`、`reviews/REVIEW-DEBT.json`，不 Git。
2. 不伪造证据：评审必须是 `codex exec` 真跑出来的；计数与结论必须与落盘报告逐字对得上；不把没跑的说成跑了。
3. 报告只在 6 张图的评审产物（`reviews/*.r1.md` + 6 个 `review.json` + `findings.json`）全部落盘后写（`report.md` 首行 `STATUS: done`）。中途卡住写 `blocked.md`（`STATUS: blocked`）。
4. 图纸只读：发现问题的唯一处理是**登记**，不许改图纸正文、不许改 `drawings/` 下任何文件。
5. `codex exec` 只读（`-s read-only`），不许让它跑测试套件。

## 回执

`report.md` 写：每张图的 codex 调用、退出码、`p0/p1/p2/p3`、结论、`reviews/*.json` 路径与其 `sha256` 是否与文件字节一致、`findings.json` 汇总条数、P0/P1 明细（逐条 `drawings/…:line`）、明确没碰的目录与「没 Git」。
