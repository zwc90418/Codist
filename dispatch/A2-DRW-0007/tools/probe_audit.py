import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from codist import claims_check, claims_store, evaluate, prd, prd_duplicates
from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.sources_model import prd_requirements


def encoded(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def show(label, findings):
    print(f"{label}: {[(item['code'], item['path']) for item in findings]}")


def drawing_snapshot():
    raw = Path("drawings/DRW-0007.md").read_bytes()
    block, findings = parse_document(raw.decode("utf-8"))
    assert not findings, findings
    print("unchanged drawing:", json.dumps({
        "revision": block["revision"], "schema": block["schema"],
        "drawing_hash": drawing_hash(block), "md_bytes": len(raw),
        "md_sha256": sha256(raw).hexdigest(), "tasks": len(block["tasks"]),
        "steps": sum(len(task["steps"]) for task in block["tasks"]),
        "wiring": len(block["architecture"]["wiring"]),
        "entrypoints": len(block["architecture"]["entrypoints"]),
    }))


def claims_probe(directory):
    directory.mkdir()
    source = directory / "doc.md"
    original = "## Same heading\n\n- First item\n- Second item\n"
    source.write_text(original, encoding="utf-8")
    documents = claims_store.document_claims(directory)
    first, second = documents
    requirements = {"REQ-1": [first["anchor"]]}
    decision = {first["id"]: {"verdict": "prd", "target": "REQ-1", "digest": first["digest"]}}
    missing = claims_check.check(decision, documents, requirements)
    show("AC-95.1 omitted second item", missing)
    anchor_only = {first["anchor"]: {"verdict": "prd", "target": "REQ-1"}}
    show("AC-95.2/3 section-only verdict", claims_check.check(anchor_only, documents, requirements))
    for atomic in ({"owner": "supervisor"}, {"due_milestone": "M2"}):
        waiver = {first["anchor"]: {"verdict": "waived", "atomic": atomic}}
        show(f"AC-95.5 waiver with only {list(atomic)}", claims_check.check(waiver, documents, requirements))
    full_decision = {**decision, second["id"]: {
        "verdict": "out_of_scope", "reason": "fixture", "digest": second["digest"],
    }}
    repeat = claims_store.document_claims(directory)
    print("AC-95.6 repeat bytes:", encoded(documents) == encoded(repeat),
          encoded(missing) == encoded(claims_check.check(decision, repeat, requirements)))

    claims_path = directory / "claims.json"
    claims_store.save(claims_path, {"schema": claims_store.SCHEMA, "claims": full_decision})
    show("AC-95.4 verdicts before text edit", claims_check.gate(directory, requirements))
    waiver = {first["anchor"]: {"verdict": "waived", "digest": first["digest"],
                               "atomic": {"owner": "supervisor", "due_milestone": "M2"}}}
    claims_store.save(claims_path, {"schema": claims_store.SCHEMA, "claims": waiver})
    show("AC-95.4 waived section before text edit", claims_check.gate(directory, requirements))
    claims_store.save(claims_path, {"schema": claims_store.SCHEMA, "claims": full_decision})
    source.write_text(original.replace("First item", "Edited item"), encoding="utf-8")
    edited = claims_store.document_claims(directory)[0]
    print("AC-95.4 heading and claim id unchanged:",
          edited["anchor"] == first["anchor"], edited["id"] == first["id"])
    show("AC-95.4 verdicts after text edit", claims_check.gate(directory, requirements))
    claims_store.save(claims_path, {"schema": claims_store.SCHEMA, "claims": waiver})
    show("AC-95.4 waived section after text edit", claims_check.gate(directory, requirements))


def backfill_probe():
    block, findings = prd.read_document("prd/PRD-0001.md")
    assert not findings, findings
    documents = claims_store.document_claims(Path("reqdiscuss/codist"))
    rebuilt = claims_store.rebuild(documents)
    open_findings = claims_check.check(rebuilt["claims"], documents, prd_requirements(block))
    print("AC-95.7 recomputable inputs:", len(rebuilt["claims"]), "clauses;",
          sum(item["code"] == "E_REQ_NO_CLAIM" for item in open_findings), "unclaimed requirements",
          "without using the saved claims ledger; no backfill priority is produced by rebuild/check")


def duplicate_probe():
    block, findings = prd.read_document("tests/fixtures/evaluate/prd/PRD-9101.md")
    assert not findings, findings
    rows = block["requirements"]
    print("AC-96.1 normalized text, helper:", prd_duplicates.structural(rows))
    show("AC-96.1 same input, PRD machine list gate", prd.validate_machine(block, stage="list"))
    near_block = deepcopy(block)
    left, right = near_block["requirements"][:2]
    right["statement"] = "评估器必须只读已存在的产物，不写档。"
    right["source_refs"] = left["source_refs"][:]
    print("AC-96.1 same anchor and same verify.cmd, helper:",
          prd_duplicates.structural(near_block["requirements"]))
    distinct_block = deepcopy(near_block)
    distinct_block["acceptance"][1]["verify"]["cmd"] = "{python} -m unittest tests.test_duplicate_req"
    print("AC-96.2/3 shared-anchor near candidate with distinct commands, no review record:",
          evaluate._pending(distinct_block, None))
    show("AC-96.2/3 PRD machine list gate (not registration)", prd.validate_machine(distinct_block, stage="list"))
    disjoint_block = deepcopy(distinct_block)
    disjoint_block["requirements"][1]["source_refs"] = rows[1]["source_refs"][:]
    show("AC-96.4 disjoint anchor and different AC command, PRD machine list gate",
         prd.validate_machine(disjoint_block, stage="list"))
    print("AC-96.4 same disjoint pair still queued:", evaluate._pending(disjoint_block, None))
    for label, check in {"structural": lambda: prd_duplicates.structural(rows),
                         "pending": lambda: evaluate._pending(distinct_block, None)}.items():
        first = encoded(check())
        second = encoded(check())
        print(f"AC-96.5 {label} repeat bytes: {first == second}, bytes={len(first)}")


def main():
    drawing_snapshot()
    with TemporaryDirectory() as temporary:
        claims_probe(Path(temporary) / "demo")
    backfill_probe()
    duplicate_probe()


if __name__ == "__main__":
    main()
