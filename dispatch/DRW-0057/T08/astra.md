VERDICT: pass  
COUNTS: P0=0 P1=0 P2=0 P3=1

FINDINGS
- [P3] `tests/test_m10_tolerance.py:109` — CLI 越界用例没有禁用账本旧守卫。当前测试能抓住“整段删除入口守卫”，但若只在显式传入 `now` 时执行入口守卫，CLI 仍可能靠 `Ledger.append` 得到相同的错误码和文案。建议在这次 CLI 调用期间也禁用 `Ledger.locked` 和 `Ledger.append`，保留现有的退出码、文案和字节断言。

CHECKED
- D-35 `src/codist/activation.py:79`：先拒绝无时区的 `at`，再按注入时钟做严格 `> 5 秒` 比较；等值放行，越界在取锁和追加之前抛 `ActivationError`。合法时间下，未注册拒绝、未授权角色经 `append` 留下 `capability.denied`、重复激活返回原事件的分支均保留。`service → io` 符合层规则，默认取时经 `clock.utc_now()`。
- D-36/D-37 `src/codist/codes.py:276`、`docs/DRAWING-CODES.md:627`：`E_TEST_ISOLATION` 与 `src/codist/test_isolation.py:16` 一致；两表的 `9.11 测试隔离`、`T02` 和修法逐字一致。`E_CONFIG` 保持原条目。
- D-38 `tests/test_m10_tolerance.py:118`：**能杀死指定变异**。对 `+5 秒 +1 微秒`，用例同时禁止默认时钟、取锁和追加，只接受 `ActivationError`；删除入口守卫会触发 `AssertionError`，旧守卫无法代答。另已覆盖容差内、带 `+08:00` 偏移的等值边界、幂等、缺时区、CLI 返回 2 及段与 `HEAD.json` 字节不变。W-08 两个方法名匹配；用例使用临时根和固定时钟，无 `skip` 或 `expectedFailure`。
- D-39 `tests/test_gate_decoupling.py:128`、`tests/test_gate_decoupling.py:878`：两组 M10 码均并入 `added_codes`，并从 `other_sorted` 扣除；已与 Git 历史内容逐字比对，四个 `PRE_T1_*` 常量及历史码集合未改。本次评审未运行测试套件。

SCOPE
- 仅改动允许的 5 个交付文件：**是**。按 T08 施工记录核对：`src/codist/activation.py`、`src/codist/codes.py`、`docs/DRAWING-CODES.md`、`tests/test_gate_decoupling.py`、`tests/test_m10_tolerance.py`。派工、评审日志不计入交付写集；未见 T08 写入所列禁区。

COUNTS-TABLE
- `activation.py` **103**（+8，限额 +12） / `codes.py` **280**（+4） / `DRAWING-CODES.md` **630**（+1） / `test_gate_decoupling.py` **916**（+1） / `test_m10_tolerance.py` **143**（新建）。