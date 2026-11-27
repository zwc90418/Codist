"""一次性补丁 12：命令短语换成自写的引号感知词法。

``shlex`` 的非 POSIX 模式不支持 ``--root="a b"``（引号不在 token 开头），
POSIX 模式又会把引号与注释信息一起丢掉。这里自己走一遍字符：
引号内的空格与 ``#`` 都属于实参；引号外的 ``#``/``&&``/``|``/``;``/``>`` 结束这条命令。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

OLD = '''def _split_command_tokens(rest: str) -> list[str]:
    """命令短语的词法分析。

    用非 POSIX 模式保留引号：这样能区分“引号里的 ``#dir``（是值）”与“引号外的 ``#``
    （注释/连接符，命令到此为止）”，也不会把引号内的空格切碎。
    """
    try:
        pieces = shlex.split(rest, posix=False)
    except ValueError:  # 引号不配对：退回空白切分，交给真实 parser 判
        pieces = rest.split()
    tokens: list[str] = []
    for raw in pieces:
        quoted = len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"')
        if quoted:
            # 引号里是原样的实参：不裁剪标点、不当注释（r8 P1）。
            tokens.append(raw[1:-1])
            continue
        token = _strip_token(raw)
        if not token or token in _STOP_TOKENS or token.startswith("#"):
            break
        tokens.append(token)
    return tokens
'''

NEW = '''def _split_command_tokens(rest: str) -> list[str]:
    """命令短语的引号感知词法：引号内原样保留，引号外按 shell 的终止符截断。

    - ``--root="a b"`` 是一个 token（引号内的空格不切）；
    - 引号内的 ``#`` / ``)`` 是实参，不裁剪、不当注释（r8 P1）；
    - 引号外的 ``#``、``&&``、``|``、``;``、``>`` 结束整条命令；
    - 未加引号的 token 才裁掉正文标点（``。``/``)`` 之类）。
    """
    tokens: list[str] = []
    buffer: list[str] = []
    quote = ""
    quoted = False
    started = False

    def flush() -> bool:
        nonlocal buffer, quoted, started
        if not started:
            return True
        token = "".join(buffer)
        if not quoted:
            token = _strip_token(token)
            if not token or token in _STOP_TOKENS or token.startswith("#"):
                return False
        tokens.append(token)
        buffer, quoted, started = [], False, False
        return True

    for char in rest:
        if quote:
            if char == quote:
                quote = ""
            else:
                buffer.append(char)
            continue
        if char in ("'", '"'):
            quote = char
            quoted = True
            started = True
            continue
        if char.isspace():
            if not flush():
                return tokens
            continue
        buffer.append(char)
        started = True
    flush()
    return tokens
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "词法函数锚点不唯一"
    source = source.replace(OLD, NEW)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")
    probe = ROOT / "dispatch" / "DRW-0019" / "T03" / "run" / "probe_surface.py"
    text = probe.read_text(encoding="utf-8")
    old_case = '    ("{python} -m codist.prd --frobnicate --help", False),\n'
    new_case = '    ("{python} -m codist.prd --frobnicate --help", True),  # argparse 遇 --help 直接退 0\n'
    assert text.count(old_case) == 1
    probe.write_text(text.replace(old_case, new_case), encoding="utf-8", newline="\n")
    print("补丁 12 已应用：自写引号感知词法")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
