"""把 T02 的裁定十二摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定十二（先读 dispatch/DRW-0024/T02/ruling-12.md）——前报两级、作答留存、只读凭据

1. **前报两级权威**（取代裁定十一第 1 条）：`reviews/<RV-id>.json`（T04 之后的正式件）**或**
   `dispatch/<drawing>/<task>/review-runs/<round>.json`（同一 `dispatch_id` 的持久化候选，你自己产）。
   两者都按字节读、`{path,sha256}` 落 `input.prior`；内联 JSON 仍不接受；旧未结 finding 必须逐条处置。
2. **哈希复验是实现缺陷**：`prior_report_sha256` 对 `input.prior.path` 当前字节重算、
   `delta_diff_sha256` 对束的 `diff_hash` 重算，任一不符 → `E_REVIEW_RECORD_STALE` 退出 2，不许有 exit 0 路径。
3. **作答必须持久化**到 `dispatch/<drawing>/<task>/review-runs/<round>/lens-answer.json`（通道直写或原子复制），
   其 path/sha256/bytes_len 落 `input.materials`，`check` 重读比对。**授权**你写 `dispatch/DRW-0024/T02/review-runs/**`，
   其余 `dispatch/` 仍禁写。
4. **只读凭据改成组声明**：group 必须声明 `read_only: true`（或 `sandbox: "read-only"`），
   `review_channel` 校验并把 `reviewer.channel={provider,model,group_index,read_only_declared:true}` 记进报告；
   未声明 → 拒并给 fix；假组声明它，另加未声明被拒的反例。
5. 其余不变：额度、六条 case、六个方法名、8 项 P1 成对反例；自评审跑到 **pass / 0 findings** 再签收；
   `arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定十二" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
