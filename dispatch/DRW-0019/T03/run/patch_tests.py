"""一次性补丁：把 ``CommandRef.subcommand`` 的测试写法改成多级 ``path``。"""

from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[4] / "tests" / "test_skills_inventory.py"

PAIRS = (
    ('doctor.CommandRef(1, "codist.next", "frobnicate")',
     'doctor.CommandRef(1, "codist.next", ("frobnicate",))'),
    ('doctor.CommandRef(1, "codist.plan", "", ("--frobnicate",))',
     'doctor.CommandRef(1, "codist.plan", (), ("--frobnicate",))'),
    ('doctor.CommandRef(1, "codist.arch", "check")',
     'doctor.CommandRef(1, "codist.arch", ("check",))'),
    ('doctor.CommandRef(1, "codist.arch", "register")',
     'doctor.CommandRef(1, "codist.arch", ("register",))'),
    ('doctor.CommandRef(1, "codist.milestones", "confirm")',
     'doctor.CommandRef(1, "codist.milestones", ("confirm",))'),
    ('doctor.CommandRef(1, "codist.closure", "check", ("--milestone",))',
     'doctor.CommandRef(1, "codist.closure", ("check",), ("--milestone",))'),
    ('doctor.CommandRef(1, "codist.sources", "check", ("--prd",))',
     'doctor.CommandRef(1, "codist.sources", ("check",), ("--prd",))'),
    ('doctor.CommandRef(1, "codist.review_debt", "check")',
     'doctor.CommandRef(1, "codist.review_debt", ("check",))'),
    ('doctor.CommandRef(1, "codist.__main__", "init")',
     'doctor.CommandRef(1, "codist.__main__", ("init",))'),
    ("references[0].subcommand", "references[0].path"),
    ('self.assertEqual(reference.subcommand, "check")',
     'self.assertEqual(reference.path, ("check",))'),
    ('doctor.CommandRef(1, "codist.prd", "check", ("--strict",))',
     'doctor.CommandRef(1, "codist.prd", ("check",), ("--strict",))'),
    ('doctor.CommandRef(1, "codist.prd", "register", ("--strict",))',
     'doctor.CommandRef(1, "codist.prd", ("register",), ("--strict",))'),
    ('doctor.CommandRef(1, "codist.prd", "")',
     'doctor.CommandRef(1, "codist.prd", ())'),
)


def main() -> int:
    source = TARGET.read_text(encoding="utf-8")
    for old, new in PAIRS:
        assert source.count(old) == 1, f"锚点不唯一：{old}"
        source = source.replace(old, new)
    TARGET.write_text(source, encoding="utf-8", newline="\n")
    print("test_skills_inventory.py 已改成 path 元组")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
