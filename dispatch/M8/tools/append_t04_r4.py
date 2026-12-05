"""把 T04 的裁定四摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定四（先读 dispatch/DRW-0024/T04/ruling-4.md）

1. **静态例外只有一种**：冻结清单登记的 `path + sha256` 才算法历史，且只用于**回放/兼容**、不用于放行；
   可信身份来自清单（我签发），**不从报告自述的 `at`/`reviewer` 推断**。`reviews/RV-0007.json` 是当前正例，
   **必须走完整收据**（束/作答/派发绑定），不享受豁免。
2. **`check --view` 只输出字节到 stdout，不写盘**（只读角色写盘是越权）；要落盘用既有发布入口，不新开派生写入口。
3. **R2 四条全采纳**：① 报告绑定本次提交的 `dispatch_id`；② 第二轮起不许删前报冒充 baseline（缺前报即拒）；
   ③ 不许改 `run_report` 后缀跳过通道核验；④ 两个入口都拒绝 `reviews/` 子目录（对称）。
4. **旧消费者迁移授权**（只改断言与路径）：`tests/test_review_channel.py`、`tests/test_code_bundle.py`、
   `tests/test_review_lenses.py` 改成读单文件 JSON 报告；`tests/test_arch_rubric.py:208` 改指
   `tests/fixtures/arch-history/RV-0007.json`（字节/sha256 不变）。**不许**恢复 Markdown 双写、改冻结摘要、放宽判据。
5. 8 项 P1 按 R2 全修，自评审必须 **0 P1**；额度不变；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
6. 签收：七步 + AC-23 正负例 + 两入口对照 + 双跑逐字节一致 + `review_schema` 净 0 + 自评审 0 P1。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定四" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
