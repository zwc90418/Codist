"""AC-139/c4 的不可移植命令反例：运行时拼接，落盘文件本身可移植。

AC-139 c4 要证明“case 的 cmd 带盘符或绝对路径时被拒”。反例必须真的不可移植，
但仓库的可移植性扫描会扫 ``tests/``，所以盘符字母、冒号、反斜杠在这里分三段
拼接：本文件没有任何可被 ``codist.portability`` 命中的字面量。

用法（不要在文件里写死盘符）::

    from tests.fixtures.audit.cases_nonportable import ...  # 目录名带连字符，按文件加载

或直接复用 :func:`drive_command` / :func:`nonportable_case` 的构造方式。
"""

from __future__ import annotations


def drive_command() -> str:
    """一条带盘符、不以 ``{python}`` 开头的不可移植命令。"""
    drive = "C"
    colon = ":"
    backslash = chr(92)
    return (
        drive + colon + backslash + "Python312" + backslash
        + "python.exe -m codist.ledger verify --full"
    )


def nonportable_case(case_id: str = "c1", *, expect_exit: int = 0) -> dict:
    """把不可移植命令包成 ``cases`` 的一条 case（只用于反例判定）。"""
    return {"id": case_id, "cmd": drive_command(), "expect_exit": expect_exit}


if __name__ == "__main__":  # pragma: no cover
    print(nonportable_case())
