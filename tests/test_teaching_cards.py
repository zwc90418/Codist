"""Offline evidence for AC-192 through the scaffold and doctor CLIs."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from difflib import unified_diff
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from codist import doctor, drawing, drawing_schema, next as codist_next, review_model, scaffold
from codist.declarations import DECLARATION_KEYS, LATEST_SCHEMA, SCHEMA_VERSIONS, V7_OPTIONAL_KEYS
from tests import change_support


ROOT = Path(__file__).resolve().parents[1]


def _run(main, *args):
    stdout, stderr = StringIO(), StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        try:
            code = main(list(map(str, args)))
        except SystemExit as exc:
            code = exc.code
    return code, stdout.getvalue(), stderr.getvalue()


def _fill_slots(slots, business):
    for key, value in slots.items():
        if key not in business:
            continue
        if isinstance(value, dict) and value:
            _fill_slots(value, business[key])
        elif value in (None, "", [], {}):
            slots[key] = deepcopy(business[key])


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


class TeachingCards(unittest.TestCase):
    def test_skeleton_matches_authoritative_schema(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            prd = change_support.seed_project(root)
            business = change_support.base_block(prd)
            artifact = f"{business['drawing_id']}.rev{business['revision']}.md"
            out = root / "drawing.skeleton"
            args = ("skeleton", "--root", root, "--drawing", artifact, "--out", out)
            code, stdout, stderr = _run(scaffold.main, *args)
            print(f"scaffold skeleton exit={code}")
            self.assertEqual(code, 0, f"scaffold must generate a fillable skeleton: {stdout}{stderr}")

            envelope = json.loads(out.read_text(encoding="utf-8"))
            candidate = envelope["drawing"]
            self.assertEqual(list(candidate), sorted(drawing_schema.TOP_REQUIRED))
            self.assertEqual(set(candidate["tasks"][0]), set(drawing_schema.TASK_REQUIRED))
            self.assertEqual(envelope["task_declaration_keys"], sorted(DECLARATION_KEYS.keys() | V7_OPTIONAL_KEYS.keys()))
            self.assertEqual(SCHEMA_VERSIONS[candidate["schema"]], LATEST_SCHEMA)
            self.assertEqual(candidate["prd"], business["prd"])
            self.assertEqual(candidate["architecture"]["arch"], business["architecture"]["arch"])
            self.assertEqual(candidate["tasks"][0]["traces"]["prd"], candidate["prd"])
            facts = codist_next.collect_facts(root)
            self.assertEqual(envelope["stage"], codist_next.recommendation(facts)["stage"])
            self.assertEqual(envelope["mode"], review_model.axes(root, "drawing", artifact)["mode"])

            before = _json(candidate)
            self.assertEqual(_run(scaffold.main, *args[:-1], root / "repeat.skeleton")[0], 0)
            self.assertEqual((root / "repeat.skeleton").read_bytes(), out.read_bytes())
            self.assertEqual(_run(scaffold.main, *args)[0], 2)
            self.assertEqual((root / "repeat.skeleton").read_bytes(), out.read_bytes())
            existing = root / "registered.md"
            existing.write_bytes(b"registered fixture\n")
            stream = existing.with_name(existing.name + ":review.skeleton")
            self.assertEqual(_run(scaffold.main, *args[:-1], stream)[0], 2)
            self.assertEqual(existing.read_bytes(), b"registered fixture\n")
            self.assertFalse(stream.exists())
            _fill_slots(candidate, business)
            _fill_slots(candidate["tasks"][0], business["tasks"][0])
            path = change_support.write_candidate(root, candidate)
            code, stdout, stderr = _run(drawing.main, "check", path, "--root", root, "--stage", "list", "--json")
            print(f"drawing check --stage list exit={code}: {stdout}{stderr}".rstrip())
            self.assertEqual(code, 0, stdout + stderr)
            print(f".skeleton prefill: {envelope['mode']=}, {envelope['stage']=}, "
                  f"{candidate['schema']=}, {candidate['prd']=}, {candidate['architecture']['arch']=}")
            print("\n".join(unified_diff(before.splitlines(), _json(candidate).splitlines(),
                                         "generated.skeleton:drawing", "minimal-fill", lineterm="", n=0)))

    def test_worker_card_limits_content_and_safety_valve(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "worker").mkdir()
            for source in sorted((ROOT / "worker").glob("*.md")):
                (root / "worker" / source.name).write_bytes(source.read_bytes())
            args = ("--root", root, "--worker-cards", "--json")
            code, stdout, stderr = _run(doctor.main, *args)
            self.assertEqual(code, 0, stdout + stderr)
            self.assertEqual(json.loads(stdout), [])

            path = root / "worker/code.md"
            good = path.read_text(encoding="utf-8")
            at_line_limit = good + "\n" * (60 - len(good.splitlines()))
            pit_count = sum(line.startswith("- ") for line in good.split("## 实证坑\n", 1)[1].splitlines())
            at_pit_limit = good + "- 附加坑\n" * (5 - pit_count)
            for boundary in (at_line_limit, at_pit_limit):
                path.write_text(boundary, encoding="utf-8")
                self.assertEqual(_run(doctor.main, *args)[0], 0)
            safety = next(line for line in good.splitlines() if line.startswith("安全阀："))
            command = "`{python} -m codist.next --json`"
            cases = (
                ("首段安全阀", (good.replace("同一门禁连续修 2 次未解或触及越权即停手并 propose，交督导裁定。", ""),
                            good.replace(safety, safety + "\n遇到越权仍可自主继续。"),
                            good.replace(safety + "\n\n", safety + "\n\u3000\n")),
                 "E_FIELD_MISSING"),
                ("超过 60 行", (at_line_limit + "\n",), "E_FIELD_OUT_OF_RANGE"),
                ("禁止写集红线", (good.replace("禁止写集红线", "其它约定"),), "E_FIELD_MISSING"),
                ("标准四步", (good.replace(command, command.replace("--json", "--no-such-option")),
                          good.replace(command, f"跳过 <!-- {command} -->"),
                          good.replace("## 标准四步命令流", "<!--\n## 标准四步命令流").rstrip() + " -->\n",
                          good.replace("\n\n## 标准四步命令流",
                                       "<details><summary>Notes</summary>\n\n## 标准四步命令流")),
                 "E_FIELD_OUT_OF_RANGE"),
                ("超过 5 条实证坑", (at_pit_limit + "- 第六条坑\n",), "E_FIELD_OUT_OF_RANGE"),
            )
            for label, variants, error in cases:
                with self.subTest(violation=label):
                    for text in variants:
                        self.assertNotEqual(text, good)
                        path.write_text(text, encoding="utf-8")
                        code, stdout, stderr = _run(doctor.main, *args)
                        self.assertEqual(code, 2, stdout + stderr)
                        findings = json.loads(stdout)
                        self.assertEqual([item["code"] for item in findings], [error], findings)
                        self.assertRegex(findings[0]["path"], r"^worker/code\.md:[1-9][0-9]*$")
                        self.assertTrue(findings[0]["fix"])
                        print(f"{label} exit={code}: {json.dumps(findings[0], ensure_ascii=False)}")

            self.assertEqual((doctor.SLICE_MAX_LINES, doctor.ROUTER_MAX_LINES), (200, 50))
            with patch.dict(os.environ, {"DSH_HOME": ""}):
                code, stdout, stderr = _run(doctor.main, "--root", root, "--json", "--credentials",
                                            ROOT / "tests/fixtures/dsh/credentials.yaml")
            self.assertEqual(code, 2, stdout + stderr)
            self.assertEqual(json.loads(stdout)["worker_cards"], findings)
