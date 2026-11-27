"""Register DRW-0028 rev3: placeholder + staged amend (created files temporarily parked outside the repo)."""
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist.review_placeholder import make_placeholder  # noqa: E402

DIGEST = "ec09438a69f7d7ffcaf371cdfc064f0287e763b017f63681113d908520c4e5ca"
AT = "2026-11-27T01:05:00+08:00"
placeholder = root / "reviews/DRW-0028.rev3.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0028", 3, DIGEST,
    reason="M9b-3 rev3：T01 把预览与派工的 L1/L2 投影并成同一规则（tier 投影补待投影任务参数），写集扩到 ledger_view",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

stage = Path("F:/codist-stage-20261127-0105")
stage.mkdir(parents=True, exist_ok=True)
parked = [root / "src/codist/supervisor_preview.py", root / "tests/test_supervisor_preview.py"]
saved = []
try:
    for path in parked:
        target = stage / path.name
        if target.exists():
            raise SystemExit(f"stage already occupied: {target}")
        shutil.move(str(path), str(target))
        saved.append((target, path))
    print("staged out:", [str(p.relative_to(root)) for p in parked])
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
                           "--of", "2", "--now", "2026-11-27T01:10:00+08:00", "--json",
                           "dispatch/M9/DRAW-M9B/DRW-0028.draft.md"],
                          cwd=root, capture_output=True, text=True, encoding="utf-8")
    print("exit", proc.returncode)
    print((proc.stdout or "")[-4000:])
    print((proc.stderr or "")[-1500:], file=sys.stderr)
finally:
    for target, path in saved:
        shutil.move(str(target), str(path))
    print("restored:", [str(p.relative_to(root)) for p in parked])
