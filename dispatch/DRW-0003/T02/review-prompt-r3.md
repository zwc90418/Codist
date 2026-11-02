# 独立只读评审（第三轮）：DRW-0003 / T02 的第二轮 P1 修复

你是独立评审者，只读。不要修改文件、不要跑写命令。仓库根：`F:\codist`。
第二轮你判 3 条 P1 + 1 条 P2。这一轮只复核这四条是否真的修好、有没有新洞。

## 修复点

1. **竞争分支**：`closure.py` 的 `confirm` 锁内发现已有 `milestone.closed` 时，统一
   `data["event"]=event` + 按 milestone_id 幂等退 0；已删除 `_digest_conflict`，全文件不再引用。
2. **内容摘要公开**：`closure_model.content_digest(entries)`（用 `content_sha256`，保留有效数字）；
   `check/confirm --json` 输出 `content_digest`；首次收口的投影写 `content_digest`。
3. **规模例外**：`DRW-0003` 升 rev5（seq 77），`ratchet_exceptions` 为
   `src/codist/closure.py: 548` 与 `src/codist/closure_model.py: 402`，owner=supervisor、due=DRW-0005。
4. **P2**：普通 `check` 打印本轮内容摘要；有历史事件且 digest 不同时打印漂移提示。

## 请判

- 锁内竞争分支现在是否真的不会崩、`closed` 字段是否与事实一致；
- `content_digest` 是否真的出现在公开 JSON 与首次投影里，且不参与幂等键；
- rev5 的例外行数是否与实际行数一致（`Get-Content`/`wc -l` 均可），有没有改到别的合同内容；
- 普通 `check` 的漂移提示是否真的能看到；
- 有没有新 P0/P1（超时、锁、退出码、证据跳过、`NameError` 残留）。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收（P0/P1 未清）**。
