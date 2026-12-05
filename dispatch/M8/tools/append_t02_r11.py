"""把 T02 的裁定十一摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定十一（先读 dispatch/DRW-0024/T02/ruling-11.md）——8 项 P1 逐条口径

1. **前报只接受仓库内持久化路径** `reviews/<RV-id>.json`（不接受 JSON 片段/临时根），读字节算 sha256 注入；
   旧未结 P1 从**那个文件的字节**取，作答必须逐条处置，未处置按"仍存在"并拒收；轮次按**同一 dispatch_id**
   的 `review.requested` 条数 +1；「新 P1 落在未改行」按**文件+行区间**判，复用旧 finding id 不豁免。
2. **哈希绑定**：作答文件是评审输入材料（`input.materials` 落 path/sha256/bytes_len，`check` 重读比对）；
   `delta_diff_sha256 == 束的 diff_hash`、`prior_report_sha256 == 前报字节 sha256`，两条都在 `check` 重算，
   对不上即 stale，**不许 exit 0**；题面用的 diff 字节必须来自同一份被哈希的束材料。
3. **轮次上限与送审同一个数**（`agents_config.resolve` 读一次），不许两处各算一次。
4. **已知恒真/漏条件**：`code_facts.known_defects[]` 必须被作答逐条处置（文件+行），省略即拒收。
5. **只读组**：只允许探针 `read_only` 为真的组；探不出就拒并给 fix。报告记
   `reviewer.channel={provider,model,group_index}`，`check` 校验与实际使用的组一致，不一致即拒收。
6. **授权**迁移 `tests/test_agents_config.py:30` 的作答夹具（同裁定四口径：只改夹具与新增断言）。
7. 额度不变；自评审必须跑到 **pass / 0 findings** 再签收；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
8. 六条 case 与六个方法名照旧；8 项 P1 各补成对反例。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定十一" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
