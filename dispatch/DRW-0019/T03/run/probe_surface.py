"""只读探针：把 r1–r8 评审用过的复现命令逐条跑一遍，打印真实判断。

用法（仓库根）：``py dispatch/DRW-0019/T03/run/probe_surface.py``

判据现在是**真实 argparse**：doctor 截获目标 CLI 的 parser，再用 ``parse_known_args``
判 skill 里的 argv（不是 doctor 自己重写的一套语义）。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from codist import doctor  # noqa: E402

CASES: tuple[tuple[str, bool], ...] = (
    # r4：派生开关 / help
    ("{python} -m codist.drawing check drawings/DRW-0019.md --stage list --no-strict", True),
    ("{python} -m codist.drawing audit DRW-0019 --no-strict", True),
    ("{python} -m codist.impact status --help", True),
    ("{python} -m codist.plan --help", True),
    # r5：父层 help / 缺值后的非法开关
    ("{python} -m codist.prd --help", True),
    ("{python} -m codist.drawing registry --help", True),
    ("{python} -m codist.sources --help", True),
    ("{python} -m codist.prd frobnicate --help", False),
    ("{python} -m codist.prd --frobnicate --help", True),  # argparse 遇 --help 直接退 0
    ("{python} -m codist.sources --root --frobnicate check", False),
    ("{python} -m codist.plan --root --frobnicate", False),
    ("{python} -m codist.plan --root . --check", True),
    # r6：短开关 / 层级 / 引号 / 前缀缩写
    ("{python} -m codist.plan -Z", False),
    ("{python} -m codist.sources check -Z", False),
    ("{python} -m codist.prd -h", True),
    ("{python} -m codist.drawing registry -h", True),
    ("{python} -m codist.prd --strict check prd/PRD-0001.md", False),
    ("{python} -m codist.prd check prd/PRD-0001.md --strict", True),
    ('{python} -m codist.sources --root "a b" check', True),
    ("{python} -m codist.plan --che", True),
    ("{python} -m codist.sources --roo . check", True),
    ("{python} -m codist.sources --p . check", False),
    # r7：内联值 / 引号值 / help 缩写 / -- 终止符
    ("{python} -m codist.sources --root=. check", True),
    ("{python} -m codist.sources --root=. frobnicate check", False),
    ('{python} -m codist.sources --root "#dir" check', True),
    ('{python} -m codist.plan --root "#dir" --frobnicate', False),
    ("{python} -m codist.plan --he", True),
    ("{python} -m codist.prd --he", True),
    ("{python} -m codist.sources -- check", True),
    # r8：内联引号值 / 引号里的标点 / -- 跨子解析器 / 负数 / 值个数
    ('{python} -m codist.plan --root="a # b" --frobnicate', False),
    ('{python} -m codist.sources --root="a b" check', True),
    ('{python} -m codist.sources "check)"', False),
    ("{python} -m codist.prd -- check prd/PRD-0001.md --frobnicate", False),
    ("{python} -m codist.sources --root -1 check", True),
    ("{python} -m codist.plan --check=true", False),
    # r9：转义引号 / 围栏反引号 / 围栏标点 / 统一入口 help / shell 语法
    ('{python} -m codist.plan --root "a\\" # b" --frobnicate', False),
    ("```sh\n{python} -m codist.plan --root '`' --frobnicate\n```\n", False),
    ("```sh\n{python} -m codist.sources check]\n```\n", False),
    ("{python} -m codist --help", True),
    ("{python} -m codist.plan --check; echo done", False),
    ("{python} -m codist.plan --check>out", False),
    ("{python} -m codist.plan --root", False),
    # r10：转义字面量 / 双引号转义子集 / ~~~ 围栏 / 行内 span / 重定向 / 续行 / 未闭合引号
    ("```sh\n{python} -m codist.plan \\#\n```\n", False),
    ('```sh\n{python} -m codist.sources "\\check"\n```\n', False),
    ("~~~sh\n{python} -m codist.sources check]\n~~~\n", False),
    ("`{python} -m codist.sources check]`", False),
    ("``{python} -m codist.sources check]``", False),
    ("{python} -m codist.plan --check >out --frobnicate", False),
    ("```sh\n{python} -m codist.plan --check\\\n --frobnicate\n```\n", False),
    ('```sh\n{python} -m codist.sources "check\n```\n', False),
    # r11：代码范围里的 # / 行内 span 范围 / 围栏类型与长度 / 单引号反斜杠
    ("```sh\n{python} -m codist.plan # --frobnicate\n```\n", False),
    ("```sh\n{python} -m codist.plan # ;\n```\n", False),
    ("` {python} -m codist.sources check] `", False),
    ("~~~sh\n```\n{python} -m codist.sources check]\n~~~\n", False),
    ("````text\n```\n{python} -m codist.sources check]\n````\n", False),
    ("```sh\n{python} -m codist.sources --root '\\dir' check\n```\n", True),
    # r12：反引号围栏的 info string 不含反引号 → 是行内代码
    ("```{python} -m codist.sources check]```", False),
    ("````{python} -m codist.sources check]````", False),
    # r13：孤立反引号是普通文本，不吞掉后面的合法 span
    ("A lone ` before ``{python} -m codist.sources check``", True),
    # r14：被转义的反引号不是代码分隔符
    ("An escaped \\` before `{python} -m codist.sources check]`", False),
    ("Even \\\\ before `{python} -m codist.sources check]`", False),
    # r15：span 内的反斜杠是字面量（命令取到反引号或行尾为止）
    ("`prefix\\` `{python} -m codist.sources check]`", False),
    # 更早几轮的形状
    ("{python} -m codist.arch check arch/ARCH-0001.md --placeholder", True),
    ("{python} -m codist.arch register arch/ARCH-0001.md --placeholder", False),
    ("{python} -m codist.sources --root . check", True),
    ("{python} -m codist.sources check --root .", True),
    ("{python} -m codist.drawing registry rebuild --check", True),
    ("{python} -m codist.drawing registry --check", False),
    ("{python} -m codist.drawing registry frobnicate", False),
    ("{python} -m codist prd check prd/PRD-0001.md --root .", True),
    ("{python} -m codist.nonexistent --x", False),
    ("{python} -m codist.next", True),
)


def main() -> int:
    bad = 0
    for command, expected_ok in CASES:
        references = doctor.skill_commands(command)
        if len(references) != 1:
            print("BAD", command, "| 解析出", len(references), "条引用")
            bad += 1
            continue
        problem = doctor._command_problem(references[0])
        ok = (problem == "") == expected_ok
        bad += 0 if ok else 1
        print(("OK " if ok else "BAD"), command, "|", problem or "supported")
    print(f"\n{len(CASES)} 条探针，{bad} 条不符合预期。")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
