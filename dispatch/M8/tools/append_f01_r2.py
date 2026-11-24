"""把 F01 的裁定二接到 prompt 末尾（幂等）：结论改为机器行，停止在散文上打补丁。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ADD = """## 督导裁定二（停止在散文上打补丁：结论改成**机器行**）

R6–R9 找到的四类漏洞（「未处置：0 个 P0；2 个 P1」「所有缺口都未关闭」「仍有 2 个缺口」「- 2 个 P1」）
说明一件事：**用正则去猜自然语言结论，是打不完的补丁**。真实作者只要换个语序、加个项目符号、
把计数写进下一行，你就要再补一条正则，而门禁的可信度不会因此提高。所以改口径：

1. **干跑记录必须有机器结论行**（前 5 行内，独立一行，大小写不敏感）：
   - `干跑结论：无缺口` —— 表示 0 个缺口；
   - `干跑结论：有缺口 N` —— N 是正整数，表示有 N 条缺口，**必须**在同一文件里存在编号 1..N 的清单。
2. **机器行是唯一权威**：
   - `无缺口` 但文件里出现编号清单（`1. …`）/ 出现 `## P0`、`## P1`、`## P2` 小节 → `E_DRY_RUN_OPEN`（结论与清单矛盾）；
   - `有缺口 N` 但清单编号集合 ≠ {1..N} → `E_DRY_RUN_OPEN`（数量与编号对不上）；
   - `有缺口 N` 且每个编号都在处置表里有**非开放词**的处置 → 放行；
   - 处置表缺行、编号重复、处置词含 `_OPEN_WORDS` → `E_DRY_RUN_OPEN`（沿用既有判据）。
3. **没有机器行的记录**：
   - 该 revision **已注册** → 跳过判定（兼容旧记录，不许把已注册的图判红）；
   - 该 revision **未注册**（首次注册或 amend 上来的新版）→ `E_DRY_RUN_OPEN`，message 写
     "干跑记录缺机器结论行「干跑结论：无缺口 / 有缺口 N」"，fix 给出这一行。
4. **散文里的"未处置/仍有/所有缺口"不再参与判定**，也不要再为它们加正则分支；把 R6–R9 那条
   推论链（`_gaps` 从散文取数）删掉，只保留：机器行 → 编号清单 → 处置表。
5. **兼容**：`dry_run.py` 真实产出的结构化记录（`## gaps` + `No gaps reported by the runner.`）
   继续按既有规则判（它是机器产物，不是散文）。

必须补的用例（在既有 6 条之外）：
- `无缺口` + 有编号清单 → 红；
- `有缺口 2` + 只有 1 条编号 → 红；
- `有缺口 2` + 2 条编号 + 2 条非开放处置 → 绿；
- 无机器行 + 未注册 revision → 红（message 含"机器结论行"）；
- 无机器行 + 已注册 revision → 不判红（兼容）。

其余不变（hash 绑定、`drawing_relations` 净 ≤ 0 且不复制解析、`dry_run.py` 作为解析归属、
六条指定用例 + 相邻套件全绿、`arch check` 无阻塞、不写 Git/账本）。自评审 P0/P1/P2 清零再写 `STATUS: done`。
**最后一条聊天消息就是回执本体**。
"""

prompt = ROOT / "dispatch/M8/REPAIR-01/F01/prompt.md"
text = prompt.read_text(encoding="utf-8")
if "督导裁定二" not in text:
    text = text.rstrip("\n") + "\n\n" + ADD
    prompt.write_text(text, encoding="utf-8", newline="\n")
(ROOT / "dispatch/M8/REPAIR-01/F01/ruling-2.md").write_text(ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
