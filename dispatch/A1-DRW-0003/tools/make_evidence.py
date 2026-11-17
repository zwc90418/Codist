"""把临时副本的全量/全检输出整理成 run/03、run/04 证据文件（带来源头）。"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "dispatch" / "A1-DRW-0003" / "run"


def main() -> int:
    suite = (RUN / "full" / "06-unregistered-suite.out").read_text(encoding="utf-8-sig")
    (RUN / "03-unittest-all.out").write_text(
        "# NOTE: run in %TEMP%\\codist-a1-6-unreg（真仓快照，rev17 尚未注册）\n"
        "# cmd: py -m unittest discover -s tests -t .\n"
        "# exit: 1\n" + suite,
        encoding="utf-8",
    )
    full = (RUN / "full" / "01-full.out").read_text(encoding="utf-8-sig")
    (RUN / "04-full-copy.out").write_text(
        "# NOTE: run in %TEMP%\\codist-a1-6-final（含 .git 的副本）\n"
        "# cmd: py -m codist.drawing check --stage full drawings/DRW-0003.md\n"
        "# exit: 0\n" + full,
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
