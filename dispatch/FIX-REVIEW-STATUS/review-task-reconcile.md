你是 RECONCILE 的独立只读评审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存。

## 背景

三处修复后的全量套件有两处红，已做最小 reconciliation：

1. `docs/DRAWING-CODES.md` 的 `E_STEP_USES_LATER_ENTRYPOINT` fix 行被 FIX-SIG-MERGE 改长，
   但 `src/codist/drawing_codes.py` 的 `Code(...)` 常量没同步，`test_document_is_a_projection_of_the_constants` 红；
   已把常量字符串改成与文档逐字一致，且**行数不变**（避免 ARCH ratchet growth）。
2. `src/codist/teaching.py` 加 `review.status` 后 403 行，`test_arch_check` 报
   `E_ARCH_RATCHET_NEW`（>400）；已在保留语义的前提下压到 **400 行**。

## 对象

`git diff HEAD -- src/codist/drawing_codes.py src/codist/teaching.py`，以及：
`dispatch/FIX-REVIEW-STATUS/run/05-reconcile.out`、`06-arch-check.out`、`07-docs-projection.out`。

## 必须回答

1. `drawing_codes.py` 的常量与 `docs/DRAWING-CODES.md:192` 是否逐字一致；
   行数是否未增长（原 774 行）；有没有改变码的 severity/归属。
2. `teaching.py` 的压缩是否保持原语义：
   - 缺省 `status` -> `completed`，`rounds>=1`；
   - `not_run` -> `rounds==0`；
   - `attempted` -> `rounds>=1`；
   - 非法 status 仍被 field 拒绝；
   - `p0/p1` 仍必须 0。
3. `teaching.py` 是否恰好 400 行、`arch check` 是否转绿、docs projection 13 项是否通过。
4. 是否还有 P0/P1/P2；P3 可只记录。
5. 明确说明没有跑测试套件、没有改文件。
6. 最后一句：是否建议督导提交这次 reconciliation。
