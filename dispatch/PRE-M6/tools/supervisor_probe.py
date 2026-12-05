"""督导独立复跑 PRE-M6 四项（不依赖施工者的新测试）。"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = r"F:\codist\src"
REPO = Path(r"F:\codist")
sys.path.insert(0, SRC)
sys.path.insert(0, str(REPO))

from codist import arch_impact, checklist, portability  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402
from tests import design_chain_support as support  # noqa: E402

OUT: list[str] = []


def say(*parts: object) -> None:
    OUT.append(" ".join(str(part) for part in parts))


def run(args: list[str], cwd: Path, env_extra: dict[str, str] | None = None):
    env = dict(os.environ)
    env["PYTHONPATH"] = SRC
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=180)


# ---------------------------------------------------------------- W1
def w1() -> None:
    say("== W1 影响面 hold ==")
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        support.append_prd(root, 19)
        support.append_arch(root, support.arch_block(revision=4))
        affected = {"components": [], "modules": ["arch_impact"],
                    "milestones": ["M4"], "drawings": ["DRW-0009"]}
        support.write_impact(root, level="minor", arch_rev=4, affected=affected)
        events = support.events(root)
        common = dict(events=events, prd_rev=19, arch_rev=4)
        confirm = arch_impact.check_hold(root, "milestone_confirm", milestone="M4", **common)
        close = arch_impact.check_hold(root, "milestone_close", milestone="M4", **common)
        say("minor+M4: confirm ->", [f.get("code") for f in confirm], "(期望 [])")
        say("minor+M4: close   ->", [f.get("code") for f in close], "(期望 [E_IMPACT_HOLD])")
        channels = arch_impact.channel_states(root, events)
        available = [c["id"] for c in channels if c["available"]]
        say("channels available:", available)
        # 同源反证：说可用的通道必须真的放行它负责的那一项
        if "①" in available:
            say("同源 ①: confirm released ->", not confirm)
        # 可用通道没放行的点，必须仍被挡（不许偷偷放行）
        drawing = arch_impact.check_hold(root, "drawing_register",
                                        drawing_id="DRW-0009", **common)
        say("受影响图纸 drawing_register ->", [f.get("code") for f in drawing],
            "(期望 [E_IMPACT_HOLD])")
        # major 仍挡确认
        support.write_impact(root, level="major", arch_rev=4, affected=affected)
        events2 = support.events(root)
        major = arch_impact.check_hold(root, "milestone_confirm", events=events2,
                                       prd_rev=19, arch_rev=4, milestone="M4")
        say("major: confirm ->", [f.get("code") for f in major], "(期望 [E_IMPACT_HOLD])")


# ---------------------------------------------------------------- W2
def w2() -> None:
    say("== W2 豁免到期 ==")
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        (root / "docs").mkdir()
        (root / "note.md").write_text("path C:\\Users\\someone\\data.txt\n", encoding="utf-8")
        (root / "list.txt").write_text("note.md\n", encoding="utf-8")
        (root / "docs" / "PORTABILITY-EXEMPTIONS.json").write_text(json.dumps({
            "schema": "codist/portability-exemptions@1",
            "entries": [{"path": "note.md", "reason": "督导探针", "due": "2020-01-01"}],
        }, ensure_ascii=False), encoding="utf-8")
        result = run([sys.executable, "-m", "codist.portability", "check",
                      "--root", str(root), "--paths-from", str(root / "list.txt")], REPO)
        text = result.stdout + result.stderr
        say("expired exemption exit:", result.returncode, "(期望 2)")
        say("  含 E_PORT_EXEMPTION_EXPIRED:", "E_PORT_EXEMPTION_EXPIRED" in text)
        say("  真命中未被静默 (E_PORT_PATH):", "E_PORT_PATH" in text)
        # 未过期：命中被冻结，退 0
        (root / "docs" / "PORTABILITY-EXEMPTIONS.json").write_text(json.dumps({
            "schema": "codist/portability-exemptions@1",
            "entries": [{"path": "note.md", "reason": "督导探针", "due": "2099-01-01"}],
        }, ensure_ascii=False), encoding="utf-8")
        fresh = run([sys.executable, "-m", "codist.portability", "check",
                     "--root", str(root), "--paths-from", str(root / "list.txt")], REPO)
        say("active exemption exit:", fresh.returncode, "(期望 0)",
            "| 输出:", (fresh.stdout or fresh.stderr).strip().splitlines()[:1])
        # 坏表：仍未退 3
        (root / "docs" / "PORTABILITY-EXEMPTIONS.json").write_text("{not json", encoding="utf-8")
        broken = run([sys.executable, "-m", "codist.portability", "check",
                      "--root", str(root), "--paths-from", str(root / "list.txt")], REPO)
        say("broken table exit:", broken.returncode, "(期望 3)",
            "|", (broken.stderr or broken.stdout).strip().splitlines()[:1])


# ---------------------------------------------------------------- W3
def w3() -> None:
    say("== W3 能力基线迁回 ==")
    baseline, error = checklist.load_baseline(REPO)
    frozen = {item["capability"]: item for item in baseline}
    wanted = [
        "cli:codist.__main__", "cli:codist.__main__#init", "cli:codist.next",
        "cli:codist.next#opt:--preflight", "cli:codist.next#opt:--json",
        "cli:codist.prd#confirm", "cli:codist.claims#opt:--reset",
        "cli:codist.impact#prd-candidates",
    ]
    say("baseline items:", len(frozen), "error:", repr(error))
    say("8 项全在基线:", all(item in frozen for item in wanted))
    source = (REPO / "src" / "codist" / "checklist.py").read_text(encoding="utf-8")
    say("代码里派生清单已删:", "M5_DERIVED_CAPABILITIES" not in source
        and "_with_derived_items" not in source)
    inventory = checklist.enumerate_inventory(REPO)
    claims = checklist.repo_capability_claims(REPO)
    real = checklist.unclaimed_capabilities(inventory, set(frozen), claims)
    say("真实 inventory:", len(inventory), "未认领:", len(real), "(期望 0)")
    probes = ["cli:codist.next#check", "cli:codist.__main__#frobnicate", "cli:codist.next_extra"]
    fabricated = checklist.unclaimed_capabilities(inventory + probes, set(frozen), claims)
    hits = [f["path"] for f in fabricated if any(p in f["path"] for p in probes)]
    say("伪造能力被拒:", len(hits), hits)


# ---------------------------------------------------------------- W4
def w4() -> None:
    say("== W4 claims --reset 确认值 ==")
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        directory = root / "reqdiscuss" / "demo"
        directory.mkdir(parents=True)
        (directory / "doc.md").write_text("# demo\n\n## 一\n\n- 必须记录判定。\n",
                                          encoding="utf-8")
        target = directory / "claims.json"
        target.write_text(json.dumps({"schema": "codist/source-claims@1",
                                      "claims": {"demo/doc#01#c01": {
                                          "verdict": "prd", "target": "REQ-01",
                                          "digest": "keep-me"}}},
                                     ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        before = hashlib.sha256(target.read_bytes()).hexdigest()
        bad = run([sys.executable, "-m", "codist.claims", "init", "--project", str(directory),
                   "--reset", "x", "--write"], REPO)
        say("reset x exit:", bad.returncode, "(期望 2) | 首行:",
            (bad.stderr or bad.stdout).strip().splitlines()[:1])
        say("  拒绝后字节不变:", hashlib.sha256(target.read_bytes()).hexdigest() == before)
        good = run([sys.executable, "-m", "codist.claims", "init", "--project", str(directory),
                    "--reset", "operator@2026-11-07:supervisor-probe", "--write"], REPO)
        say("reset operator@… exit:", good.returncode, "(期望 0)")
        say("  回显确认值:", "operator@2026-11-07:supervisor-probe" in (good.stdout + good.stderr))


if __name__ == "__main__":
    for step in (w1, w2, w3, w4):
        try:
            step()
        except Exception as exc:  # 探针自身失败也要留痕
            say(f"!! {step.__name__} 探针异常：{type(exc).__name__}: {exc}")
        say("")
    target = Path(r"F:\codist\dispatch\PRE-M6\supervisor-probe.txt")
    target.write_text("\n".join(OUT) + "\n", encoding="utf-8")
    print("\n".join(OUT))
