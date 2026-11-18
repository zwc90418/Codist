"""督导签字工具（DRW-0009 rev3）。只改 confirmation 块，不动其余字节。"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")
from codist.drawing_schema import drawing_hash

MD = Path("drawings/DRW-0009.md")
CAPABILITY = "operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override"
FENCE = re.compile(r"(?<=```codist-drawing\n).*?(?=\n```)", re.S)


def main(timestamp: str) -> None:
    text = MD.read_text(encoding="utf-8")
    block = json.loads(FENCE.search(text).group())
    assert block["revision"] == 3 and block["schema"] == "codist/drawing@7"
    canonical = drawing_hash(block)
    if block.get("confirmation"):
        raise SystemExit("已签字：不要重复签")
    block["confirmation"] = {
        "at": timestamp,
        "by": "supervisor",
        "capability_ref": CAPABILITY,
        "drawing_hash": canonical,
    }
    assert drawing_hash(block) == canonical, "confirmation 不得影响规范化哈希"
    signed = (text[:FENCE.search(text).start()] + json.dumps(block, ensure_ascii=False, indent=2)
              + text[FENCE.search(text).end():])
    MD.write_text(signed, encoding="utf-8", newline="\n")
    raw = MD.read_bytes()
    print(f"drawing_hash: {canonical}")
    print(f"md_sha256: {hashlib.sha256(raw).hexdigest()}")
    print(f"bytes_len: {len(raw)}")
    print(f"confirmation_at: {timestamp}")


if __name__ == "__main__":
    main(sys.argv[1])
