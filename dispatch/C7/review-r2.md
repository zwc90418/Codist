**P0：0；P1：0；P2：0。可以提交 C7。**

r1 的 P1 已关闭。用内存夹具调用真实 `arch check --placeholder --json`，纯重钉返回 `0`，三种反例均返回 `2` 并命中 `/artifact/scope`。按只读要求，本轮没有执行注册。下表的 `register` 退出码来自 r2 收据，我核对了入口、断言和两条路径共用的门。 [arch_register.py:255](F:/codist/src/codist/arch_register.py:255) · [arch_register.py:392](F:/codist/src/codist/arch_register.py:392) · [report-r2.md:13](F:/codist/dispatch/C7/report-r2.md:13)

| 1. 入口复核 | 本轮证明值 | 本轮 `check` | `register` 收据 |
|---|---:|---|---|
| 只改 PRD pin 和修订信息 | `True` | `0`，`findings=[]` | `0`，恰好新增一条 `arch.registered`。[测试:694](F:/codist/tests/test_review_record_gate.py:694) |
| 重钉，同时删除独占 REQ 的组件并归并模块 | `False` | `2`，`E_FIELD_MISSING /artifact/scope` | `2`。[测试:702](F:/codist/tests/test_review_record_gate.py:702) |
| pin 不变，修改组件的 `rejects` | `False` | `2`，同一路径 | `2`。[测试:722](F:/codist/tests/test_review_record_gate.py:722) |
| 只升 revision，pin 不变 | `False` | `2`，同一路径 | `2`。[测试:730](F:/codist/tests/test_review_record_gate.py:730) |
| 上一版快照缺失；同一 ARCH revision 有两个不同事件哈希 | 两例均 `False` | 两例均 `2`，`E_FIELD_MISSING /artifact/scope` | 证明捕获复核失败并返回 `False`，`@2` 门在取独立 scope 时保留拒绝诊断。[arch_register.py:349](F:/codist/src/codist/arch_register.py:349) · [review_record_gate.py:177](F:/codist/src/codist/review_record_gate.py:177) |

**2. 比较覆盖的设计面**

我分别改动 `gaps`、`components`、`modules`、`target_state`、`migrations`、`drivers`，六次证明均为 `False`。实现只剔除三个**顶层**键，其余值连同嵌套内容一起做规范 JSON 字节比较。对象键换序不影响结果，数组换序会影响结果。给 `prd` 多塞一个 `components`，实测得到 `E_ARCH_PRD_SHAPE /prd`。`prd` 恰好只允许 `id/rev/hash`，三项也各有类型或格式检查。[arch_register.py:343](F:/codist/src/codist/arch_register.py:343) · [canonical.py:24](F:/codist/src/codist/canonical.py:24) · [arch_schema.py:124](F:/codist/src/codist/arch_schema.py:124)

`confirmation` 有一个需要说清的边界。实测 `by="operator"` 时，在 `reason` 里嵌入 `{"components":[...]}` 可以通过签字形状检查，纯重钉证明也为 `True`。这能在签字元数据里保存附加内容，但不能替换顶层组件或改变 REQ 覆盖；`confirmation_of` 也会丢弃这个非字符串 `reason`。因此证明成立的范围是**机器读取的设计未变**。[arch_schema.py:246](F:/codist/src/codist/arch_schema.py:246) · [arch_schema.py:260](F:/codist/src/codist/arch_schema.py:260) · [arch_schema.py:293](F:/codist/src/codist/arch_schema.py:293) · [arch_register.py:311](F:/codist/src/codist/arch_register.py:311)

**3. 相对 HEAD 的删除逻辑**

逐段对照了 `git show HEAD:src/codist/review_checks.py`。下表左列是 HEAD 行号，右列是工作树中承担同一判据的位置。

| HEAD 判据 | 当前承担位置与结果 |
|---|---|
| `281`、`283`、`284`，有事件时取最新 rev 并拒旧 pin；`330`、`331`、`338`，回退读取最新 rev 并拒无版本或旧版本 | 两路合并。`facts` 非空取 `max(facts)`，否则取 `latest_revision`，随后分别判无版本和版本不等。[review_checks.py:298](F:/codist/src/codist/review_checks.py:298) · [review_checks.py:306](F:/codist/src/codist/review_checks.py:306) |
| `317`，该 ID 无事件，但注册门要求事件或同类已有事件时拒绝 | 两个条件都保留。`require_events=True` 时直接拒绝，省去一次同类事件扫描。[review_checks.py:290](F:/codist/src/codist/review_checks.py:290) |
| `291`、`293`、`296` 和 `346`、`349`，重算内容哈希，读失败判 stale | 普通路径共用一次内容复核。pin-only 的里程碑走 `plan_binding`，仍核确认事件、上游 pin、计数和正文摘要，并额外拒绝缺摘要的降级结果。[review_checks.py:314](F:/codist/src/codist/review_checks.py:314) · [review_checks.py:322](F:/codist/src/codist/review_checks.py:322) · [review_store.py:1113](F:/codist/src/codist/review_store.py:1113) |
| `302`，内容哈希与事件冲突；`309`、`355`，声明的 pin 哈希错误 | 先拒 `content_hash != facts[latest]`，再比较 `content_hash` 与 `pin.hash`。有事件时，走到第二项就已知内容哈希等于事件哈希。[review_checks.py:331](F:/codist/src/codist/review_checks.py:331) |
| `1673`、`1681`、`1688`，缺 input、独立 artifact 字段或声明 artifact 时提前返回 | 三处仍先追加原 finding，再返回 `False`，因此不能取得 pin 覆盖豁免。[review_checks.py:1660](F:/codist/src/codist/review_checks.py:1660) |
| `1731`、`1733`、`1755`、`1769`，逐条核 pin，匹配显式或从已注册制品读出的必需 pin | 两类必需集合仍逐项匹配。局部变量 `pins` 取自同一个 `input.pins`。[review_checks.py:1726](F:/codist/src/codist/review_checks.py:1726) · [review_checks.py:1753](F:/codist/src/codist/review_checks.py:1753) · [review_checks.py:1767](F:/codist/src/codist/review_checks.py:1767) |
| `1770`、`1771`、`1774`、`1781`，解析 scope、拒坏或空 scope、逐项核 coverage；`1523`，纳入放行依据 findings | scope 解析前移，坏 scope 仍拒，非空 scope 仍逐项核。唯一有意放宽的是已证明纯重钉且 pins 全部核实后的空覆盖。[review_checks.py:1723](F:/codist/src/codist/review_checks.py:1723) · [review_checks.py:1768](F:/codist/src/codist/review_checks.py:1768) · [review_checks.py:1780](F:/codist/src/codist/review_checks.py:1780) · [review_checks.py:1505](F:/codist/src/codist/review_checks.py:1505) |

**4. 放宽范围**

非 pin-only 路径的 `pin_only=False`，`require_events` 仍等于 HEAD 的 `required_pins is not None`。`gates` 只在 `pin_coverage=True`、报告 `coverage` 是字典、且 finding 精确等于 `E_FIELD_MISSING /coverage` 时跳过该项。`/coverage/req_refs`、字段类型错误和独立性错误均保留。非空 REQ 差集缺覆盖有单独的注册拒绝断言。[review_record_gate.py:186](F:/codist/src/codist/review_record_gate.py:186) · [review_checks.py:1730](F:/codist/src/codist/review_checks.py:1730) · [review_checks.py:1507](F:/codist/src/codist/review_checks.py:1507) · [test_review_record_gate.py:746](F:/codist/tests/test_review_record_gate.py:746)

**5. 负例诊断**

五类负例的只读入口实测均返回 `2`，测试也逐一断言了相应的 `(path, code)`。旧 pin 命中 `/input/pins/0` 的 `E_REVIEW_RECORD_STALE`，空 pins 命中 `/input/pins` 的 `E_FIELD_MISSING`，未知 kind 命中 `/input/pins/1` 的 `E_TYPE_MISMATCH`，未注册 ID 和错误 hash 分别命中 `/input/pins/1` 的 `E_REVIEW_RECORD_STALE`。空 pins 实际产生两条相同码、相同路径的诊断，分别来自“必须非空”和“缺少必需 pin”。现有断言能锁定拒绝原因和路径，不能单独区分这两个内部分支。[test_review_record_gate.py:675](F:/codist/tests/test_review_record_gate.py:675) · [test_review_record_gate.py:736](F:/codist/tests/test_review_record_gate.py:736) · [test_review_record_gate.py:764](F:/codist/tests/test_review_record_gate.py:764) · [review_checks.py:262](F:/codist/src/codist/review_checks.py:262) · [review_checks.py:418](F:/codist/src/codist/review_checks.py:418)

**6. 定向回归**

| 本轮逐模块运行 `python -B -m unittest` | 实际输出 | 退出码 |
|---|---|---:|
| `tests.test_review_record_gate` | `Ran 34 tests in 1.318s`，`FAILED (errors=34)` | `1` |
| `tests.test_review_gate_roots` | `Ran 5 tests in 0.030s`，`OK` | `0` |
| `tests.test_prd_register_review_gate` | `Ran 7 tests in 0.359s`，`FAILED (errors=7)` | `1` |

两组失败停在只读环境的 `TemporaryDirectory` 初始化，错误为 `No usable temporary directory found`。已有 r3 收据记录这三个模块合跑 `Ran 46 tests`、退出 `0`。`DRW-0008` 的 `@7` 预期也已在 r3 同步。[report-r3.md:11](F:/codist/dispatch/C7/report-r3.md:11) · [test_drawing_arch_pin.py:323](F:/codist/tests/test_drawing_arch_pin.py:323)

**最小修复面：无。**