"""追加 OPS-LOG §52：ARCH rev42（ledger_query）与「我把 arch_bump.py 覆盖了」这条教训。"""

from pathlib import Path

PATH = Path(r"F:\codist\dispatch\M8\OPS-LOG.md")
text = PATH.read_text(encoding="utf-8")

SECTION = """
## 52. ARCH rev42（`ledger_query`）与三处自我翻车（2026-11-26 02:45–03:05）

### 52.1 rev42：出图时撞到容量墙，先登记名字

`DRW-0026`（`REQ-169`，账本四层投影与历史查询）的草稿在自查时报出一个真问题：`ledger_view.py` **400/400 行**，零余量；
`ledger_store.py` 499/499、`ledger_shapes.py` 439/443。`ledger query` 的四项过滤 + 紧凑摘要 + 归档收据路径 + L3/L4 投影
无处安放，硬塞只能靠折叠语法（D-CH21 那条）或削既有行为。

rev42 只增 `ledger_query`（`component=ledger`、`layer=service`、`status=planned`），M9 行「15 → 16 个规划模块」；
`arch.registered seq=446`。仍不命中四条 ARCH 禁区。

这轮的顺序值得记下来：**先出图草稿 → 草稿自查撞容量墙 → 再补 ARCH → 再修草稿**。
反过来做（先猜要哪些模块）会多出一版 ARCH，而猜错的概率不低——`DRW-0026` 的 `ledger_query` 不是我想到的，是 worker 读行数读出来的。

### 52.2 `arch_bump.py` 被我整份覆盖了（D-CH26）

我写新脚本时用了 `dispatch/M9/arch_bump.py` 这个**已存在**的名字（它是 rev36–rev40 用来把 `planned` 转正的工具），
`write` 直接替换掉了整份文件——`git status` 里显示成 `M` 而不是 `??` 时我才发现。

- 处置：`git checkout -- dispatch/M9/arch_bump.py` 从 HEAD 恢复（已核对 `--help` 与原用法一致），新脚本改名 `arch_add_module.py`。
- 根因：**没有先看目标路径是否存在**。AGENTS.md 写了「read before overwrite」，我只对自己"以为不存在"的判断负责，没对文件系统负责。
- 规则补充：写任何 `dispatch/M9/*.py` 之前先 `Test-Path`；`git status` 里出现 `M` 而我以为是新增，就是要停下来核对的信号。

### 52.3 两次同类型翻车都在 `impact record` 上（D-CH23/D-CH24 的续）

rev41 用 `arch_finish.py` 那套（先 record 再手改 affected）失败两次，rev42 换成 `arch_add_module.py` 一次通过，
差别就是三处：① `record` 必须带 `--milestones M9`（段落级 `modules` 变化点名里程碑）；② `--defenses` 单版单写
（`impact42-defenses.json`）；③ 先 `--json` 干算、加宽后**一次** `write_record`，避免撞出 `.r2.json`/`.r3.json`。

`arch_add_module.py` 还需要一个前置：先把机器块 `revision` 顶到目标版（`arch_bump_rev.py`），
因为脚本按 `block["revision"] != args.rev` fail-fast。这是协议本身的两段式（先顶版、再补内容），不是脚本缺陷。
"""

marker = "## 52."
if marker in text:
    raise SystemExit("section 52 already present")
PATH.write_text(text.rstrip("\n") + "\n" + SECTION, encoding="utf-8", newline="\n")
print("appended; new length", len(PATH.read_text(encoding="utf-8")))
