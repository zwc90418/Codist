"""只读收集 T03 收据要贴的两组对照，不写仓库产物。

1. 规则四态：OK / STALE / DRIFT / MISSING 各跑一次 ``codist.rules check``（OK 用
   ``tests/fixtures/rules/agents-only`` 的**临时副本**，注入后核对；仓库内夹具不变）；
2. 两次生成字节对照：``plan --stdout`` 跑两次取 **原始字节** 的 sha256，并与
   ``docs/PROGRESS.md`` 的字节比（codex r1 P2：不许比较归一化后的文本）。

用法（仓库根）：``py dispatch/DRW-0019/T03/run/receipt_facts.py``
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FIXTURES = ROOT / "tests" / "fixtures"
PY = ["py"]


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _run(args: list[str]) -> subprocess.CompletedProcess[bytes]:
    # 二进制捕获：--stdout 的换行不许被 text=True 的通用换行翻译改掉。
    return subprocess.run(
        PY + args, cwd=ROOT, env=_env(), capture_output=True, timeout=120, check=False,
    )


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _first_line(done: subprocess.CompletedProcess[bytes]) -> str:
    raw = done.stderr or done.stdout
    return raw.decode("utf-8", errors="replace").splitlines()[0] if raw else ""


def main() -> int:
    print("== 规则四态 ==")
    with tempfile.TemporaryDirectory() as name:
        project = Path(name) / "project"
        shutil.copytree(FIXTURES / "rules" / "agents-only", project)
        inject = _run(["-m", "codist.doctor", "--rules", "--confirmed", "--root", str(project)])
        print(f"[OK] inject exit={inject.returncode}")
        for line in (inject.stdout + inject.stderr).decode("utf-8", "replace").splitlines():
            print(f"     {line}")
        ok = _run(["-m", "codist.rules", "check", "--root", str(project)])
        print(f"[OK] rules check exit={ok.returncode}")
        for line in ok.stdout.decode("utf-8", "replace").splitlines():
            print(f"     {line}")

    for state, relative in (
        ("STALE", "stale"),
        ("DRIFT", "missing-version"),
        ("MISSING", "none"),
    ):
        done = _run(["-m", "codist.rules", "check", "--root",
                     str(FIXTURES / "rules" / relative)])
        print(f"[{state}] exit={done.returncode} first={_first_line(done)}")

    print("\n== 两次生成字节对照（原始字节） ==")
    first = _run(["-m", "codist.plan", "--stdout"])
    second = _run(["-m", "codist.plan", "--stdout"])
    on_disk = (ROOT / "docs" / "PROGRESS.md").read_bytes()
    print(f"run1 exit={first.returncode} sha256={_digest(first.stdout)}")
    print(f"run2 exit={second.returncode} sha256={_digest(second.stdout)}")
    print(f"run1 == run2: {first.stdout == second.stdout}")
    print(f"docs/PROGRESS.md sha256={_digest(on_disk)}")
    print(f"run1 bytes == docs/PROGRESS.md: {first.stdout == on_disk}")

    print("\n== skill 行数与引用数 ==")
    skills = _run(["-m", "codist.doctor", "--skills"])
    print(f"exit={skills.returncode}")
    for line in skills.stdout.decode("utf-8", "replace").splitlines():
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
