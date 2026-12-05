"""DRW-0027 T03 / REQ-171 / AC-197 c2: 首次注册干跑 at 全序时序阻断与矩阵验证。"""

from __future__ import annotations

import copy, json, shutil, tempfile, unittest
from pathlib import Path

from codist import dispatch, dry_run
from codist.drawing_parse import parse_document
from codist.drawing_relations import check_relations
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

ROOT, FIXTURES, REG_AT = Path(__file__).resolve().parents[1], Path(__file__).resolve().parents[1] / "tests" / "fixtures", "2026-11-05T00:00:00.000Z"
BAD_TIMESTAMPS = (
    "", "2026-11-05", "2026-11-05T00:00:00", "2026-11-05T00:00",
    "2026-11-05T00:00:00.\uff11Z", "2026-11-05T00:00:00.000000\uff11Z",
    "2026-11-05T00:00:00.000000aZ", "2026-11-05T25:00:00Z", "not-a-timestamp",
)
_TZ_BASES = (
    ("z", "2026-11-17T16:00", "2026-11-17T15:59", "2026-11-17T16:01", "Z"),
    ("p08m", "2026-11-18T00:00", "2026-11-17T23:59", "2026-11-18T00:01", "+08:00"),
    ("m05m", "2026-11-17T11:00", "2026-11-17T10:59", "2026-11-17T11:01", "-05:00"),
    ("p08", "2026-11-18T00:00", "2026-11-17T23:59", "2026-11-18T00:01", "+08"),
    ("m05", "2026-11-17T11:00", "2026-11-17T10:59", "2026-11-17T11:01", "-05"),
)


def _basic(text: str) -> str:
    return text.replace("-", "").replace(":", "")
def _matrix_cases() -> list[tuple[str, str, bool]]:
    cases: list[tuple[str, str, bool]] = []
    sec_shapes = [
        *((f"ext_{n}", f"{eq}:00", f"{early}:59", ".", tz) for n, eq, early, _, tz in _TZ_BASES),
        *((f"ext_comma_{n}", f"{eq}:00", f"{early}:59", ",", tz) for n, eq, early, _, tz in _TZ_BASES if n in ("z", "p08m", "m05")),
        *((f"basic_{n}", _basic(f"{eq}:00"), _basic(f"{early}:59"), ".", tz.replace(":", "")) for n, eq, early, _, tz in _TZ_BASES if n in ("z", "p08m", "p08")),
        *((f"basic_comma_{n}", _basic(f"{eq}:00"), _basic(f"{early}:59"), ",", tz) for n, eq, early, _, tz in _TZ_BASES if n in ("z", "m05")),
    ]
    for name, eq, early, sep, tz in sec_shapes:
        for w in (0, 1, 3, 6, 7, 9):
            z = "" if w == 0 else sep + "0" * w
            cases.extend(((f"{name}_d{w}_eq", eq + z + tz, False), (f"{name}_d{w}_early1s", early + z + tz, False)))
            if w in (1, 3, 7, 9):
                cases.append((f"{name}_d{w}_late_min", f"{eq}{sep}{'0' * (w - 1)}1{tz}", True))
            if w >= 6:
                cases.append((f"{name}_d{w}_late1us", f"{eq}{sep}000001{'0' * (w - 6)}{tz}", True))
    for n, eq, early, late, tz in _TZ_BASES:
        cases.extend(((f"ext_min_{n}_eq", eq + tz, False), (f"ext_min_{n}_early1m", early + tz, False), (f"ext_min_{n}_late1m", late + tz, True)))
        if n in ("z", "p08"):
            cases.extend(((f"basic_min_{n}_eq", _basic(eq) + tz, False), (f"basic_min_{n}_early1m", _basic(early) + tz, False), (f"basic_min_{n}_late1m", _basic(late) + tz, True)))
    for lbl, pfx, sep, tz in (("ext_min_dot", "2026-11-17T16:00", ".", "Z"), ("ext_min_comma", "2026-11-18T00:00", ",", "+08:00"),
                              ("basic_min_dot", "20261117T1600", ".", "Z"), ("basic_min_comma", "20261117T1600", ",", "Z")):
        cases.extend(((f"{lbl}_d9_eq", f"{pfx}{sep}000000000{tz}", False), (f"{lbl}_d6_late1us", f"{pfx}{sep}000001{tz}", True),
                      (f"{lbl}_d7_late100ns", f"{pfx}{sep}0000001{tz}", True), (f"{lbl}_d9_late1ns", f"{pfx}{sep}000000001{tz}", True)))
    return cases
def _signed_block(at: str = REG_AT) -> dict:
    block, errors = parse_document((FIXTURES / "relations" / "baseline-with-mustnot.md").read_text(encoding="utf-8"))
    assert block is not None and not errors, errors
    result = copy.deepcopy(block)
    result["drawing_id"], result["revision"] = "DRW-9971", 1
    result.pop("confirmation", None)
    result["confirmation"] = {"by": "operator", "at": at, "drawing_hash": drawing_hash(result)}
    return result

def _write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text, encoding="utf-8")

def _write_repo_drawing(root: Path, block: dict) -> None:
    _write_file(root / "drawings" / f"{block['drawing_id']}.md", f"# repo\n\n```codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n")

def _write_dry_run(root: Path, block: dict, header: str, body: str = "# 干跑结论：无缺口\n") -> None:
    _write_file(root / "dispatch" / str(block["drawing_id"]) / "dry-run.md", header + body)

def _write_registry(root: Path, block: dict) -> None:
    entry = {"drawing_id": block["drawing_id"], "revision": block["revision"], "drawing_hash": drawing_hash(block)}
    _write_file(root / "drawings" / "REGISTRY.json", json.dumps({"schema": "codist/drawing-registry@1", "entries": [entry]}))

def _check_findings(block: dict, root: Path, **kwargs: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []; check_relations(block, findings, root, **kwargs); return findings

def _dry_run_findings(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    return [item for item in findings if item["code"].startswith("E_DRY_RUN_")]

def _dry_run_env(root: Path):
    for name in ("drawings", "worker"): (root / name).mkdir()
    src = FIXTURES / "worker"
    for dst, rel in ((root / "drawings" / "DRW-9910.md", "dry-run/drawing.md"), (root / "prompt.md", "dry-run/prompt.md"), (root / "worker" / "default.json", "channels/local.json")):
        shutil.copyfile(src / rel, dst)
    reg_block, findings = parse_document((root / "drawings" / "DRW-9910.md").read_text(encoding="utf-8"))
    assert reg_block is not None and not findings, findings
    def make_spec(did: str, *, readonly: bool = True) -> dispatch.DispatchSpec:
        return dispatch.parse_spec({
            "schema": dispatch.SCHEMA, "dispatch_id": did, "kind": "worker", "target": "DRW-9910/T01", "timeout_s": 30,
            "prompt": {"path": "prompt.md"}, "runner": {"channel": "local", "vendor": "offline", "model": "dry-run-fixture", "readonly": readonly},
            "worker_type": "code", "artifact_kind": "drawing", "stage": "drawing", "drawing_id": "DRW-9910", "drawing_revision": 1,
        }, root)
    return reg_block, make_spec, (lambda spec, ws: dispatch.RawResult(0, json.dumps({"gaps": []})))

def _produce_and_check(root: Path, reg_block: dict, make_spec, runner, did: str, dry_at: str) -> list[dict[str, str]]:
    dry_run.run(root, make_spec(did), at=dry_at, runner=runner)
    assert f"at: {dry_at}\n".encode("utf-8") in (root / "dispatch" / "DRW-9910" / "dry-run.md").read_bytes()
    return _check_findings(reg_block, root)


class DryRunTimestampGate(unittest.TestCase):
    def _assert_blocked(self, findings: list[dict[str, str]], code: str = "E_DRY_RUN_OPEN", contains: str = "") -> None:
        self.assertTrue(any(i["code"] == code and i["severity"] == "block" and contains in i["message"] for i in findings), findings)

    def test_dry_run_at_after_registration_is_blocked(self) -> None:
        block, digest, long_f = _signed_block(at=REG_AT), drawing_hash(_signed_block(at=REG_AT)), "1" * 4307
        late_ats = (
            ("1s_utc", "2026-11-05T00:00:01Z"), ("1d_utc", "2026-11-06T00:00:00Z"), ("basic_utc", "20261105T000001Z"),
            ("basic_tz", "20261105T080001+0800"), ("min_utc", "2026-11-05T00:01+00:00"), ("min_hour_tz", "2026-11-05 08:01+08"),
            ("plus08", "2026-11-05T08:00:01+08:00"), ("hour_tz", "2026-11-05T08:00:01+08"), ("minus05", "2026-11-04T19:00:01-05:00"),
            ("usec", "2026-11-05T00:00:00.000001Z"), ("d7_100ns", "2026-11-05T00:00:00.0000001Z"), ("d9_1ns", "2026-11-05T00:00:00.000000001Z"),
            ("d9_comma", "2026-11-05T08:00:00,000000001+08:00"), ("d13_tail", "2026-11-05T00:00:00.0000000000001Z"),
            ("tz_sub_neg", "2026-11-05T00:00:00-00:00:00.0000001"), ("tz_60m_late", "2026-11-05T01:00:00.000000001+00:60"),
            ("long_frac_late", f"2026-11-05T00:00:00.{long_f}1+00:00:00.{long_f}"),
            ("comma_frac", "2026-11-05T00:00:00,1Z"), ("year_9999", "9999-12-31T23:59:59-01:00"),
        )
        headers = [(lbl, f"drawing_hash: {digest}\nat: {at}\n") for lbl, at in late_ats] + [
            ("mixed_early_late", f"drawing_hash: {digest}\nat: 2026-11-04T23:00:00Z\nat: 2026-11-05T00:00:00.0000001Z\n"),
        ]
        for lbl, hdr in headers:
            with self.subTest(case=lbl), tempfile.TemporaryDirectory() as tmp:
                _write_repo_drawing(Path(tmp), block); _write_dry_run(Path(tmp), block, hdr); self._assert_blocked(_check_findings(block, Path(tmp)), contains="晚于注册时刻")

    def test_producer_consumer_timestamp_matrix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg_block, make_spec, runner = _dry_run_env(Path(tmp))
            for idx, (lbl, dry_at, expect_late) in enumerate(_matrix_cases()):
                with self.subTest(case=lbl, at=dry_at):
                    findings = _produce_and_check(Path(tmp), reg_block, make_spec, runner, f"D-m-{idx}", dry_at)
                    self._assert_blocked(findings, contains="晚于注册时刻") if expect_late else self.assertEqual(_dry_run_findings(findings), [])

    def test_dry_run_at_before_or_equal_registration_passes(self) -> None:
        long_f = "1" * 4307
        extra_ok = (
            ("hour_only_z", "2026-11-17T16Z"), ("week_date_z", "2026-W47-2T16:00:00Z"), ("dot_sep_basic", "20261117.160000Z"),
            ("tz_sub_cancel", "2026-11-17T16:00:00.0000001+00:00:00.0000001"), ("tz_60m_eq", "2026-11-17T17:00:00+00:60"),
            ("long_frac_eq", f"2026-11-17T16:00:00.{long_f}+00:00:00.{long_f}"), ("early_1ns", "2026-11-17T15:59:59.999999999Z"),
            ("year_0001_early", "0001-01-01T00:00:00+01:00"), ("line_sep_u2028", "2026-11-17\u202816:00:00Z"), ("ext_min_space_tz", "2026-11-18 00:00+08"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            reg_block, make_spec, runner = _dry_run_env(Path(tmp))
            for idx, (lbl, dry_at) in enumerate(extra_ok):
                with self.subTest(case=lbl, at=dry_at):
                    self.assertEqual(_dry_run_findings(_produce_and_check(Path(tmp), reg_block, make_spec, runner, f"D-ok-{idx}", dry_at)), [])

    def test_explicit_now_and_invalid_confirmation_at_fail_closed(self) -> None:
        block, unsigned = _signed_block(at="2026-11-10T00:00:00Z"), _signed_block(at="2026-11-10T00:00:00Z")
        unsigned.pop("confirmation", None)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); _write_repo_drawing(root, block); _write_dry_run(root, block, f"drawing_hash: {drawing_hash(block)}\nat: 2026-11-05T00:00:00.123456789Z\n")
            for late_now in (REG_AT, "2026-11-05T00:00:00.123456788Z", "20261105T000000.123456Z"):
                self._assert_blocked(_check_findings(block, root, now=late_now), contains="晚于注册时刻")
            for ok_now in ("2026-11-05T08:00:00.123456789+08", "2026-11-05T00:00:00.123456790Z"):
                self.assertEqual(_dry_run_findings(_check_findings(block, root, now=ok_now)), [])
            _write_repo_drawing(root, unsigned); _write_dry_run(root, unsigned, f"drawing_hash: {drawing_hash(unsigned)}\nat: 2026-11-05T00:00:00.000000001Z\n")
            self._assert_blocked(_check_findings(unsigned, root, now=REG_AT), contains="晚于注册时刻")
            for bad in BAD_TIMESTAMPS:
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError): check_relations(block, [], root, now=bad)
                    bad_block = _signed_block(at=bad); _write_repo_drawing(root, bad_block)
                    _write_dry_run(root, bad_block, f"drawing_hash: {drawing_hash(bad_block)}\nat: 2026-11-04T00:00:00Z\n")
                    self._assert_blocked(_check_findings(bad_block, root), contains="confirmation.at")

    def test_valid_at_with_wrong_hash_and_legacy_gates_unchanged(self) -> None:
        block, digest = _signed_block(at=REG_AT), drawing_hash(_signed_block(at=REG_AT))
        wrong_hash = ("0" if digest[0] != "0" else "1") + digest[1:]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); _write_repo_drawing(root, block); self._assert_blocked(_check_findings(block, root), "E_DRY_RUN_MISSING")
            for hdr in (f"drawing_hash: {wrong_hash}\nat: 2026-11-04T23:00:00Z\n", f"drawing_hash: {digest}\n",
                        f"drawing_hash: {digest}\nat: 2026-11-05\t\n00:00:00Z\n", f"drawing_hash: {digest}\nat: 2026-11-05 \n00:00:00Z\n",
                        *(f"drawing_hash: {digest}\nat: {at}\n" for at in BAD_TIMESTAMPS)):
                _write_dry_run(root, block, hdr); self._assert_blocked(_check_findings(block, root))
            (root / "dispatch" / "DRW-9971" / "dry-run.md").write_bytes(f"drawing_hash: {digest}\nat: 2026-11-05\r\n00:00:00Z\n# 干跑结论：无缺口\n".encode("utf-8"))
            self._assert_blocked(_check_findings(block, root))
            _write_dry_run(root, block, f"drawing_hash: {digest}\nat: 2026-11-04T23:00:00Z\n", "# 干跑\n\n## 缺口\n\n1. open gap\n\n## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 未处置 |\n")
            self._assert_blocked(_check_findings(block, root))
            _write_registry(root, block); _write_dry_run(root, block, f"drawing_hash: {digest}\nat: 2026-11-09T00:00:00Z\n")
            self.assertEqual(_dry_run_findings(_check_findings(block, root)), [])

    def test_dry_run_runner_late_after_registration_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); reg_block, make_spec, runner = _dry_run_env(root)
            with self.assertRaises(dry_run.DryRunError) as cap_err:
                dry_run.run(root, make_spec("D-cap", readonly=False), at=REG_AT, runner=runner)
            self.assertEqual(cap_err.exception.code, "E_CAPABILITY")
            payload = {"drawing_id": "DRW-9910", "revision": 1, "drawing_hash": drawing_hash(reg_block), "json_hash": "b" * 64,
                       "prd": {"id": "PRD-fixture", "rev": 1, "hash": "c" * 64}, "task_ids": ["T01", "T02"]}
            fixture_append(Ledger(root), "drawing.validated", {"role": "validator", "id": "dry-run-fixture"}, {"kind": "drawing", "id": "DRW-9910"}, payload, at=REG_AT)
            with self.assertRaises(dry_run.DryRunError) as late_err:
                dry_run.run(root, make_spec("D-late"), at="2026-11-05T00:00:01Z", runner=runner)
            self.assertEqual(late_err.exception.code, "E_DRY_RUN_LATE")
            self.assertFalse((root / "dispatch" / "DRW-9910" / "dry-run.md").exists())

if __name__ == "__main__":  # pragma: no cover
    unittest.main()
