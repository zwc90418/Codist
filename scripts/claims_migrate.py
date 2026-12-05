"""``claims.json`` 机械字段迁移脚本（M9-D1）。

仅在 ``entry["digest"] == document["digest"]`` 时，用当前切分器产出的机械字段
（``kind`` / ``basis`` / ``digest`` / ``body_digest`` / ``full_digest`` /
``section_digest`` / ``text`` / ``anchor``）补齐或覆盖同名键，完整保留既有判定
（``verdict`` / ``target`` / ``reason`` / ``atomic`` / ``owner`` / ``note`` /
``line`` / ``empty`` 及未知键）。不做任何启发式猜测，不自动创建缺失条目，不触碰
``digest`` 漂移条目。

用法（在仓库根下）：
    py -X utf8 scripts/claims_migrate.py                # 默认只报不改（零写盘）
    py -X utf8 scripts/claims_migrate.py --apply        # 落盘并写迁移报告
    py -X utf8 scripts/claims_migrate.py --json         # 以 JSON 输出结果
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from codist import claims_store  # noqa: E402

REPORT_SCHEMA = "codist/claims-migrate-report@1"
DEFAULT_PROJECT = "reqdiscuss/codist"
DEFAULT_CLAIMS = "reqdiscuss/codist/claims.json"
DEFAULT_REPORT = "dispatch/M9/CLAIMS-MIGRATION/migrate-report.json"

#: 唯一允许由切分器机械覆盖的字段；其余所有字段（含判定与未知键）原样保留。
MECHANICAL_FIELDS: tuple[str, ...] = (
    "kind",
    "basis",
    "digest",
    "body_digest",
    "full_digest",
    "section_digest",
    "text",
    "anchor",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _portable_path(path: Path) -> str:
    if not path.is_absolute():
        return path.as_posix()
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _save_json_atomic(path: Path, data: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    temp = path.with_name(path.name + ".tmp")
    try:
        temp.write_bytes(payload)
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def migrate_claims(
    data: Mapping[str, Any],
    documents: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Any], dict[str, int], list[dict[str, str]]]:
    """纯函数迁移：输入已加载的 ``claims.json`` 数据与切分器条款列表。

    返回 ``(迁移后的完整数据副本, counts, items)``：
    - ``entry is None`` -> ``missing-entry``，不创建；
    - ``entry["digest"] != document["digest"]`` -> ``digest-drift``，不改任何字节；
    - 否则用 ``document`` 里的机械字段覆盖同名键，保留其它所有键。
    """
    updated_data: dict[str, Any] = copy.deepcopy(dict(data))
    claims = updated_data.get("claims")
    if not isinstance(claims, dict):
        raise ValueError("claims.json 缺少合法的 claims 对象")

    counts = {
        "backfilled": 0,
        "missing_entry": 0,
        "digest_drift": 0,
        "unchanged": 0,
    }
    items: list[dict[str, str]] = []

    for document in documents:
        claim_id = document.get("id")
        if not isinstance(claim_id, str) or not claim_id:
            continue
        entry = claims.get(claim_id)
        if entry is None:
            counts["missing_entry"] += 1
            items.append({
                "id": claim_id,
                "reason": "missing-entry",
                "detail": "claims.json 中不存在该条款条目；不自动创建",
            })
            continue
        doc_digest = document.get("digest")
        entry_digest = entry.get("digest") if isinstance(entry, dict) else None
        if (
            not isinstance(entry, dict)
            or not isinstance(entry_digest, str)
            or not entry_digest.strip()
            or entry_digest != doc_digest
        ):
            counts["digest_drift"] += 1
            items.append({
                "id": claim_id,
                "reason": "digest-drift",
                "detail": (
                    f"entry.digest={entry_digest!r} 与 document.digest={doc_digest!r} 不一致；未修改"
                ),
            })
            continue

        updated_entry = copy.deepcopy(entry)
        for field in MECHANICAL_FIELDS:
            if field in document and document[field] is not None:
                updated_entry[field] = document[field]

        if updated_entry != entry:
            claims[claim_id] = updated_entry
            counts["backfilled"] += 1
        else:
            counts["unchanged"] += 1

    return updated_data, counts, items


def run_migration(
    project: str | Path,
    claims_path: str | Path,
    *,
    apply: bool = False,
    report_path: str | Path | None = DEFAULT_REPORT,
    at: str | None = None,
) -> dict[str, Any]:
    """执行检查或落盘迁移，返回结构化报告字典。

    - ``apply=False``：只读，不修改 ``claims.json``，也不写 ``report_path``。
    - ``apply=True``：仅当 ``changed > 0`` 时调用 ``claims_store.save()`` 写盘；
      当已有迁移报告且本轮为纯幂等空跑（``changed == 0`` 且无未匹配项）时，
      保留既有迁移报告不被空跑覆盖。
    """
    project_dir = Path(project)
    claims_file = Path(claims_path)
    sha_before = _sha256_file(claims_file)
    existing_data = claims_store.load(claims_file)
    documents = claims_store.document_claims(project_dir)

    updated_data, counts, items = migrate_claims(existing_data, documents)
    changed = counts["backfilled"]

    if apply and changed > 0:
        claims_store.save(claims_file, updated_data)

    sha_after = _sha256_file(claims_file) if apply else sha_before
    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "at": at if at is not None else _utc_now(),
        "project": _portable_path(project_dir),
        "claims_sha256_before": sha_before,
        "claims_sha256_after": sha_after,
        "changed": changed,
        "counts": counts,
        "items": items,
    }

    if apply and report_path is not None:
        target_report = Path(report_path)
        if changed > 0 or items or not target_report.exists():
            _save_json_atomic(target_report, report)

    return report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="py -X utf8 scripts/claims_migrate.py",
        description="按 digest 严格相等条件机械补齐 claims.json 缺失字段（默认只报不改）。",
    )
    parser.add_argument(
        "--project",
        default=DEFAULT_PROJECT,
        help="需求讨论目录（默认 reqdiscuss/codist）",
    )
    parser.add_argument(
        "--claims",
        default=DEFAULT_CLAIMS,
        help="claims.json 路径（默认 reqdiscuss/codist/claims.json）",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="实际落盘（通过 claims_store.save()）并写迁移报告；不传则零写盘",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式输出报告",
    )
    parser.add_argument(
        "--report",
        default=DEFAULT_REPORT,
        help="迁移报告输出路径（仅 --apply 时落盘）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        report = run_migration(
            args.project,
            args.claims,
            apply=args.apply,
            report_path=args.report,
        )
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"E_INPUT: {exc}", file=sys.stderr)
        return 3

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        mode = "apply" if args.apply else "dry-run"
        c = report["counts"]
        print(
            f"[{mode}] changed={report['changed']} "
            f"backfilled={c['backfilled']} unchanged={c['unchanged']} "
            f"missing_entry={c['missing_entry']} digest_drift={c['digest_drift']}"
        )
        print(f"sha256_before={report['claims_sha256_before']}")
        print(f"sha256_after={report['claims_sha256_after']}")
        for item in report["items"]:
            print(f"  {item['reason']} {item['id']}: {item['detail']}")

    unmatched = report["counts"]["missing_entry"] + report["counts"]["digest_drift"]
    return 0 if unmatched == 0 else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
