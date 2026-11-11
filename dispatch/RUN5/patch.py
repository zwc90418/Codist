"""run5 沙箱：从 run4 的 seq1-4 前缀派生，只把图纸契约改成 @7。

用法：python dispatch/RUN5/patch.py E:\\codist_run5 F:\\codist
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import shutil
import sys

TARGET = pathlib.Path(sys.argv[1])
REPO = pathlib.Path(sys.argv[2])
PATCHES = pathlib.Path(__file__).with_name("patches")

KEEP_LEDGER_EVENTS = 4


def read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def write(path: pathlib.Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def cut_ledger() -> tuple[int, str]:
    ledger = TARGET / "ledger" / "current.jsonl"
    lines = [line for line in read(ledger).splitlines() if line.strip()]
    kept = lines[:KEEP_LEDGER_EVENTS]
    write(ledger, "\n".join(kept) + "\n")
    last = json.loads(kept[-1])
    head_path = TARGET / "ledger" / "HEAD.json"
    head = json.loads(read(head_path))
    head["last_seq"] = last["seq"]
    head["last_hash"] = last["hash"]
    write(head_path, json.dumps(head, ensure_ascii=False, separators=(",", ":")) + "\n")
    return last["seq"], last["hash"]


def clear_drawings() -> None:
    for name in ("DRW-0001.md", "DRW-0001.rev1.json"):
        path = TARGET / "drawings" / name
        if path.exists():
            path.unlink()
    write(
        TARGET / "drawings" / "REGISTRY.json",
        json.dumps(
            {"entries": [], "schema": "codist/drawing-registry@1"},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n",
    )
    placeholder = TARGET / "reviews" / "DRW-0001.rev1.placeholder.json"
    if placeholder.exists():
        placeholder.unlink()


def repath() -> None:
    old, new = "E:\\codist_run4", "E:\\codist_run5"
    for pattern in ("run/*.ps1", "run/*.md", "AGENTS.md", "plugins/codist/AGENTS.md"):
        for path in TARGET.glob(pattern):
            text = read(path)
            if old in text:
                write(path, text.replace(old, new))


def patch_drawing_prompt() -> None:
    path = TARGET / "run" / "04-drawing.prompt.md"
    text = read(path)
    assert '"schema": "codist/drawing@6"' in text
    text = text.replace('"schema": "codist/drawing@6"', '"schema": "codist/drawing@7"')
    text = text.rstrip("\n") + "\n" + read(PATCHES / "04-variable.md")
    write(path, text)


def patch_skill() -> None:
    path = TARGET / "plugins" / "codist" / "skills" / "codist-flow" / "SKILL.md"
    text = read(path)
    assert '"codist/drawing@6"' in text
    text = text.replace('"codist/drawing@6"', '"codist/drawing@7"')
    text = text.replace(
        "**产出**：`drawings/DRW-0001.md`，机器块 `\"codist/drawing@7\"`",
        "**产出**：`drawings/DRW-0001.md`，机器块 `\"codist/drawing@7\"`\n"
        "（`@7` 起：每步 `do`/`intent`/`expect` 四件套，每个交付物 `produces` 或 "
        "`infrastructure` 二选一；判据见 `docs/DRAWING-CODES.md` §8.21）",
    )
    old_steps = re.compile(r"^5\. `steps`：每步一条.*$", re.MULTILINE)
    assert old_steps.search(text)
    text = old_steps.sub(read(PATCHES / "skill-steps-line.md").strip(), text)
    write(path, text)


def bump_plugin() -> str:
    path = TARGET / "plugins" / "codist" / ".codex-plugin" / "plugin.json"
    data = json.loads(read(path))
    data["version"] = "0.4.1"
    write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    alt = TARGET / "plugins" / "codist" / "plugin.json"
    if alt.exists():
        alt_data = json.loads(read(alt))
        alt_data["version"] = "0.4.1"
        write(alt, json.dumps(alt_data, ensure_ascii=False, indent=2) + "\n")
    return data["version"]


def ship_codes_doc() -> None:
    src = REPO / "docs" / "DRAWING-CODES.md"
    shutil.copyfile(src, TARGET / "docs" / "DRAWING-CODES.md")


def tree_hash(root: pathlib.Path) -> tuple[int, str]:
    files = sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    )
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\n")
        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
        digest.update(b"\n")
    return len(files), digest.hexdigest()


def strip_post_phase04() -> list[str]:
    """删除 run4 在 04 之后（05 评审段）才产生的文件，保持前缀=04 开工态。"""
    names = [
        "reviews/PRD-0001.rev1.review.json",
        "reviews/review-verification.rev1.json",
        "reviews/source-comparison.rev1.json",
        "reviews/source-reconstruction.rev1.json",
        "reviews/build-independent-review.cjs",
        "docs/drawing-opinion.md",
        "docs/review-progress.md",
        "run/05-review.log",
        "run/05-review.out.md",
        "run/runner-batch.log",
    ]
    removed = []
    for name in names:
        path = TARGET / name
        if path.exists():
            path.unlink()
            removed.append(name)
    for cache in (TARGET / "tool" / "src" / "codist" / "__pycache__",):
        if cache.exists():
            shutil.rmtree(cache)
            removed.append("tool/src/codist/__pycache__")
    return removed


def main() -> None:
    seq, head_hash = cut_ledger()
    clear_drawings()
    strip_post_phase04()
    repath()
    patch_drawing_prompt()
    patch_skill()
    version = bump_plugin()
    ship_codes_doc()

    gates = TARGET / "run" / "gates.log"
    with gates.open("a", encoding="utf-8") as handle:
        handle.write("\n=== run5:04 (schema @7) start ===\n")

    tool_files, tool_hash = tree_hash(TARGET / "tool" / "src")
    plugin_files, plugin_hash = tree_hash(TARGET / "plugins" / "codist")
    docs_files, docs_hash = tree_hash(TARGET / "docs")
    freeze = [
        "codist run5 sandbox (04-only, drawing schema @7)",
        f"derived_from: E:\\codist_run4 prefix, ledger seq1-{seq}, last_hash {head_hash}",
        "prd/arch/milestones: byte-identical to run4 (registered facts, seq2-4)",
        "difference_vs_run4: drawing schema @7 + 04 prompt addendum + skill steps line",
        "tool_src_files: %d" % tool_files,
        "tool_src_tree_sha256: %s" % tool_hash,
        "plugin_files: %d" % plugin_files,
        "plugin_tree_sha256: %s" % plugin_hash,
        "plugin_version: %s" % version,
        "docs_files: %d" % docs_files,
        "docs_tree_sha256: %s" % docs_hash,
        "docs_added: DRAWING-CODES.md (repo copy, §8.21 @7 codes)",
    ]
    write(TARGET / "run" / "00-freeze-run5.txt", "\n".join(freeze) + "\n")
    print("\n".join(freeze))


if __name__ == "__main__":
    main()
