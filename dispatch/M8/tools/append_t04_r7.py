"""把 T04 的裁定七摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定七（先读 dispatch/DRW-0024/T04/ruling-7.md）——`ReviewEntry` 两条旧断言迁移，不变量必须仍在

我独立复验发现 `tests/test_m6_review.ReviewEntry` 两条红（你未跑这个类）：
`test_c2:161` 断言产出 `*.report.md`（旧 Markdown 产物）；`test_c3:227` 目录替换用例的触发点（`os.link`）又失效。

1. 允许改 `tests/test_m6_review.py` 的 `ReviewEntry`，只做两件事：① 产物形状断言改成**单文件 JSON 报告**
   （按 AC-20，断言 `report=` 指向它；**不许**断言 Markdown 必须消失）；② 目录替换触发点移到你现在**实际**的发布动作上
   （硬链接/os.replace/写临时文件），断言不变：换掉 `reviews/` → `run` **退出非 0** + 被评制品字节不变 + 不写进换进来的目录。
2. **不变量必须仍在**：不许删这两条断言、不许只断言"退出码不为 0"而不管写没写盘。
3. 若触发点在当前实现里根本不存在，**照实写进回执并停手**，别构造必然失败的场景骗绿。
4. 自评审 0 P1；`arch check` exit 0；额度不变。
5. 回执必须贴：`ReviewEntry.test_c2`、`ReviewEntry.test_c3`、`tests.test_m6_review` 三条命令的输出。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定七" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
