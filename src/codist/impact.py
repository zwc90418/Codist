"""``codist.impact``：影响面只读状态、确定性 diff 与记录生成（REQ-97 / REQ-98）。

    python -m codist.impact status [--root .] [--now <ISO>] [--json]
    python -m codist.impact diff --base <ARCH 文件> --head <ARCH 文件> [--root .] [--json]
    python -m codist.impact record --prd-rev 19 --arch-rev 4 --base <文件> --head <文件> \
        --level minor --milestones M4,M5 --modules arch_impact,... --summary "…" \
        --rationale "…" --decided-by supervisor --capability-ref "…" --at <ISO> [--write]
    python -m codist.impact check [--root .] [--now <ISO>] [--json]

``status`` 只读：输出当前 ``(prd, arch)`` 对、等级、受影响集合、已走通道、是否 hold。
``record`` 默认只**打印**算出来的记录（``--write`` 才落盘到 ``arch/impacts/``），
``diff_sha256`` 由工具算，不手写。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import arch_impact, drawing_parse, drawing_registry, impact_prd, prd_parse, prd_registry
from .arch_schema import content_digest as arch_content_digest
from .arch_schema import parse as parse_arch
from .canonical import prd_digest, prd_hash
from .drawing_schema import drawing_hash


class _Parser(argparse.ArgumentParser):
    """用法错误返回 3（与 ``check`` 的判据缺口 2 区分）。"""

    def error(self, message: str) -> None:
        raise ValueError(message)


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()] if value else []


def _load_block(path: Path) -> dict:
    block, findings = parse_arch(path.read_text(encoding="utf-8"))
    if block is None or findings:
        raise SystemExit(f"E_INPUT: {path} 里没有可解析的 codist-arch 机器块")
    return block


def _print(findings: list[dict[str, str]]) -> None:
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")


# ---------------------------------------------------------------- PRD 侧候选（REQ-107）

def _prd_document(path: Path) -> dict:
    block, findings = prd_parse.parse_document(path.read_text(encoding="utf-8"))
    if block is None or findings:
        raise ValueError(f"{path} 里没有可解析的 codist-prd 机器块")
    return block


def _artifact_problem(label: str, message: str) -> dict[str, str]:
    return {
        "code": "E_IMPACT_PRD_ARTIFACT",
        "severity": "block",
        "path": label,
        "message": message,
    }


def _prd_artifact(
    root: Path, prd_id: str, revision: int
) -> tuple[dict | None, dict[str, str] | None]:
    """读注册产物并核对身份、版本与重算哈希；漂移返回 ``(None, problem)``。"""
    label = f"prd/{prd_id}.rev{revision}.json"
    path = root / label
    if not path.is_file():
        return None, _artifact_problem(label, f"缺注册产物 {label}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, _artifact_problem(label, f"注册产物读不了：{exc}")
    machine = data.get("machine") if isinstance(data, dict) else None
    if not isinstance(machine, dict):
        return None, _artifact_problem(label, "注册产物缺 machine 对象")
    if data.get("prd_id") != prd_id or data.get("revision") != revision:
        return None, _artifact_problem(label, "产物身份/版本与请求不一致")
    if machine.get("prd_id") != prd_id or machine.get("revision") != revision:
        return None, _artifact_problem(label, "machine 的 prd_id/revision 与产物封套不一致")
    computed_hash = prd_hash(machine)
    if data.get("prd_hash") != computed_hash:
        return None, _artifact_problem(
            label, "产物的 prd_hash 与 machine 重算值不一致（历史正文漂移）"
        )
    computed_digest = prd_digest(
        machine.get("requirements"), machine.get("acceptance")
    )
    if data.get("digest") != computed_digest:
        return None, _artifact_problem(
            label, "产物的 digest 与 requirements/acceptance 重算值不一致"
        )
    try:
        entry = prd_registry.find_entry(prd_registry.load_registry(root), prd_id, revision)
    except RuntimeError as exc:
        return None, _artifact_problem(label, f"PRD registry 读不了：{exc}")
    if entry is None:
        return None, _artifact_problem(label, "PRD registry 缺这一版条目")
    if entry.get("prd_hash") != computed_hash or entry.get("digest") != computed_digest:
        return None, _artifact_problem(label, "registry 与产物的 prd_hash/digest 不一致")
    return machine, None


def _previous_prd_revision(root: Path, prd_id: str, revision: int) -> int | None:
    """上一版只从注册记录选；目录里多出来的产物不能当注册历史。"""
    try:
        entries = prd_registry.load_registry(root)
    except RuntimeError:
        return None
    candidates = {
        entry.get("revision")
        for entry in entries
        if entry.get("prd_id") == prd_id
        and isinstance(entry.get("revision"), int)
        and entry["revision"] < revision
    }
    return max(candidates) if candidates else None


def _current_prd(
    root: Path,
) -> tuple[dict | None, int, list[dict[str, str]]]:
    """当前 PRD：优先最新注册产物并核验，其次 prd/*.md。"""
    try:
        entries = prd_registry.load_registry(root)
    except RuntimeError as exc:
        return None, 0, [_artifact_problem("prd/REGISTRY.json", str(exc))]
    latest = None
    prd_id = None
    for entry in entries:
        revision = entry.get("revision")
        if isinstance(revision, int) and (latest is None or revision > latest):
            latest, prd_id = revision, entry.get("prd_id")
    if isinstance(latest, int) and isinstance(prd_id, str):
        machine, problem = _prd_artifact(root, prd_id, latest)
        if problem is not None:
            return None, latest, [problem]
        return machine, latest, []
    for path in sorted((root / "prd").glob("*.md")):
        try:
            block = _prd_document(path)
        except (OSError, ValueError):
            continue
        revision = block.get("revision")
        if isinstance(revision, int):
            return block, revision, []
    return None, 0, []


def _drawing_scopes(root: Path) -> tuple[list[dict], list[dict[str, str]]]:
    """已注册图纸的只读 scope 索引；注册记录在、正文不可核验时 fail-closed。

    返回 ``(scopes, problems)``。registry 里有条目但 md 缺失、读不了、revision
    或 drawing_hash 对不上时，记一条 ``E_IMPACT_PRD_DRAWING``；调用方必须把它
    当阻塞，不能降格成“无图纸可映射”而让候选下限变空。
    """
    scopes: list[dict] = []
    problems: list[dict[str, str]] = []
    try:
        entries = drawing_registry.load_registry(root)
    except RuntimeError as exc:
        return scopes, [
            {
                "code": "E_IMPACT_PRD_DRAWING",
                "severity": "block",
                "path": "drawings/REGISTRY.json",
                "message": f"已注册图纸索引读不了，候选集无法核对：{exc}",
            }
        ]
    latest: dict[str, dict] = {}
    for entry in entries:
        drawing_id = entry.get("drawing_id")
        revision = entry.get("revision")
        if not isinstance(drawing_id, str) or not isinstance(revision, int):
            continue
        previous = latest.get(drawing_id)
        if previous is None or revision > previous.get("revision", -1):
            latest[drawing_id] = entry
    for entry in latest.values():
        drawing_id = entry.get("drawing_id")
        revision = entry.get("revision")
        if not isinstance(drawing_id, str) or not isinstance(revision, int):
            continue
        label = f"drawings/{drawing_id}.md"
        path = root / label
        try:
            block, findings = drawing_parse.parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            problems.append(
                {
                    "code": "E_IMPACT_PRD_DRAWING",
                    "severity": "block",
                    "path": label,
                    "message": f"registry 有 {drawing_id} rev{revision}，但正文读不到：{exc}",
                }
            )
            continue
        if block is None or findings:
            problems.append(
                {
                    "code": "E_IMPACT_PRD_DRAWING",
                    "severity": "block",
                    "path": label,
                    "message": f"registry 有 {drawing_id} rev{revision}，但正文机器块不可解析",
                }
            )
            continue
        if block.get("revision") != revision or drawing_hash(block) != entry.get("drawing_hash"):
            problems.append(
                {
                    "code": "E_IMPACT_PRD_DRAWING",
                    "severity": "block",
                    "path": label,
                    "message": (
                        f"{drawing_id} 的正文 revision/drawing_hash 与 registry 不一致："
                        "候选集不能拿漂移后的 scope 计算"
                    ),
                }
            )
            continue
        scope = block.get("scope") if isinstance(block.get("scope"), dict) else {}
        architecture = block.get("architecture") if isinstance(block.get("architecture"), dict) else {}
        modules = [
            item.get("id")
            for item in architecture.get("modules") or []
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]
        scopes.append(
            {
                "drawing_id": drawing_id,
                "revision": revision,
                "scope": {
                    "req_refs": sorted(
                        item for item in scope.get("req_refs") or [] if isinstance(item, str)
                    ),
                    "ac_refs": sorted(
                        item for item in scope.get("ac_refs") or [] if isinstance(item, str)
                    ),
                },
                "modules": sorted(set(modules)),
            }
        )
    return scopes, problems


def _component_problem(label: str, message: str) -> dict[str, str]:
    return {
        "code": "E_IMPACT_PRD_COMPONENT",
        "severity": "block",
        "path": label,
        "message": message,
    }


def _arch_components(root: Path) -> tuple[dict[str, str], list[dict[str, str]]]:
    """从最新 **已注册** ARCH 的正文读 ``module -> component``，并核对 arch_hash。"""
    from .ledger_store import Ledger

    try:
        events = Ledger(root).verified_events()
    except Exception:  # noqa: BLE001 - 账本读不了时下面按“无已注册 ARCH”处理
        events = []
    latest: dict | None = None
    for event in events:
        if event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if isinstance(payload, dict):
            latest = payload
    if latest is None:
        # 没有已注册 ARCH 时不给组件映射；候选集若真的命中模块，调用方会用
        # missing_components 记 E_IMPACT_PRD_COMPONENT。
        return {}, []
    arch_id = latest.get("arch_id")
    revision = latest.get("revision")
    expected = latest.get("arch_hash")
    if not isinstance(arch_id, str) or not isinstance(revision, int):
        return {}, [_component_problem("arch", "最新 arch.registered 缺 arch_id/revision")]
    candidates = [
        root / "arch" / f"{arch_id}.rev{revision}.md",
        root / "arch" / f"{arch_id}.md",
    ]
    block: dict | None = None
    for path in candidates:
        try:
            parsed, findings = parse_arch(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if parsed is None or findings:
            continue
        if parsed.get("arch_id") != arch_id or parsed.get("revision") != revision:
            continue
        block = parsed
        break
    if block is None:
        return {}, [
            _component_problem(
                f"arch/{arch_id}.rev{revision}.md",
                "已注册 ARCH 的正文/快照读不到，组件映射无法核验",
            )
        ]
    if arch_content_digest(block) != expected:
        return {}, [
            _component_problem(
                f"arch/{arch_id}.md",
                "ARCH 正文 arch_hash 与最新 arch.registered 不一致",
            )
        ]
    return impact_prd.module_components(block.get("modules") or []), []


def _candidates_for(
    root: Path, head: dict, head_revision: int, prd_id: str
) -> dict:
    problems: list[dict[str, str]] = []
    base: dict = {}
    previous = _previous_prd_revision(root, prd_id, head_revision)
    if previous is not None:
        machine, problem = _prd_artifact(root, prd_id, previous)
        if problem is not None:
            problems.append(problem)
        elif machine is not None:
            base = machine
    diff = impact_prd.diff_blocks(base, head)
    scopes, drawing_problems = _drawing_scopes(root)
    problems.extend(drawing_problems)
    components, component_problems = _arch_components(root)
    document = impact_prd.candidates(diff, scopes, components)
    if document.get("modules"):
        problems.extend(component_problems)
    missing_components = sorted(set(document.get("modules") or []) - set(components))
    if missing_components:
        problems.append(
            _component_problem(
                "arch",
                f"候选模块 {missing_components} 在 ARCH 模块表里没有 component，"
                "组件下限不可计算",
            )
        )
    document["problems"] = problems
    return document


def _candidates_for_current(root: Path) -> dict | None:
    block, revision, problems = _current_prd(root)
    if block is None:
        return {"problems": problems, "diff": {}, "changed": {}, "modules": [], "drawings": [], "components": [], "milestones": []}
    prd_id = block.get("prd_id")
    if not isinstance(prd_id, str):
        return {"problems": problems + [_artifact_problem("prd", "PRD 机器块缺 prd_id")]}
    document = _candidates_for(root, block, revision, prd_id)
    document["problems"] = problems + list(document.get("problems") or [])
    return document


def prd_candidates(path: str | Path, root: str | Path = ".") -> dict:
    """``prd-candidates`` 的符号入口：读 head PRD，按上一已注册版本算候选集。"""
    head = _prd_document(Path(path))
    prd_id = head.get("prd_id")
    revision = head.get("revision")
    if not isinstance(prd_id, str) or not isinstance(revision, int):
        raise ValueError("PRD 机器块缺 prd_id / revision")
    return _candidates_for(Path(root), head, revision, prd_id)


def check(root: str | Path = ".", now: str | None = None) -> tuple[dict, list[dict[str, str]]]:
    """``impact check`` 的符号入口：状态 + 记录形状 + PRD 候选下限。"""
    base = Path(root)
    document = arch_impact.status(base, now=now)
    findings = list(document["findings"])
    value = document.get("pair")
    record = None
    if isinstance(value, dict):
        from .ledger_store import Ledger
        try:
            events = Ledger(base).verified_events()
        except Exception:  # noqa: BLE001 - 账本读不了时只做纯形状校验
            events = None
        record, _dups = arch_impact.latest_record(base, value)
        if record is not None:
            findings.extend(arch_impact.validate_record(record, value=value))
            findings.extend(arch_impact.validate_against_record(record))
            findings.extend(arch_impact.verify_content(base, record, events))
            findings.extend(arch_impact.verify_revert(base, record, events))
    candidate_document = _candidates_for_current(base)
    if isinstance(candidate_document, dict):
        findings.extend(candidate_document.get("problems") or [])
    floor = (
        impact_prd.affected_floor(candidate_document)
        if isinstance(candidate_document, dict)
        else {}
    )
    findings.extend(impact_prd.floor_findings(record, floor))
    return document, findings


def _render_candidates(document: dict) -> None:
    diff = document.get("diff") if isinstance(document.get("diff"), dict) else {}
    changed = document.get("changed") if isinstance(document.get("changed"), dict) else {}
    print(f"PRD 候选集：requirements={len(changed.get('requirements') or [])} "
          f"acceptance={len(changed.get('acceptance') or [])}")
    for section in ("requirements", "acceptance"):
        item = diff.get(section) if isinstance(diff.get(section), dict) else {}
        print(
            f"  {section}: added={item.get('added') or []} "
            f"removed={item.get('removed') or []} "
            f"changed={[row.get('id') for row in item.get('changed') or [] if isinstance(row, dict)]}"
        )
    print(f"  drawings: {document.get('drawings') or []}")
    print(f"  modules: {document.get('modules') or []}")
    print(f"  components: {document.get('components') or []}")
    message = document.get("message")
    if isinstance(message, str) and message:
        print(message)


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(prog="python -m codist.impact", description="影响面判定")
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="只读：当前对、等级、受影响集合、通道、hold")
    status.add_argument("--root", default=".")
    status.add_argument("--now", default=None, type=arch_impact.clock_arg)
    status.add_argument("--json", action="store_true")

    diff = sub.add_parser("diff", help="两版 ARCH 的确定性 diff")
    diff.add_argument("--base", required=True)
    diff.add_argument("--head", required=True)
    diff.add_argument("--root", default=".")
    diff.add_argument("--json", action="store_true")

    record = sub.add_parser("record", help="生成（默认只打印）一条 impact@1 记录")
    record.add_argument("--prd-rev", type=int, required=True)
    record.add_argument("--arch-rev", type=int, required=True)
    record.add_argument("--prd-id", default="PRD-0001")
    record.add_argument("--arch-id", default="ARCH-0001")
    record.add_argument("--base", default="")
    record.add_argument("--head", default="")
    record.add_argument("--root", default=".")
    record.add_argument("--level", required=True, choices=arch_impact.LEVELS)
    record.add_argument("--components", default="")
    record.add_argument("--modules", default="")
    record.add_argument("--milestones", default="")
    record.add_argument("--drawings", default="")
    record.add_argument("--summary", required=True)
    record.add_argument("--rationale", required=True)
    record.add_argument("--decided-by", default="supervisor")
    record.add_argument("--capability-ref", default="")
    record.add_argument("--at", required=True)
    record.add_argument("--revision", type=int, default=1)
    record.add_argument("--bootstrap", action="store_true")
    record.add_argument("--revert-of", type=int, default=0)
    record.add_argument("--write", action="store_true")
    record.add_argument("--json", action="store_true")

    check_parser = sub.add_parser("check", help="校验当前对的影响面记录")
    check_parser.add_argument("--root", default=".")
    check_parser.add_argument("--now", default=None, type=arch_impact.clock_arg)
    check_parser.add_argument("--json", action="store_true")

    candidates = sub.add_parser(
        "prd-candidates", help="两版 PRD 的 REQ/AC diff 与 scope 候选集（只读）"
    )
    candidates.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    candidates.add_argument("--root", default=".")
    candidates.add_argument("--json", action="store_true")

    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"E_USAGE: {exc}", file=sys.stderr)
        return 3
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(args.root)

    if args.command == "prd-candidates":
        try:
            document = prd_candidates(args.file, root)
        except (OSError, UnicodeError, ValueError) as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 2
        problems = document.get("problems") or []
        if args.json:
            print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            _render_candidates(document)
            _print(problems)
        return 2 if problems else 0

    if args.command == "status":
        now = args.now if args.now is not None else arch_impact.now_iso()
        document = arch_impact.status(root, now=now)
        if args.json:
            print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
            return 0
        pair = document.get("pair")
        if pair is None:
            print("没有可判定的 (prd, arch) 对")
            _print(document["findings"])
            return 2
        print(f"生效点 seq={document['adoption_seq']}")
        print(f"当前对 {arch_impact.pair_key(pair)}：等级 {document['level']}"
              f"{'（自举，不参与阻塞）' if document['bootstrap'] else ''}")
        for key in arch_impact.AFFECTED_KEYS:
            print(f"  affected.{key}: {document['affected'][key] or '—'}")
        print(f"hold={document['hold']}  记录={document['record'] or '（缺，按 major）'}")
        for channel in document["channels"]:
            state = "可用" if channel["available"] else "不可用"
            print(f"  通道{channel['id']} {channel['name']}：{state}（{channel['detail']}）")
        for grant in document["grants"]:
            print(f"  授权 {grant['grant_id']} task={grant['task']} "
                  f"scope={grant['scope']} 到期={grant['expires_at']}")
        _print(document["findings"])
        return 0 if not document["findings"] else 2

    if args.command == "diff":
        base = _load_block(Path(args.base))
        head = _load_block(Path(args.head))
        payload = arch_impact.diff_blocks(base, head,
                                          drawings=arch_impact.drawings_index(root))
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
            print(f"diff_sha256={arch_impact.diff_digest(payload)}")
        return 0

    if args.command == "check":
        now = args.now if args.now is not None else arch_impact.now_iso()
        document, findings = check(root, now=now)
        if args.json:
            print(json.dumps(findings, ensure_ascii=False, indent=2))
        else:
            _print(findings)
            if not findings:
                print(f"记录可用：{document['record']}（等级 {document['level']}）")
        return 0 if not findings else 2

    # record
    base_path, head_path = args.base, args.head
    if base_path and head_path:
        base_block = _load_block(Path(base_path))
        head_block = _load_block(Path(head_path))
        payload = arch_impact.diff_blocks(
            base_block, head_block, drawings=arch_impact.drawings_index(root)
        )
        verified = True
    else:
        from .ledger_store import Ledger
        try:
            events = Ledger(root).verified_events()
        except Exception:  # noqa: BLE001 - 记录生成不在门里跑
            events = None
        previous = arch_impact._previous_registered(events, args.arch_id, args.arch_rev)
        if previous is None:
            previous = arch_impact._previous_revision(root, args.arch_id, args.arch_rev)
        if previous is None:
            print("E_INPUT: 没有上一版可比较；显式给 --base 与 --head", file=sys.stderr)
            return 3
        payload, available = arch_impact.compute_diff(
            root, arch_id=args.arch_id, from_rev=previous, to_rev=args.arch_rev,
            events=events,
        )
        if payload is None:
            print("E_INPUT: 拿不到两版正文（缺快照），用 --base/--head 指定文件", file=sys.stderr)
            return 3
        verified = available
    record = arch_impact.make_record(
        value=arch_impact.pair(args.prd_id, args.prd_rev, args.arch_id, args.arch_rev),
        level=args.level,
        affected={
            "components": _split(args.components),
            "modules": _split(args.modules),
            "milestones": _split(args.milestones),
            "drawings": _split(args.drawings),
        },
        diff=payload,
        summary=args.summary,
        rationale=args.rationale,
        decided_by=args.decided_by,
        at=args.at,
        capability_ref=args.capability_ref or None,
        revision=args.revision,
        bootstrap=args.bootstrap,
        revert_of=args.revert_of or None,
        verified_content=verified,
    )
    findings = arch_impact.validate_record(record) + arch_impact.validate_against_record(record)
    if args.json:
        print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
    if findings:
        _print(findings)
        return 2
    if args.write:
        path = arch_impact.write_record(root, record)
        print(f"已写 {path.as_posix()}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
