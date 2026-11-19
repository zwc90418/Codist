# 评审任务：C8-A r3 复审（只看 3 条 + 回归面）

你上一轮 `dispatch/C8-A/codex-r2.md` 判 blocked（P1-1、P1-2、P3-1）。看 `git diff` 与 `dispatch/C8-A/report-r3.md`。只读；可跑单个 `python -m unittest tests.<模块>`；不跑全量套件。

## 逐条确认是否真的关掉（要能构造反例，构造不出才写「关掉」）

1. **P1-1**：永久例外现在绑 `(path, 顶层函数名, 最近语句的 ast.unparse)`。请试这些反例：
   - 同一行/同一语句里既有判定用 `time.time()` 又有写入用调用；
   - 判定调用被包成 `bool(time.time() > 0)` 或 `time.time() - t0` 之后赋给时间戳变量；
   - 语句等价但写法不同（括号、`tz=timezone.utc`、多行）；
   - 把写入语句挪进 `if`/`with`/三元表达式。
   如果某种改写能让「判定用途的读钟」消耗永久例外 → P1；如果只是「合法写入被误拒」→ P2（宁可误拒）。
2. **P1-2**：`_prd_block` 结果现在由 `_placeholder_findings` 缓存并传进 `_review_scope`，`prd_problem` 非空时 `GateInputsUnreadable`。请确认：
   - 真的只读一次盘（含 `check_report` 与 `register_file` 两条路径）；
   - 首次成功、二次失败不再可能（因为不再二次读）；
   - `E_ARCH_REQ_UNREADABLE` 路径是否变成「判不了即拒」而不是 warning；
   - 缓存对象是每次门调用新建的（不能跨版本/跨调用复用旧 PRD）。
3. **P3-1**：文案已改；`drawing_codes.py` 的 `fix` 投影因逐行一致性检查未同步（报告已 propose）。确认没有把退役码塞回新图纸可用闭集。

## 回归面（只报事实）

- `arch_register.py` 从 482 行压到 477 行：本轮又删了哪些 docstring/注释？有没有把「注册入口只读一次盘」这类不变量彻底删掉？`review_record_gate.py` 里是否仍有对应记录？
- `tests/test_review_record_gate.py` 新增 125 行：有没有把既有断言的**强度**降低（例如把「必须拒绝」改成「任一 finding」）？
- `arch check` 基线仍是唯一 error `E_ARCH_PRD_NOT_LATEST`；确认本轮没有新增 error、没有新增 `W_ARCH_LAYER_IMPORT_STALE`。

## 输出

`## P0|P1|P2|P3-N：一句话` + 证据（文件:行 / 复现）+ 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。只给问题。
