"""一次性补丁 3：``skill_commands`` 在路径结束后继续扫开关；修正 c6 的期望值。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_LOOP = '''            for token in tokens:
                if token.startswith("--"):
                    flags.append(token.split("=", 1)[0])
                    continue
                if token.startswith("-"):
                    continue
                if node is not None and node.children and not flags:
                    child = node.children.get(token)
                    path.append(token)
                    node = child  # 未知的一段也记下来，交给漂移核对报
                    continue
                if node is None and not path and not flags:
                    path.append(token)
                # 路径已经解析到叶子（或已出现开关）后，裸词都是位置参数/值。
                break
'''
NEW_LOOP = '''            path_closed = False
            for token in tokens:
                if token.startswith("--"):
                    flags.append(token.split("=", 1)[0])
                    continue
                if token.startswith("-"):
                    continue
                if path_closed:
                    # 路径结束后的裸词是位置参数或开关的值；开关本身还要继续扫。
                    continue
                if node is not None and node.children and not flags:
                    child = node.children.get(token)
                    path.append(token)
                    node = child  # 未知的一段也记下来，交给漂移核对报
                    continue
                if node is None and not path and not flags:
                    path.append(token)
                path_closed = True
'''

OLD_EXPECT = 'self.assertEqual(references[0].path, "")\n'
NEW_EXPECT = 'self.assertEqual(references[0].path, ())\n'


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD_LOOP) == 1, "skill_commands 锚点不唯一"
    DOCTOR.write_text(source.replace(OLD_LOOP, NEW_LOOP), encoding="utf-8", newline="\n")
    text = TESTS.read_text(encoding="utf-8")
    assert text.count(OLD_EXPECT) == 1, "c6 期望值锚点不唯一"
    TESTS.write_text(text.replace(OLD_EXPECT, NEW_EXPECT), encoding="utf-8", newline="\n")
    print("已补丁：路径结束后继续扫开关；c6 期望值改为空元组")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
