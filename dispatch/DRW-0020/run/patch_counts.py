"""One-off: update count references in the drawing builder (r2 -> r3 wording)."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")
subs = [
    (
        "M7 worker 运行时七类契约的回归骨架（本图七个 REQ 共用这一个文件）",
        "M7 worker 运行时九类契约的回归骨架（本图七个 REQ 共用这一个文件）",
    ),
    (
        "同一轮复跑**本图的八个类**（不跑 DRW-0021 的六个类）",
        "同一轮复跑**本图的八个业务契约类**（不跑 DRW-0021 的六个类，也不跑 C-09 的 Docs）",
    ),
    (
        "tests.test_worker_contract 的八个类退出 0；命令显式列出八个类",
        "tests.test_worker_contract 的八个业务契约类退出 0；命令显式列出这八个类名",
    ),
    (
        '"集成收口：八个类逐条复跑、跨图改动核对与 M7 worker 教学增量（交叉）"',
        '"集成收口：八个业务类逐条复跑、四处跨图改动核对与 M7 worker 教学增量（交叉）"',
    ),
    (
        '"不得用整文件一条命令代替“八个类显式列出 + 每个入口逐条复跑”"',
        '"不得用整文件一条命令代替“八个业务类显式列出 + 每个入口逐条复跑 + Docs 单独跑”"',
    ),
    (
        '"assert": "本图八个类在同一轮里同时全绿；命令显式列出类名',
        '"assert": "本图八个业务契约类在同一轮里同时全绿；命令显式列出类名',
    ),
    (
        '"逐条命令与退出码、七个入口的复跑顺序、八个类同轮复跑的汇总、Docs 类的核对结果"',
        '"逐条命令与退出码、七个入口的复跑顺序、八个业务类同轮复跑的汇总、Docs 类的核对结果"',
    ),
    (
        '"input_hash": "七类契约文件的 sha256 与整文件复跑的退出码"',
        '"input_hash": "九类契约文件的 sha256 与八个业务类同轮复跑的退出码"',
    ),
    ('"name": "七类契约的集成入口"', '"name": "九类契约的集成入口"'),
    (
        "SelfReview` 七类，DRW-0021 声明 `Lifecycle / Submit / DryRun / Channels / Activation / Teaching` 六类；",
        "SelfReview / Docs` 九类，DRW-0021 声明 `Lifecycle / Submit / DryRun / Channels / Activation / Teaching` 六类；",
    ),
]
for old, new in subs:
    if old not in t:
        print("MISS:", old[:50])
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
