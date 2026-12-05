**P1（阻塞）**　无三轴新派工仍有一条旁路。`parse_spec` 检查 `target.strip()` 非空，却保留原值。图纸解析会去掉首尾空白，新增的 `DRW-` 前缀判定却直接读取原值。因此，带前导空白的图纸目标在缺少 `drawing_id` 和三轴时会进入通用派工分支，跳过激活检查，在其余门禁通过后启动 runner。应让两处判定使用相同的目标规范化规则，并补上 runner 零调用、账本零新增的断言。[保留原值 L213](F:/codist/src/codist/dispatch.py:213) · [图纸解析 L401](F:/codist/src/codist/dispatch.py:401) · [前缀判定 L569](F:/codist/src/codist/dispatch.py:569) · [激活门 L647](F:/codist/src/codist/dispatch.py:647)

**另一条 r2 P1 已修复。** `require_active` 与同键 `activate` 重放都先核对同一 `(id, rev)` 的 `drawing.validated`。仅有激活记录时，两条入口均拒绝；补上匹配注册后，两者返回原激活事件，账本字节不变，新派工成功。[读取门 L43](F:/codist/src/codist/activation.py:43) · [重放门 L88](F:/codist/src/codist/activation.py:88) · [遗留账本断言 L1301](F:/codist/tests/test_worker_contract.py:1301)

**兼容性已核对。** 显式绑定图号及标准 `DRW-` 目标均有拒绝断言。普通目标仍可通用派工，历史两事件重放返回 `duplicate`，不调用 runner。r4 末次回归记录为 299 项通过，本次仅作只读核对。[新派工断言 L2202](F:/codist/tests/test_worker_contract.py:2202) · [通用派工 L778](F:/codist/tests/test_worker_contract.py:778) · [只读重放 L2194](F:/codist/tests/test_worker_contract.py:2194) · [回归记录 L85](F:/codist/dispatch/DRW-0021/T03/run/r4-regression.out:85)

**P0** 未发现。**P2** 无新增；r2 的 W-14 探针现已直接在 `require_active` 调用处断言 `E_LEDGER_SCHEMA`。[探针 L41](F:/codist/tests/activation/require_active/probe.py:41)

REVIEW: block