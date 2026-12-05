"""PRE-M6 / W1 回放：minor + affected.milestones 的 confirm/close 分离。

用法（仓库根，PYTHONPATH=src）：

    py -3 dispatch/PRE-M6/tools/w1_replay.py

它只在临时目录里造夹具，不触碰真实仓库的 ledger/arch/prd：
PRD rev19 + ARCH rev4（自举对）+ ``minor`` 记录（affected.milestones=[M1]）。

预期：

- ``milestones confirm`` 退 0（确认是对新对的合法响应，不再自锁）；
- ``closure confirm --milestone M1`` 退 2，stderr 首行 ``E_IMPACT_HOLD``。
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import arch_impact, closure, milestones  # noqa: E402
from codist.canonical import content_hash, prd_hash  # noqa: E402
from tests import design_chain_support as support  # noqa: E402


def main() -> int:
    temporary = tempfile.TemporaryDirectory()
    root = Path(temporary.name)
    prd = support.write_prd_doc(root)
    digest = prd_hash(prd)
    arch = dict(support.arch_block(revision=4),
                prd={"id": "PRD-0001", "rev": 19, "hash": digest})
    installed = support.append_arch(root, arch)
    support.append_prd(root, 19, digest=digest)
    support.write_impact(
        root, level="minor", prd_rev=19, arch_rev=4,
        affected={"components": [], "modules": [],
                  "milestones": ["M1"], "drawings": []},
    )

    block = support.milestones_block(
        {"id": "ARCH-0001", "rev": 4, "hash": installed["digest"]},
        {"hash": digest},
    )
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "MILESTONES.draft.md").write_text(
        support.milestones_markdown(block), encoding="utf-8", newline="\n")
    support.write_placeholder(
        root, kind="milestones", artifact_id="MILESTONES", revision=1,
        digest=content_hash(milestones.plan_document(block)),
    )

    status = arch_impact.status(root, now=support.FIXED_AT)
    print(f"level={status['level']} channels="
          f"{[(item['id'], item['available']) for item in status['channels']]}")
    print("point milestone_confirm hold:",
          arch_impact.check_hold(root, "milestone_confirm", events=support.events(root),
                                 prd_rev=19, arch_rev=4))
    print("point milestone_close M1 hold:",
          [item["code"] for item in arch_impact.check_hold(
              root, "milestone_close", events=support.events(root), milestone="M1")])

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        confirm_code = milestones.main(["confirm", "--root", str(root)])
    print(f"milestones confirm exit={confirm_code}")
    print(out.getvalue().strip())

    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        close_code = closure.main(["confirm", "--milestone", "M1", "--root", str(root)])
    first = (err.getvalue().splitlines() or [""])[0]
    print(f"closure confirm --milestone M1 exit={close_code}")
    print(f"closure stderr first line={first}")
    temporary.cleanup()
    return 0 if confirm_code == 0 and close_code == 2 and first.startswith("E_IMPACT_HOLD") else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
