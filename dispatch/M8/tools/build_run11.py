"""构建 RUN11 冷启动沙箱：run5 的 04 开工态 + 当前 HEAD 的 tool/skills/docs。

用法：py -X utf8 dispatch/M8/tools/build_run11.py [--force]

不变量：
- 输入只读 `E:\\codist_run5`；输出 `E:\\codist_run11`（已存在时只有 --force 才删）；
- 只换被测对象（tool/src、plugins/codist/skills、docs/DRAWING-CODES.md、docs/WORKER.md）；
- 清掉 run5 的“答案”与运行记录（图纸、评审占位、生成脚本、结果/统计、run 日志）；
- 账本保持 seq1-4（prd.resigned/registered、arch.registered、milestones.confirmed）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

SRC = Path(r"E:\codist_run5")
DST = Path(r"E:\codist_run11")
REPO = Path(r"F:\codist")

DECONTAMINATE = [
    "drawings/DRW-0001.md",
    "reviews/DRW-0001.rev1.placeholder.json",
    "docs/blocked.md",
    "docs/build-drawing-run5.cjs",
    "docs/finalize-drawing-run5.cjs",
    "docs/build-drawing-stage4.py",
    "docs/finalize-drawing-stage4.py",
    "docs/drawing-stage4-gate.py",
    "docs/drawing-run5-result.md",
    "docs/drawing-run5-audit.json",
    "docs/drawing-run5-gates.jsonl",
    "docs/drawing-run5-statistics.json",
    "docs/drawing-run5-gate.cjs",
    "docs/drawing-stage4-result.md",
    "docs/drawing-stage4-audit.json",
    "docs/drawing-stage4-gates.jsonl",
    "docs/drawing-stage4-statistics.json",
    "run/00-freeze-run5.txt",
    "run/00-freeze.txt",
    "run/00-probe.prompt.md",
    "run/01-prd.log",
    "run/01-prd.out.md",
    "run/01-prd.prompt.md",
    "run/02-arch.log",
    "run/02-arch.out.md",
    "run/02-arch.prompt.md",
    "run/03-milestones.log",
    "run/03-milestones.out.md",
    "run/03-milestones.prompt.md",
    "run/04-drawing.log",
    "run/04-drawing.out.md",
    "run/05-review.prompt.md",
]

EMPTY_REGISTRY = '{"entries":[],"schema":"codist/drawing-registry@1"}\n'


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


def ledger_facts(root: Path) -> tuple[int, str]:
    lines = [line for line in (root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    last = json.loads(lines[-1])["hash"] if lines else ""
    return len(lines), last


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    if not SRC.is_dir():
        raise SystemExit(f"E_INPUT: 缺 {SRC}")
    if DST.resolve() == Path(r"E:\codist_run11").resolve() and DST.exists():
        if not args.force:
            raise SystemExit(f"E_EXISTS: {DST} 已存在；确认要重建再加 --force")
        shutil.rmtree(DST)
    if DST.exists():
        raise SystemExit(f"E_EXISTS: 拒绝删除非预期路径 {DST}")

    shutil.copytree(SRC, DST)
    for relative in DECONTAMINATE:
        target = DST / relative
        if target.exists():
            target.unlink()
    (DST / "drawings" / "REGISTRY.json").write_text(EMPTY_REGISTRY, encoding="utf-8", newline="\n")
    (DST / "docs" / "progress.md").write_text(
        "# progress\n\n（RUN11 冷启动沙箱：04 开工态，进度由工具重新派生）\n", encoding="utf-8", newline="\n")
    (DST / "run" / "gates.log").write_text("", encoding="utf-8", newline="\n")

    tool = DST / "tool" / "src" / "codist"
    shutil.rmtree(tool)
    shutil.copytree(REPO / "src" / "codist", tool)
    skills = DST / "plugins" / "codist" / "skills"
    if skills.exists():
        shutil.rmtree(skills)
    shutil.copytree(REPO / "skills", skills)
    for name in ("DRAWING-CODES.md", "WORKER.md"):
        shutil.copyfile(REPO / "docs" / name, DST / "docs" / name)

    wrapper = DST / "tool" / "bin" / "codist.cmd"
    text = wrapper.read_text(encoding="utf-8")
    old = 'echo %DATE% %TIME% ^| %* ^| exit=%RC%'
    new = 'echo RUN11 ^| %* ^| exit=%RC%'
    if old not in text:
        raise SystemExit("E_WRAPPER: 包装脚本的日志行不是预期形状")
    wrapper.write_text(text.replace(old, new), encoding="utf-8", newline="\r\n")

    tool_files, tool_hash = tree_hash(DST / "tool" / "src")
    plugin_files, plugin_hash = tree_hash(DST / "plugins" / "codist")
    events, last_hash = ledger_facts(DST)
    head = __import__("subprocess").run(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    freeze = "\n".join([
        "codist run11 sandbox (04 开工态；自变量=工具 M8 HEAD + M8 教学增量)",
        f"derived_from: codist_run5 04-prefix, ledger seq1-{events}, last_hash {last_hash}",
        "prd/arch/reqdiscuss/plan: 与 run5 字节一致（输入冻结）",
        "difference_vs_run10b: 同一 04 开工态与同一任务书；tool/src 换 M8 HEAD，skills/DRAWING-CODES/WORKER 换 M8 HEAD 教学；agent 换 agy gemini-4-neon-high/high（与 RUN10B 的 gpt-6.1-sol 不同，撞墙计数对比需注明该变量）",
        f"decontaminated: {', '.join(DECONTAMINATE)}；run/gates.log 清空；docs/progress.md 重置",
        f"tool_src_files: {tool_files}",
        f"tool_src_tree_sha256: {tool_hash}",
        f"plugin_files: {plugin_files}",
        f"plugin_tree_sha256: {plugin_hash}",
        f"repo_head: {head}",
        "",
    ])
    (DST / "run" / "00-freeze-run11.txt").write_text(freeze, encoding="utf-8", newline="\n")
    print(json.dumps({
        "sandbox": str(DST), "tool_files": tool_files, "tool_tree": tool_hash,
        "plugin_files": plugin_files, "plugin_tree": plugin_hash,
        "ledger_events": events, "ledger_last_hash": last_hash, "repo_head": head,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
