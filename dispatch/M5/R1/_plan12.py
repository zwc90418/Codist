"""Supervisor-only: re-pin the milestone draft to PRD rev21 / ARCH rev6."""

from __future__ import annotations

from pathlib import Path

PAIRS = (
    (
        '"rev": 20,\n    "hash": "ed135ca59b4036a7fb338a3cd58d8043bd5cfb1dafc09dbf218c7ef2b26489fa"',
        '"rev": 21,\n    "hash": "e3570cc6ad51c21d0fc42e71cf8c67be9a988e142dae2a3c6d063f32d85ec4a5"',
    ),
    (
        '"id": "ARCH-0001",\n    "rev": 5,\n    "hash": "143157c100b65707176dd4c0dbbb276623e92fe33278ba0d27b93da34ecec7bc"',
        '"id": "ARCH-0001",\n    "rev": 6,\n    "hash": "be5747d80b94d882bcf529984bca7cc469552a57d19671695646fc11b17e01c7"',
    ),
)


def main() -> int:
    path = Path("docs/MILESTONES.draft.md")
    text = path.read_text(encoding="utf-8")
    for old, new in PAIRS:
        if text.count(old) != 1:
            print("unexpected occurrences", text.count(old), old[:40])
            return 1
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("re-pinned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
