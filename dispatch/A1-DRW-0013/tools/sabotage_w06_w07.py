"""F4 佐证：抽掉 W-06/W-07 声称验证的调用后，负例必须变红。

只在本进程内做 sabotage，不改任何文件：
- W-06：把 ``codist.evaluate.machine_pass_rate`` 置 None，run_chain 在汇总时 TypeError；
- W-07：删掉 ``codist.evaluate.report_json``，``tests.test_evaluate`` 的顶层 import 失败。

退出码 0 表示“两条负例在 sabotage 下都真的红了”；1 表示至少一条仍绿（证据不足）。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))


def run(name: str) -> tuple[bool, str]:
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    return result.wasSuccessful(), name


def main() -> int:
    import codist.evaluate as evaluate

    # W-06：先导入测试模块，再把汇总函数抽掉；run_chain 会在构造 machine 时失败。
    import tests.test_evaluate as test_module  # noqa: F401

    original = evaluate.machine_pass_rate
    evaluate.machine_pass_rate = None  # type: ignore[assignment]
    try:
        ok, name = run(
            "tests.test_evaluate.DeterminismTest."
            "test_report_is_sorted_json_without_timestamps_or_absolute_paths"
        )
        print(f"W-06 sabotage: {name} successful={ok} (expect False)")
        w06_red = not ok
    finally:
        evaluate.machine_pass_rate = original  # type: ignore[assignment]

    # W-07：删掉 report_json 后重新导入测试模块，顶层 from-import 必须失败。
    saved = evaluate.report_json
    del evaluate.report_json
    try:
        for module_name in [key for key in sys.modules if key == "tests.test_evaluate"]:
            del sys.modules[module_name]
        try:
            __import__("tests.test_evaluate")
        except ImportError as exc:
            print(f"W-07 sabotage: import tests.test_evaluate raised ImportError: {exc}")
            w07_red = True
        else:
            print("W-07 sabotage: import tests.test_evaluate still succeeded (unexpected)")
            w07_red = False
    finally:
        evaluate.report_json = saved  # type: ignore[assignment]

    return 0 if (w06_red and w07_red) else 1


if __name__ == "__main__":
    raise SystemExit(main())
