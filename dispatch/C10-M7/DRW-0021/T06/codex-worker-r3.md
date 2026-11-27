`doctor --skills --root` 现在按目标根核对五个 worker 模块的源文件。目标根没有 `src/codist/` 时仍回退到 `find_spec()`，轻量夹具继续通过。[doctor.py](F:/codist/src/codist/doctor.py:725)

- `Regression` 9 项全部通过，仓库根的 `doctor --skills` 退出 0。
- 保留完整 ARCH、删除 `submit.py` 的临时根退出 2，stderr 首行报告 `E_DOCTOR_MISSING: src/codist/submit.py`，消息点名 `submit`。

已追加 r3 收据及三份验证日志，保留 r1/r2。本机 `py` 未登记解释器，验证直接使用 Python 3.12.9。[receipt.md](F:/codist/dispatch/DRW-0021/T06/receipt.md:78)

STATUS: done