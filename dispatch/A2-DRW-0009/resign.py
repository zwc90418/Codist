"""重签 DRW-0009 rev3：只改 confirmation.at，并写签字收据（绑定证据摘要）。"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")
from codist.drawing_schema import drawing_hash

MD = Path("drawings/DRW-0009.md")
CAPABILITY = "operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override"
FENCE = re.compile(r"(?<=```codist-drawing\n).*?(?=\n```)", re.S)
RUN = Path("dispatch/A2-DRW-0009/run")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(timestamp: str) -> None:
    text = MD.read_text(encoding="utf-8")
    block = json.loads(FENCE.search(text).group())
    assert block["revision"] == 3 and block["schema"] == "codist/drawing@7"
    canonical = drawing_hash(block)
    block["confirmation"] = {
        "at": timestamp,
        "by": "supervisor",
        "capability_ref": CAPABILITY,
        "drawing_hash": canonical,
    }
    assert drawing_hash(block) == canonical, "confirmation 不得影响规范化哈希"
    start, end = FENCE.search(text).span()
    signed = text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:]
    MD.write_text(signed, encoding="utf-8", newline="\n")
    raw = MD.read_bytes()
    receipt = Path("dispatch/A2-DRW-0009/confirm.md")
    receipt.write_text(
        "# DRW-0009 rev3 签字收据\n\n"
        f"md: {MD.as_posix()}\n"
        f"md_sha256: {hashlib.sha256(raw).hexdigest()}\n"
        f"bytes_len: {len(raw)}\n"
        f"drawing_hash: {canonical}\n"
        f"confirmation_at: {timestamp}\n"
        f"dryrun_summary_sha256: {sha(RUN / 'dryrun/summary.json')}\n"
        f"negatives_summary_sha256: {sha(RUN / 'negatives/summary.json')}\n"
        f"facts_sha256: {sha(RUN / 'facts.json')}\n"
        "evidence_latest_mtime: 见 run/ 下文件时间（均早于本收据）\n"
        "pending: reviews/DRW-0009.rev3.review.json 尚未落盘；落盘后复跑 list 门并记 run/03-post-review-check.out\n"
        "signed_by: supervisor\n"
        "note: 最终干跑（含 A2-1r5 的代码修正后重跑）落盘后才签字；本收据绑定三份摘要，不用 mtime 证明顺序。\n",
        encoding="utf-8", newline="\n",
    )
    print("drawing_hash:", canonical)
    print("md_sha256:", hashlib.sha256(raw).hexdigest())
    print("bytes_len:", len(raw))


if __name__ == "__main__":
    main(sys.argv[1])
