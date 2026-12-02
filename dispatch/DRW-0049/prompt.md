# 派工：出第二张图 DRW-0049（M10A：棘轮额度与 `arch.line_limit` 配置面）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0049 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**本任务只出图，不写生产代码**：不实现 `arch_headroom`，不写测试，不改 `src/`。

## 边界（违反即整轮作废）

1. 只许新建/修改这些路径：
   - `dispatch/DRW-0049/**`（含本提示书的同目录产物）
   - `run/m11/**`（你写的生成脚本）
   - `drawings/DRW-0049.rev1.json`（候选 JSON，供督导登记用）
2. 禁止修改：`src/**`、`tests/**`、`ledger/**`、`arch/**`、`drawings/` 下任何**已存在**的文件、`docs/**`、`prd/**`、`.codist/**`。
3. 禁止写账本：只准跑 `codist.drawing check --stage list`；**不许**跑 `--stage full`、`codist.closure`、`dispatch/M9/drawing_register.py`（登记是督导的活）。
4. 禁止任何 Git 写操作。
5. 不许把机器路径、盘符、凭据写进产物。

## 背景（先读，别猜）

1. `prd/PRD-0001.rev51.json` → `machine.requirements` 里的 `REQ-184`、`machine.acceptance` 里的 `AC-210`。**这两个是本图唯一范围**。
2. `drawings/DRW-0048.md`（rev12，2095 行）——这是**格式样板**：`# 标题` → `>` 引言 → 散文小节 → 一个 ```codist-drawing 围栏 JSON（schema `codist/drawing@7`）→ 尾部散文。照它的结构写，别自创字段。
3. `run/m10/build_drw0048.py`（23 KB）——**生成器样板**：它把 Python 字典渲染成 md + json。你写 `run/m11/build_drw0049.py`，用同一套路，改一点跑一次，别手写 1500 行 JSON。
4. `src/codist/drawing.py` —— 校验器就是它。**所有硬门以它的实现为准**，不要凭 DRW-0048 的表象猜规则。
5. `src/codist/arch_ratchet.py`（345 行）、`src/codist/agents_config.py`（**正好 400 行**）、`src/codist/grant.py`（授权生命周期，`scope.kind` 含 `ratchet_headroom@1`）、`src/codist/arch_review.py`（固定 400 口径）。
6. `arch/ARCH-0001.md` rev53（当前 HEAD）——查你要引用的模块 id、层、`planned`/`existing` 状态、以及 `arch/ratchet.json` 现状。

## 图的范围

- **REQ-184**：历史棘轮基线继续按固定 400 行校验，运行时配置不追溯；`.codist/agents.json` 的 `arch.line_limit` 运行时加载并输出；常设 `ratchet_headroom@1` 允许督导按单文件硬限分配至 +50%（默认 400 的 +50% = 200 行，按生效 `arch.line_limit` 算，不按文件当前行数）；超 50% 需单次授权，封顶 100%；`REQ-27` 存量不得再增，只有有效分配内可增；新模块只能挂既有层并记 `arch.module.provisional`；每次用额记拆分债；收口冻结新基线。
- **AC-210**：逐字读 PRD，七个 case 的命令名是：

```
c1 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_allocated_inside_headroom
c2 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_over_half_requires_single_grant
c3 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_hundred_percent_is_hard_cap
c4 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_expired_allocation_turns_red
c5 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_headroom_is_authoritative
c6 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_line_limit_config_takes_effect
c7 {python} -m unittest tests.test_m10_ratchet.Ratchet.test_invalid_line_limit_rejected
```

七个名字必须**逐字**出现在某个 step 的 `expect` 里，一个都不能漏、不能改名、不能多造。

## 已经由督导定死的设计（不要改，改了退图）

1. **引擎另起新模块** `src/codist/arch_headroom.py`（≤400 行，layer **`service`**、component `spec-arch` —— 已核对 ARCH rev53：`arch_ratchet` 是 `service`、`arch_review` 是 `domain`，把它放 `domain` 就够不着 `arch_ratchet.allocation_valid`，反而会逼你复制一份判据，那是 R4 违规）。理由：`arch_ratchet.py` 只剩 55 行余量，`agents_config.py` 已满 400；把额度算术塞进任何一个都是在用本图要交付的机制给自己开后门。督导会在登记前把 `arch_headroom` 以 `planned` 写进 ARCH（rev54），你在图里按 `planned → existing` 的交付路径写（照 DRW-0048 里 `grant` 的写法）。
2. `arch_headroom` 只做**算术与判定**：`resolve_limit(config_section)`、`ceiling(limit, spent=...)`（= limit × 1.5 默认；超 50% 需单次授权；>100% 一律拒）、`grandfathered(baseline, limit)`（已登记历史超限基线不纳入下界）、`allocation_valid(...)` 的**消费方**（复用 `arch_ratchet.allocation_valid`，不要重写一份判据）。**不读文件、不读账本、不写事件**，输入全部由调用方注入。
3. `.codist/agents.json` 的 `arch` 段由 `agents_config.parse` 单点解析（它是唯一解析权威）：你只画"加 `arch` 段到允许集 + 把段落深校验委派给 `arch_headroom.validate_arch_section`"这条接线，并**明确写出 `agents_config.py` 会从 400 行长到 ~405 行**，需要一笔 `ratchet_headroom@1` 分配（由督导在本图内批，图里只写事实，不写授权号）。
4. 账本事件：额度分配用现成的 `grant.recorded`（`scope.kind = ratchet_headroom@1`），**不要新造事件类型**。若你判断必须新造，先停手在 `report.md` 里写清"为什么现成事件不够"，不要自己造。
5. 打印面：`c6` 要"运行时变更后打印新 `arch.line_limit`"——落在既有 `codist.arch` 命令的输出里（照 `src/codist/arch.py` 现状接），不新开命令。

## 三个任务（用这三个 id 与切分，别合并、别加第四个）

- **T01 引擎**：新建 `src/codist/arch_headroom.py` + 落地产物 D-01。authority：`arch_headroom#<你的子能力名>`。
- **T02 配置面**：改 `src/codist/agents_config.py`（+~5 行，唯一解析权威）+ `src/codist/arch.py` 打印面 + 启动拒并给 `fix`。authority：`agents_config#arch-section`、`arch#line-limit-surface`。T02 必须 `resolution_by` 引 T01（跨任务权威）。
- **T03 用例**：新建 `tests/test_m10_ratchet.py`，七个方法，名字逐字照上面。authority：`tests#m10-ratchet`（测试模块不是 src 模块，但 authority 必须唯一且被 wiring 消费）。

每个任务的 `intent` 只能是 `red` 或 `green`（不许空、不许 "mixed"）。

## 硬门清单（这些不满足，交回来我也会退）

1. 每个 `authority_of` 非空、**跨任务唯一**、并且都能被某条 wiring 的 `to` 消费；`to` 只能是 `entrypoint:EP-xx` 或本图声明过的 authority。
2. 每条 AC case 都要出现在某步 `expect` 中（7/7）。
3. 测试方法名必须**能被 AST 找到**，或写进该任务 `declarations.created`。
4. 每个被写/改的 `src/codist/<module>.py` ≤ 400 行；新模块也在内。测试文件与文档不受 400 行约束（R1 域只覆盖生产模块），但别把测试写成 3000 行。
5. `created` / `modified`（带 `reason`）/ `writes` 三类都要与实际写权一致，`modified` 只列本图真的会改的路径。
6. `traces.ac_refs` 必须覆盖 `AC-210`；`scope.req_refs` 必须覆盖 `REQ-184`（收口 L0 就靠这两处）。
7. `wiring` 里不许出现"隐含"边：每条边都要有 `from`/`to`，跨任务权威消费必须 `resolution_by`（有序数组，按执行顺序）。
8. `prd` 钉 `rev 51` 与其 canonical hash；`architecture` 钉 `ARCH-0001`（登记时我会再改到 rev54，你**先按 rev53 的真实 hash 写**并在交付说明里注明"登记前由督导重钉")。
9. schema 必须 `codist/drawing@7`，`revision` 为 `1`。

## 证据命令（把输出贴进 report.md）

```
py -X utf8 -m codist.drawing check --stage list draft/...DRAW-0049.md   # 你生成的候选正本
py -X utf8 -m codist.drawing check --stage list --json <同上>            # findings 为 []
py -X utf8 -c "..."                                                      # 自查 7/7 case 名都在
```

（`PYTHONPATH=F:\codist\src`，`PYTHONIOENCODING=utf-8`；`py -X utf8`，**不要**用裸 `python`。）

## 自评审

落盘候选后，自己发起只读评审：

```
py -X utf8 scripts/review.py --prompt-file <你的评审提示> --out dispatch/DRW-0049/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo F:\codist
```

评审提示里让它只读 `dispatch/DRW-0049/`、`drawings/DRW-0048.md`、`src/codist/drawing.py`、PRD rev51 的 REQ-184/AC-210，判：范围是否只覆盖这两个 id、三任务切分是否成立、七个 case 是否全覆盖、写集是否够用、有没有把额度机制用来自证。P0/P1 修完再复审；**评审记录落盘前不许写 `report.md`**。

## 回执

`dispatch/DRW-0049/report.md`：

1. 一句话结论（候选可登记 / 有几条未解）
2. 改了哪些文件（路径 + 行数变化）
3. 证据命令与退出码（原样贴）
4. 自评审结论（轮次、P0/P1 数、如何修的）
5. 交给督导的动作清单（要重钉的 hash、要批的分配）

不要写"目标"句式，不要开宿主 Goal，写完回执即回 idle。
