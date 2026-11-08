"""T01 收据演示：同一成品两次收口的收据逐字节对照 + 失败变体点名 case。

只读仓库、只在系统临时目录建夹具；把结果写进 stdout（receipt.md 引用）。
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from tests.test_audit_fixes import _case, _closure_root  # noqa: E402


def check(root: Path) -> subprocess.CompletedProcess:
    env = dict(__import__("os").environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "codist.closure", "check", "--milestone", "M1",
         "--root", str(root), "--json"],
        cwd=str(ROOT), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120, check=False,
    )


with tempfile.TemporaryDirectory() as tmp:
    root = _closure_root(tmp, [
        _case("c2", "{python} -c open('run.log','a').write('c2')"),
        _case("c1", "{python} -c open('run.log','a').write('c1')"),
    ])
    first, second = check(root), check(root)
    print("run1 exit:", first.returncode)
    print("run2 exit:", second.returncode)
    print("stdout 逐字节相同:", first.stdout == second.stdout)
    data = json.loads(first.stdout)
    print("evidence_digest:", data["digest"])
    print("content_digest:", data["content_digest"])
    for entry in data["evidence"]:
        if entry.get("kind") in ("setup", "case"):
            print("receipt:", json.dumps(entry, ensure_ascii=False, sort_keys=True))
    print("声明顺序 == 收据顺序:", [e["id"] for e in data["evidence"]
                                   if e.get("kind") == "case"] == ["AC-01/c2", "AC-01/c1"])
    print("case 副作用 run.log:", (root / "run.log").read_text(encoding="utf-8"))

with tempfile.TemporaryDirectory() as tmp:
    root = _closure_root(tmp, [
        _case("c1", "{python} -c exit(0)"),
        _case("c2", "{python} -c exit(3)"),
        _case("c3", "{python} -m codist.closure confirm --milestone M1"),
    ])
    failed = check(root)
    print("失败变体 exit:", failed.returncode)
    gaps = json.loads(failed.stdout)["gaps"]
    for gap in gaps:
        print("gap:", gap["code"], gap["subject"], "|", gap["detail"])
    print("case 副作用（不应有账本）:", (root / "ledger").exists())
