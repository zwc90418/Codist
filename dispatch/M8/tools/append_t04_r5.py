"""把 T04 的裁定五摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定五（先读 dispatch/DRW-0024/T04/ruling-5.md）

1. **旧报告按当轮快照核验，不判 stale**：每轮报告核对它自己那轮的
   `review-runs/<dispatch_id>/<round>/code-bundle.json`；**快照在就按快照核**，不因 live 束换版判早期报告 stale；
   **快照缺失** → `E_REVIEW_RECORD_STALE`（不回落 live 束、不拿新束顶替）。与 T02 的每轮隔离一致。
2. **冻结清单只用于回放**：正式放行链（`check` 接收、`accept_code` 放行）不得因"报告在清单里"跳过
   束/作答/派发绑定与 blast 覆盖中的任何一项。**授权**修 `src/codist/review_record_gate.py`（余量 164）
   与 `src/codist/arch_register.py`（余量 17，**别超**）。判据：**删掉清单文件后正式放行链结论不变**。
3. **两份缺现收据的旧夹具**按范围授权迁移（夹具建立处补齐路径/摘要/派发绑定），不许放宽判据/改 skip；回执列 `文件:行`。
4. R3 的 6 项 P1 全修，自评审必须 **0 P1**；额度不变；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定五" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
