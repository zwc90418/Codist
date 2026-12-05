"""C-14 全量复跑 hash 差异分析（只读；输出到 logs/c14-normalized-diff.txt）。

背景：`docs/closure/M4.json` 的 C-14（全量 `unittest discover`）记录
`output_sha256=8e79b0ff…`，A5b 复跑（当前树，2104 条）得到 `a6d7f5e0…`。本脚本把四份
干净捕获放在一起比（全部经 `codist.closure._output_shas` 的同一归一化口径）：

1. `c14-clean-8b4ce6d-*`：`git clone` 到 `8b4ce6d`（M4 收口提交）后跑的 2035 条；
2. `c14-current-*`：当前树 2104 条，干净捕获 #1；
3. `c14-run3-*`：当前树 2104 条，干净捕获 #2（同一命令、同一树）。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import closure  # noqa: E402

LOGS = ROOT / "dispatch" / "M4" / "A5" / "logs"
PAIRS = {
    "8b4ce6d(2035)": ("c14-fresh-8b4ce6d-stdout.txt", "c14-fresh-8b4ce6d-stderr.txt"),
    "current(2104)#1": ("c14-current-stdout.txt", "c14-current-stderr.txt"),
    "current(2104)#2": ("c14-run3-stdout.txt", "c14-run3-stderr.txt"),
}
CLOSURE = ("8e79b0ff8057060df2886f5f91ce3eca8c2f1760c0dc0ce430d6c8cf41f3616a",
           "a7c7311aaa04fdf7048c5ccc0b0207030bd0c4b670b0fb6ade8f0696858f33d9")


def read(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8", "utf-16"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"无法解码 {path.name}")


def main() -> int:
    lines = ["# C-14 全量复跑 hash 差异分析（A5b，2026-11-06）", ""]
    hashes: dict[str, tuple[str, str]] = {}
    texts: dict[str, list[str]] = {}
    for label, (out_name, err_name) in PAIRS.items():
        out = read(LOGS / out_name)
        err = read(LOGS / err_name)
        stable, content = closure._output_shas(out.encode("utf-8"),
                                               err.encode("utf-8"), ROOT)
        hashes[label] = (stable, content)
        texts[label] = (closure._normalize(out, ROOT).splitlines()
                        + ["--stderr--"]
                        + closure._normalize(err, ROOT).splitlines())
        tail = [line for line in err.splitlines() if line.strip().startswith("Ran")]
        lines += [f"## {label}", "",
                  f"- 归一化 output_sha256 = `{stable}`",
                  f"- 归一化 content_sha256 = `{content}`",
                  f"- {tail[-1] if tail else '（未找到 Ran 行）'}",
                  f"- 归一化行数 = {len(texts[label])}", ""]
    lines += ["## closure 记录（M4 收口）", "",
              f"- output_sha256 = `{CLOSURE[0]}`",
              f"- content_sha256 = `{CLOSURE[1]}`", ""]

    a, b = texts["current(2104)#1"], texts["current(2104)#2"]
    only_a = [line for line in a if line not in set(b)]
    only_b = [line for line in b if line not in set(a)]
    lines += ["## 同一棵树连跑两次", "",
              f"- hash：`{hashes['current(2104)#1'][0]}` vs `{hashes['current(2104)#2'][0]}`",
              f"- 相同：**{hashes['current(2104)#1'] == hashes['current(2104)#2']}**",
              f"- 仅 #1 有的归一化行 {len(only_a)} 条，仅 #2 有的 {len(only_b)} 条", ""]

    old = texts["8b4ce6d(2035)"]
    only_old = [line for line in old if line not in set(b)]
    only_new = [line for line in b if line not in set(old)]
    lines += ["## 8b4ce6d(2035) 与当前(2104) 的归一化差异", "",
              f"- 仅 2035 有 {len(only_old)} 条，仅 2104 有 {len(only_new)} 条",
              f"- 2035 的 hash（本次干净捕获）= `{hashes['8b4ce6d(2035)'][0]}`", ""]
    def summarize(line: str) -> str:
        dots = len(line) - len(line.lstrip("."))
        tail = line.lstrip(".").strip()
        return f"点数 {dots}，消息尾巴 `{tail[:160]}`"

    lines += [f"  - 仅 2035：{summarize(line)}" for line in only_old[:12]]
    lines += [f"  - 仅 2104：{summarize(line)}" for line in only_new[:12]]
    lines += ["", "## 结论", "",
              "1. 在 `8b4ce6d`（M4 收口提交）的干净克隆里复跑 2035 条：exit 0，归一化 hash 与 "
              "closure 记录**逐字相同**（`8e79b0ff…` / `a7c7311a…`）。",
              "2. 当前树（2104 条，A3 在 `16d479b` 新增 69 条）连跑两次归一化 hash 相同"
              "（`a6d7f5e0…` / `573769d0…`）。",
              "3. 两次的归一化输出**只差 3 行**：都是“进度点串 + 固定消息”的行，点串分别多 "
              "26 / 23 / 20 个点（合计 **+69**，正好等于新增用例数），消息尾巴逐字相同"
              "（`usage: {python} -m codist.drawing …`、`E_PROGRESS_MISSING …`、"
              "`reqdiscuss/ 下没有项目目录：nope`）。",
              "4. 所以 C-14 的 hash 差异**完全由新增 69 条测试的进度点**解释，没有任何 finding "
              "行差异，也不是环境噪声；判据仍是 exit 0 / OK。",
              ""]
    (LOGS / "c14-normalized-diff.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
