"""M7B T2（REQ-154 / AC-180 c5）：真实历史 PRD/ARCH 相邻对回填与现存评审只读回归测试。"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from codist import (  # noqa: E402
    arch_schema,
    drawing_arch_pin,
    ledger_store,
    review_checks,
    slice_digest,
)
from tests.registration_support import fixture_append

GOLDEN_PATH = ROOT / "tests" / "fixtures" / "slice-digest" / "history-golden.json"


def _compute_prd_pairs(root: Path) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    for rev in range(1, 34):
        old = json.loads((root / "prd" / f"PRD-0001.rev{rev}.json").read_text("utf-8"))["machine"]
        new = json.loads((root / "prd" / f"PRD-0001.rev{rev + 1}.json").read_text("utf-8"))["machine"]
        rep = slice_digest.impact_report(old, new)
        old_reqs = sorted(item["req_id"] for item in old["requirements"])
        unchanged = sum(
            1 for rid in old_reqs
            if slice_digest.verify_upstream_pin("prd", old, new, {"req_refs": [rid], "ac_refs": []}).equivalent
        )
        pairs.append({
            "from_rev": rev,
            "to_rev": rev + 1,
            "changed_req_refs": rep["req_refs"],
            "changed_ac_refs": rep["ac_refs"],
            "out_of_scope_changed": rep["categories"]["out_of_scope"],
            "glossary_changed": rep["categories"]["glossary"],
            "total_old_reqs": len(old_reqs),
            "unchanged_req_count": unchanged,
            "changed_req_count": len(old_reqs) - unchanged,
            "all_old_reqs_equivalent": slice_digest.verify_upstream_pin(
                "prd", old, new, {"req_refs": old_reqs, "ac_refs": []},
            ).equivalent,
            "full_equivalent": slice_digest.verify_upstream_pin("prd", old, new, {"full": True}).equivalent,
        })
    return pairs


def _compute_arch_pairs(root: Path) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    for rev in range(3, 25):
        old, err1 = arch_schema.parse((root / "arch" / f"ARCH-0001.rev{rev}.md").read_text("utf-8"))
        new, err2 = arch_schema.parse((root / "arch" / f"ARCH-0001.rev{rev + 1}.md").read_text("utf-8"))
        assert old is not None and not err1, (rev, err1)
        assert new is not None and not err2, (rev + 1, err2)
        old_mods = sorted(m["id"] for m in old["modules"])
        changed_mods = [
            mid for mid in old_mods
            if not slice_digest.verify_upstream_pin(
                "arch", old, new, {"modules": [mid], "req_refs": [], "adrs": [], "tech": []},
            ).equivalent
        ]
        pairs.append({
            "from_rev": rev,
            "to_rev": rev + 1,
            "from_schema": old["schema"],
            "to_schema": new["schema"],
            "from_module_count": len(old_mods),
            "to_module_count": len(new["modules"]),
            "unchanged_module_count": len(old_mods) - len(changed_mods),
            "changed_module_count": len(changed_mods),
            "all_old_modules_equivalent": slice_digest.verify_upstream_pin(
                "arch", old, new, {"modules": old_mods, "req_refs": [], "adrs": [], "tech": []},
            ).equivalent,
            "sample_changed_modules": changed_mods[:5],
            "full_equivalent": slice_digest.verify_upstream_pin("arch", old, new, {"full": True}).equivalent,
        })
    return pairs


def _independent_scope(root: Path, report: dict[str, Any]) -> dict[str, list[str]] | None:
    """从被评制品独立派生 scope（绝不读报告自己的 coverage）；取不到返回 None（明确拒）。"""
    inp = report.get("input")
    decl = inp.get("artifact") if isinstance(inp, dict) else None
    if not isinstance(decl, dict):
        return None
    kind, aid, rev = decl.get("kind"), decl.get("id"), decl.get("rev")
    if not isinstance(kind, str) or not isinstance(aid, str) or not isinstance(rev, int) or isinstance(rev, bool):
        return None
    if kind == "drawing":
        blk = review_checks._block_for(root, "drawing", aid, rev)
        if not isinstance(blk, dict):
            return None
        reqs, acs = slice_digest._drawing_scope_refs(blk)
        tasks = sorted({t["task_id"] for t in (blk.get("tasks") or ()) if isinstance(t, dict) and isinstance(t.get("task_id"), str) and t["task_id"].strip()})
        scope = {"anchors": [], "req_refs": reqs, "ac_refs": acs, "tasks": tasks}
        return scope if any(scope.values()) else None
    if kind == "arch":
        blk = review_checks._block_for(root, "arch", aid, rev)
        if not isinstance(blk, dict):
            return None
        reqs = slice_digest.arch_prd_subscription(blk)["req_refs"]
        return {"anchors": [], "req_refs": reqs, "ac_refs": [], "tasks": []} if reqs else None
    if kind == "prd":
        blk = review_checks._block_for(root, "prd", aid, rev)
        if not isinstance(blk, dict):
            return None
        reqs = sorted({r["req_id"] for r in (blk.get("requirements") or ()) if isinstance(r, dict) and isinstance(r.get("req_id"), str)})
        acs = sorted({a["ac_id"] for a in (blk.get("acceptance") or ()) if isinstance(a, dict) and isinstance(a.get("ac_id"), str)})
        anchors = sorted({s for r in (blk.get("requirements") or ()) if isinstance(r, dict) for s in (r.get("source_refs") or ()) if isinstance(s, str) and s.strip()})
        scope = {"anchors": anchors, "req_refs": reqs, "ac_refs": acs, "tasks": []}
        return scope if any(scope.values()) else None
    return None


def _compute_existing_reviews(root: Path) -> dict[str, Any]:
    bind_ok: list[str] = []
    bind_rej: list[str] = []
    scope_unavail: list[str] = []
    pin_ok: list[str] = []
    pin_rej: list[str] = []
    non_v2: list[str] = []
    for path in sorted((root / "reviews").glob("*.review.json")):
        data = json.loads(path.read_text("utf-8"))
        scope = _independent_scope(root, data)
        if scope is None:
            scope_unavail.append(path.name)
        (bind_ok if review_checks.bind_inputs(root, data, scope)["ok"] else bind_rej).append(path.name)
        if data.get("schema") == "codist/review@2":
            inp = data.get("input") or {}
            decl = inp.get("artifact") if isinstance(inp.get("artifact"), dict) else {}
            art = {k: decl.get(k) for k in ("kind", "id", "rev")} if decl else None
            fs: list[dict[str, str]] = []
            review_checks._check_pins(root, inp.get("pins"), fs, artifact=art)
            (pin_rej if fs else pin_ok).append(path.name)
        else:
            non_v2.append(path.name)
    return {
        "total": len(bind_ok) + len(bind_rej),
        "bind_inputs_ok": bind_ok,
        "bind_inputs_rejected": bind_rej,
        "scope_unavailable": scope_unavail,
        "pin_check_ok": pin_ok,
        "pin_check_rejected": pin_rej,
        "non_v2_records": non_v2,
    }


def _reviews_snapshot_hashes(root: Path) -> dict[str, str]:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((root / "reviews").glob("*.review.json"))
    }


class SliceDigestBackfill(unittest.TestCase):
    """AC-180 c5 / W-14：真实历史 PRD rev1..34、ARCH rev3..25 回填与现存评审只读回归。"""

    def test_c5(self) -> None:
        self.assertTrue(GOLDEN_PATH.is_file(), f"缺少实算夹具：{GOLDEN_PATH}")
        golden = json.loads(GOLDEN_PATH.read_text("utf-8"))
        self.assertEqual(golden["schema"], "codist/slice-digest-history-golden@1")
        self.assertEqual(golden["prd_range"], [1, 34])
        self.assertEqual(golden["arch_range"], [3, 25])

        # 1. PRD rev1..34 全部 33 个相邻对逐项比对
        prd_pairs = _compute_prd_pairs(ROOT)
        self.assertEqual(len(prd_pairs), 33)
        self.assertEqual(prd_pairs, golden["prd_adjacent_pairs"])
        # 历史实证：rev18 -> rev19 仅修改 out_of_scope，不再污染既有 REQ
        pair_18_19 = next(item for item in prd_pairs if item["from_rev"] == 18 and item["to_rev"] == 19)
        self.assertTrue(pair_18_19["out_of_scope_changed"])
        self.assertEqual(pair_18_19["changed_req_refs"], [])
        self.assertTrue(pair_18_19["all_old_reqs_equivalent"])

        # 2. ARCH rev3..25 全部 22 个相邻对逐项比对
        arch_pairs = _compute_arch_pairs(ROOT)
        self.assertEqual(len(arch_pairs), 22)
        self.assertEqual(arch_pairs, golden["arch_adjacent_pairs"])

        # 3. 现存 reviews/*.review.json 只读重跑，通过/拒绝集合与基线一致且磁盘零修改
        before_hashes = _reviews_snapshot_hashes(ROOT)
        review_summary = _compute_existing_reviews(ROOT)
        after_hashes = _reviews_snapshot_hashes(ROOT)
        self.assertEqual(before_hashes, after_hashes)
        # 随 arch.registered#409 / prd.registered#325 更新：新记录入枚举，旧 rev28 pin 不再等价。
        self.assertEqual(review_summary, golden["existing_reviews"])
        self.assertGreater(review_summary["total"], 0)

        # 4. W-14 负例：用真实历史 ARCH rev24 -> rev25 快照在临时根验证消费切片变化真实触发 E_ARCH_STALE
        pair_24_25 = arch_pairs[-1]
        self.assertEqual((pair_24_25["from_rev"], pair_24_25["to_rev"]), (24, 25))
        self.assertTrue(pair_24_25["sample_changed_modules"])
        changed_mod = pair_24_25["sample_changed_modules"][0]
        raw24 = (ROOT / "arch" / "ARCH-0001.rev24.md").read_text("utf-8")
        raw25 = (ROOT / "arch" / "ARCH-0001.rev25.md").read_text("utf-8")
        b24, _ = arch_schema.parse(raw24)
        b25, _ = arch_schema.parse(raw25)
        assert b24 is not None and b25 is not None
        h24, h25 = arch_schema.content_digest(b24), arch_schema.content_digest(b25)
        unchanged_mod = next(
            m["id"] for m in sorted(b24["modules"], key=lambda x: x["id"])
            if slice_digest.verify_upstream_pin(
                "arch", b24, b25, {"modules": [m["id"]], "req_refs": [], "adrs": [], "tech": []},
            ).equivalent
        )
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            (troot / "arch").mkdir(parents=True, exist_ok=True)
            (troot / "arch" / "ARCH-0001.rev24.md").write_text(raw24, encoding="utf-8")
            (troot / "arch" / "ARCH-0001.rev25.md").write_text(raw25, encoding="utf-8")
            (troot / "arch" / "ARCH-0001.md").write_text(raw25, encoding="utf-8")
            ledger = ledger_store.Ledger(troot)
            for rev, digest in ((24, h24), (25, h25)):
                fixture_append(ledger,
                    "arch.registered",
                    {"role": "validator", "id": "test"},
                    {"kind": "arch", "id": "ARCH-0001", "rev": rev},
                    {"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest},
                )
            events = ledger.verified_events()

            def _drw_for(mod_id: str) -> dict[str, Any]:
                mod_row = next(m for m in b24["modules"] if m["id"] == mod_id)
                return {
                    "schema": "codist/drawing@7",
                    "drawing_id": "DRW-9999",
                    "revision": 1,
                    "scope": {"req_refs": [], "ac_refs": []},
                    "architecture": {
                        "arch": {"arch_id": "ARCH-0001", "revision": 24, "hash": h24},
                        "layers": [{"id": mod_row["layer"]}],
                        "modules": [{"id": mod_id, "layer": mod_row["layer"]}],
                    },
                    "tasks": [],
                }

            # 消费变化模块 → E_ARCH_STALE（W-14）
            dirty_findings: list[dict[str, str]] = []
            drawing_arch_pin.check_arch_pin(_drw_for(changed_mod), dirty_findings, troot, events=events)
            self.assertIn("E_ARCH_STALE", [f["code"] for f in dirty_findings])

            # 消费未变化模块 → 不报 E_ARCH_STALE
            clean_findings: list[dict[str, str]] = []
            drawing_arch_pin.check_arch_pin(_drw_for(unchanged_mod), clean_findings, troot, events=events)
            self.assertNotIn("E_ARCH_STALE", [f["code"] for f in clean_findings])


def _write_golden() -> None:
    data = {
        "schema": "codist/slice-digest-history-golden@1",
        "prd_range": [1, 34],
        "arch_range": [3, 25],
        "prd_adjacent_pairs": _compute_prd_pairs(ROOT),
        "arch_adjacent_pairs": _compute_arch_pairs(ROOT),
        "existing_reviews": _compute_existing_reviews(ROOT),
    }
    GOLDEN_PATH.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                           encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-golden"]:
        _write_golden()
    else:
        unittest.main()
