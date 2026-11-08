"""T03 的往返演示：豁免/授权入账 + 三态 fold + 升版重签（全程临时目录）。

用法（仓库根）：``py -3 dispatch/DRW-0016/T03/demo_waiver_resign.py``
只写 ``dispatch/DRW-0016/T03/demo_waiver_resign.out.txt``；真实账本一条事件都不写。
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = HERE / "demo_waiver_resign.out.txt"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import ledger_core, prd, prd_schema  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402
from tests.support import sample_block, sample_markdown  # noqa: E402

AT = "2026-11-08T19:00:00+08:00"
OLD_AT = "2026-11-07T00:00:00+08:00"
EXPIRES = "2026-12-31T00:00:00+08:00"
AUTHORIZATION = "operator@2026-11-08T19:05:00+08:00:操作员同意本轮占位/授权（演示）"
SUPERVISOR = {"role": "supervisor", "id": "supervisor"}
REVIEWER = {"role": "reviewer", "id": "codex-independent-r8"}
LINES: list[str] = []


def say(text: str = "") -> None:
    LINES.append(text)
    print(text)


def dump(label: str, value: object) -> None:
    say(f"{label}: {json.dumps(value, ensure_ascii=False, sort_keys=True)}")


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _cli(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", *argv], cwd=str(ROOT), env=_env(),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, check=False,
    )


def _payload(**overrides: object) -> dict:
    facts = {
        "object_kind": "ac", "object_id": "AC-134", "revision": 28,
        "reason": "占位放行：本轮未评审，登记为豁免",
        "expires_at": EXPIRES, "authorization": AUTHORIZATION,
    }
    facts.update(overrides)
    return ledger_core.review_fact_payload(**facts)  # type: ignore[arg-type]


def part_waiver() -> None:
    say("=" * 78)
    say("1 豁免（占位放行）与授权各写一条可核事件（REQ-110 / AC-134 c1/c2）")
    say("=" * 78)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        root.mkdir()
        ledger = Ledger(root)
        waived, created = ledger.record_waiver(_payload(), actor=SUPERVISOR, at=AT)
        dump("review.waived created", created)
        dump("review.waived payload", waived["payload"])
        grant_payload = _payload(
            object_kind="task", object_id="T03", revision=1,
            reason="operator 授权 T03 在 M6 内扩权")
        grant, grant_created = ledger.record_grant(grant_payload, actor=SUPERVISOR, at=AT)
        dump("grant.recorded created", grant_created)
        dump("grant.recorded payload", grant["payload"])
        say(f"事件类型: {[item['type'] for item in ledger.events()]}")
        say(f"链校验: {ledger.verify()} 条")
        again, created_again = ledger.record_waiver(_payload(), actor=SUPERVISOR, at=AT)
        say(f"同键重放: created={created_again} seq={again['seq']} "
            f"事件数={len(ledger.events())}（不得追加第二条）")
        say("")
        say("缺字段 / 坏值必须拒写（fail-closed）：")
        for label, broken in (
            ("缺 reason", {k: v for k, v in _payload().items() if k != "reason"}),
            ("缺 expires_at", {k: v for k, v in _payload().items() if k != "expires_at"}),
            ("缺 authorization",
             {k: v for k, v in _payload().items() if k != "authorization"}),
            ("到期不带时区", _payload(expires_at="2026-12-31T00:00:00")),
            ("来源不是 operator@", _payload(authorization="supervisor 说可以")),
        ):
            before = len(ledger.events())
            try:
                ledger.record_grant(broken, actor=SUPERVISOR, at=AT)
                say(f"  {label}: 竟然通过了（错）")
            except ledger_core.PayloadSchemaError as exc:
                say(f"  {label}: 拒 —— {exc}")
            say(f"    事件数 {before} → {len(ledger.events())}（拒写不留事件）")
        say("")
        say("越权写（worker 不得登记豁免）:")
        try:
            ledger.record_grant(grant_payload, actor={"role": "worker", "id": "w-01"}, at=AT)
        except ledger_core.CapabilityError as exc:
            say(f"  拒 —— {exc.code}: {exc.detail}")
        say(f"  留痕: {[item['type'] for item in ledger.events()]}")


def part_fold() -> None:
    say("")
    say("=" * 78)
    say("2 账本 fold 三种状态：评审过 / 豁免放行 / 没有记录（REQ-110 / AC-134 c3）")
    say("=" * 78)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        root.mkdir()
        ledger = Ledger(root)
        ledger.append(
            "review.received", REVIEWER,
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {"review_id": "RV-0001", "dispatch_id": "D-0001", "verdict": "pass",
             "counts": {"p0": 0}, "findings": [], "report": {}}, at=AT)
        ledger.record_waiver(_payload(), actor=SUPERVISOR, at=AT)
        events = ledger.events()
        folded = ledger_core.fold_review_states(events)
        for key in ("drawing/DRW-0001@1", "ac/AC-134@28"):
            say(f"  {key} → {folded[key]['state']}")
        say("  drawing/DRW-0002@1 → "
            f"{ledger_core.review_state(events, object_kind='drawing', object_id='DRW-0002', revision=1)}"
            "（没有记录）")
        say(f"  三态集合: {list(ledger_core.REVIEW_STATES)}；"
            f"豁免放行是否等于评审过: "
            f"{ledger_core.WAIVED == ledger_core.REVIEWED}")


def part_resign() -> None:
    say("")
    say("=" * 78)
    say("3 升版后的重签（REQ-111 / AC-135 c1…c4）")
    say("=" * 78)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        path = root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True)
        block = copy.deepcopy(sample_block())
        block.pop("confirmation", None)
        old_digest = prd_schema.confirmation_hash(block)
        block["confirmation"] = {
            "by": "operator", "at": OLD_AT, "digest": old_digest,
            "authorization": "operator@2026-11-07T00:00:00+08:00:旧版确认（演示）",
        }
        block["requirements"][0]["statement"] += "（升版后已改，旧签名摘要不再相符）"
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        say(f"旧签名 digest={old_digest} at={OLD_AT}")
        say(f"旧 confirmation 仍在机器块里: {'\"confirmation\"' in path.read_text(encoding='utf-8')}")
        plain = _cli("codist.prd", "confirm", str(path), "--at", AT, "--root", str(root))
        say(f"不带 --resign 的 confirm: exit={plain.returncode} "
            f"{plain.stderr.strip().splitlines()[-1] if plain.stderr.strip() else ''}")
        result = _cli("codist.prd", "confirm", "--resign", str(path),
                      "--at", AT, "--root", str(root))
        say(f"confirm --resign: exit={result.returncode}")
        say(f"  stdout: {result.stdout.strip()}")
        updated, findings = prd.parse_document(path.read_text(encoding="utf-8"))
        new_digest = prd_schema.confirmation_hash(updated)
        say(f"新签名 digest={updated['confirmation']['digest']} at={updated['confirmation']['at']}"
            f"（与重算一致: {updated['confirmation']['digest'] == new_digest}）")
        events = [event for event in Ledger(root).events()
                  if event["type"] == "prd.resigned"]
        payload = events[0]["payload"]
        say("账本历史（前后两条）：")
        say(f"  [旧] digest={payload['superseded']['digest']} at={payload['superseded']['at']}")
        say(f"  [新] digest={payload['digest']} at={payload['confirmed_at']}")
        before = path.read_bytes()
        replay = _cli("codist.prd", "confirm", "--resign", str(path),
                      "--at", AT, "--root", str(root))
        say(f"同内容重放: exit={replay.returncode} 字节不变={path.read_bytes() == before} "
            f"事件数={len(Ledger(root).events())}")
        say(f"  stdout: {replay.stdout.strip()}")
        missing = root / "prd" / "PRD-0002.md"
        unsigned = copy.deepcopy(block)
        unsigned.pop("confirmation", None)
        missing.write_text(sample_markdown(unsigned), encoding="utf-8", newline="\n")
        rejected = _cli("codist.prd", "confirm", "--resign", str(missing),
                        "--at", AT, "--root", str(root))
        say(f"没有旧签名时 --resign: exit={rejected.returncode} "
            f"{rejected.stderr.strip()}")


def part_entries() -> None:
    say("")
    say("=" * 78)
    say("4 入口：--schema 过事件闭集与 payload 形状（EP-05）")
    say("=" * 78)
    for root in ("tests/fixtures/audit/waived", "tests/fixtures/audit/waived-bad"):
        result = _cli("codist.ledger", "verify", "--schema", "--root", root)
        say(f"{root}: exit={result.returncode}")
        if result.stdout.strip():
            say(f"  stdout: {result.stdout.strip()}")
        if result.stderr.strip():
            say(f"  stderr: {result.stderr.strip()}")


def main() -> int:
    say(f"python: {sys.version.split()[0]}  root: {ROOT}")
    part_waiver()
    part_fold()
    part_resign()
    part_entries()
    OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
