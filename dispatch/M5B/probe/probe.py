"""M5B / R0 存量违规面探针（只读）。

用途：拿 run3 的 8 条机器判据去量本仓已注册图纸，回答「新判据会不会把存量打红」。
不写 src/、不进测试套件、不碰账本、不派工；只读 drawings/ arch/ prd/，输出 report.md + facts.json。

覆盖范围（明确标注，不夸大）：
  能机判：03 步骤 do/intent/expect、05 交付物生产索引、07 引用后建文件、10 被引用测试/夹具生产者、
          12 触发器闭集、04 组件 req_refs（ARCH）、PRD 的 AC 形态分布
  只统计：11 wiring 边数与入口覆盖（完整可达性留给 R2 判据）
  不覆盖：08 技术选型子集、09 常量单一权威（要 R2 的判据落地后才能量）
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
CODE_ROOT = ROOT / "src" / "codist"

TRIGGERS = {
    "errors", "persistence", "time", "config", "state",
    "output", "typing", "contract", "retire",
}
PATH_RE = re.compile(r"(?:tests|src)/[A-Za-z0-9_./-]+")
TEST_MOD_RE = re.compile(r"\btests\.([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)")


def load_block(path: Path, marker: str) -> dict:
    text = path.read_text(encoding="utf-8")
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    return json.loads(text[start:end].strip())


def latest_registered() -> dict[str, int]:
    registry = json.loads((ROOT / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
    latest: dict[str, int] = {}
    for entry in registry.get("entries", []):
        did = entry.get("drawing_id")
        rev = entry.get("revision")
        if isinstance(did, str) and isinstance(rev, int):
            latest[did] = max(latest.get(did, 0), rev)
    return latest


def task_created(tasks: list[dict]) -> list[dict]:
    rows = []
    for index, task in enumerate(tasks):
        decl = task.get("declarations") if isinstance(task.get("declarations"), dict) else {}
        for item in decl.get("created") or []:
            path = item.get("path") if isinstance(item, dict) else item
            if isinstance(path, str) and path.strip():
                rows.append({"task": task.get("task_id"), "index": index, "path": path})
    return rows


def covered_by(path: str, created: list[dict]) -> list[dict]:
    hits = []
    for row in created:
        base = row["path"].rstrip("/")
        if path == row["path"] or path == base or path.startswith(base + "/") or base.startswith(path):
            hits.append(row)
    return hits


def refs_in(text: str) -> set[str]:
    found = set()
    for token in PATH_RE.findall(text or ""):
        token = token.rstrip(".,;:)]}'\"")
        if token.startswith("src/") or token.startswith("tests/"):
            found.add(token)
    return found


def inspect_drawing(did: str, block: dict) -> dict:
    tasks = block.get("tasks") if isinstance(block.get("tasks"), list) else []
    steps = 0
    full_steps = 0
    run_only = 0
    for task in tasks:
        for step in task.get("steps") or []:
            if not isinstance(step, dict):
                continue
            steps += 1
            if all(isinstance(step.get(key), str) and step.get(key).strip() for key in ("do", "intent", "expect")):
                full_steps += 1
            if set(step.keys()) <= {"n", "run"}:
                run_only += 1

    deliverables = []
    for task in tasks:
        for item in task.get("deliverables") or []:
            if isinstance(item, dict):
                deliverables.append(item)
    no_index = [
        item for item in deliverables
        if not item.get("produces") and not item.get("infrastructure")
    ]

    created = task_created(tasks)
    unproduced: list[str] = []
    later: list[str] = []
    refs_seen: set[str] = set()
    test_refs: set[str] = set()
    for index, task in enumerate(tasks):
        blob = json.dumps(task.get("steps") or [], ensure_ascii=False)
        for path in refs_in(blob):
            refs_seen.add(path)
            hits = covered_by(path, created)
            if not hits:
                unproduced.append(f"{task.get('task_id')}:{path}")
            elif min(row["index"] for row in hits) > index:
                later.append(f"{task.get('task_id')}:{path}")
        for module in TEST_MOD_RE.findall(blob):
            parts = module.split(".")
            keep = []
            for part in parts:
                if part[:1].isupper():
                    break
                keep.append(part)
            if len(keep) >= 2:
                test_refs.add("tests/" + "/".join(keep[1:]) + ".py")

    non_trigger = []
    for task in tasks:
        for value in task.get("touches") or []:
            if value not in TRIGGERS:
                non_trigger.append(f"{task.get('task_id')}:{value}")

    architecture = block.get("architecture") if isinstance(block.get("architecture"), dict) else {}
    module_ids = {
        item.get("id") for item in architecture.get("modules") or []
        if isinstance(item, dict) and item.get("id")
    }
    unknown_authority = []
    for task in tasks:
        decl = task.get("declarations") if isinstance(task.get("declarations"), dict) else {}
        for item in decl.get("authority_of") or []:
            if isinstance(item, str) and "#" in item:
                module = item.split("#", 1)[0]
                if module not in module_ids:
                    unknown_authority.append(f"{task.get('task_id')}:{item}")
    wiring = architecture.get("wiring") if isinstance(architecture.get("wiring"), list) else []
    entrypoints = architecture.get("entrypoints") if isinstance(architecture.get("entrypoints"), list) else []
    ep_ids = [ep.get("id") for ep in entrypoints if isinstance(ep, dict)]
    wired = {
        str(edge.get("from", "")).split(":", 1)[-1]
        for edge in wiring
        if isinstance(edge, dict)
    }
    return {
        "drawing": did,
        "revision": block.get("revision"),
        "schema": block.get("schema"),
        "tasks": len(tasks),
        "steps": steps,
        "steps_full_intent": full_steps,
        "steps_run_only": run_only,
        "deliverables": len(deliverables),
        "deliverables_no_index": len(no_index),
        "created": len(created),
        "refs": len(refs_seen),
        "refs_unproduced": len(unproduced),
        "refs_later": len(later),
        "test_refs": len(test_refs),
        "test_refs_unproduced": sum(1 for p in test_refs if not covered_by(p, created)),
        "non_trigger": len(non_trigger),
        "unknown_authority": len(unknown_authority),
        "entrypoints": len(entrypoints),
        "entrypoints_wired": sum(1 for ep in ep_ids if ep in wired),
        "wiring": len(wiring),
    }


def main() -> int:
    latest = latest_registered()
    facts = {"drawings": [], "missing": [], "arch": {}, "prd": {}}

    for did, rev in sorted(latest.items()):
        path = ROOT / "drawings" / f"{did}.md"
        if not path.exists():
            facts["missing"].append(did)
            continue
        block = load_block(path, "```codist-drawing")
        if block.get("revision") != rev:
            facts["missing"].append(f"{did}:file-rev{block.get('revision')}-registry{rev}")
            continue
        facts["drawings"].append(inspect_drawing(did, block))

    arch_path = ROOT / "arch" / "ARCH-0001.md"
    if arch_path.exists():
        arch = load_block(arch_path, "```codist-arch")
        components = arch.get("components") if isinstance(arch.get("components"), list) else []
        facts["arch"] = {
            "revision": arch.get("revision"),
            "components": len(components),
            "with_req_refs": sum(1 for c in components if isinstance(c, dict) and c.get("req_refs")),
        }

    prd_path = ROOT / "prd" / "PRD-0001.md"
    if prd_path.exists():
        prd = load_block(prd_path, "```codist-prd")
        kinds: dict[str, int] = {}
        for ac in prd.get("acceptance") or []:
            kind = (ac.get("verify") or {}).get("kind") if isinstance(ac, dict) else None
            kinds[kind or "?"] = kinds.get(kind or "?", 0) + 1
        facts["prd"] = {
            "revision": prd.get("revision"),
            "reqs": len(prd.get("requirements") or []),
            "acs": len(prd.get("acceptance") or []),
            "kinds": kinds,
        }

    (OUT / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")

    rows = facts["drawings"]
    lines = [
        "# 存量违规面探针结果（M5B / R0）",
        "",
        "> 只读测量，不是评审结论。判据措辞见 `reqdiscuss/codist/2026-11-09-review-reqs.md`。",
        "> 覆盖：03/05/07/10/12 可机判；04 只量 ARCH；11 只量边数；08/09 未覆盖（判据未落地）。",
        "",
        f"- 图纸：{len(rows)} 张（按 `drawings/REGISTRY.json` 最新 revision）；缺失/不一致：{facts['missing'] or '无'}",
        f"- PRD rev{facts['prd'].get('revision')}：{facts['prd'].get('reqs')} REQ / {facts['prd'].get('acs')} AC，形态 {facts['prd'].get('kinds')}",
        f"- ARCH rev{facts['arch'].get('revision')}：{facts['arch'].get('components')} 组件，带 req_refs 的 {facts['arch'].get('with_req_refs')}",
        "",
        "| 图 | rev | 任务 | 步骤 | 有 do/intent/expect | 只有 run | 交付物 | 无生产索引 | created | 引用未被覆盖 | 引用后建 | 测试引用未被覆盖 | touches 非闭集 | authority 未声明模块 | 入口 | 已接线入口 | wiring |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {drawing} | {revision} | {tasks} | {steps} | {steps_full_intent} | {steps_run_only} | {deliverables} | "
            "{deliverables_no_index} | {created} | {refs_unproduced} | {refs_later} | {test_refs_unproduced} | "
            "{non_trigger} | {unknown_authority} | {entrypoints} | {entrypoints_wired} | {wiring} |".format(**row)
        )
    total_steps = sum(row["steps"] for row in rows)
    full_steps = sum(row["steps_full_intent"] for row in rows)
    total_deliv = sum(row["deliverables"] for row in rows)
    total_no_index = sum(row["deliverables_no_index"] for row in rows)
    refs_unproduced = sum(row["refs_unproduced"] for row in rows)
    test_unproduced = sum(row["test_refs_unproduced"] for row in rows)
    non_trigger = sum(row["non_trigger"] for row in rows)
    unwired = sum(row["entrypoints"] - row["entrypoints_wired"] for row in rows)
    unwired_rows = [
        f"{row['drawing']}({row['entrypoints'] - row['entrypoints_wired']})"
        for row in rows if row["entrypoints"] > row["entrypoints_wired"]
    ]
    lines += [
        "",
        "## 读法",
        "",
        "- **03**：`有 do/intent/expect` 是同时带这三键的步数；当前图纸用 `action`+`run`，所以为 0。",
        "- **05**：`无生产索引` 是缺 `produces`/`infrastructure` 的交付物数。",
        "- **07/10**：`引用未被覆盖`/`引用后建` 是步骤命令与 action 里引用的 `src/`、`tests/` 路径；`测试引用未被覆盖` 按 `tests.test_x` 折算成文件。",
        "- **12**：`touches 非闭集` 是写了模块名等非触发词的任务数。",
        "- **11**：`入口/已接线入口` 是从入口出发的 wiring 边覆盖数；完整可达性留 R2 判据。",
        "",
        "## 实测结论",
        "",
        f"- **03**：{len(rows)} 张图共 {total_steps} 步，带 `do/intent/expect` 的 **{full_steps}** 步 → 回溯适用会让全部 {len(rows)} 张图失效；`drawing@7` 的生效点必须写死在新图。",
        f"- **05**：{total_deliv} 个交付物，缺 `produces`/`infrastructure` 的 **{total_no_index}** 个 → 只能对新图强制，旧图登记豁免。",
        f"- **07**：{refs_unproduced} 处步骤引用没有 `created` 覆盖；R2 判据必须把 `authority_of`/`infrastructure` 也算生产者，否则会误报既有模块。",
        f"- **10**：{test_unproduced} 处测试引用无覆盖（当前启发式口径，R2 以判据实现为准）。",
        f"- **12**：{non_trigger} 个任务的 `touches` 含非闭集词。",
        f"- **判据漏水**：{sum(row['unknown_authority'] for row in rows)} 处 `authority_of` 指向本图未声明的模块（当前 checker 不报码）。",
        f"- **11**：{unwired} 个入口没有从它出发的 wiring 边（{', '.join(unwired_rows) or '无'}）→ 判据要按「入口→端口路径」而不是边数。",
        f"- **02**：PRD 现有 {facts['prd'].get('acs')} 条 AC 中 command {facts['prd'].get('kinds', {}).get('command')} 条；探针不判「一条命令是否承载两个判据」，那要 R2 的判据落地后才能逐条量。",
        "",
        "> 探针只读，不改任何制品；数字随图纸升版会变，复跑即得。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))
    print(f"... wrote {OUT / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
