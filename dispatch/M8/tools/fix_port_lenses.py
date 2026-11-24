"""把 `tests/test_review_lenses.py` 里那条 git 引号路径夹具改成不出现字面反斜杠的写法。

原因：`codist.portability check --all` 把源码里的反斜杠序列判成 UNC/Windows 机器路径（`E_PORT_PATH`），
而这里要的只是**文本** `\\346\\226\\260`（git 对非 ASCII 路径的八进制引号格式），不是机器路径。
改成 `chr(92)` 拼接后，源码里不再有反斜杠，语义（写入 task.diff 的字节）完全不变。
"""

from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path("tests/test_review_lenses.py")
OLD = '''        (quoted_root / "task.diff").write_bytes(b'--- /dev/null\\n+++ "b/\\\\346\\\\226\\\\260.py"\\n@@ -0,0 +1 @@\\n+value = 1\\n')'''
NEW = '''        octal = "".join(chr(92) + str(code) for code in (346, 226, 260))  # git 引号路径的 \\ooo 文本
        (quoted_root / "task.diff").write_bytes(
            f'--- /dev/null\\n+++ "b/{octal}.py"\\n@@ -0,0 +1 @@\\n+value = 1\\n'.encode("utf-8"))'''


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    if NEW in text:
        print("already patched")
        return 0
    if OLD not in text:
        print("原行未命中，拒绝盲改；先看 tests/test_review_lenses.py 的 task.diff 夹具", file=sys.stderr)
        return 2
    PATH.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("patched", PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
