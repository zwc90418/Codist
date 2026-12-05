"""DRW-0016/T02 的证据运行器：逐条跑命令、落 ``run/NN-*.out``、把结果追加进 ``gates.log``。

硬规矩 4：``gates.log`` 只许命令/工具追加，每条非 ``ANNOTATION`` 行都带退出码与输出文件的
sha256；``ANNOTATION`` 不写精确时刻。

用法（仓库根，Windows，Python 3.12）::

    py dispatch/DRW-0016/T02/run_gates.py            # 跑 01–10
    py dispatch/DRW-0016/T02/run_gates.py 11         # 只跑副本里的 C-04

``11`` 只在仓库副本里跑：``C-04`` 会往账本追加 ``prd.resigned`` 并改写夹具，不能碰真实仓库。
副本路径由环境变量 ``T02_COPY`` 给出，缺省 ``%TEMP%\\t02-copy``。
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "dispatch" / "DRW-0016" / "T02"
RUN = BASE / "run"
LOG = RUN / "gates.log"

#: ``(编号, 名字, argv)``；argv 里的 ``{python}`` 由 sys.executable 替换。
STEPS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("01", "review-record",
     ("-m", "unittest", "tests.test_audit_fixes.ReviewRecord", "-v")),
    ("02", "sign-identity",
     ("-m", "unittest", "tests.test_audit_fixes.SignIdentity", "-v")),
    ("03", "probe",
     ("-m", "unittest", "tests.prd.check_file.negative.probe", "-v")),
    ("04", "prd-stage-list",
     ("-m", "codist.prd", "check", "prd/PRD-0001.md", "--stage", "list")),
    ("05", "unittest-all",
     ("-m", "unittest", "discover", "-s", "tests", "-t", ".")),
    ("06", "drawing16",
     ("-m", "codist.drawing", "check", "drawings/DRW-0016.md", "--stage", "list")),
    ("07", "prd",
     ("-m", "codist.prd", "check", "prd/PRD-0001.md")),
    ("08", "plan",
     ("-m", "codist.plan", "--check")),
    ("09", "claims",
     ("-m", "codist.claims", "check")),
    ("10", "registry",
     ("-m", "codist.drawing", "registry", "rebuild", "--check")),
)
#: 输出文件名与上面一一对应（out 文件比编号多描述，便于人读）。
OUT = {
    "01": "01-review-record.out",
    "02": "02-sign-identity.out",
    "03": "03-probe.out",
    "04": "04-prd-stage-list.out",
    "05": "05-unittest-all.out",
    "06": "06-drawing16.out",
    "07": "07-prd.out",
    "08": "08-plan.out",
    "09": "09-claims.out",
    "10": "10-registry.out",
    "11": "11-resign-copy.out",
}
#: 命令在 receipt/gates.log 里逐字保留的形态（``py`` 是入口约定，不是 sys.executable）。
DISPLAY = {number: f"py {' '.join(argv)}" for number, _, argv in STEPS}
DISPLAY["11"] = "py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md"


def _env(root: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((root / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _append(lines: str) -> None:
    RUN.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(lines)


def _header() -> None:
    if LOG.exists():
        return
    _append(
        "ANNOTATION base=dispatch/DRW-0016/T02; out paths below are relative to base; "
        "env PYTHONPATH=src PYTHONIOENCODING=utf-8 PYTHONUTF8=1\n"
        "ANNOTATION append-only: every non-ANNOTATION line is written by run_gates.py with "
        "the process exit code and the sha256 of the output file\n"
        "ANNOTATION C-04（11 行）只在仓库副本里跑：它会往账本追加 prd.resigned 并改写夹具；"
        "复制时排除 .git 与 __pycache__，路径相对副本根，等价同一条命令\n"
    )


def _run_step(number: str, name: str, argv: tuple[str, ...], *,
              cwd: Path, root: Path, extra: str = "",
              out_name: str | None = None, display: str | None = None) -> int:
    out = RUN / (out_name or OUT[number])
    RUN.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as stream:
        completed = subprocess.run(
            [sys.executable, *argv],
            cwd=str(cwd), env=_env(root),
            stdout=stream, stderr=subprocess.STDOUT, check=False,
        )
    _append(
        f"{number} {name} exit={completed.returncode} out=run/{out.name} "
        f"sha256={_sha256(out)}{extra} cmd={display or DISPLAY[number]}\n"
    )
    return completed.returncode


def main(argv: list[str]) -> int:
    only = argv[0] if argv else ""
    _header()
    failures: list[str] = []
    if only == "":
        for number, name, command in STEPS:
            code = _run_step(number, name, command, cwd=ROOT, root=ROOT)
            print(f"{number} {name} exit={code}")
            if code != 0:
                failures.append(number)
    if only == "rerun":
        # ``py run_gates.py rerun "<说明>" 01 05``：只重跑点名的步骤，先追加一条 ANNOTATION。
        _append(f"ANNOTATION {argv[1]}\n")
        for number in argv[2:]:
            _, name, command = next(step for step in STEPS if step[0] == number)
            code = _run_step(number, name, command, cwd=ROOT, root=ROOT)
            print(f"{number} {name} exit={code}")
            if code != 0:
                failures.append(number)
    if only in ("11", "11b", "11idem"):
        copy = Path(os.environ.get("T02_COPY") or (Path(os.environ["TEMP"]) / "t02-copy"))
        if not (copy / "src" / "codist").is_dir():
            print(f"E_INPUT: 副本不存在或不是仓库副本：{copy}", file=sys.stderr)
            failures.append("11")
        else:
            if only == "11b":
                _append(
                    "ANNOTATION 11 行是在已经跑过一次 --resign 的副本上产生的（输出为幂等重放"
                    "「已确认（未改动）」）；11b 是**新鲜副本**上的首次重签，11b 行与"
                    " run/11-resign-copy.out 的文件 sha256 以本行为准。11 行所指输出已被 11b 覆盖，"
                    "其内容可用 `py run_gates.py 11idem` 在同一副本上幂等重放复核（见 11idem 行）\n"
                )
            code = _run_step(
                only, "resign-copy",
                ("-m", "codist.prd", "confirm", "--resign",
                 "tests/fixtures/audit/resign/PRD-0001.md"),
                cwd=copy, root=copy, extra=f" cwd_copy={copy}",
                out_name=("11-resign-copy.idempotent.out" if only == "11idem"
                          else "11-resign-copy.out"),
                display=DISPLAY["11"],
            )
            print(f"{only} resign-copy exit={code} (copy={copy})")
            if code != 0:
                failures.append(only)
    return 0 if not failures else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
