# T-FIX 收据：DRW-0016 rev2 后三条测试的预期更新

**结论：4 条红测全部按事实更新预期，判据没有放宽；改后定向 119 条、全量 2530 条均 0 失败；
codex 只读评审 r1 为 PASS（P0/P1/P2/P3 均无）。**

## 1. 命令与退出码

| # | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_contract_e2e tests.test_m5b_checks tests.test_prd_revision`（改前） | **1** | 4 条 FAIL：EP-02 ×2、`Legacy`、`ReadOnly` |
| 2 | `py -m unittest tests.test_contract_e2e tests.test_m5b_checks tests.test_prd_revision`（改后） | **0** | `Ran 119 tests ... OK`（84.253s） |
| 3 | `py -m unittest discover -s tests -t .`（改后） | **0** | `Ran 2530 tests ... OK`（365.104s） |
| 4 | `py -m unittest tests.test_m5b_checks.Legacy.test_latest_registered_drawings_are_not_backscanned tests.test_prd_revision.ReadOnlyTest.test_scan_does_not_touch_the_repository_copy` | **0** | 2 条定点用例 OK |
| 5 | `Get-Content ...codex-prompt-r1.md -Raw -Encoding UTF8 \| codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <repo> -o dispatch/DRW-0016/rev2/testfix/codex-r1.md -` | **0** | PASS，P0/P1/P2/P3 均无 |

命令 2/3 的原始输出另存 `targeted-suite.log` / `full-suite.log`。

## 2. 逐条改了什么，原本证明什么，改后仍证明什么

| 测试 | 改了什么 | 原本证明 | 改后仍证明 |
|---|---|---|---|
| `test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_zero`（EP-02） | 删掉 EP-02 的 exit 2 + `E_PRD_HASH_MISMATCH` + `DRW-0016` 特判，改为与其它入口同一条 `exit == 0`；保留 `Traceback` 检查。注释写明 `DRW-0016-stale` 豁免已由 rev2（seq230）重钉消解，stale 判据的覆盖仍在 `tests/test_prd_revision.py` 单测里。 | EP-02 在真仓库上退 2，且只允许那条**授权已知**的 stale finding。 | EP-02 入口在真仓库上退 0、无 Traceback；八个入口的退出码契约仍被逐条锁住。stale 判据不再由这条 e2e 代证，但单测覆盖未减。 |
| `test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint` | EP-02 首行断言从 `startswith("E_PRD_HASH_MISMATCH")` 改为严格 `== "pass"`。 | EP-02 首行是那条 stale 报码。 | EP-02 首行契约仍是 `pass`，且比 `startswith` 更严格（不是放宽）。 |
| `test_m5b_checks.Legacy.test_latest_registered_drawings_are_not_backscanned` | 新增 `at7` 集合；`version >= 7` 时记入 `at7`、`checked` 后 `continue`，注释说明 DRW-0016 rev2 是仓库第一张真实 @7 图。`checked == set(latest)` 保留，另加 `checked - at7` 非空断言。 | 每张最新已注册图都 < @7，且六条新规则对它们 `leaked == []`；强制按 @7 判时探针必须报 `E_STEP_INTENT`。 | 所有最新图仍被遍历和归档（`checked == set(latest)`）；每张 **@7 之前**的最新图仍跑六项检查并断言 `leaked == []`；`checked - at7` 保证至少检查了一张旧图；探针保留，证明新规则在 @7 下确实会触发。@7 图不再被误当作“回溯”对象。 |
| `test_prd_revision.ReadOnlyTest.test_scan_does_not_touch_the_repository_copy` | 复制完仓库后调用 `_make_stale(copy_root)`：把副本 `drawings/DRW-0018.md` 的 `prd.rev` 回退到 28、`prd.hash` 写成 `0…0`。断言改为 exit 2 + 输出含 `E_PRD_HASH_MISMATCH` + 首行 `E_PRD_HASH_MISMATCH /prd:` + `before == after`。 | 真仓库里 DRW-0016 钉 rev28 的 stale 制造 findings，同时 scan 前后副本逐字不变；原断言点名 `DRW-0016`。 | 副本自己造的 stale 同样让 scan 退 2 并报目标码；`before == after` 仍逐文件、逐 SHA-256 证明 scan 只读；不再依赖真仓库当前状态，也不点名具体图纸。 |

### 关于第 3 条的实现事实（避免“只改 hash 就会触发”的误解）

`prd_revision._stale_findings` 的失效判据是 **`prd.rev` 与最新已注册版本求交**，不读 `prd.hash`。
实测：只改 `DRW-0018` 的 `prd.hash` 时 scan 仍 exit 0；只改 `DRW-0017` 的 `prd.hash` 时只报
`E_ARCH_STALE`。因此副本里不仅写错 hash，还把 pin 回退到 rev28——rev28→rev30 的变更命中
DRW-0018 的 scope（REQ-124…126 / AC-149…151），这样才是真正“过期的图”，scan 必然报
`E_PRD_HASH_MISMATCH`。helper 只接收临时 `copy_root`，只改副本文件，真仓库未被触碰。

## 3. 第 4 项：豁免记录

`dispatch/M5B/waivers/DRW-0016-stale.md` 末尾只追加：

> 2026-11-12 resolved：DRW-0016 rev2（seq230）重钉 PRD rev30 / ARCH rev16，stale 消失。

历史正文未改。

## 4. 边界与自评审

- 本轮代码改动仅 4 个文件：`tests/test_contract_e2e.py`、`tests/test_m5b_checks.py`、
  `tests/test_prd_revision.py`、`dispatch/M5B/waivers/DRW-0016-stale.md`（另新增本收据、报告、
  评审 prompt、r1 评审与两份测试日志）。未改 `src/`、`drawings/`、`prd/`、`ledger/`、`plan`、其它测试；
  工作区里 DRW-0016 rev2 注册相关的既有改动不是本轮 T-FIX 产生的。
- 未 `git commit`；未跑 codex 以外的评审通道。
- codex r1：**PASS，无 P0/P1/P2/P3**，故无 r2。输出见
  `dispatch/DRW-0016/rev2/testfix/codex-r1.md`。
