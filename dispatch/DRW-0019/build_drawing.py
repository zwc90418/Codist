"""生成 drawings/DRW-0019.md 的正文 + 机器块，并写占位。

只读 src/ 的纯函数（drawing_hash / make_placeholder），不碰 prd/arch/src/tests/ledger。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder, write_placeholder  # noqa: E402

AT = "2026-11-12T23:30:00+08:00"

BODY = """# DRW-0019 M6：12 条横切 AC（P0–P3 债务 / 通道 / 规则 / 进度报告）

> 本文件是 `DRW-0019` 的 **rev3**，机器块 `revision: 3`、`schema: codist/drawing@7`。
> **rev1** 由 `py -m codist.drawing check drawings/DRW-0019.md --stage full` 注册
> （`drawing.validated` seq 237）；只读自评审 r1 给出 5 条 P2 / 2 条 P3，**rev2** 用
> `amend --reason repair --of 1`（seq 238）修了 AC-42 过期反例、五片 skill 交付、人工记录
> 声明与 EP 引用；r2 又指出两条声明形状（`created` 命中 `forbidden`、`modified` 缺
> OWNERS/行区间）和收口接缝，**rev3** 用 `amend --reason repair --of 2` 修完再复审。
> 三版都不改 scope / milestone / 任务 id / AC；rev1、rev2 的事件与产物仍可读，不被覆盖。
> 钉 **PRD-0001 rev31**（`f90f4a5e…`）与 **ARCH-0001 rev17**（`aa524085…`），两个值都取自
> `prd/REGISTRY.json`、`arch/ARCH-0001.md` 与账本事件，不凭记忆。
>
> 本图只承接 MILESTONES rev22 里 M6 剩下的 **12 条横切 AC**：AC-22 / AC-26 / AC-27 /
> AC-28 / AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48 / AC-73，归属
> REQ-15 / 18 / 19 / 29 / 30 / 31 / 33 / 57。DRW-0016 已认领的 23 条 AC（含 AC-141）
> 一条都不在本图出现；M6 的 35 条 AC 由这两张图恰好覆盖完。
>
> **本图是施工图，不是补收据图**：12 条 AC 目前一条都没实现（`codist.review` 之外的
> `codist.findings`、`codist.rules`、`codist.review_channel`、`tests/test_review_channel.py`、
> `tests/test_review_closure.py` 都不存在），所以每个任务都有 red 步骤；出图只做静态检查，
> 不执行任何证据命令。

## 1. 范围：8 条 REQ / 12 条 AC

`req_refs` = REQ-15、REQ-18、REQ-19、REQ-29、REQ-30、REQ-31、REQ-33、REQ-57，共 8 条；
`ac_refs` = AC-22、AC-26、AC-27、AC-28、AC-40、AC-41、AC-42、AC-43、AC-46、AC-47、
AC-48、AC-73，共 12 条。

| AC | REQ | 原文判据（摘要，不替代 PRD） |
|---|---|---|
| AC-22 | REQ-15 | 评审提示词原文含 P0–P3 口径与跨门槛原则 |
| AC-26 | REQ-18 | p2 债务清单能查、能核销，且没有自动降级成 p3 的路径 |
| AC-27 | REQ-19 | 通道探针：0/6 组被拒、探针失败不发起、全失败不放行、报告记实际组 |
| AC-28 | REQ-19 | 退避 15 分钟/1 小时/3 小时、未到点拒绝、代码评审复用配置、探针先行 |
| AC-40 | REQ-29 | 首次接入规则块写进用户项目规则文件并请用户确认 |
| AC-41 | REQ-29 | 规则块版本与工具不一致时报过期，不静默使用 |
| AC-42 | REQ-33 | 进度报告与派生结果逐字节一致 |
| AC-43 | REQ-33 | 进度报告是纯表格、不含代码块 |
| AC-46 | REQ-29 | 规则块写到实际在用的文件，重复注入不留第二份 |
| AC-47 | REQ-30 | 五片 skill 与一片路由齐全，每片可整篇读完，一次只加载一片 |
| AC-48 | REQ-31 | skill 引用的每条命令都被工具支持，漂移即 SKILL_DRIFT 并阻塞 |
| AC-73 | REQ-57 | p1/p2 未关闭时收口被拒；p3 未转 owner/到期欠账也被拒 |

## 2. pin：当前注册事实

| 上游 | 版本 | hash |
|---|---|---|
| PRD-0001 | rev31 | `f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d` |
| ARCH-0001 | rev17 | `aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c` |

`docs/plan.milestones.json` 的 M6 scope 是「四类制品评审：工具、契约、门禁与通道」；
本图的 12 条 AC 正是这 30 条 REQ / 35 条 AC 里未被 DRW-0016 认领的剩余部分。

## 3. 任务切分（3 个任务）

| 任务 | 认领 | 交付 |
|---|---|---|
| T01 | REQ-15 / REQ-18 / REQ-57；AC-22、AC-26、AC-73 | P0–P3 提示词与策略常量、p2 债务清单、收口门 |
| T02 | REQ-19；AC-27、AC-28 | reviewer 通道 1–5 组串行探针、退避、代码评审复用 |
| T03 | REQ-29 / 30 / 31 / 33；AC-40、AC-41、AC-42、AC-43、AC-46、AC-47、AC-48 | 规则块注入与过期判定、五片 skill 与路由、skill 漂移自检、进度报告派生 |

依赖：T01 是唯一无依赖任务（`entry=T01`）；T02、T03 都挂 T01。每条 AC 只由一个任务
**整条**认领，不跨任务点名；AC-27/AC-28 的每个 case 只在 T02 的步骤里证明。

## 4. `@7` 判据在本图的落法

- **每步三件套**：27 个步骤都写 `do` / `intent` / `expect` 与 `run{id,cmd,expect_exit}`；
  每对 red→green 指同一条真实调用边（`EP-xx`），red 的 `expect` 同时点名 `AssertionError`
  与 `test_*` 方法，`expect_exit=1`；green 一律 `expect_exit=0`。
- **case 点名**：AC-27 的 c1…c4 与 AC-28 的 c1…c4 全部在 T02 某步 `expect` 里以
  `AC-27/c1`…`AC-28/c4` 点名；两条 AC 都是 `cases` 型。T02 只有 C-01（AC-27/c1）与
  C-03（AC-28/c1）两条 red 原样执行 PRD 的 case 命令；其余六条由类级 green 覆盖同一条
  命令，收口再按 case 逐条执行并留证。
- **命令型 AC 的执行面**：AC-26、AC-41、AC-42、AC-48、AC-73 的 `verify.cmd` 各自原样
  出现在认领任务的某一步 `run.cmd`（T01 的 C-05/C-07，T03 的 C-05/C-08/C-13）。
- **wiring 负例绑码**：16 条接线都带 `e2e`、`negative` 与 `negative_case`；`error_code`
  全部取自 `DRAWING_CODES` 闭集：`E_FIELD_OUT_OF_RANGE`、`E_REVIEW_DEBT_SHAPE`、
  `E_CONFIRMATION_STALE`、`E_TYPE_MISMATCH`、`E_CHECKLIST_MISSING`、`E_DOC_BOM`、
  `E_REQ_REF_UNKNOWN`、`E_FIELD_MISSING`；没有新造码。`to` 不同的边不复用同一条负例命令；同一 `to` 的两条
  边（CLI 面 + 测试面）共用同一条负例，是刻意设计。
- **交付物归宿**：每件交付物按 `infrastructure{owner,reason}` 登记；`review_debt`、
  `review_channel`、`doctor`、`plan` 是 ARCH rev17 已声明的模块，本图不新增未登记模块。
- **created 覆盖**：本图新建的 `src/` 与 `tests/` 路径逐条进 `declarations.created`，
  因此尚未存在的测试目标按“声明足够”过 AC 可解析门，而不是靠目录存在性放行。
- **触发器闭集**：`touches` 只用 errors/persistence/time/config/state/output/typing/
  contract/retire/concurrency 里的词。

## 5. 已知边界

- **模块属主移交**：`review_debt` 原属 DRW-0014、`review_channel` 原属 DRW-0016、
  `doctor` 原属 DRW-0002。本图按 DEC-01 的 `handover[]` 接收这三个模块（`to_drawing`
  都是 DRW-0019，`to_task` 分别为 T01/T02/T03），`capability_ref` 指向 operator 派发
  本图的 `dispatch/DRW-0019/prompt.md#产出要求（operator 派发本图）`；`plan` 没有重复属主。
  接管只改本图认领的符号，不改原图已受理任务的 id/traces/断言/证据。
- **manual AC 的人工半**：AC-40、AC-43、AC-46、AC-47 的 PRD `verify.kind=manual`。
  本图交付机器可判的半边（规则文件检测/行数/纯表格），人工记录落 D-10
  `dispatch/M6/manual.jsonl`；该文件是**证据**，由督导在 M6 收口前写 `by`/`at`/`evidence`，
  不进 `created`（`forbidden: dispatch/**` 划分的是实现写权）。没有人工记录即未验证，
  本图任何步骤都不声称这四条已通过。
- **`review_channel` 与 DRW-0016 T12 同文件**：DRW-0016 认领 `review_channel#argue_event`，
  本图只加 `probe` / `backoff` / `reuse` 三个符号。施工轮谁先建谁写文件，后建者只改
  自己符号所在区段，不改 `argue_event`；两图都不把同文件当成自己的独占写权。
- **`codist.findings` / `codist.rules` 是薄 CLI**：ARCH rev17 只声明 `review_debt` 与
  `doctor`，没有 `findings` / `rules` 模块，所以命令面各是一个薄壳，判定归属仍在已声明模块。
  这样既不新增未登记的 ARCH 模块，也不把 PRD 的 `-m codist.findings` / `-m codist.rules`
  改成别的命令。
- **`plan --check` 的运行码**：`src/codist/plan.py` 现在对过期报告打印 `E_PROGRESS_STALE`
  （不在 `DRAWING_CODES` 闭集）。本图按已登记码把负例绑到 `E_DOC_BOM`（同属报告输入
  的编码拒绝），并把“`E_PROGRESS_STALE` 未登记”记在 `dispatch/DRW-0019/report.md` 的
  未证明事项；不为过门禁新增码，也不把过期判定改弱。
- **影响面预期**：本图 `architecture.modules` 含 `review_channel`，而 PRD rev31 / ARCH
  rev17 的 minor 影响面覆盖 `review_channel`；operator 授权
  `arch/grants/GRANT-M5C-M6-2026-11-12.json` 的 `scope.drawings` 只有 `["DRW-0016"]`。
  因此 `--stage full` 预期被 `E_IMPACT_HOLD` 挡住；本图**不绕过、不改 grant、不改影响面
  记录**，只交 `dispatch/DRW-0019/grant-draft.json` 与一条 `propose(repair)`。
- **静态检查的边界**：`drawing check` 不执行任何 case；red 探针在施工前保持失败是预期。
  本图所有 green 步骤现在会因测试/模块不存在而失败，施工轮再逐组转绿，不许把未实现写成已通过。
- **本轮不写实现**：不碰 `prd/`、`arch/`、`src/`、`tests/`、`ledger/`（注册由工具写）、
  `drawings/DRW-0016.md`、其它已注册图纸与 Git。

## 6. 自评审 r1 的处置（rev2 改动）

rev2 只修自评审指出的缺口，不动 scope、milestone、任务 id 与依赖拓扑。

| r1 编号 | 处置 |
|---|---|
| P2 负例码语义 | 在 §4 写明每个码的领域合同：`E_REVIEW_DEBT_SHAPE` 用于未清零 p2 债（与 DRW-0016 W-32 同一口径）；`E_CONFIRMATION_STALE` 用于带版本+digest 的提示词/规则块“摘要与重算值不符”；`E_TRACE_UNKNOWN` 用于 skill 引用了解析不到的命令；`E_DOC_BOM` 用于报告编码。施工轮的负例测试必须断言具体码，不能只断言退出码 |
| P2 AC-42 缺过期拒绝 | 新增 EP-16 / W-16 与 C-14（red）/ C-15（green）：合法编码但内容过期的报告必须被 `plan --check` 拒绝；BOM 反例仍保留，两条反例不互相替代 |
| P2 人工记录创建范围 | `dispatch/M6/manual.jsonl` 进 T03 `declarations.created`；它与各任务 `receipt.md` 同属**证据**，不是 `forbidden` 所指的实现写权。状态字段统一写 `status=open`，语义即“未验证”，由督导在 M6 收口前填 `by`/`at`/`evidence` |
| P2 五片 skill 无交付物 | 新增 D-12 `skills/`：五片 skill（记需求 / 出 PRD / 出图 / 评审 / 督导）各 ≤200 行 + router ≤50 行；`created` 登记四片新建，`modified` 登记 `codist-flow`（路由）与 `codist-drawing`（出图）两片；`tests/fixtures/skills/` 只放反例，不能替代真实文件 |
| P2 收口接缝 | `review_debt#closure_gate` 是 p1/p2/p3 债务清零的**唯一**判定；DRW-0016 T12 的 `closure#run_cases` 在执行任何 case 前调用 `review_checks#gates`，后者委托本图的 gate。T01 的 D-06 用真实 `closure.run_cases` + 假下游执行器证明“先过 gate 再跑 case”；实际调用点属 DRW-0016 T12 |
| P3 “逐字来自 PRD” | 改为准确表述：AC-27/AC-28 的 case 命令用于**反例 red** 逐字执行；green 用类级目标覆盖同一条命令，收口按 case 逐条执行。不再声称八条命令都逐字出现在 green |
| P3 green 的 EP 引用 | C-04 的 EP 改为 EP-14（RuleCheck），C-10 的 EP 改为 EP-15（ReportShape）；与 W-14/W-15 的接线一致 |

## 7. 自评审 r2 的处置（rev3 改动）

| r2 编号 | 处置 |
|---|---|
| P2 人工记录与 forbidden 冲突 | 从 T03 `created` 移除 `dispatch/M6/manual.jsonl`。人工记录与 `receipt.md` 同属**证据**，由督导写；`created` 只登记实现路径，`forbidden: dispatch/**` 仍表示实现禁区，两者不再互相顶替。D-10 保留为交付物并写明“督导填”，机器块不声明它被实现任务创建 |
| P2 skill 的 modified 不可执行 | 删除 `modified`。五片 skill 与路由改为：新建 router + requirements/prd/review/supervisor 五份（`created`），出图片复用既有 `skills/codist-drawing/SKILL.md`（76 行，≤200）；不再对既有文件声明 `modified`，避免缺 OWNERS/行区间 |
| P2 收口接缝 | 接缝的**唯一**调用链：`closure#run_cases`（DRW-0016 T12）→ `review_checks#gates`（DRW-0016 T12 的共享门）→ `review_debt#closure_gate`（本图 T01 的债务清零判定）；共享输入是同一份 p1/p2/p3 债务记录。`review_checks#gates` 是收口入口，`review_debt#closure_gate` 是它委托的清零判定，不是第二道平行门；本图 T01 的 D-06 提供“真实 `closure.run_cases` + 注入假下游执行器”的接缝测试合同：未清 p1/p2 时执行器 0 次，放行时 gate→runner 顺序且各 1 次。若 DRW-0016 T12 尚未施工，该条测试保持红，收口按跨图依赖顺序执行 |
| P2 负例码（残留） | `DRAWING_CODES` 没有 skill 漂移、规则块过期、报告过期的领域码；本轮写权不含 `src/codist/drawing_codes.py` 与 `docs/DRAWING-CODES.md`，不能造新码也不能登记。按合同绑最接近的已登记码（`E_TRACE_UNKNOWN` / `E_CONFIRMATION_STALE` / `E_DOC_BOM`），并要求负例测试断言具体码。码表缺口与 repair 建议（下一轮登记 `E_SKILL_DRIFT` / `E_RULE_STALE` / `E_PROGRESS_STALE`）写进 `report.md` 的未证明事项与 propose(repair)，不把判据改弱 |
| P3 “red 逐字”措辞 | 已改成准确表述：两条 red 原样执行 AC-27/c1、AC-28/c1；八条 case 由类级 green 覆盖，收口逐方法留证 |
"""


def main() -> int:
    block = json.loads((ROOT / "dispatch/DRW-0019/block.json").read_text(encoding="utf-8"))
    digest = drawing_hash(block)
    signed = dict(block)
    signed["confirmation"] = {
        "by": "supervisor",
        "at": AT,
        "capability_ref": "arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id",
        "drawing_hash": digest,
    }
    text = (
        BODY
        + "\n<!-- codist-drawing:begin -->\n```codist-drawing\n"
        + json.dumps(signed, ensure_ascii=False, indent=2, sort_keys=False)
        + "\n```\n"
    )
    target = ROOT / "drawings/DRW-0019.md"
    target.write_text(text, encoding="utf-8", newline="\n")

    placeholder = make_placeholder(
        "drawing",
        "DRW-0019",
        block["revision"],
        digest,
        reason=(
            "M6 第二张图：承接 12 条横切 AC（REQ-15/18/19/29/30/31/33/57），"
            "P0–P3 债务、通道探针、规则注入与进度报告；只做图纸侧，施工与收口留待派工。"
        ),
        target_milestone="M6",
        created_by="supervisor",
        at=AT,
    )
    path = write_placeholder(ROOT, placeholder)
    print(f"drawing_hash={digest}")
    print(f"placeholder={path.relative_to(ROOT)}")
    print(f"md={target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
