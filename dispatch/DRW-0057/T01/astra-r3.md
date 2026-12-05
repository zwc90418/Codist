VERDICT: fail  
COUNTS: P0=0 P1=0 P2=1 P3=0  
FINDINGS:
- [P2] `tests/test_m10_rituals.py:255` | 原 P1-2 的实现已修，但缺少“启动恢复遇到非争锁错误时零重试”的反例。 | `src/codist/ledger_store.py:365` 会直接抛出非争锁错误；现有用例只在真实争锁的第三次延时释放锁，并断言恰好追加一条事件（`tests/test_m10_rituals.py:275`）。若误把 `EIO` 也纳入重试，该用例仍会通过。应在同一恢复入口注入 `EIO`，断言取锁仅一次、零延时、原错误传出且账本不变。

COVERAGE: 已只读逐项核对六条及两项兜底；五条关闭，一条仅剩反例缺口。未运行测试、未改文件、未写账本。
- **P1-1 关闭。** `src/codist/channel_adapter.py:323` 扫描两路日志，按 EOF／空会话 ID 两个已知错误族匹配，允许非空 stdout 中有启动文字和零轮次失败结果，不是只给真实整行加特判。`run/workers/f6112ca2c01349189e556a61b905d570/stream.log:1` 的原行进入 `tests/test_m10_rituals.py:220` 的合流、分流夹具；`tests/test_m10_rituals.py:235` 走进程退出后的分类，`:243` 断言目标错误共尝试三次、非目标仅一次。
- **P1-2 未完全关闭。** `src/codist/supervisor_loop.py:332` 创建启用有界重试的 `Ledger`，`src/codist/supervisor_loop.py:348` 用同一实例取锁并追加；`tests/test_m10_rituals.py:282` 核对三次延时和唯一恢复事件。非争锁反例见唯一 finding。
- **P1-3 关闭。** `src/codist/drawing_rituals.py:218` 在恢复前取旧包快照，`:222` 在同一发布锁内重比文件身份和字节；已替换时只归档旧快照，不移动新包。`tests/test_m10_rituals.py:329` 在归档取锁前调用真实发布入口，`:339` 核对旧包原字节，`:340` 用 `supervisor_wake.wait` 读回完整新包。
- **P2-1 关闭。** `tests/test_m10_rituals.py:71` 只在真实取锁后标记持锁，`:86` 明确要求两次授权判断的持锁状态为 `[False, True]`。把第二次判断前移到锁外会失败。
- **P2-2 关闭。** `tests/test_m10_rituals.py:132` 在污染前保存各任务的正确 pin，`:154` 按任务 ID 比对修复结果，`:155` 将 `PROGRESS.md` 完整字节与生成器输出比较。
- **P2-3 关闭。** `tests/test_ledger_busy_real.py:95` 将写入口改为 `register`，`:103` 仍要求退出 4；`:129` 的独立用例比较持锁和解锁时 `check` 的退出码及输出，并核对账本文件集与字节不变。
- **兜底一：** 所审 T01 改动未见新增 P0/P1、放宽既有断言或新增 `skip`／`expectedFailure`。未见 worker 越权写禁区的证据；不能把整个脏工作树归给本轮，例如 `dispatch/M10/status.md:1988` 已记录督导注册 ARCH rev58。
- **兜底二：** 按 `dispatch/DRW-0057/T01/prompt-r3.md:31` 的返工基线，以两种逐行计数方式复核一致：`drawing.py` 1648、`ledger_store.py` 408、`ledger.py` 143、`next_model.py` 407、`supervisor.py` 400、`channel_adapter.py` 475、`supervisor_loop.py` 400；七个既有模块本轮均净 **0**。T01 新模块 `drawing_rituals.py` 228 行、`rebind.py` 174 行，均未超 400。