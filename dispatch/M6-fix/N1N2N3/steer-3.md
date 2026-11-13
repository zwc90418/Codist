督导定调（N2 的 covers 出口，按这个收口，不要再迭代选项表）：

r6 的 P1 又是 pytest 别名绕过（`--collectonly`/`--setupplan`/`--setuponly`）。这类"按运行器维护
选项/别名表"的做法**必然被一直找出新洞**——你要证明的是"这条命令会执行用例"，而 runner 的
选项面是开放的。所以改成**白名单形状，判据只认形状、不认选项语义**：

1. **covers 出口只接受一种测试命令形状**：
   `{python} -m unittest <dotted target>`，且解析后**恰好三个 token**：`-m`、`unittest`、
   一个 `tests.x` / `tests.x.Case` / `tests.x.Case.method` 形态的目标。
   出现任何第三个 token（`-v`、`-k`、`--`、`-q`…）→ 不满足 covers 出口，仍报 `E_E2E_MISMATCH`。
2. **删掉 pytest 分支与所有选项/别名表**（包括 `--collectonly` 那类"信息模式"清单）：
   它们不再是判据的一部分，留着只会让下一位评审继续找洞。covers 出口不承诺支持 pytest；
   想用 pytest 的图纸就写同签名 e2e，或自己写一个 unittest 入口。
3. 两向测试改成：`-m unittest tests.x`（+正确 covers）通过并给 `W_E2E_COVERS_DECLARED`；
   `-m unittest tests.x -v` 拒；`-m unittest tests.x --` 拒；`-m pytest tests/x.py` 拒（不再支持）；
   `covers` 指错模块拒；不带 covers 的旧写法行为不变。
4. 文档（`DRAWING-CODES.md` 的 `E_E2E_MISMATCH` 与 `W_E2E_COVERS_DECLARED` 两处）写清：
   covers 出口只支持 `-m unittest` 目标形状；**门禁只校验命令形状，不保证运行时真的执行了用例**，
   收口须核对执行记录（这条边界已由 r4 确认，保留）。
5. 删表后跑 r7 复审；若 r7 只剩这条"运行时不保证"的已知边界 → 收口，不再加判据。

仍按 steer-2 的 §2 收口 9 条红灯（`plan --write`、REVIEW-DEBT 补 DRW-0019、test_next_stage 改成
派生、test_arch_unblock 用当时快照），全量 0 失败后再写最终 report。
