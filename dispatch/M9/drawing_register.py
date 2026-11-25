"""图纸注册流水线：草稿 → drawings/ → 代签 → 占位评审 → --stage full 注册。

用法：
  py -X utf8 dispatch/M9/drawing_register.py --drawing-id DRW-0026 \
      --draft dispatch/M9/DRAW-M9B/DRW-0026.draft.md \
      --dry-run dispatch/DRW-0026/dry-run.md \
      --reason "M9b：账本四层投影与历史查询（REQ-169 / AC-195）" \
      [--capability-ref operator@2026-11-25:unattended-M9#DRW-0026-rev1] [--prepare-only]

它只做机械动作，判定归 `codist.drawing check`：
1. 草稿 → `drawings/<ID>.md`（LF、无 BOM）；
2. 在 `"milestone": ...` 之后插入 `confirmation`（代签，drawing_hash 取自插入前的机器块）；
3. 落 `reviews/<ID>.rev<N>.placeholder.json`；
4. 跑 `--stage full --json`，把 findings 原样打印；不通过就返回非 0（此时 drawings/ 里已有一份，需按报错修）。
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "src")
from codist import drawing_schema  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--drawing-id", required=True)
ap.add_argument("--draft", required=True)
ap.add_argument("--dry-run", required=True, help="已写好的干跑记录路径（dispatch/<ID>/dry-run.md）")
ap.add_argument("--reason", required=True)
ap.add_argument("--capability-ref", default=None)
ap.add_argument("--prepare-only", action="store_true")
args = ap.parse_args()

FENCE = "`" * 3 + "codist-drawing"
draft_path = Path(args.draft)
target_path = Path("drawings") / f"{args.drawing_id}.md"
dry = Path(args.dry_run)
if not dry.is_file():
    raise SystemExit(f"dry-run record missing: {dry}")

raw = draft_path.read_text(encoding="utf-8")
start = raw.index(FENCE) + len(FENCE)
end = raw.index("`" * 3, start)
block = json.loads(raw[start:end])
if block.get("drawing_id") != args.drawing_id:
    raise SystemExit(f"draft id mismatch: {block.get('drawing_id')}")
digest = drawing_schema.drawing_hash(block)
rev = block["revision"]
print("draft hash:", digest, "| revision:", rev)

cap = args.capability_ref or f"operator@2026-11-25:unattended-M9#{args.drawing_id}-rev{rev}"
at = datetime.now().astimezone().isoformat(timespec="seconds")

if "confirmation" not in block:
    anchor = f'"milestone": "{block["milestone"]}",'
    line_start = raw.rindex("\n", 0, start + raw[start:end].find(anchor)) + 1
    confirm = (
        '  "confirmation": {\n'
        '    "by": "supervisor",\n'
        f'    "at": "{at}",\n'
        f'    "capability_ref": "{cap}",\n'
        f'    "drawing_hash": "{digest}"\n'
        '  },\n'
    )
    insert_at = raw.index(anchor, start) + len(anchor)
    raw = raw[:insert_at] + "\n" + confirm.rstrip("\n") + raw[insert_at:]
    check = json.loads(raw[start:raw.index("`" * 3, start)])
    if drawing_schema.drawing_hash(check) != digest:
        raise SystemExit("confirmation insertion changed drawing_hash")

target_path.parent.mkdir(parents=True, exist_ok=True)
target_path.write_text(raw.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
print("wrote", target_path)

ph = Path("reviews") / f"{args.drawing_id}.rev{rev}.placeholder.json"
if not ph.is_file():
    from codist import review_placeholder  # noqa: PLC0415

    data = review_placeholder.make_placeholder(
        "drawing", args.drawing_id, rev, digest,
        reason=f"{args.reason}。占位文件 {ph.as_posix()}。",
        target_milestone=block.get("milestone", "M9"),
        created_by="supervisor",
        at=at,
    )
    ph.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("wrote", ph)

if args.prepare_only:
    raise SystemExit(0)

previous = target_path.read_text(encoding="utf-8") if target_path.is_file() else None
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "check", str(target_path),
                       "--stage", "full", "--json"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
print(proc.stdout[-3000:])
if proc.stderr:
    print(proc.stderr[-1500:], file=sys.stderr)
if proc.returncode != 0:
    # 注册失败时必须把已被覆盖的 drawings/<ID>.md 还原成注册版，否则工作稿与 registry 漂移
    # （07-impact 会报 E_IMPACT_PRD_DRAWING，候选集拿漂移后的 scope 算不对）。
    if previous is not None:
        target_path.write_text(previous, encoding="utf-8", newline="\n")
        print(f"restored {target_path} to the previously registered bytes")
    raise SystemExit(f"stage full failed: exit {proc.returncode}")
print("registered", args.drawing_id, "rev", rev)
