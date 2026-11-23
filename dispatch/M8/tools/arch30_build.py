"""ARCH rev30 第四版（按 r3 评审判定修正）：额度按量化净增定、收口回收整份基线、title 跟版。"""

import hashlib
import json
import re
from pathlib import Path

BASELINE = Path("arch/ratchet.json")
SNAPSHOT = Path("arch/ratchet-baselines/ARCH-0001.rev30.json")
DOC = Path("arch/ARCH-0001.md")
MARKER = re.compile(r"<!-- codist-ratchet-baseline@1 path=\S+ sha256=[0-9a-f]{64} -->")
BLOCK = re.compile(r"```codist-arch\r?\n(.*?)\r?\n```", re.S)
CAPABILITY = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#ratchet-rebaseline-rev30b"
AT = "2026-11-24T03:10+08:00"
DUE = "M8@2026-12-31"
TITLE = "M8 施工链：评审三透镜与报告真值、派工前置、作战卡与 Worker 运行时（rev30）"

#: 路径 → (现状基线行数, 批准上限)。上限 = 工作树实测 + **已逐项量化的净增**，不留未解释余量。
PLAN = {
    "src/codist/drawing.py": (1473, 1533),
    "src/codist/review.py": (2052, 2102),
    "src/codist/review_model.py": (617, 647),
    "src/codist/review_schema.py": (976, 1016),
    "src/codist/review_channel.py": (1373, 1415),
}

BASIS = """| 文件 | 工作树实测 | 现状基线 | 批准上限 | 净增 | 逐项依据（合计 = 净增） |
|---|---|---|---|---|---|
| `drawing.py` | 1473 | 1473 | 1533 | +60 | amend 时钟透传 8 + list 分支包装 3 + 受理丢失报告 20 + 新码登记与消息 10 + 对应测试外的实现分支 19 |
| `review.py` | 2052 | 2052 | 2102 | +50 | `check` 两处哈希重算 12 + 作答重读比对 8 + `check <path> --blast` 位置参数与类型推断 18 + 报告路径绑定 12 |
| `review_model.py` | 616 | 617 | 647 | +30 | code 轴 delta 形状校验 14 + 轮次注入与跨派发校验 10 + 返回值字段 6 |
| `review_schema.py` | 976 | 976 | 1016 | +40 | code finding 码闭集校验 22 + 历史兼容分支 12 + 错误码 fix 文案 6 |
| `review_channel.py` | 1371 | 1373 | 1415 | +42 | 一次 `execute` 调用 14 + 只读证明（argv/声明两级）12 + 作答文件读取 10 + 拒绝分支 6 |
"""

FLIP_MODULES = (
    "agents_config", "channel_adapter", "code_bundle", "config", "deferred_resume",
    "ledger_view", "review_lenses", "worker", "worker_notifier", "worker_status",
)

SECTION = """## rev30 变更说明（M8b 施工期：10 模块转正 + 棘轮例外带 due；钉 PRD rev37）

> 触发：M8b 剩余施工与工具修补（REPAIR-01）都要改 `review.py`/`review_schema.py`/`drawing.py` 等
> 已冻结基线的文件，而 rev29 的基线把它们卡在**当前行数**，改一行即 `E_ARCH_RATCHET_GROWTH`；
> 同时 rev29 预登记的 13 个 planned 模块已有 10 个落盘，而 `arch register` 要求磁盘上存在的模块
> 不得仍标 planned（`E_ARCH_MODULE_UNMAPPED`），本版一并转正。
>
> **变更范围（两项）**
> ① 机器块只动 `revision`（29→30）、`title`（跟版）、`confirmation` 与 10 个模块的 `status`
>    （planned→existing：`agents_config`、`channel_adapter`、`code_bundle`、`config`、`deferred_resume`、
>    `ledger_view`、`review_lenses`、`worker`、`worker_notifier`、`worker_status`）；
>    `components`/`layers`/`wiring`/`target_state`/`adrs` 一字不改。剩余 3 个 planned（`arch_rubric`、
>    `review_report`、`teaching_cards`）随各自交付另行转正。
> ② 棘轮：新冻结快照 `arch/ratchet-baselines/ARCH-0001.rev30.json`（工作基线与它字节相同）。
>    **只给 5 个本就超过 400 行的文件登记例外**，每行带 `owner=supervisor` 与 `due=M8@2026-12-31`；
>    基线行数保持现状不虚增，**上限 = 实测 + 逐项量化的净增，不留未解释余量**。
>    **四个 ≤400 行文件（`channel_adapter`/`drawing_relations`/`impact_points`/`worker`）不登记**：
>    400 行硬限保持，第 401 行照旧报 `E_ARCH_RATCHET_NEW`。
>
> **批准依据（工作树实测，净增逐项相加）**
>
{BA}
> **对在建图纸的影响（按实际判定）**：模块 `status` 属于消费切片，10 个模块转正会改变切片；
> 但 `drawing_arch_pin._registered_before_latest_arch` 只对**注册早于本版**的图成立，
> 所以 `DRW-0023`（已 `drawing.closed`）与 `DRW-0024` rev1（#381）**都不会因本版报 `E_ARCH_STALE`**。
> 该豁免**只对"本版注册前的那一次注册"成立**：这两张图**下一次升版**时 pin 与切片判定即恢复生效，
> 新版本若仍钉 rev29 就会被判 stale（机器判据，不是建议）。
>
> **DRW-0024 的两次升版（拆开，且需要先补影响面记录）**：`--reason align` 的差集门比较普通任务
> （除 traces）的内容，所以**不能**把 T02 的 `consumes` 修订塞进 align 版。顺序是：
> **先补 `PRD37×ARCH30` 的 impact@2 记录**（ARCH30 注册不会自动生成它；缺它时 rev3 的普通 repair 会报
> `E_IMPACT_HOLD` + `E_ALIGNMENT_REQUIRED`）；
> **rev2 = align**（新增重钉任务，只把 pin 从 rev29 换到 rev30，普通任务一字不动）；
> **rev3 = repair**（`M8B-DRW0024-REV2` 的债务：`T02/D-01`、`D-02` 的假消费边、T01 的三个测试文件
> `modified` 登记、`codist/discipline@1` 合同）。两次升版各自 rebase 一次受理事实。
>
> **收口条件（写死，且回收整份基线）**：M8 收口前必须
> ① 清掉这 5 条临时 exception；② **把整份基线按实测重新冻结**——不只是这 5 条：rev28/rev29 遗留的
> 无 `due` 余量（例如 `arch_impact.py` 基线 1768 / 实测 1565、`next.py` 基线 658 / 实测 514）也要一并降到实测，
> 否则"清完新例外"只是兑现了一半承诺、旧余量仍可无警告使用。
> 收口代码对**没有 `due` 的行**会跳过到期检查，所以本版的 `due` 是让新例外真的挡住收口的手段，
> 而旧余量只能靠 rev31 的整份重冻来回收。
>
> **与 rev29 承诺的偏差**：rev29 写"另升一版（rev30）转正并在同版收紧"。本版**兑现转正**、**不收紧**：
> 施工期先收紧等于让手边的修复无处落地。收紧（整份基线按实测重冻）顺延到 **rev31（M8 收口批）**。

"""

REASON = (
    "M8 夜间值守（操作员授权全链代签）：rev29 的 13 个 planned 模块已有 10 个落盘（register 要求转正），"
    "且其基线把 review.py/review_schema.py/drawing.py 等卡在当前行数。本版：① 10 模块转正；"
    "② 只给 5 个超过 400 行的文件登记带 owner 与 due(M8@2026-12-31) 的临时 exception，"
    "上限 = 实测 + 逐项量化净增、基线行数不虚增；≤400 行文件不登记、保持 400 硬限；"
    "M8 收口前必须清掉这些 exception，并由 rev31 把整份基线按实测重冻（含回收 rev28/29 遗留余量）。"
)


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n"


def flip_modules(block: dict) -> list[str]:
    flipped = []
    for module in block.get("modules") or ():
        if module.get("id") in FLIP_MODULES and module.get("status") == "planned":
            module["status"] = "existing"
            flipped.append(module["id"])
    return flipped


def bump_block(text: str) -> tuple[str, list[str]]:
    match = BLOCK.search(text)
    if match is None:
        raise SystemExit("找不到 codist-arch 机器块")
    block = json.loads(match.group(1))
    if block.get("revision") != 29:
        raise SystemExit(f"机器块 revision 是 {block.get('revision')}，本脚本只处理 rev29→rev30")
    flipped = flip_modules(block)
    block["revision"] = 30
    block["title"] = TITLE
    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAPABILITY,
                             "reason": REASON}
    rendered = "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```"
    return text[:match.start()] + rendered + text[match.end():], flipped


def main() -> int:
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    for path, (lines, ceiling) in PLAN.items():
        row = data.setdefault(path, {"owner": "supervisor", "lines": lines})
        row["lines"], row["owner"], row["due"] = lines, "supervisor", DUE
        row["approval"] = {"by": "supervisor", "at": AT,
                           "capability_ref": CAPABILITY, "lines": ceiling}
    for stale in ("src/codist/channel_adapter.py", "src/codist/drawing_relations.py",
                  "src/codist/impact_points.py", "src/codist/worker.py"):
        data.pop(stale, None)
    raw = canonical(data)
    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.write_bytes(raw)
    BASELINE.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()

    text = DOC.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if "## rev30 变更说明" in text:
        raise SystemExit("rev30 变更说明已存在，先人工确认")
    text, flipped = bump_block(text)
    marker = f"<!-- codist-ratchet-baseline@1 path={SNAPSHOT.as_posix()} sha256={digest} -->"
    replaced, count = MARKER.subn(marker, text)
    if count != 1:
        raise SystemExit(f"基线标记行命中 {count} 次（应 1 次），不盲改")
    head, sep, rest = replaced.partition("\n## rev29 变更说明")
    if not sep:
        raise SystemExit("找不到 rev29 变更说明这个锚，拒绝盲插")
    body = SECTION.replace("{BA}", BASIS)
    document = (head.rstrip("\n") + "\n\n" + body + "## rev29 变更说明" + rest)
    DOC.write_bytes(document.replace("\n", "\r\n").encode("utf-8"))
    print(json.dumps({"snapshot": SNAPSHOT.as_posix(), "sha256": digest, "flipped": flipped,
                      "rows": len(data), "doc_bytes": len(document.encode("utf-8"))},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
