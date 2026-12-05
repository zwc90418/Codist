# 独立复审：DRW-0021/T02 r7（最终收敛）

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review-r5.md`，核对 2 条 P1 是否修复。

**只报**会让 AC-167/AC-168 直接失败、或让 worker 越权/伪造的 P0/P1；纯加固建议列 P2，不作为阻塞。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/submit.py`（690 行）
- `tests/test_worker_contract.py` 的 `Lifecycle` / `Submit`（50 项）
- `dispatch/DRW-0021/T02/receipt.md` r7 节、`run/r7-*`

## 核对

1. **casefold scope**：`reviews/ARCH.JSON` / `arch.json` / `ARCH` 上的未决争议是否阻塞 `reviews/arch.json`；小写裁决是否放行；路径规范化是否仍生效。
2. **外部 finding 不借裁决**：外部 `argued` P1 + 报告内同 fid 的合法裁决是否仍拒；报告内 finding 是否仍可按裁决关闭。
3. 是否引入新的越权/放行旁路。
