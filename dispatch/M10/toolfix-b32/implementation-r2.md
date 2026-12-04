STATUS: done

# B32 最终修复

## 实现与验证

| 项 | 修法与位置 | 离线验证 |
|---|---|---|
| F-04 | `src/codist/supervisor_bundle.py:167` 以 task、dispatch 和 run 定位签名 `ca-*`，载荷继续绑定 bundle 摘要。`:251` 恢复 `bl-*` 的累计标记，`:257` 在提取普通 delta 前查授权，`:267` 校验图纸 pin 和门禁输入。已授权分支在写 `adm-*` 前重验工作树和原 bundle/diff，并用原 `at`、`code_facts` 在固定目录只读核对重建字节（`:271`、`:286`）。 | `tests/test_supervisor_bundle.py:1192` 用同一 producer 覆盖新增、修改、删除、mode 元数据变化、删除或覆盖 manifest、删除 manifest 并新增源码，以及实跑门禁期间改写 diff。拒绝均无 admission、无 round claim、评审 0 次，宿主未覆盖原有材料。`:1265` 删除 `ca-*` 后制造真实 delta，热路径和冷恢复均拒绝。`:1029` 核对普通零改动原错误、跨 task/dispatch/run 和复制授权拒绝。 |
| F-05 | `src/codist/supervisor_bundle.py:159` 从已验证账本确认 active 且无 in-flight，严格验包和 `pub-*`，签发绑定账本头的 `cs-*`，同体幂等、异体拒绝。配置摘要取注册图纸门禁、配置文件和相关账本事实。`:378` 在拍基线前读取本账本头票据，拒绝材料或身份漂移并把摘要写进签名基线（`:308`、`:389`）。`:390` 在宿主持锁范围内验证活跃 started 和 requested 的前序哈希，重验票据后签 `ca-*`、消费 `cs-*`，再执行 worker。 | `tests/test_supervisor_bundle.py:1286` 验证参数、活动状态、在途阻断、同键异体、工作树和门禁等预检漂移，以及复制旧票据到新账本头。预检拒绝时账本无新增派工，启动时前序哈希不符时 worker 未执行。`:845` 经真实 `WakeService.tick → start_dispatch → worker.execute_prepared` 接缝验证签发与消费先于 worker。 |
| 风险 6.1 | `src/codist/supervisor_bundle.py:261` 将累计采纳限为 round 1。 | `tests/test_supervisor_bundle.py:845` 在首轮成功和同派工冷重放后投递 round 2、3，均因 `/round` 拒绝，无对应 admission 或 round claim，评审累计 1 次。 |
| 风险 6.2 | `src/codist/supervisor_bundle.py:386` 把累计包的 `pub-*` 加入 worker 执行期 `protected_files`，`:174` 签发时钉锁 `ca-*`。 | `tests/test_supervisor_bundle.py:845` 中真实 Windows 独立进程在 worker 开始后以写权限打开 `pub-*`，收到 `PermissionError`。 |
| 风险 6.3 | `src/codist/supervisor_bundle_state.py:245` 将命中持锁缓存、打开或创建密钥、长度和回滚核对、登记指纹放在同一个 `_STATE_LOCK` 临界区。保留原签名格式、内存缓存路径和 Windows 跨进程共享模式。 | `tests/test_supervisor_bundle_state.py:127` 在实际 `host.key` 打开动作前用非阻塞锁探针确认锁已经持有，随后执行原打开逻辑。修复前此用例确定性失败。 |
| P3 | `src/codist/supervisor_bundle.py:325` 用显式循环筛选存在的请求，按数字轮次排序，再按序重放并收集有效收据。 | 同派工冷重放校验原报告 SHA-256，评审调用总计 1 次。原 bundle/state 冷恢复用例通过。 |

使用原有只读快照门禁。宿主绝对 `PYTHONPATH` 指向同名模块时，`src/` 和根目录两种布局均从快照导入。基线、declared、drawing pin、门禁输入或 bundle/diff 漂移及预置假绿均在首次 admission 前拒绝。请求首绑及未知结果禁止重跑由既有用例和累计包回归验证。相关用例见 `tests/test_supervisor_bundle.py:793`、`:1118`、`:1134`、`:1169`、`:1343`。

## Windows 跨进程证据

bundle 套件在真实 Windows 子进程中记录 `host.key CreateFileW: winerr=32`、`host.key read: E_REVIEW_RECORD_STALE`、`external authorization: E_REVIEW_RECORD_STALE` 和 `pub-* write-open: PermissionError`。用例通过另一个仅转发的独立进程校验请求身份、原样搬运字节并用 `icacls <正式报告> /inheritance:e` 恢复报告 ACL。正式执行接缝已在启动 worker 前完成授权。用例核对原始请求 SHA-256、磁盘桥回执、报告摘要和真实 worker `receipt.json` 的制品哈希。评审后端为离线夹具。证据见 [40-r2-unittest-bundle.out](run/40-r2-unittest-bundle.out)。

真实运行时，在起督导前由准备端调用 `stage_cumulative_bundle`。持锁宿主负责签发，外部转发器只校验 task、dispatch、run 和 round 并原样转发请求，正式报告落盘后恢复继承 ACL。仓内授权写集没有部署用的外部转发脚本，本班在离线独立进程验证了该接线。

## 原始命令和证据

本机无 `py`，使用 `python -X utf8`，设置 `PYTHONPATH=src`。两组完整套件首次运行均通过。补上累计分支的基线根目录校验和签发时的基线标记校验后，再执行下表命令。原始输出保留临时目录 `ResourceWarning` 和测试夹具中的 Git 换行提示。arch check 退出 0，保留三条已落盘 planned 模块告警和一条预算未校准告警。[首次 bundle 输出](run/40-r2-unittest-bundle-before-baseline-guard.out) · [首次 state 输出](run/41-r2-unittest-bundle-state-before-baseline-guard.out)

| 命令 | 退出码 | 原始输出与 SHA-256 |
|---|---:|---|
| 修复前两条定向 `unittest` 用例 | 1 | [39-r2-red.out](run/39-r2-red.out) · `dc67c183453ff886cacc002bb828a56d5793e4564a376ae6cc3f2c77af0150c8` |
| `python -X utf8 -m unittest tests.test_supervisor_bundle -v` | 0 | [40-r2-unittest-bundle.out](run/40-r2-unittest-bundle.out) · 18 项 · `9af0d0b7fda4603aa8f7e609de0a400530ca65395b2e30bd92c0ae65f0c95ec5` |
| `python -X utf8 -m unittest tests.test_supervisor_bundle_state -v` | 0 | [41-r2-unittest-bundle-state.out](run/41-r2-unittest-bundle-state.out) · 7 项 · `87a14b801785b7f44602f56ce2009cbc5688ac55d9e1d8eed19f1783eeb129e2` |
| 派工指定的 `python -X utf8 -c` UTF-8 `splitlines()` 计数 | 0 | [42-r2-line-count.out](run/42-r2-line-count.out) · 400 / 398 行 · `e94367f4071fc1fa9b5082013c76c600d799efba08b21409867f296798e1a59d` |
| `python -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 | [43-r2-arch-check.out](run/43-r2-arch-check.out) · `418786ed6e09fb9dae8e4e7a803af177d2805a2a82dd57a673592291dc553503` |
| 施工前、施工后用 `code_bundle.verify_bundle` 读验 T02 | 0 / 0 | [38-r2-t02-before.out](run/38-r2-t02-before.out) · [44-r2-t02-after.out](run/44-r2-t02-after.out) · 两份输出的 SHA-256 均为 `3d537a702f88c44f8bbaa7623f0a97dda3d99743e75413657874c144ab4dd264` |

## 冻结材料及写集

T02 manifest 1,492 字节，SHA-256 为 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`。`task.diff` 110,451 字节，SHA-256 为 `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432`。两个核验输出分别列出 `supervisor.py`、`supervisor_authority.py`、`supervisor_resume.py`、`supervisor_wake.py` 和 `test_supervisor_resume.py` 的完整哈希与字节数，逐字节一致。

本班只写派工允许的两份源码、两份测试和本证据目录。未碰 T02 五文件及正式材料、`worker.py`、`supervisor_wake.py`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/` 和 `.codist/`。未写本仓 Git、未跑全仓套件、未起督导进程、未调用 Codex/AGY 自评审、未创建 `report.md`。
