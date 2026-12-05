from pathlib import Path

p = Path("tests/test_negative_cli.py")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "import subprocess\nimport sys\nimport unittest\n",
    "import json\nimport shutil\nimport subprocess\nimport sys\nimport tempfile\nimport unittest\n",
    1,
)
old = '''    # ---------------------------------------------------------------- clean install
    def test_install_clean_env_has_no_skips(self) -> None:'''
new = '''    # ---------------------------------------------------------------- ledger_core edges
    def test_plan_check_missing_segment_is_coded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            shutil.copytree(ROOT / "tests/fixtures/stale-plan", root)
            (root / "ledger/current.jsonl").unlink()
            self.assert_code(
                cli("-m", "codist.plan", "--check", "--root", str(root)),
                "E_SEGMENT_TAMPERED",
                stdout=False,
            )

    def test_milestones_check_tampered_chain_is_coded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            shutil.copytree(ROOT / "tests/fixtures/audit/stale-prd", root)
            path = root / "ledger/current.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            event = json.loads(lines[0])
            event["hash"] = "0" * 64
            lines[0] = json.dumps(
                event, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
            path.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
            self.assert_code(
                cli("-m", "codist.milestones", "check", "--root", str(root)),
                "E_SEGMENT_TAMPERED",
                stdout=False,
            )

    # ---------------------------------------------------------------- clean install
    def test_install_clean_env_has_no_skips(self) -> None:'''
assert old in s
s = s.replace(old, new, 1)
old2 = '''        self.assertIn("test_editable_install_then_plan_write_and_check", out)
        self.assertIn("test_plan_check_is_green", out)
        self.assertIn(" ... ok", out)'''
new2 = '''        lines = out.splitlines()
        for name in (
            "test_editable_install_then_plan_write_and_check",
            "test_plan_check_is_green",
        ):
            self.assertTrue(
                any(name in line and line.rstrip().endswith("ok") for line in lines),
                f"{name} 必须单独以 ... ok 收尾，实际输出没有这一行",
            )'''
assert old2 in s
s = s.replace(old2, new2, 1)
p.write_text(s, encoding="utf-8")
print("patched")
