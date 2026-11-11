"""按文档真实标题修正 coverage.title，并给 REQ-19 补回指锚点。"""

from __future__ import annotations

import json
import pathlib
import re

DISCUSS = pathlib.Path(r"F:\codist\reqdiscuss\codist")
PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")
DOCS = {
    "codist/2026-11-11-m5c-drawing-contract": DISCUSS / "2026-11-11-m5c-drawing-contract.md",
    "codist/2026-11-11-m6-review": DISCUSS / "2026-11-11-m6-review.md",
}


def headings(path: pathlib.Path) -> dict[int, str]:
    found: dict[int, str] = {}
    index = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            index += 1
            found[index] = line[3:].strip()
    return found


def main() -> None:
    coverage_path = DISCUSS / "coverage.json"
    coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
    for doc, path in DOCS.items():
        for number, title in headings(path).items():
            key = f"{doc}#{number:02d}"
            entry = coverage["anchors"].get(key)
            if entry is None:
                raise SystemExit(f"missing anchor {key}")
            entry["title"] = title
    coverage_path.write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    text = PRD.read_text(encoding="utf-8")
    match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
    block = json.loads(match.group(1))
    for item in block["requirements"]:
        if item["req_id"] == "REQ-19":
            anchor = "codist/2026-11-11-m6-review#13"
            if anchor not in item["source_refs"]:
                item["source_refs"].append(anchor)
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    text = text[: match.start(1)] + rendered + text[match.end(1):]
    PRD.write_text(text, encoding="utf-8", newline="\n")
    print("coverage titles fixed; REQ-19 refs", [x for x in block["requirements"] if x["req_id"] == "REQ-19"][0]["source_refs"])


if __name__ == "__main__":
    main()
