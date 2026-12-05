"""Run a read-only Codex review from outside the target sandbox."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

DEFAULT_MODEL = "gpt-6.2-astra"


class InputParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.exit(2, f"E_INPUT: {message}\n")


def validate(root: Path, prompt: Path, out: Path) -> None:
    if not root.is_dir():
        raise ValueError(f"--root is not an existing directory: {root}")
    if not prompt.is_file():
        raise ValueError(f"--prompt is not an existing file: {prompt}")
    if out.is_dir():
        raise ValueError(f"--out is a directory: {out}")
    for parent in out.parents:
        if parent.is_dir():
            return
        if parent.exists():
            break
    raise ValueError(f"--out cannot have a directory at {out.parent}")


def resolve_codex() -> str:
    for name in ("codex.cmd", "codex.exe", "codex"):
        executable = shutil.which(name)
        if executable is not None:
            return str(Path(executable).absolute())
    raise FileNotFoundError("codex executable not found")


def build_argv(
    root: Path, out: Path, add_dirs: list[Path], model: str = DEFAULT_MODEL, codex: str = "codex",
) -> list[str]:
    argv = [
        codex, "exec", "-m", model, "-c", "model_reasoning_effort=high",
        "-s", "read-only", "--skip-git-repo-check", "-C", str(root),
    ]
    for directory in add_dirs:
        argv.extend(("--add-dir", str(directory)))
    argv.extend(("-o", str(out), "-"))
    return argv


def main(argv: list[str] | None = None) -> int:
    parser = InputParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--prompt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--add-dir", type=Path, action="append", default=[])
    parser.add_argument("--model", default=DEFAULT_MODEL, help="review model (default: %(default)s)")
    parser.add_argument("--dry-run", action="store_true", help="print argv without running Codex")
    args = parser.parse_args(argv)

    try:
        root = args.root.resolve()
        out = args.out.resolve()
        add_dirs = [directory.resolve() for directory in args.add_dir]
        validate(root, args.prompt, out)
        if not args.dry_run:
            prompt_bytes = args.prompt.read_bytes()
            out.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"E_INPUT: {error}", file=sys.stderr)
        return 2

    try:
        command = build_argv(root, out, add_dirs, args.model, codex=resolve_codex())
        if args.dry_run:
            print(json.dumps(command))
            return 0
        return subprocess.run(command, input=prompt_bytes, check=False).returncode
    except OSError as error:
        print(f"E_EXEC: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
