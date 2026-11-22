"""按当前 PRD 重冻 docs/prd-contract-baseline.json（督导自用工具，M8 rev37 批次）。

规则（与 `prd_contract_baseline.evaluate` 对齐）：
  * pin = (prd_id, revision, prd_hash(block))，必须是当前文件；
  * items 只保留「当前仍存在的契约债」——已修好的必须删（留着会 `E_PRD_BASELINE_STALE`）；
  * 已存在的债沿用原 owner/due/reason；出现**新债**直接报错退出（不许悄悄登记）。

用法：python dispatch/M8/tools/freeze_contract_baseline.py [--write]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import prd_parse  # noqa: E402
from codist.canonical import prd_hash  # noqa: E402
from codist.prd_contract_baseline import RULES, _acceptance_ids, _debt_key  # noqa: E402

BASELINE = Path("docs/prd-contract-baseline.json")
PRD = Path("prd/PRD-0001.md")
PY = sys.executable


def check_findings() -> list[dict]:
    proc = subprocess.run(
        [PY, "-m", "codist.prd", "check", str(PRD)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if proc.returncode not in (0, 1, 2):
        raise SystemExit(f"prd check 异常退出 {proc.returncode}: {proc.stderr[:400]}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"prd check 输出不是 JSON: {exc}\n{proc.stdout[:400]}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)

    block, problems = prd_parse.parse_document(PRD.read_text(encoding="utf-8"))
    if block is None:
        raise SystemExit(f"PRD 机器块解析失败：{problems[:3]}")
    ac_ids = _acceptance_ids(block)
    old = json.loads(BASELINE.read_text(encoding="utf-8"))
    old_items = {(i["ac_id"], i["rule"]): i for i in old["items"]}

    findings = check_findings()
    keys: dict[tuple[str, str], str] = {}
    for item in findings:
        if item.get("code") != "E_AC_UNVERIFIABLE":
            continue
        key = _debt_key(item, ac_ids)
        if key is None:
            raise SystemExit(f"契约债无法归键：{item.get('path')} / {item.get('message')[:80]}")
        keys.setdefault(key, item.get("message", ""))

    new_items = []
    for key in sorted(keys):
        ac_id, rule = key
        previous = old_items.get(key)
        if previous is None:
            raise SystemExit(
                f"出现新契约债 {ac_id} {rule}，必须先修或由操作员登记 owner/due：\n"
                f"  {keys[key][:160]}"
            )
        new_items.append({
            "ac_id": ac_id,
            "due": previous["due"],
            "owner": previous["owner"],
            "reason": previous["reason"],
            "rule": rule,
        })

    dropped = sorted(set(old_items) - set(keys))
    pin = {
        "hash": prd_hash(dict(block)),
        "id": block["prd_id"],
        "revision": block["revision"],
    }
    data = {
        "frozen_at": date.today().isoformat(),
        "items": new_items,
        "prd": pin,
        "schema": "codist/prd-contract-baseline@1",
    }
    print(f"旧基线 {len(old_items)} 条 → 新基线 {len(new_items)} 条；pin={pin['id']} rev{pin['revision']} {pin['hash'][:12]}…")
    if dropped:
        print(f"已修好、从基线删除 {len(dropped)} 条：")
        for ac_id, rule in dropped:
            print(f"  - {ac_id} {rule}")
    if not args.write:
        print("（dry-run：加 --write 落盘）")
        return 0
    BASELINE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print("已写盘", BASELINE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
