# DRW-0055 / T01 / revision 1 — r5 回执

**结论：容量门禁通过。** `src/codist/review.py` 从 r4 的 2096 行降回 HEAD 的 **2090 行，净增 0**；架构检查只余原有三条棘轮红，图纸检查与指定测试通过。r4 的正式阶段严格校验、直调探针兼容、非 code reuse 零读盘、合法旧配置与分组 agents 正式运行均保留。

## 压缩点与等价理由

- `src/codist/review.py:835`（−1）：旧配置读取失败的 `if` 与 `return` 合为一行；读错仍立即用原码拒绝，不执行严格校验。
- `src/codist/review.py:836`（−1）：严格校验的 `if` 与 `return` 合为一行；仍只在读取成功后校验一次，有 finding 即沿 `/channel/reuse` 拒绝，不调用 reuse。
- `src/codist/review.py:839`（−2）：内联同一 `_internal(...)` 调用的换行；仍先判 `code == 2`，业务拒绝走 `_emit`，其余走原内部错误出口，消息拼接不变。
- `src/codist/review.py:841`（−1）：通道结果的 `if` 与 `return` 合为一行；仍先拒绝非 OK 结果，再记录成功载荷。
- `src/codist/review.py:846`（−1）：重排跨阶段配置漂移的 finding 调用；判定位置、`E_FIELD_OUT_OF_RANGE`、`/channel` 和消息均不变。

## 容量证据

- LF 字节计数、`splitlines()` 分别复算，均为 HEAD 2090 → r5 2090；r4 为 2096。
- r4 与 r5 整文件的 `ast.dump(ast.parse(...))`（不含位置信息）SHA-256 相同：`f688f6a1953f8fdb4c477b17aacd03a2019b4b9b028b149b8fe5410deaea898a`。
- `git diff --check -- src/codist/review.py` exit 0；`git diff --stat -- src/codist/review.py`：

```text
 src/codist/review.py | 16 ++++++++--------
 1 file changed, 8 insertions(+), 8 deletions(-)
```

## 套件与门禁

- `-m unittest tests.test_m8_review_formal_guard`：`Ran 3 tests`，`OK`，exit 0；三个测试涵盖 r4 的四组对照。
- `-m unittest tests.test_worker_contract`：`Ran 182 tests`，`OK (skipped=1)`，exit 0。
- `-m unittest tests.test_review_channel tests.test_agents_config tests.test_review_run_path`：`Ran 54 tests`，`OK`，exit 0。首跑两条配置写入测试因 Windows 沙箱拒绝打开系统临时目录的祖先目录（WinError 5）而失败；仅为本套件将进程内 `TEMP` 和 `TMP` 指向工作区已有的 `run/tmp` 后，原样复跑全绿。
- 两条指定的 `py -X utf8` 门禁命令均实跑；启动器未登记解释器，均 exit 112。改用本机已有的 Python 3.12.9，保留 `-X utf8` 及相同模块、参数（测试和门禁均使用 `PYTHONPATH=src`）。
- `-m codist.arch check arch/ARCH-0001.md`：exit 2，只有原有三条棘轮红；与 r4 相比只移除了 `review.py` 红项。输出：

```text
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/channel_adapter.py: src/codist/channel_adapter.py 从 450 增到 475，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: src/codist/supervisor_judge.py 从 506 增到 706，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: src/codist/worker.py 从 457 增到 464，无足额增长审批
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

- `-m codist.drawing check drawings/DRW-0055.md --root . --stage list`：输出 `pass`，exit 0。

## 未动项

- `src/codist/review_channel.py` 仍为 1402 行；AST 语句数用遍历及递归分别复算，均为 1940。`src/codist/agents_config.py` 仍为 387 行。两文件 SHA-256 前后相同。
- `tests/test_m8_review_formal_guard.py`（r4 已有的未跟踪文件）、四份既有测试、`.codist/agents.json` 与目标图纸的 SHA-256 前后相同。未改棘轮、PRD、图纸、账本、评审或其他派工文件。只交付 `review.py` 压缩和本回执；未暂存或提交。
