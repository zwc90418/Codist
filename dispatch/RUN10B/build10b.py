"""RUN10B 沙箱：从 run5 的 04 开工态派生（与 RUN9/RUN10 同前缀）。

用法：py dispatch/RUN10B/build10b.py [--target E:\\codist_run10b] [--repo F:\\codist] [--dry]

与 run5 的差别（这就是实验的自变量）：
- tool/src = 仓库 HEAD（M7 收口态：worker runtime / 提交门 / 干跑 / 激活 / 教学门）
- plugins/codist/skills/* = 仓库 HEAD（五片 + 路由 + 遗留 flow，含 RUN10B-FIX 的 S-01/S-02）
- docs/DRAWING-CODES.md = 仓库 HEAD
- 删掉 run5 自己留下的阶段 4 失败叙述（progress.md 末段、blocked.md、04 日志、drawing-run5-*），
  让前缀回到"04 开工前"的干净态；这是去污染，不是自变量。

不动：prd/ arch/ reqdiscuss/ ledger(seq1-4) docs/plan.milestones.json reviews 前缀占位、
04 提示词正文（只把工作目录 run5 改成 run10b）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

LEDGER_EVENTS = 4

CONTAMINATION = [
    "docs/blocked.md",
    "docs/drawing-run5-result.md",
    "docs/drawing-run5-audit.json",
    "docs/drawing-run5-gates.jsonl",
    "docs/drawing-run5-statistics.json",
    "docs/build-drawing-run5.cjs",
    "docs/finalize-drawing-run5.cjs",
    "docs/drawing-stage4-result.md",
    "docs/drawing-stage4-audit.json",
    "docs/drawing-stage4-gates.jsonl",
    "docs/drawing-stage4-statistics.json",
    "docs/drawing-stage4-gate.py",
    "docs/build-drawing-stage4.py",
    "docs/finalize-drawing-stage4.py",
    "docs/drawing-opinion.md",
    "run/04-drawing.log",
    "run/04-drawing.out.md",
    "run/05-review.log",
    "run/05-review.out.md",
    "run/01-prd.log",
    "run/02-arch.log",
    "run/03-milestones.log",
    "run/00-freeze-run5.txt",
]

PROGRESS_MARK = "## run5 阶段 4 当前有效结果"


def tree_hash(root: Path) -> tuple[int, str]:
    files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\n")
        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
        digest.update(b"\n")
    return len(files), digest.hexdigest()


def copy_tree(src: Path, dst: Path) -> None:
    shutil.copytree(
        src, dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock"),
        dirs_exist_ok=False,
    )


def copy_dir_contents(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="E:\\codist_run10b")
    parser.add_argument("--repo", default="F:\\codist")
    parser.add_argument("--source", default="E:\\codist_run5")
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args(argv)

    target = Path(args.target)
    repo = Path(args.repo)
    source = Path(args.source)
    if not source.is_dir():
        raise SystemExit(f"E_INPUT: 找不到源沙箱 {source}")
    if args.dry:
        print(f"would build {target} from {source} with tool/skill from {repo}")
        return 0
    if target.exists():
        shutil.rmtree(target)
    copy_tree(source, target)

    removed = []
    for name in CONTAMINATION:
        path = target / name
        if path.exists():
            path.unlink()
            removed.append(name)

    # RUN8 额外去污染：run5 的 gates.log 里有阶段 4 的 three 条记录（图纸检查的历史），
    # 会让冷启动 agent 读到"别人已经做过 04"的痕迹；只保留阶段 1-3 的行。
    gates = target / "run" / "gates.log"
    if gates.exists():
        raw = gates.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("gbk", errors="replace")
        lines = text.splitlines()
        kept = [l for l in lines if "drawing" not in l and "DRW" not in l]
        if len(kept) != len(lines):
            gates.write_text("\n".join(kept).rstrip("\n") + "\n",
                             encoding="utf-8", newline="\n")
            removed.append(f"run/gates.log#stage4-lines({len(lines) - len(kept)})")

    progress = target / "docs" / "progress.md"
    text = progress.read_text(encoding="utf-8-sig")
    if PROGRESS_MARK in text:
        head, _sep, _tail = text.partition(PROGRESS_MARK)
        progress.write_text(head.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        removed.append("docs/progress.md#run5-tail")

    # 图纸回到未生成态
    drawings = target / "drawings"
    for path in drawings.glob("DRW-*"):
        path.unlink()
        removed.append(f"drawings/{path.name}")
    (drawings / "REGISTRY.json").write_text(
        json.dumps({"entries": [], "schema": "codist/drawing-registry@1"},
                   ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8", newline="\n",
    )
    for placeholder in (target / "reviews").glob("DRW-*.placeholder.json"):
        placeholder.unlink()
        removed.append(f"reviews/{placeholder.name}")

    # 自变量 1/2/3：工具、skill（五片 + 路由 + 遗留 flow）、码表
    copy_dir_contents(repo / "src", target / "tool" / "src")
    copy_dir_contents(repo / "skills", target / "plugins" / "codist" / "skills")
    shutil.copyfile(repo / "docs" / "DRAWING-CODES.md", target / "docs" / "DRAWING-CODES.md")
    plugin = target / "plugins" / "codist" / ".codex-plugin" / "plugin.json"
    data = json.loads(plugin.read_text(encoding="utf-8-sig"))
    data["version"] = "0.7.0"
    plugin.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8", newline="\n")

    # 账本截到 seq1-4（run5 已是，幂等）
    ledger = target / "ledger" / "current.jsonl"
    lines = [line for line in ledger.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    kept = lines[:LEDGER_EVENTS]
    ledger.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")
    last = json.loads(kept[-1])
    head_path = target / "ledger" / "HEAD.json"
    head = json.loads(head_path.read_text(encoding="utf-8-sig"))
    head["last_seq"] = last["seq"]
    head["last_hash"] = last["hash"]
    head_path.write_text(json.dumps(head, ensure_ascii=False, separators=(",", ":")) + "\n",
                         encoding="utf-8", newline="\n")

    # 提示词与入口脚本里的工作目录改成 run10
    for pattern in ("run/*.ps1", "run/*.md", "AGENTS.md", "plugins/codist/AGENTS.md"):
        for path in target.glob(pattern):
            body = path.read_text(encoding="utf-8-sig")
            if "E:\\codist_run5" in body:
                path.write_text(body.replace("E:\\codist_run5", "E:\\codist_run10b"),
                                encoding="utf-8", newline="\n")

    tool_files, tool_hash = tree_hash(target / "tool" / "src")
    plugin_files, plugin_hash = tree_hash(target / "plugins" / "codist")
    freeze = [
        "codist run10b sandbox (04 开工态；自变量=工具 M7 HEAD + skill 含 S-01/S-02 教学修复)",
        f"derived_from: {source.name} 04-prefix (same as run9/run10), ledger seq1-{last['seq']}, last_hash {last['hash']}",
        "prd/arch/reqdiscuss/plan: 与 run5 字节一致（输入冻结）",
        "difference_vs_run9: 工具与 skill 换 M7 HEAD，另加 RUN10B-FIX 的 S-01/S-02 教学；"
        "tool/src=HEAD(M7：worker runtime/提交门/干跑/激活/教学门) + skills=HEAD(五片 codist-* + 路由 + 遗留 flow) + "
        "DRAWING-CODES=HEAD + plugin 0.7.0；前缀、提示词正文、ledger seq1-4、prd/arch/plan 与 run9 一致",
        "difference_vs_run10: 同一 M7 工具与 skill 基线，只多 RUN10B-FIX 的两片教学修改；"
        "冷启动由 supervisor 代签（操作员 2026-11-21 授权），其余协议不变",
        "decontaminated: " + ", ".join(removed),
        f"tool_src_files: {tool_files}",
        f"tool_src_tree_sha256: {tool_hash}",
        f"plugin_files: {plugin_files}",
        f"plugin_tree_sha256: {plugin_hash}",
    ]
    (target / "run" / "00-freeze-run10b.txt").write_text("\n".join(freeze) + "\n",
                                                       encoding="utf-8", newline="\n")
    print("\n".join(freeze))
    return 0


if __name__ == "__main__":
    sys.exit(main())




