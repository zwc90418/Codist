督导补充：codex 第 2 轮的 P0 已由督导处理——`dispatch/M4/session_send.py` 是督导的临时工具，已移出工作树，不属于本轮改动；现在 `git status` 里不应再有它。

请继续修 P1（C-14 复现证据：在 `8b4ce6d` 的无额外文件副本里复跑、把 stdout/stderr 捕获到副本外、记录环境与前后状态；在复现前把结论改成“尚未复现，原因未确定”）和 P2（T01 收据措辞），然后重跑 codex 到 P0=0 / P1=0。

另外顺手把 `reviews/REVIEW-DEBT.json` 的 `note` 里“ARCH-0001 rev4 的占位已落，注册后由督导补一条债务”改成“已补（2026-11-06）”，避免 note 与 items 不一致。

边界不变：不写账本（174）、不提交、不改已注册产物；codex 第 3 轮存档 `codex-round3.md`。