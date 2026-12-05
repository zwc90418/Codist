"""补丁 15b：围栏内的行仍要抽取命令（上一版把整行 continue 掉了）。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

OLD = '''    references: list[CommandRef] = []
    fence_char = ""
    fence_len = 0
    for number, line in enumerate(text.splitlines(), 1):
        marker = _fence_marker(line)
        if fence_char:
            # 只有“同字符、长度不短于开头、行尾无内容”的围栏行才关闭（r11 P1）。
            if (
                marker is not None
                and marker[0] == fence_char
                and marker[1] >= fence_len
                and not marker[2].strip()
            ):
                fence_char, fence_len = "", 0
            continue
        if marker is not None:
            fence_char, fence_len = marker[0], marker[1]
            continue
        spans = _code_spans(line)
        for match in _COMMAND_RE.finditer(line):
            module = match.group(1) or "__main__"
            span = next(
                (item for item in spans if item[0] <= match.start() < item[1]), None
            )
            if span is not None:
                rest = line[match.end():span[1]]
                literal = True
            else:
                rest = line[match.end():]
                literal = False
            tokens, error = _split_command_tokens(rest, literal=literal)
            references.append(
                CommandRef(number, f"codist.{module}", tuple(tokens), error)
            )
'''
NEW = '''    references: list[CommandRef] = []
    fence_char = ""
    fence_len = 0
    for number, line in enumerate(text.splitlines(), 1):
        marker = _fence_marker(line)
        in_fence = bool(fence_char)
        if in_fence:
            # 只有“同字符、长度不短于开头、行尾无内容”的围栏行才关闭（r11 P1）；
            # 围栏内的其他行仍要抽取命令（只是按 literal 处理）。
            if (
                marker is not None
                and marker[0] == fence_char
                and marker[1] >= fence_len
                and not marker[2].strip()
            ):
                fence_char, fence_len = "", 0
                continue
        elif marker is not None:
            fence_char, fence_len = marker[0], marker[1]
            continue
        spans = _code_spans(line)
        for match in _COMMAND_RE.finditer(line):
            module = match.group(1) or "__main__"
            span = next(
                (item for item in spans if item[0] <= match.start() < item[1]), None
            )
            if in_fence:
                rest = line[match.end():]
                literal = True
            elif span is not None:
                rest = line[match.end():span[1]]
                literal = True
            else:
                rest = line[match.end():]
                literal = False
            tokens, error = _split_command_tokens(rest, literal=literal)
            references.append(
                CommandRef(number, f"codist.{module}", tuple(tokens), error)
            )
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "围栏循环锚点不唯一"
    DOCTOR.write_text(source.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("补丁 15b 已应用：围栏内仍抽取命令")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
