"""修 v3 生成器的四处：EXTRA 的 owner 必须是图内模块、去掉 EXTRA 的 consumes、assert 截断 290。"""

from __future__ import annotations

import re
from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")

    # ① EXTRA 里既有的「改既有文件」交付物：owner 换成驱动它的图内模块。
    owner_map = {
        '"owner": "review_checks"': '"owner": "agents_config"',
        '"owner": "ledger"': '"owner": "ledger_view"',
        '"owner": "dispatch"': '"owner": "deferred_resume"',
        '"owner": "codes"': '"owner": "worker"',
    }
    for old, new in owner_map.items():
        t = t.replace(old, new)

    # ② 去掉 EXTRA 定义里的 consumes 键（改既有文件不 produces 符号，也就不该 consumes）。
    t = re.sub(r'\n\s+"consumes": \["[^"]*"\],', "", t)
    t = re.sub(r'\n\s+"consumes": \[\],', "", t)

    # ③ test_item 的 consumes 不再并入 EXTRA。
    t = t.replace(
        '        consumed = ([{"kind": "symbol", "ref": SYMBOLS[m]} for m in CONSUMES.get(tid, [])]\n'
        '                    + [{"kind": "symbol", "ref": r} for r in EXTRA.get(tid, {}).get("consumes", [])])',
        '        consumed = [{"kind": "symbol", "ref": SYMBOLS[m]} for m in CONSUMES.get(tid, [])]',
    )

    # ④ assert 上限 300 字：截到 290。
    t = t.replace(
        '"assert": f"{ac_id}/{case}：{acs[ac_id].get(\'criterion\', \'\')}"',
        '"assert": f"{ac_id}/{case}：{acs[ac_id].get(\'criterion\', \'\')[:285]}"',
    )

    P.write_text(t, encoding="utf-8", newline="")
    compile(t, str(P), "exec")
    print("patched ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
