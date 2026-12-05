"""追加 OPS-LOG §54：T02 撞 400 行 → ARCH rev44 → repair；以及「rev2 注册被 E_CREATED_COVERAGE 挡在后面」。"""

from pathlib import Path

PATH = Path(r"F:\codist\dispatch\M8\OPS-LOG.md")
text = PATH.read_text(encoding="utf-8")

SECTION = """
## 54. DRW-0026/T02 撞 400 行墙 → ARCH rev44 → 重开 repair（2026-11-26 03:55–04:35）

### 54.1 worker 这次做对了：停手 + 报数 + PROPOSE

T02（L4 收口清债台账）把完整 L4 原型跑红转绿后实测：

| 文件 | 基线 | 原型 | 上限 |
|---|---:|---:|---:|
| `ledger_query.py` | 392 | **542**（L3 310 + L4 228） | 400 |
| `ledger_view.py` | 384 | 393 | 400 |
| `ledger.py` | 140 | 143 | 400 |

`ledger_query` 收紧 L3 后仍超 142 行，「先腾再增」无处腾；`ledger.py` 是 `cli` 层，`service → cli` 是禁止边。
worker **按合同恢复了自己改的 4 个文件**、交 `STATUS: blocked` 并给 `PROPOSE: repair`（建议 ARCH 新增 `ledger_close`），
证据留在 `dispatch/DRW-0026/T02/run/arch-check-over400.out`。这是「worker 只申请、不自裁」的正面样本：
它没有偷偷把 400 行改成 500 行，也没有为凑绿删断言。

### 54.2 处置链

1. **ARCH rev44**（seq 454）：新增 `ledger_close`（`component=ledger`、`layer=service`、`planned`），
   M9 行「16 → 17 个规划模块」。仍不命中四条禁区（不是删/推翻 ADR、不是删层或既有层间边、不是增删 technology）。
2. **DRW-0026 rev2 草稿**：声明 `ledger_close`、把 T02 的 L4 交付挪过去、重钉 rev44；
   三条 `steps[].run.cmd` 与 rev1 逐字未变（这是验收底线）。
3. **T02 repair**：按 rev2 草稿施工，L4 落 `ledger_close.py`（约 228 行），`ledger_query` 回到只做 L3。

### 54.3 一个必须记住的顺序约束：`E_CREATED_COVERAGE` 把 rev2 的注册挡在后面

`drawing check --stage full` 对**已存在**的测试文件按 AST 校验「图纸里引用的测试方法真的存在」。
T01 已经建了 `tests/test_ledger_query.py`（30 例），而 T02/T03 的 `AC-195/c2`、`c3` 方法还没写——
于是 rev2 的注册被 12 条 `E_CREATED_COVERAGE` 拦住（rev1 注册时文件还不存在，所以没这道门）。

**结论**：这类「amend 时后续任务的测试尚未落盘」的图纸，注册顺序必须是
**先按草稿施工 → 测试方法落地 → 再注册 rev2**。这不是门禁的缺陷，而是它正确地要求「图纸不许引用幻影测试」。
派工书里要明写这条顺序（`dispatch/DRW-0026/T02/prompt-r2.md` 的「注意」段就是这么写的）。
"""

marker = "## 54."
if marker in text:
    raise SystemExit("section 54 already present")
PATH.write_text(text.rstrip("\n") + "\n" + SECTION, encoding="utf-8", newline="\n")
print("appended; new length", len(PATH.read_text(encoding="utf-8")))
