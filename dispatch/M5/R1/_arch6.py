"""Supervisor-only: bump ARCH-0001 to rev6 and re-pin to PRD rev21."""

from __future__ import annotations

from pathlib import Path

OLD = (
    '  "revision": 5,\n'
    '  "title": "codist 的系统架构（rev5：跟随 PRD rev20）",\n'
    '  "prd": {\n'
    '    "id": "PRD-0001",\n'
    '    "rev": 20,\n'
    '    "hash": "ed135ca59b4036a7fb338a3cd58d8043bd5cfb1dafc09dbf218c7ef2b26489fa"\n'
)
NEW = (
    '  "revision": 6,\n'
    '  "title": "codist 的系统架构（rev6：跟随 PRD rev21）",\n'
    '  "prd": {\n'
    '    "id": "PRD-0001",\n'
    '    "rev": 21,\n'
    '    "hash": "e3570cc6ad51c21d0fc42e71cf8c67be9a988e142dae2a3c6d063f32d85ec4a5"\n'
)


def main() -> int:
    path = Path("arch/ARCH-0001.md")
    text = path.read_text(encoding="utf-8")
    if text.count(OLD) != 1:
        print("unexpected occurrences", text.count(OLD))
        return 1
    path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("patched")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
