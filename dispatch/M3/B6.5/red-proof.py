"""B6.5 红证：把冻结门的任务号解析换回修复前实现，接缝测试必须变红。

用法（仓库根，`$env:PYTHONPATH='F:\\codist\\src'`）：

    py dispatch/M3/B6.5/red-proof.py

判据是**精确**的：只跑 6 条接缝/单点测试，必须恰好 6 failures、0 errors；
把 ``_frozen_tasks`` 换回修复前实现后仍全过（或出现环境错误）都算红证失败。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import drawing  # noqa: E402
from codist.drawing_schema import is_dict, is_str  # noqa: E402

OLD_FROZEN = ("task.activated", "task.completed", "task.accepted", "dispatch.requested")


def old_frozen(events, drawing_id):
    """B6.5 修复前的实现：只读 payload.task_id / object.kind == "task"。"""
    frozen = set()
    for event in events:
        if not is_dict(event) or event.get("type") not in OLD_FROZEN:
            continue
        payload = event.get("payload") if is_dict(event.get("payload")) else {}
        task_id = payload.get("task_id")
        if not is_str(task_id):
            obj = event.get("object")
            if is_dict(obj) and obj.get("kind") == "task":
                task_id = obj.get("id")
        owner = payload.get("drawing_id")
        if is_str(task_id) and owner in (None, drawing_id):
            frozen.add(task_id)
    return frozen


drawing._frozen_tasks = old_frozen

NAMES = [
    "tests.test_task_freeze.DispatchFreezeContractTest.test_real_requested_target_freezes",
    "tests.test_task_freeze.DispatchFreezeContractTest.test_ended_half_pairs_with_requested",
    "tests.test_task_freeze.DispatchProducerSeamTest.test_dispatched_expected_change_is_refused",
    "tests.test_task_freeze.DispatchProducerSeamTest.test_dispatched_traces_change_is_refused_by_upgrade_check",
    "tests.test_task_freeze.DispatchProducerSeamTest.test_requested_half_without_ended_still_freezes",
    "tests.test_task_freeze.DispatchProducerSeamTest.test_undispatched_task_in_same_drawing_stays_editable",
]
EXPECTED = len(NAMES)

suite = unittest.TestLoader().loadTestsFromNames(NAMES)
result = unittest.TextTestRunner(verbosity=2).run(suite)
failures, errors = len(result.failures), len(result.errors)
print(f"红证：testsRun={result.testsRun} failures={failures} errors={errors}")
if result.testsRun != EXPECTED or failures != EXPECTED or errors:
    print(f"红证不成立：期望 testsRun={EXPECTED} failures={EXPECTED} errors=0")
    sys.exit(1)
print("红证成立：修复前实现下，6 条接缝/单点测试恰好全红。")
