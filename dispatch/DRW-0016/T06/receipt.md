# DRW-0016 / T06 收据（N1：影响面通道④在 `milestone_confirm` 可达）

> 施工 worker 收据，不是评审结论。时钟一律注入（`--now` / `NOW` 常量），不读墙钟。
> 夹具只复制进 `tempfile` 临时根，未碰真实 `arch/grants`、`ledger/`、`docs/`、`prd/`。
> 命令均在仓库根 `F:\codist` 执行，`$env:PYTHONPATH='F:\codist\src'`（探针额外加 `.`）。

## 1 逐条命令与退出码

| # | 命令 | 退出码 | 结论 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_audit_impact_channel` | 0 | 8 tests OK（W-15 的 e2e 形态） |
| C-02 | `{python} -m codist.impact status --root tests/fixtures/audit/grant-expired` | 2 | 反例按预期被拒 |
| E-1 | `{python} -m unittest discover -s tests -p "test_arch_impact*.py" -t .` | 0 | Ran 53 tests OK |
| E-2 | `{python} -m unittest discover -s tests -p "test_milestone*.py" -t .` | 0 | Ran 84 tests OK |
| E-3 | `{python} -m unittest discover -s tests -p "test_impact*.py" -t .` | 0 | Ran 38 tests OK |
| E-4 | `{python} -m codist.impact check --root . --now 2026-11-08T21:00:00+08:00` | 0 | 记录可用（等级 minor） |
| E-5 | `{python} -m codist.milestones check --root .` | 0 | 无 findings（无输出） |

**EP-07 已知偏差**：图纸 EP-07 的 e2e 写作 `codist.impact status --root tests/fixtures/audit/grant-channel`
（**没有 `--now`**），期望 0。当前实现下它退 2：夹具只有授权文件、没有账本，先报
`E_IMPACT_MISSING`；即便补上账本，没有时钟也无法判过期（fail-closed，按授权不可用）。
这一条属于图纸侧的调用形态问题，见 §5。

## 2 `impact status` 通道表：授权前后

`tests/fixtures/audit/grant-channel/arch/grants/GRANT-001.json`（`scope.milestones=["M6"]`，
`expires_at=2026-12-31T23:59:59+08:00`）复制进临时根后：

```
[1] 无授权：通道表 {"①": false, "②": false, "③": false, "④": false}
    授权表 []
[2] 有效授权：通道表 {"①": false, "②": false, "③": false, "④": true}
    授权表 [{'grant_id': 'G-0001', 'expires_at': '2026-12-31T23:59:59+08:00'}]
```

## 3 `milestone_confirm` 与 `milestone_close` 的判定对照

同一 major 影响面（`affected.milestones=["M6"]`）、同一条授权：

```
[1] 无授权：
    milestone_confirm(M6): hold=['E_IMPACT_HOLD']  gate=null
    message=PRD-0001.rev19__ARCH-0001.rev4 的影响面是 major：major 判定：未完工制品必须重钉/重确认，阻塞点一律不放行
[2] 有效授权：
    milestone_confirm(M6): hold=[]  gate={"kind": "grant", "impact": "major", "grant_id": "G-0001",
        "source": "operator@2026-11-08:authorize-DRW-0016#independent-task",
        "expires_at": "2026-12-31T23:59:59+08:00", "milestones": ["M6"], ...}
    milestone_close(M6):   hold=[]  gate={"kind": "grant", ...}（同一份授权，按里程碑命中）
    milestone_close(M9):   hold=['E_IMPACT_HOLD']  gate=null（范围不覆盖，仍挡）
    milestone_confirm(M9): hold=['E_IMPACT_HOLD', 'E_IMPACT_GRANT_MISS']  gate=null
```

授权命中时 `gate.kind == "grant"`，带 `grant_id` / 授权来源（`capability_ref`）/ 到期 /
命中的里程碑；**同时带 `impact: "major"`**——它不是「影响面为 none」。
`milestones confirm` 成功时 stdout 打同一行留痕，`--json` 输出
`{"gate": {...}, "plan": {...}, "event": {...}}`（见 `tests/test_audit_impact_channel.py::
test_json_confirmation_carries_the_gate_facts`）。

## 4 未命中：与「没有授权」分开报

```
[3] grant-expired：
    授权未命中（不是「没有授权」）：目标里程碑 ['M6'] 没有一条授权覆盖它 —— G-0001 已于 2026-11-07T00:00:00+08:00 到期
[3] grant-bad-shape：
    授权未命中（不是「没有授权」）：目标里程碑 ['M6'] 没有一条授权覆盖它 —— G-0001 形状不合法（授权字段不匹配：缺 ['expires_at', 'owner']，多 []）
    milestone_confirm(M9)（授权 M6）：
    授权未命中（不是「没有授权」）：目标里程碑 ['M9'] 没有一条授权覆盖它 —— G-0001 的 scope.milestones=['M6'] 不覆盖 ['M9']
```

一条授权文件都没有时，仍然只有 `E_IMPACT_HOLD` 一条（不额外制造「授权未命中」噪音），
见 `test_grant_hit_confirms_and_records_the_grant` 的前半段。

## 5 判定口径（实现决定）

1. **里程碑上下文从被确认的 plan 取**：`milestones confirm` 确认整份 plan，一次覆盖
   `block["milestones"][].id`；`arch_gate` 把它们交给 `check_hold(milestones=[...])`。
   不新增 `--milestone` 参数（`milestones.py` 的现有形参里没有它，plan 里的声明足够判定）。
2. **命中判据**：`scope.milestones` 与上下文**相交**才放行；过期、形状坏、范围不覆盖都
   命中不了。`grant_allows(milestone=...)` 的旧单值用法保留（收口/派工走它）。
3. **一次判定派生两处**：`check_hold` 的 findings 与 `gate` 都来自 `point_verdict`
   （`_point_hold` 是唯一规则实现），`impact status` 的通道表仍来自 `evaluate_state`。
4. **留痕边界**：`milestones.confirmed` 的 payload 是闭集（`ledger_core.PLAN_PAYLOAD_OPTIONAL`
   只收 `arch` / `scale_hint`），扩字段属 T03 的 `ledger_core#validate_payload` 权限，T06
   没有动它。所以 gate 事实落在确认输出（stdout / `--json`）上；可复核三元组是
   「确认事件 rev + 输出里的 `gate=grant` + `arch/grants/*.json` 原件（`impact status` 同源列出）」。

## 6 已知偏差 / 需要督导决定

1. **EP-07 的 e2e 缺 `--now`**（见 §1）：建议注册时改成
   `{python} -m codist.impact status --root tests/fixtures/audit/grant-channel --now <ISO>`
   并给夹具补一个可判定账本；否则该 e2e 永远退 2，而 `--now` 是过期判定的硬前提（R22）。
2. **图纸 X-01 的措辞与既有测试冲突**：X-01 写「同一状态下 `milestone_close` 仍报影响面
   hold」。既有 `tests/test_milestone_hold.py::ChannelFourTest::test_grant_opens_only_the_authorized_milestone`
   锁的是「授权 M1 → close M1 放行、close M9 仍挡」。T06 沿用既有语义（授权按里程碑放行
   该里程碑的 confirm + close），未改它；范围不覆盖时 close 仍挡（§3 的 M9）。
   要么把 X-01 改成「范围不覆盖的里程碑 close 仍挡」，要么另起需求把通道④收窄为只放行
   confirm（会改 REQ-98 的语义并推翻那条既有测试）。
3. **提交归属**：本轮改动被外部在 `18b635e`（消息为 T02+T04）里一并提交，T06 的文件因此
   落在别人的提交里；当前工作树里 `arch_impact.py` 还有两处**外部未提交**加固（注入时钟的
   时区校验、坏授权文件不静默跳过，`load_grants_with_problems`）。我保留并复跑了全部相关
   测试，见 `dispatch/DRW-0016/T06/result.md` §4。未执行 `git add` / `git commit`。
   同目录 `test_audit_impact_grant_gate.py` / `run_exit_commands.py` / `exit_commands.txt` /
   `_probe*.py` 是并行复核的产出（第二组独立回归与收据），见 §7；它们没有改本 worker 的文件。

## 7 第二组独立回归与两处加固（并行复核）

### 7.1 `tests/test_audit_impact_grant_gate.py`（新建，9 条全绿）

与 §1 的 `test_audit_impact_channel.py` 不共享断言，独立构造同一场景：

| # | 用例 | 断言 |
|---|---|---|
| 1 | `ValidGrantTest.test_hit_passes_and_leaves_grant_facts_in_the_trail` | 无授权先拒且**不**报「授权未命中」→ 有效授权后 confirm 退 0，stdout 有 `gate=grant` / `G-0001` / 授权来源 / 到期 / `命中里程碑=['M6']` / `影响面等级 major`，且无 `gate=none`；plan 与 `milestones.confirmed` 已落盘 |
| 2 | `ValidGrantTest.test_json_report_carries_the_same_gate_object` | `--json` 的 `gate.kind/grant_id/impact` 与 `event.type` |
| 3 | `ExpiredGrantTest.test_expired_is_a_miss_and_not_an_absence` | 过期 → 退 2 + `E_IMPACT_HOLD` + `E_IMPACT_GRANT_MISS` + 到期时刻；**只**把 `expires_at` 改到未来，同一根立即通过 |
| 4 | `MilestoneMismatchTest.test_scope_outside_the_confirmed_plan_is_a_miss` | `scope.milestones=["M9"]` → 拒并点名「不覆盖 ['M6']」；**只**把 scope 改成 M6 后通过 |
| 5 | `ClockInjectionTest.test_missing_clock_still_fails_closed_with_a_grant` | 有授权但无 `--now` → 退 2，理由「未注入时钟」 |
| 6 | `ClockInjectionTest.test_naive_clock_is_refused_without_crashing` | `--now` 无时区 / 不可解析 → 退 2 且不抛异常，理由点名「不是带时区的 ISO-8601」；换合法时钟后通过 |
| 7 | `ClockInjectionTest.test_active_grants_returns_findings_instead_of_raising` | 坏时钟下 `active_grants` 返回 `([], E_IMPACT_GRANT_SHAPE)` 而非 `TypeError`/`ValueError` |
| 8 | `BadGrantFileTest.test_wrong_schema_grant_is_not_treated_as_absent` | `schema=codist/impact-grant@0` → 拒 + `E_IMPACT_GRANT_MISS` 点名 schema（不是「没有授权」） |
| 9 | `BadGrantFileTest.test_unreadable_grant_file_is_reported` | 读不动的 json → `E_IMPACT_GRANT_SHAPE` |

### 7.2 两处加固（`src/codist/arch_impact.py`）

1. **注入时钟先校验再比较**：`active_grants` 对 `--now` 先过 `is_iso_at`；无时区/不可解析
   以前会在 `datetime` 比较处抛 `TypeError`/`ValueError`（traceback 退出 1），现在返回
   `E_IMPACT_GRANT_SHAPE` 并按授权不可用处理（fail-closed，不读墙钟）。`_grant_miss_reason`
   同样先验时钟，保证「授权未命中」的原因可读而不是崩。
2. **坏授权文件不静默跳过**：新增 `load_grants_with_problems`；`arch/grants/*.json` 里读不动 /
   非 JSON 对象 / schema 不对的文件报 `E_IMPACT_GRANT_SHAPE`，并让 `E_IMPACT_GRANT_MISS`
   把它算作「有一条坏授权」，与「没有授权」区分。`load_grants` 保持原签名（只返回合法授权），
   既有调用方不受影响。

### 7.3 第二组的命令

| 命令 | 退出码 | 结论 |
|---|---|---|
| `py -3 -m unittest tests.test_audit_impact_grant_gate` | 0 | 9 tests OK |
| `py -3 -m unittest tests.test_audit_impact_channel tests.test_audit_impact_grant_gate` | 0 | 17 tests OK（CMD6） |
| `py -3 dispatch/DRW-0016/T06/run_exit_commands.py` | 0 | 6 条命令全 0；最终复跑 20:01，原始输出见 `exit_commands.txt` |

全量 `discover` 的原始输出见 `full-suite.txt`（全仓快照，含其它在途任务的红；不是 T06 的收据）。
