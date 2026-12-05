# M10C 收敛地基实现面独立调查报告（REQ-210 / REQ-211）

## 1. 结论
- **可实现性总判**：[PRD-0001.md](prd/PRD-0001.md) rev53（`seq 1890`）、[ARCH-0001.md](arch/ARCH-0001.md) rev74（`seq 1891`）、[plan.milestones.json](docs/plan.milestones.json) rev40（`seq 1892`）**无实现阻断条款**，无需再改 PRD 或重开历史事件。
- **REQ-210 写侧切口**：在 [ledger_store.py](src/codist/ledger_store.py#L120-L303) `Ledger` 注入时钟可调用对象（避开 `now/today/time` 封印属性名），自 M10C 地基图 `drawing.activated` `seq` 起拒绝一切外部显式 `at`（零追加），同一次 `self.locked()` 内恰读一次时钟算 `effective_at = max(clock_read, prev_max_at)`，同时供锁内时间门与盖章使用，保留 REQ-87 CAS。
- **REQ-210 读侧与 AST 门**：新建 `domain` 模块 `src/codist/ledger_time_view.py` 作为全仓唯一事件 `at`/时钟比较权威，返回连续 `seq` 前缀 `[1..k]`；九类消费者及 9 个辅助时间比较点全部改为单行委托，[doctor.py](src/codist/doctor.py#L225-L232) 保留历史逆序（56 条）与外部未来事件告警。
- **DRW-0063 F-01 根治**：连续 `seq` 前缀从构造上杜绝“跳号打孔”引起的裸任务错绑，但**必须同步清理** [supervisor_recovery_projection.py](src/codist/supervisor_recovery_projection.py#L155-L160) 与 [:254-315](src/codist/supervisor_recovery_projection.py#L254-L315) 的 `task_exclusions` 负向归属推高 `commit_time` 逻辑，二者合拢即可根治 DRW-0061..0063 全部同类 P1。
- **REQ-211 谱系切口**：新建 `domain` 模块 `src/codist/supervisor_lineage.py` 连接 `superseded_by`、`repair` 与显式承接，禁用生效点后 [supervisor_converge.py](src/codist/supervisor_converge.py#L225-L243) 的介入归零，仅同谱系 `task.accepted` 清零；正式评审失败 6 次或修复 3 轮先到即产出 `task.blocked(BLOCK_LINEAGE_NONCONVERGENT, block_code_table="BLOCK_CODE_TABLE@3")` 与唯一一条 A/B/C 收件箱项。
- **正式评审入账缺口**：实盘核出 `seq 1743..1889` 的宿主 `@2` 失败仅落盘 `reviews/D-*.json` 与 `dispatch.ended(propose_pending)` 而未写账本 `review.received`；必须在宿主评审收口接缝补记既有 `review.received`（或向纯域显式喂入已验签报告摘要并按 `dispatch_id/review_id` 幂等去重），否则生产中 6 次失败计数无法触发。
- **拆分与棘轮决策（推荐方案 A）**：优先拆为 **2 个正交串行任务**（`T01`=REQ-210/AC-236，`T02`=REQ-211/AC-237；3 任务拆分作备选方案 B）；多数 400 行封顶消费者删本地时间解析后净减行数，但 `ledger_store.py`（422/423）、`flow_model.py`（413/413）余量极紧，建议操作员补签一条 `milestone="M10C"` 的 `ratchet_headroom@1` 常设授权（现行 `seq 1618` 仅覆盖 `M10B`）。

---

## 2. 已核事实（`file:line` / `seq`）

### 2.1 账本与里程碑锚点
- **账本总长与基线**：共 `1892` 条事件（`seq 1..1892`），链尾 `seq 1892`（`milestones.confirmed`，`PLAN` rev40，`at=2026-12-05T18:12:53.450864+00:00`，`plan_digest=1eb67ed9f3c6435c076fa45fa18a41928626fd035d75525f68086d35ee739d05`）。
- **前置注册三件套**：
  - `seq 1890`：`prd.registered`（[PRD-0001.md](prd/PRD-0001.md#L38) rev53，`prd_hash=5dd7018d12fb1befc6d3125fc1d12d0655e55a739b40910a995e47d5a0807c59`，211 REQ / 237 AC；`REQ-210` 见 [:2569-2578](prd/PRD-0001.md#L2569-L2578)，`REQ-211` 见 [:2580-2589](prd/PRD-0001.md#L2580-L2589)，`AC-236` 见 [:7169-7196](prd/PRD-0001.md#L7169-L7196)，`AC-237` 见 [:7198-7225](prd/PRD-0001.md#L7198-L7225)）。
  - `seq 1891`：`arch.registered`（[ARCH-0001.md](arch/ARCH-0001.md#L3-L10) rev74，`arch_hash=4de7a8e0ae8f5479e04f4a2c71f1bc5402825ff2039ee96157ef3370fef365f5`；`ledger` 组件认领 `REQ-210` 见 [:1535](arch/ARCH-0001.md#L1535)，`supervisor` 组件认领 `REQ-211` 见 [:1863](arch/ARCH-0001.md#L1863)，新增 `planned` `domain` 模块 `ledger_time_view` 见 [:3083-3087](arch/ARCH-0001.md#L3083-L3087)、`supervisor_lineage` 见 [:3089-3093](arch/ARCH-0001.md#L3089-L3093)，`M10C` `target_state` 见 [:3932-3942](arch/ARCH-0001.md#L3932-L3942)）。
  - `seq 1892`：`milestones.confirmed`（[plan.milestones.json](docs/plan.milestones.json) `M10C` 首段交付收敛地基，`codist inbox` 五类汇总对应的 [ARCH-0001.md](arch/ARCH-0001.md#L2897-L2900) `inbox` 模块仍为 `planned`，尚未落盘）。
- **历史 `at` 逆序实测**：全链共 **56 条**事件满足 `parsed(event.at) < max_{i < seq} parsed(at_i)`；首条为 `seq 457`（`task.activated`，`2026-11-26T03:05:00+08:00 < 2026-11-25T21:58:05.975Z`），末条为 `seq 1688`（`arch.registered`，`2026-12-04T00:27:46.612Z < 2026-12-03T19:42:00-05:00`）。
- **未收敛谱系与 DRW-0063 挂起实证**：
  - `DRW-0059/T02`（`seq 1743..1778` 连续多轮失败重派）→ `seq 1781` `drawing.validated(DRW-0059 rev3, reason="repair")` + `seq 1784` `task.activated(T05)`（`seq 1785,1799,1804,1809,1817,1825` 共 6 次 `task.repairing` 均触发旧归零）→ `seq 1838` `task.skipped(DRW-0059/T05, kind="superseded", superseded_by="T06")` → `seq 1854` `task.skipped(DRW-0059/T06, superseded_by="DRW-0061/T01")` → `seq 1867` `task.skipped(DRW-0061/T01, superseded_by="DRW-0062/T01")` → `seq 1880` `task.skipped(DRW-0062/T01, superseded_by="DRW-0063/T01")` → `seq 1881` `drawing.activated(DRW-0063 rev1)` → `seq 1886` `task.activated(DRW-0063/T01)` → `seq 1889` `dispatch.ended(D-d59b95a4ed554584b3593f52a1fc6089, terminal_state="propose_pending")`。
  - 正式累计 @2 报告 [D-d59b95a4ed554584b3593f52a1fc6089.json](reviews/D-d59b95a4ed554584b3593f52a1fc6089.json) 报 `F-01`（P1，定位 [supervisor_recovery_projection.py:159](src/codist/supervisor_recovery_projection.py#L159)）与 `F-02`（P2，定位 `tests/test_supervisor_recovery_boundaries.py:91`）；止损裁决记录在 [adjudication-t05-architecture-stop.md](dispatch/M10/adjudication-t05-architecture-stop.md#L1-L40)。
- **架构层与时钟/棘轮约束**：
  - `domain` 层定义（[ARCH-0001.md:1872-1879](arch/ARCH-0001.md#L1872-L1879)）：`depends_on: []`，明确禁止 `read_text` / `Path` / `argparse`；`io`、`service`、`cli`、`adapter` 均可合法依赖 `domain`（[:1881-1927](arch/ARCH-0001.md#L1881-L1927)）。
  - 时钟门禁（[arch_clock.py:18-35](src/codist/arch_clock.py#L18-L35)）：封印 [clock.py](src/codist/clock.py#L1-L19)，并在全仓静态拦截 `.today()` / `.now()` / `.time()` 属性调用与裸 `time()` 调用；目前 [clock-allowlist.json](arch/clock-allowlist.json#L1-L9) 仅登记 [grant.py:136](src/codist/grant.py#L136) 一条限期例外。
  - 棘轮基线与授权：[ARCH-0001.md:675](arch/ARCH-0001.md#L675) 钉 [ARCH-0001.rev67.json](arch/ratchet-baselines/ARCH-0001.rev67.json)，运行时 `arch.line_limit = 400`；账本 `seq 1618` 的 `ratchet_headroom@1` 授权 `scope.milestone` 为 `"M10B"`（[arch_headroom.py:97-99](src/codist/arch_headroom.py#L97-L99) 按里程碑精确匹配），**当前账本尚无 `M10C` 的 `ratchet_headroom@1` 授权**。

---

## 3. REQ-210 实现面与 API 建议

### 3.1 现行生产写者的读钟、`at` 比较与 `append` 全景盘点

#### （A）账本底层写者（`ledger_store.py` / `_ledger_recover.py` / `ledger_codes.py`）
1. **无时钟注入入口**：[ledger_store.py:120-124](src/codist/ledger_store.py#L120-L124) `Ledger.__init__(self, root=".", *, retry_busy=False)` 未接受时钟对象；[:97-99](src/codist/ledger_store.py#L97-L99) `utc_now_ms()` 硬编码调 `clock.utc_now()`。
2. **锁外弱校验、锁内盲信显式 `at`**：[ledger_store.py:245-249](src/codist/ledger_store.py#L245-L249) `Ledger.append(..., *, cause_seq=None, locked=False, at=None)` 在锁外调 [ledger_codes.py:42-49](src/codist/ledger_codes.py#L42-L49) `validate_append_at(at)`（只验时区偏移，不验单调或未来时点）；锁内 [:267-287](src/codist/ledger_store.py#L267-L287) 执行 `at = utc_now_ms() if at is None else at`，既不拒绝外部 `at`，也不与 `previous["at"]`（[:277](src/codist/ledger_store.py#L277)）取 `max`。
3. **锁内双时点与时间门漏检**：
   - `_approve_waiver`（[ledger_store.py:88-96](src/codist/ledger_store.py#L88-L96)）：锁内已生成 `event["at"]` 后，第 88 行**第二次读钟** `final_at = utc_now_ms()` 并传 `at=event["at"], check_at=final_at` 给 [evidence_waiver.py:160](src/codist/evidence_waiver.py#L160)，违反“锁内只读一次时钟、判门与盖章同点”。
   - `_approve_ratchet`（[ledger_store.py:35-53](src/codist/ledger_store.py#L35-L53)）：调 [ledger_core.py:324-329](src/codist/ledger_core.py#L324-L329) `ratchet_approval_error`（仅检 `grant.at <= event.at`）与 [:339-351](src/codist/ledger_core.py#L339-L351) `first_ratchet_allocation`，但**未在写入锁内校验常设/单次授权 `grant.payload.expires_at > effective_at` 及未撤销状态**（若 `effective_at` 因上一条 `10:02` 推到 `10:02`，`10:01` 到期的授权在现行 `_approve_ratchet` 会被放行入账！）。
   - `record_waiver` / `record_grant` / `_record_review_fact`（[ledger_store.py:304-330](src/codist/ledger_store.py#L304-L330)）：接受 `at: str | None = None` 并透传给 `self.append`。
   - `recover`（[ledger_store.py:421-422](src/codist/ledger_store.py#L421-L422) → [_ledger_recover.py:41-62, 92](src/codist/_ledger_recover.py#L41-L62)）：锁内直接调 `now()` 写 `system.recovered`，未与 `records[-1]["at"]` 取 `max`。

#### （B）锁外预采样或暴露显式 `at` 参数的 16 个上层写者模块
| 模块与行号 | 写入事件 | 当前读钟 / 传 `at` 方式 | 显式公开参数 / CLI |
|---|---|---|---|
| [registration_transaction.py:52,129,187,201](src/codist/registration_transaction.py#L52) | `prd.registered` / `arch.registered` / `drawing.validated` / `milestones.confirmed` | `begin()` 锁内调 `clock.utc_now()` 存 `self._moment`，用 `at=self.moment.isoformat()` 验门并传 `self._ledger.append(..., locked=True, at=at)`；[:195](src/codist/registration_transaction.py#L195) 验 `_head == self._head`（CAS） | 内部事务接口（不对外收 `at`） |
| [drawing_rituals.py:247,252,261,267-272](src/codist/drawing_rituals.py#L247) | `task.activated` / `drawing.activated` | 先锁外预检 `clock.utc_now()`，再锁内复用 `tx.moment.isoformat()` 传 `at=at` 连写两条激活 | `amend --apply` 无 `--at` |
| [activation.py:64-101](src/codist/activation.py#L64-L101) & [dispatch.py:775,782](src/codist/dispatch.py#L775) | `drawing.activated` | **锁外**读 `clock.utc_now() / now()` 判 `timestamp - current > FUTURE_AT_TOLERANCE`（5s 容差，AC-219/c2），再传 `at=at` 入账 | `activate(..., at: str)`、`codist.dispatch activate --at` |
| [grant.py:120-139,185-196](src/codist/grant.py#L120-L139) | `grant.recorded` / `grant.revoked` | `GrantCli.record` **锁外**调 `self._moment()` 传 `at=`；`revoke` 锁内调 `self._moment()` 判 `project_grants` 后传 `at=` | `GrantCli(now=...)`（无 `--at` CLI） |
| [closure.py:1385,1401-1411,1429](src/codist/closure.py#L1385) | `milestone.closed` | 锁外 `collected_at = utc_now_ms()`，锁内 `:1401` **再次读钟** `committed_at = now or utc_now_ms()`，判豁免/债门与 CAS（`:1400`）后传 `at=committed_at` | `confirm(..., now=None)`、`codist.closure confirm --now` |
| [drawing.py:1141-1155,1179-1259](src/codist/drawing.py#L1141-L1259) | `evidence.waived` / `drawing.closed` | `record_evidence_waiver` 锁外/锁内连读 3 次 `utc_now_ms()`；`close_drawing` 锁内多次调 `utc_now_ms()` 验豁免/裁决/前账本授权到期（`:1118`）后传 `at=close_at` | `record_evidence_waiver(..., at=None)`、`close_drawing(..., at=None)` |
| [dispatch.py:386,398,580,590,715,723,748](src/codist/dispatch.py#L386) | `dispatch.requested` / `started` / `deferred` / `ended` | 锁外调注入 `clock()` 字符串传 `at=`；[:556,576](src/codist/dispatch.py#L556) 锁外比 `started_at < requested_at` | `request(..., at)`、`end(..., at)` |
| [submit.py:578,667,678,683,690](src/codist/submit.py#L578) | `note.closed` / `review.requested` | 锁外/锁内取 `utc_now_ms()` 或显式 `at` 传 `store.append(..., at=at)` | `register_code_review(..., at)`、`begin_code_review(..., at=None)` |
| [prd.py:549,562,735](src/codist/prd.py#L549) | `prd.resigned` | 传 `at=signed_at`（来自 `--at` 或 `utc_now_ms()`） | `prd.confirm(..., at=None)`、`codist.prd confirm --at` |
| [review.py:706-715,1648-1659](src/codist/review.py#L706-L715) & [review_debt.py:1613](src/codist/review_debt.py#L1613) | `review.received` / `review.waived` / `finding.*` / `polish.requested` | CLI 传 `--at` 到 `store.append(..., at=args.at or None)` | `codist.review ... --at` |
| [worker_runtime.py:262,276,288,295](src/codist/worker_runtime.py#L262) | `capability.denied` / worker 允许事件 | 透传 `at: str | None = None` 给 `ledger.append` | `append_worker_event(..., at=None)` |
| [supervisor.py:33,137,232,258,269,335,381](src/codist/supervisor.py#L232) | `capability.denied` / 裁决与收敛事件 / `supervisor.handover` | 锁外采样 `read_time()` 或用 `terminal_commit_time` 生成 `PlannedEvent.at`，锁内按 `at=pl["at"]` 落账 | `record_adjudication(..., now=None)`、`enforce_convergence_gate(..., now=None)` |
| [supervisor_wake.py:234,241,332,390](src/codist/supervisor_wake.py#L234) | `dispatch.started` / `ended` / `task.*` | tick 开始采样 `at`，锁外/锁内传 `at=at.isoformat()` | 内部服务方法 |
| [supervisor_loop.py:351](src/codist/supervisor_loop.py#L351) | `dispatch.ended` / `dispatch.reconciled` | 冷启动对账写入 `at=a.event_at` | 内部服务方法 |
| [supervisor_lease.py:246](src/codist/supervisor_lease.py#L246) & [supervisor_adhoc.py:243,318,380](src/codist/supervisor_adhoc.py#L243) | `capability.denied` / `dispatch.*` / `drawing.activated` | 锁外采样 `now` 转 ISO 字符串传 `at=` | 内部服务方法 |

---

### 3.2 `ledger_time_view` 最小纯函数 API 建议

模块落点：`src/codist/ledger_time_view.py`（`component="ledger"`, `layer="domain"`, 预算 `≤260` 行，零 `Path` / 零文件 IO / 零 `clock` 导入）。

```python
"""账本单调有效时间、生效点判定与唯一可见前缀（REQ-210 / AC-236，domain 层纯模块）。"""
from __future__ import annotations
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

FOUNDATION_DRAWING_ID = "DRW-0064"  # M10C 地基新图号（注册并激活该图即触发 REQ-210/211 生效）
LEGACY_FUTURE_TOLERANCE = timedelta(seconds=5)

@dataclass(frozen=True, slots=True)
class TimeAnomalyReport:
    historical_inversions: tuple[dict[str, Any], ...]  # {seq, at, prev_max_at}
    future_events: tuple[dict[str, Any], ...]          # {seq, at, deadline}

def parse_at(raw: object) -> datetime | None:
    """解析带时区偏移的 ISO-8601 字符串（兼容尾部 Z）；缺偏移或非法返回 None。"""

def require_aware(moment: object, *, code: str = "E_FIELD_OUT_OF_RANGE") -> datetime:
    """校验传入时钟值必为带显式 utcoffset 的 datetime，否则抛 ValueError(code: ...)。"""

def format_utc_ms(moment: datetime) -> str:
    """统一格式化为 UTC 毫秒精度 ISO-8601（YYYY-MM-DDTHH:MM:SS.mmmZ），与既有 utc_now_ms 同形。"""

def foundation_activated_seq(
    events: Sequence[Mapping[str, Any]],
    *, foundation_drawing_id: str = FOUNDATION_DRAWING_ID,
) -> int | None:
    """返回 M10C 地基图首次合法 drawing.activated 的 seq；未激活返回 None。"""

def is_monotonic_effective(
    events: Sequence[Mapping[str, Any]],
    *, foundation_drawing_id: str = FOUNDATION_DRAWING_ID,
    force: bool | None = None,
) -> bool:
    """判当前账本前缀是否已越过 M10C 地基生效点（force 仅供单测在无整链夹具时显式启闭）。"""

def max_effective_at(events: Sequence[Mapping[str, Any]]) -> tuple[datetime | None, str | None]:
    """扫描事件序列，返回全前缀最大有效时间 (max_dt, max_raw_iso)。"""

def compute_write_effective_at(
    clock_read: datetime,
    events: Sequence[Mapping[str, Any]],
) -> tuple[datetime, str]:
    """锁内写者唯一算时纯函数：effective_dt = max(require_aware(clock_read), prev_max_dt)。
    若 clock_read >= prev_max_dt 返回 (clock_read, format_utc_ms(clock_read))；
    若 clock_read < prev_max_dt 返回 (prev_max_dt, format_utc_ms(prev_max_dt))。"""

def visible_prefix(
    events: Sequence[Mapping[str, Any]],
    now: datetime | str | None,
    *,
    role_filter: Callable[[Mapping[str, Any]], bool] | None = None,
) -> list[dict[str, Any]]:
    """REQ-210 唯一可见账本入口：按 seq 升序计算前缀最大有效时间 eff(seq)=max_{i<=seq} at(i)，
    返回满足 eff(seq) <= now 的最长连续 seq 前缀（now is None 时返回全链；role_filter 在切出前缀后过滤角色）。"""

def prefix_effective_map(events: Sequence[Mapping[str, Any]]) -> dict[int, datetime]:
    """返回 {seq: eff_dt} 映射，供恢复投影取任意终态事件的确定性提交有效时点。"""

def is_unexpired(expires_at: object, *, at: datetime | str) -> bool:
    """统一未到期判定：parse_at(at) < parse_at(expires_at)（与 AC-227 now>=expires_at 为过期一致）。"""

def is_active_window(starts_at: object, expires_at: object, *, at: datetime | str) -> bool:
    """统一有效窗口判定：parse_at(starts_at) <= parse_at(at) < parse_at(expires_at)。"""

def is_at_or_before(left: object, right: object) -> bool:
    """统一时点先后判定：parse_at(left) <= parse_at(right)。"""

def check_legacy_future_tolerance(
    explicit_at: str, *, clock_read: datetime, tolerance: timedelta = LEGACY_FUTURE_TOLERANCE,
) -> bool:
    """仅生效前（AC-219/c2 历史兼容期）可用：explicit_at - clock_read <= tolerance。"""

def inspect_time_anomalies(
    events: Sequence[Mapping[str, Any]], *, now: datetime, tolerance: timedelta = LEGACY_FUTURE_TOLERANCE,
) -> TimeAnomalyReport:
    """供 doctor 只读诊断：一次返回历史逆序事件（如存量 56 条）与超容差外部未来事件告警。"""
```

### 3.3 锁内单次读钟、时间门同点、拒显式 `at` 零追加与 REQ-87 CAS 保证机制

1. **时钟对象注入与 `arch_clock` 兼容**：
   - `Ledger.__init__(self, root: str | Path = ".", *, retry_busy: bool = False, clock_source: Callable[[], datetime] | ClockProtocol | None = None, enforce_monotonic: bool | None = None)`：接受零参可调用或带 `read_utc() -> datetime` 方法的时钟对象（默认 `clock.utc_now`），存为私有 `self._read_clock`。**严禁把方法/属性命名为 `.now` / `.today` / `.time`**，从根源避开 [arch_clock.py:18](src/codist/arch_clock.py#L18) 静态拦截，同时可顺手清掉 [grant.py:136](src/codist/grant.py#L136) 的 `self.now()` 历史豁免。
2. **持锁事务上下文 `Ledger.locked_write()` 保“单次读钟 + 同点判门 + 同点盖章”**：
   - 在 `Ledger` 增加持锁写事务对象 `_WriteSession`（由 `with store.locked_write(expected_head=...) as session:` 创建；单次直接调 `store.append(...)` 时内部自动包一层 `locked_write`）：
     - **Step 1（锁内重读与 CAS 先验）**：进入 OS 文件锁 `self.locked()` 后，读取已验证全链 `predecessors = self.verified_events()`（冷缓存或增量核验）；若调用方声明 `expected_head`（如 `registration_transaction`、`closure.confirm`、`drawing.close_drawing`、`supervisor.record_adjudication`），立即核对 `(last_hash == expected_head)`，不符抛 `LedgerError(..., code="E_HEAD_MISMATCH")`，**零读钟或零追加退出，REQ-87 CAS 丝毫不削弱**。
     - **Step 2（生效点判定与显式 `at` 拦截）**：调 `ledger_time_view.is_monotonic_effective(predecessors, force=self._enforce_monotonic)`：
       - **生效后（Post-M10C）**：任何公开写入口（`Ledger.append`、`record_grant`、`record_waiver`、`activation.activate`、`GrantCli.record/revoke`、`closure.confirm`、`prd.confirm`、`review` CLI `--at`）只要收到外部传入的 `at is not None`（非当前活跃 `_WriteSession` 自己签发的内部 `_SessionStamp` 令牌），**立即抛 `PayloadSchemaError("生效点后禁止显式指定事件 at", code="E_FIELD_OUT_OF_RANGE")` 且不写任何字节（零追加）**。
       - **生效前（Pre-M10C）**：保持既有 `validate_append_at` 与 [activation.py:81-87](src/codist/activation.py#L81-L87) `check_legacy_future_tolerance` 口径，确保旧测试（如 [test_m10_rituals.py:116-150](tests/test_m10_rituals.py#L116-L150) `AC-219/c2`）在未激活 M10C 地基图的独立沙箱账本上原样通过。
     - **Step 3（锁内唯一一次读钟）**：`_WriteSession` 在其持锁生命周期内**懒加载且最多调用一次** `raw_dt = self._read_clock()`，经 `compute_write_effective_at(raw_dt, predecessors)` 得到唯一的 `(effective_dt, effective_iso)`。同一持锁事务若需判门后再 `append`（或如 `amend --apply` / `adjudicate` 同锁连写 2 条事件），全部复用该 `session.effective_dt` / `session.effective_iso`（若同锁写第 2 条，前驱链最大时间仍 `<= effective_dt`，故无需二次读钟；可计数假时钟 `clock.calls == 1` 恒成立）。
     - **Step 4（锁内时间门与 `append` 严格同点）**：所有时效性门禁在 `session` 内统一用 `session.effective_dt` 判定，失败即抛异常中止、零追加：
       - **授权到期门**（直击 `AC-236/c1` 必测题：假时钟读 `10:00`、上一条 `at=10:02` → `effective_dt=10:02`、授权 `expires_at=10:01`）：
         - `_approve_ratchet`（[ledger_store.py:42-48](src/codist/ledger_store.py#L42-L48)）：新增锁内 `arch_headroom.allocation_valid(predecessors, payload, session.effective_dt, ...)` 校验，因 `10:02 >= 10:01`，`is_unexpired("10:01", at=10:02)` 为 `False`，直接拒绝且零追加；
         - `_approve_waiver`（[ledger_store.py:88-96](src/codist/ledger_store.py#L88-L96)）：删去第 88 行二次 `utc_now_ms()`，`at` 与 `check_at` 统一传 `session.effective_iso`；
         - `supervisor_authority` / `drawing_rituals` / `drawing.close_drawing` / `SupervisorLeaseGuard`：锁内重验授权与租约时一律传 `moment=session.effective_dt`，淘汰锁外预造的 `pl["at"]`（`PlannedEvent` 改为不固化最终盖章 `at`，由 `session.append` 在锁内统一盖 `session.effective_iso`）。

---

## 4. 九类消费者迁移表

### 4.1 九类指定消费者现状与迁移设计

| 序号 | 消费者类别 | 当前读取/过滤入口与裸 `at` 比较点（`file:line`） | 角色属性（直调 vs 消费投影） | 迁移后唯一可见性调用方式 |
|---|---|---|---|---|
| 1 | **supervisor**（主循环/唤醒/队列/收敛/简报/对账/预览/adhoc） | [supervisor.py:252](src/codist/supervisor.py#L252) `em <= rec_at`；[supervisor_queue.py:213,222](src/codist/supervisor_queue.py#L213) `event["at"] <= now < expires_at`；[supervisor_converge.py:91,165](src/codist/supervisor_converge.py#L91) `moment > now`、`ended_at > now`；[supervisor_brief.py:179](src/codist/supervisor_brief.py#L179) `m <= cutoff`；[supervisor_preview.py:174,373](src/codist/supervisor_preview.py#L174) `t <= at`；[supervisor_adhoc.py:26,235,309](src/codist/supervisor_adhoc.py#L26) `_events_up_to`；[supervisor_reconcile.py:387,389](src/codist/supervisor_reconcile.py#L387) `ended_dt > at_dt`；[supervisor_wake.py:114-120](src/codist/supervisor_wake.py#L114-L120) 未切前缀直传全链 | **入口直调** `visible_prefix`，子步骤消费已切前缀 | `wake`/`run`/`preview`/`adhoc`/`brief`/`queue`/`converge` 统一调 `ledger_time_view.visible_prefix(events, at)`；到期与先后改调 `is_active_window` / `is_at_or_before` |
| 2 | **doctor** | [doctor.py:318](src/codist/doctor.py#L318) `fromisoformat(row["at"]) <= moment`；[:228](src/codist/doctor.py#L228) `fromisoformat(row["at"]) > deadline` | **直调** `visible_prefix` + 异常诊断纯函数 | `:318` 改调 `visible_prefix(events, moment, role_filter=next_tool._role_allowed)`；`:228` 改调 `inspect_time_anomalies(events, now=now)` 输出历史逆序与未来事件告警 |
| 3 | **worker**（含 L1–L4 视图查询链） | [worker.py:251](src/codist/worker.py#L251) `fromisoformat(event["at"]) <= stamp`；[:214](src/codist/worker.py#L214) `at < row["at"] + 900s`；[ledger_query.py:83](src/codist/ledger_query.py#L83) `at <= now`；[ledger_view.py:19](src/codist/ledger_view.py#L19) `_unexpired` | `worker.py` 与 `ledger_query.py` **直调** `visible_prefix`，`ledger_view` 消费 `ledger_query` 已切前缀 | `worker.py:251` 与 `ledger_query.py:83` 统一调 `visible_prefix`；退避窗口与 `_unexpired` 改调 `ledger_time_view` 窗口谓词 |
| 4 | **next** | [next.py:143-155,332-336](src/codist/next.py#L332-L336) `_events()` 直读全链无时间门（与 `doctor.py:318` 手工过滤口径分裂） | **直调** `visible_prefix` | `collect_facts(root, *, events=None, now=None)` 内部统一经 `ledger_time_view.visible_prefix(raw, now)` 取可见前缀（`now=None` 取全链前缀） |
| 5 | **judge**（含门禁裁决投影） | [supervisor_judge.py:69](src/codist/supervisor_judge.py#L69) `moment > cutoff`；[:108](src/codist/supervisor_judge.py#L108) `ev_at <= moment < exp_at`；[:184](src/codist/supervisor_judge.py#L184) `moment >= next_dt`；[gate_adjudication.py:158,167,195,198,308](src/codist/gate_adjudication.py#L158) 五处 `eat <= cutoff/verify_at` | **直调** `visible_prefix` + 窗口谓词（注：`supervisor_judge.py:375` `requested_at` 实为 `int seq`，重命名为 `requested_seq` 防混淆） | `build_context` 与 `gate_adjudication` 统一调 `visible_prefix`、`is_active_window`、`is_at_or_before` |
| 6 | **handover** | [supervisor_handover.py:108](src/codist/supervisor_handover.py#L108) `cutoff is not None and m > cutoff` | **直调** `visible_prefix` | 删本地 `_parse_iso` 过滤循环，统一调 `ledger_time_view.visible_prefix(events, cutoff)` |
| 7 | **authority** | [supervisor_authority.py:83](src/codist/supervisor_authority.py#L83) `_ordered_events`（逐条 `parsed <= now`）；[:170](src/codist/supervisor_authority.py#L170) `moment >= exp`；[:384](src/codist/supervisor_authority.py#L384) `terminal_commit_time <= moment` | **直调** `visible_prefix` + `is_unexpired` / `is_at_or_before` | `_ordered_events` 直接委托 `visible_prefix(events, now)`；授权到期调 `is_unexpired` |
| 8 | **resume** | [supervisor_resume.py:276-298](src/codist/supervisor_resume.py#L276-L298) 委托 `supervisor_recovery_projection`；[deferred_resume.py:1-244](src/codist/deferred_resume.py#L1-L244) 纯顺序扫描输入序列 | `supervisor_resume` 经恢复投影消费 `visible_prefix`，`deferred_resume` **纯消费已投影前缀** | `supervisor_resume` 对外时间入口统一经 `ledger_time_view.visible_prefix` 取前缀再折叠 |
| 9 | **recovery projection** | [supervisor_recovery_projection.py:94,137,290-297,311,317-323](src/codist/supervisor_recovery_projection.py#L317-L323) `aware_events_up_to` 逐条 `parsed <= at` 打孔过滤及 `commit_time` 比较 | **直调** `visible_prefix` + `prefix_effective_map` | `aware_events_up_to` 直接委托 `visible_prefix`；删除 `_timed_events` 与 `task_exclusions` 时钟膨胀，`commit_time` 取目标终态在可见前缀中的有效时间 |

### 4.2 全仓其余 `at` / 时钟比较点与 AST 门禁可行口径（`AC-236/c3`）

对全仓 `src/codist/*.py` 的完整 AST 扫描表明，除上述九类消费者外，还有 **9 个模块**含事件 `at` / `expires_at` 与时间值的比较，**必须一并改为单行调用 `ledger_time_view`**，否则全仓 AST 单一所有者断言会报红：
1. [grant.py:63,90,157](src/codist/grant.py#L63)（`project_grants` 与 `list` 到期比较）
2. [arch_headroom.py:92,100,186](src/codist/arch_headroom.py#L92) 与 [arch_ratchet.py:173](src/codist/arch_ratchet.py#L173)（棘轮授权可见性与 `expires_at` 比较）
3. [evidence_waiver.py:178,181,223](src/codist/evidence_waiver.py#L178)（豁免核验时刻与授权有效期比较）
4. [closure.py:948](src/codist/closure.py#L948) 与 [closure_debt.py:262,407](src/codist/closure_debt.py#L262)（收口与债表核验时刻过滤）
5. [drawing.py:1118](src/codist/drawing.py#L1118) 与 [drawing_relations.py:368](src/codist/drawing_relations.py#L368)（前账本关图授权到期与注册时刻比较）
6. [ledger_core.py:325,350](src/codist/ledger_core.py#L325)（`grant_at <= allocation_at` 与 `event["at"] < expires_at`）
7. [dispatch.py:556,576](src/codist/dispatch.py#L556)（`started.at < requested.at`）
8. [review_inputs.py:48,77](src/codist/review_inputs.py#L48)（文档评审生效时点 `object_at >= effective_at` 与 `at > cutoff`）
9. [activation.py:83](src/codist/activation.py#L83)（生效前未来容差比较，迁入 `ledger_time_view.check_legacy_future_tolerance`）

**AST 检查可行口径与不可避免边界**：
- **受检范围**：`src/codist/*.py` 全部生产模块，唯一豁免模块为 `src/codist/ledger_time_view.py`（可同步接入 `arch_check` 或由 `tests/test_ledger_time_view.py::test_single_time_comparison_owner` 强制锁死）。
- **精确 AST 判定规则**：在非豁免模块内，禁止任何 `ast.Compare`（含 `Lt / LtE / Gt / GtE`）的操作数（含同函数局部变量赋值链追踪）来源于：
  1. 映射键 `"at"`、`"expires_at"`、`"effective_at"`、`"confirmed_at"`、`"registered_at"` 的取值（如 `ev["at"]`、`ev.get("at")`）；
  2. `datetime.fromisoformat(...)`、`parse_event_at(...)`、`clock.utc_now()` 或任何 ISO 时间解析函数的返回值。
- **合法非事件边界（不误杀、不开口子）**：
  - **进程内单调秒表**：`time.monotonic()`（`float` 秒数超时锁等待，如 [supervisor_loop.py:386](src/codist/supervisor_loop.py#L386)、[supervisor_lease.py:309](src/codist/supervisor_lease.py#L309)、[worker_budget.py:17](src/codist/worker_budget.py#L17)）测量的是本地相对耗时，与账本事件 `at` 无关。
  - **纯日历到期日 `date`**：[debt_due.py:140,165](src/codist/debt_due.py#L140) 比较债表 `YYYY-MM-DD` 与 `today: date`（不含账本事件 `at`）。
  - **通道退避与教学时间窗**（[review_channel.py:401,751,759](src/codist/review_channel.py#L401)、[review.py:1914](src/codist/review.py#L1914)、[teaching.py:148](src/codist/teaching.py#L148)）：建议同样顺手改为调 `ledger_time_view.is_at_or_before`，使全仓除 `ledger_time_view.py` 外实现**零 `datetime` 大小比较**，AST 规则零白名单债务。
  - **测试文件 `tests/**`**：允许测试构造假时钟与断言结果，不属于生产可见性实现。

---

## 5. 历史/恢复不变性验证设计

### 5.1 冷启动、常驻、裁决三条路径共用唯一可见前缀
1. **冷启动恢复路径**：`supervisor_loop` 启动对账（[supervisor_loop.py:345-353](src/codist/supervisor_loop.py#L345-L353)）、冷接手（[supervisor_handover.py:105-115](src/codist/supervisor_handover.py#L105-L115)）与恢复投影（[supervisor_resume.py:276-298](src/codist/supervisor_resume.py#L276-L298)）在入口处统一执行 `visible = ledger_time_view.visible_prefix(raw_events, t)`，后续所有状态折叠只读 `visible`。
2. **常驻 tick 路径**：`supervisor.py` / `supervisor_wake.py` 每轮 tick 采样单个 `tick_at`，调同一个 `visible = ledger_time_view.visible_prefix(raw_events, tick_at)`，同轮 `queue`、`judge`、`converge`、`resume` 共享同一 `visible` 快照。
3. **裁决重放路径**：`supervisor.record_adjudication`（[supervisor.py:238-259](src/codist/supervisor.py#L238-L259)）持锁取得 `effective_at` 后，同样调 `visible = ledger_time_view.visible_prefix(raw_events, effective_at)` 送入 `AuthorityPolicy`、`ConvergenceAuthorityGate` 与 `supervisor_resume`。
4. **AC-236/c4 定点序列核验**：对按 `seq` 排列且 `at = [10:00, 10:02, 09:59]` 的历史：
   - 前缀最大有效时间为 `eff(1)=10:00`、`eff(2)=10:02`、`eff(3)=max(10:02, 09:59)=10:02`；
   - 在 `t=10:01`，`eff(1) <= 10:01 < eff(2)`，三条路径均恰返回 `[seq 1]`；
   - 在 `t=10:02`，`eff(1), eff(2), eff(3) <= 10:02`（有效时间等于 `t` 可见），三条路径均恰返回 `[seq 1, 2, 3]`。

### 5.2 全账本四项关键折叠改动前后逐字节对比设计
当回放时刻 `t >= max_effective_at(events)` 时，无论历史含多少条逆序事件（如当前账本的 56 条），`visible_prefix(events, t)` 返回的事件列表与原始 `events`（`seq 1..N`）**逐元素、逐字段 100% 恒等**（历史事件 `at` 原文不改）。逐字节对比方法：
1. **活动图（Active Drawing）**：固定 `t_head = max_effective_at(events)[0]`，断言 `canonical_bytes(ledger_view.build_tier(root, 1, now=t_head))` 中的 `active_drawing` 及 `canonical_bytes(asdict(supervisor_queue.drawing_facts(visible).active))` 改动前后逐字节一致（当前 1892 条基线实测：`DRW-0063` rev1，L1 整包 SHA-256 `034fbed1c09fd102728888ad860f8be022310b97c9a5b420287ee376d9705a41`）。
2. **当前任务（Current Task）**：断言 L1 字节中的 `current_task` 与 `canonical_bytes(next.collect_facts(root, events=visible)["current_task"])` 改动前后逐字节一致（基线实测：`{"attempt": 2, "goal": "恢复投影通用上下文绑定", "id": "T01", "state": "current"}`）。
3. **已受理集合（Accepted Tasks）**：断言 `canonical_bytes(sorted(next._accepted_tasks(verified_visible)))` 与 `canonical_bytes(supervisor_brief.extract_context(visible, at=t_head).accepted_tasks)` 改动前后逐字节一致。
4. **收口摘要（Closure Summary）**：断言 `canonical_bytes(closure._drawing_summary(visible))`（基线实测 6718 字节，SHA-256 `c30b01ec842e6ecc9c74757f8c0382fa0b5a8b3af428de4d366b6f15d97ccbe2`）及隔离测试沙箱（守 REQ-196 测试隔离门，不直扫仓根正本 `ledger/`，使用含多图、56 类同构逆序时间戳、豁免与关图事件的冻结 JSONL 夹具）上 `closure.check(..., as_json=True)` / `CloseDebtProjection.render(...)` 的输出字节改动前后逐字节相等。

### 5.3 DRW-0063 F-01 是否被新时间视图自动根治？—— 数学证明与必要结构清理
- **问题本质**：
  1. 旧 `aware_events_up_to`（[supervisor_recovery_projection.py:317-323](src/codist/supervisor_recovery_projection.py#L317-L323)）按单条 `parsed_at <= at` 过滤，在逆序历史中会“跳号打孔”，导致裸短 `task.activated(T01)` 丢失前置 `drawing.activated(DRW-B)` 而错绑到 `DRW-A`（DRW-0062 的三条 P1 根源）。
  2. DRW-0063 为修补打孔错绑，在 `_causal_scope_seqs`（[:155-160, 254](src/codist/supervisor_recovery_projection.py#L155-L160)）把异图裸任务的负向排他证据 `task_exclusions` 混入 `terminal_causal_seqs`，并在 `commit_time`（[:300-315](src/codist/supervisor_recovery_projection.py#L300-L315)）取其原始 `at` 最大值。当存在 `at = t + 30s` 的未来异图裸任务时，当前时刻 `t` 的合法裁决因 `terminal_commit_time = t + 30s > t` 被 [supervisor_authority.py:384](src/codist/supervisor_authority.py#L384) 拒绝（即 **F-01 P1**）。
- **结论：新时间视图消除了打孔根因，但必须同步删除 `supervisor_recovery_projection.py` 的残留 `task_exclusions` 时钟推高逻辑**：
  1. **为什么不再需要 `task_exclusions` 推高时钟**：`visible_prefix(events, t)` 恒返回连续前缀 `[1..k]`，任何可见事件 `j <= k` 的全部历史前置 `[1..j-1]` 100% 完整保留，裸短 `task.activated` 在 `visible_prefix` 上的 `DrawingContext` 归属与全链前缀 `[1..j]` **数学恒等**；同时目标终态 `ended_seq <= k` 的前置逆序事件已被 `eff(ended_seq) = max_{1<=i<=ended_seq} at(i) <= t` 自然覆盖，而 `seq > k` 的未来异图事件被直接截断在前缀之外。
  2. **为什么仍需清理结构代码**：若保留 [supervisor_recovery_projection.py:155-160, 254, 300-315](src/codist/supervisor_recovery_projection.py#L155-L160) 在全量 `events` 上扫 `task_exclusions` 算 `commit_time` 的旧实现，`supervisor.py:252` 与 `supervisor_authority.py:384` 传入 `events` 时依然会把 `commit_time` 推到 `t+30`！
  3. **精确修复动作**：在 `supervisor_recovery_projection.py` 中，先切 `visible = ledger_time_view.visible_prefix(events, observed_at)`，只在 `visible` 上做正本任务因果折叠，`commit_time` 直接取 `eff_map[max_target_seq_in_visible]`（必 `<= observed_at`），删除 `_timed_events` 与 `task_exclusions` 时间膨胀（预计净删 ~70 行）。

---

## 6. REQ-211 实现面与 API 建议

### 6.1 现行事件/字段表达与 REQ-179 计数/熔断实现定位

| 语义概念 | 现行账本事件 / 机器块字段 | 权威源码位置 | 关键现状与缺口发现 |
|---|---|---|---|
| **正式评审失败** | 账本 `review.received`（`verdict=="fail"` 或未清 `p0/p1 > 0`）；宿主磁盘 `reviews/D-<did>*.json` | [ledger_shapes.py:187-196](src/codist/ledger_shapes.py#L187-L196)、[supervisor_converge.py:111-114](src/codist/supervisor_converge.py#L111-L114)、[supervisor_bundle.py:304,338,373](src/codist/supervisor_bundle.py#L304) | **重大缺口**：实盘 `seq 1743..1889` 中宿主代码 `@2` 评审失败只写了 `reviews/D-*.json` + `dispatch.ended(terminal_state="propose_pending")`，**未写 `review.received` 事件**（最后一条 `review.requested` 在 `seq 1285`），且 `:117` 把 `propose_pending` 判为 `(False, False)` 不计未收敛！必须在宿主评审完成收口接缝补记既有 `review.received` 事件（并在纯域支持传入已验签评审摘要幂等去重）。 |
| **修复轮（Repair）** | `task.repairing`、`task.unblocked(to="repairing")`、`drawing.validated(reason="repair")`、`proposal.decided(decision="repair")` | [ledger_shapes.py:102,148-166,264](src/codist/ledger_shapes.py#L148-L166)、[supervisor_converge.py:225-239](src/codist/supervisor_converge.py#L225-L239) | 需按修复轮锚点幂等去重：同一次 `amend --apply` 连写 `drawing.validated(reason="repair")` + `task.activated` + `task.repairing`（如 `seq 1781..1785`）只计 **1 轮修复**，避免双计。 |
| **`superseded_by` 连接** | `task.skipped`（`kind=="superseded"`, `superseded_by="Txx" \| "DRW-xxxx/Txx"`） | [ledger_shapes.py:167-171](src/codist/ledger_shapes.py#L167-L171)、[ledger_core.py:964-971](src/codist/ledger_core.py#L964-L971)、[plan_model.py:144-169](src/codist/plan_model.py#L144-L169) | 现成可用（实盘 `seq 1838,1854,1867,1880` 全部使用该字段）。 |
| **`repair` 承接连接** | ① 同任务 `task.repairing`；② 同图 `drawing.validated(reason="repair")` 下激活新 `repair` 任务承接原未结活动任务（如 `seq 1781..1784` `T02→T05`）；③ 抢占修复图 `preempted_by` / `drawing.closed.scope` | [supervisor_converge.py:225-234](src/codist/supervisor_converge.py#L225-L234) | 现成可提取：当 `DRW` 有未 `accepted`/未 `superseded` 的活动任务 `T_old` 时，同图 `reason=="repair"` 激活的新任务 `T_new` 或抢占修复图自动与 `T_old` 建 `repair` 谱系边。 |
| **新图显式承接** | 现仓仅有模块级 `handover[]`（受 REQ-73 收口前不生效限制）与 `depends_on`（要求上游 `accepted`） | [ownership.py:48-102](src/codist/ownership.py#L48-L102)、[flow_model.py:270-280](src/codist/flow_model.py#L270-L280) | **需补轻量显式承接字段**：推荐在 [ledger_shapes.py:135-139](src/codist/ledger_shapes.py#L135-L139) `task.activated` optional 增 `succeeds=str`（形如 `"DRW-xxxx/Txx"`，零破坏旧事件），同时兼容 `operator.override.scope.succeeds` 与纯域 `explicit_edges`（来自于新图可选声明或激活参数），不触发 `depends_on` 的 `accepted` 死锁。 |
| **`accepted` 清零** | `task.accepted`（`object.id` 或 `payload.{drawing_id,task_id}`） | [ledger_shapes.py:144-147](src/codist/ledger_shapes.py#L144-L147)、[supervisor_converge.py:180,233](src/codist/supervisor_converge.py#L180) | 生效点后改为：**仅当 `task_key` 属于谱系 `L` 时清零 `L` 的失败与修复计数**；删除 [supervisor_converge.py:225,231,234,238-239,242](src/codist/supervisor_converge.py#L225-L242) 在生效点后对改图、repair、换组的归零。 |
| **`@1/@2` 码表与熔断** | `BLOCK_CODE_TABLE@1`（8 码）、`BLOCK_CODE_TABLE@2`（9 码，含 `BLOCK_NO_ROUTE`） | [flow_model.py:32-66,287-303](src/codist/flow_model.py#L32-L66)、[ledger_shapes.py:405,485-496](src/codist/ledger_shapes.py#L405)、[supervisor_converge.py:81-83,203-212,367-370](src/codist/supervisor_converge.py#L81-L83) | 注意 [supervisor_converge.py:81-83](src/codist/supervisor_converge.py#L81-L83) `_blocked_task_event` 目前硬编码只认 `@1` 的 `TASK_BLOCKED_CODES` 且未写 `block_code_table` 键，必须扩展支持 `block_code_table="BLOCK_CODE_TABLE@3"`！ |

### 6.2 `supervisor_lineage` 最小纯域 API 与关键落点

模块落点：`src/codist/supervisor_lineage.py`（`component="supervisor"`, `layer="domain"`, 预算 `≤360` 行，零 IO / 零墙钟 / 零 `Path`）。

```python
"""任务谱系不收敛累计、@3 熔断、单条收件箱项与结构复盘题面（REQ-211 / AC-237，domain 层纯模块）。"""
from __future__ import annotations
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

MAX_FORMAL_REVIEW_FAILURES = 6
MAX_REPAIR_ROUNDS = 3
BLOCK_LINEAGE_NONCONVERGENT = "BLOCK_LINEAGE_NONCONVERGENT"
BLOCK_CODE_TABLE_V3 = "BLOCK_CODE_TABLE@3"

@dataclass(frozen=True, slots=True)
class FormalReviewSummary:
    review_key: str          # 幂等键：review_id 或 f"{dispatch_id}:r{round_num}:{report_sha256}"
    dispatch_id: str
    task_key: str            # "DRW-xxxx/Txx"
    failed: bool             # verdict == "fail" or unresolved P0/P1 > 0
    has_p0: bool = False
    unresolved_p1_ids: tuple[str, ...] = ()
    report_sha256: str | None = None

@dataclass(frozen=True, slots=True)
class P1UnreachableEvidence:
    fid: str
    report_sha256: str
    verified_unreachable: bool
    proof_ref: str

@dataclass(frozen=True, slots=True)
class LineageInboxItem:
    item_id: str             # f"lineage:{lineage_id}:epoch-{epoch}" — 保证同一熔断周期只产唯一一条！
    kind: Literal["lineage_nonconvergent"]
    lineage_id: str
    target_task: str
    members: tuple[str, ...]
    formal_review_failures: int
    repair_rounds: int
    retrospective_index: int # 第几次进入结构复盘（1, 2, ...）
    background: str
    options: tuple[dict[str, Any], ...]  # 固定恰为 A, B, C 三项及推荐标记
    consequence_if_ignored: str
    confirm_commands: Mapping[str, str]  # A/B/C 可复制 CLI 命令模板

@dataclass(frozen=True, slots=True)
class LineageState:
    lineage_id: str
    members: tuple[str, ...]
    epoch: int
    formal_review_failures: int
    repair_rounds: int
    tripped: bool
    trip_trigger: Literal["formal_review_failures", "repair_rounds"] | None
    active_block_seq: int | None
    retrospective_count: int # 跨解除保留：记录本谱系已触发过多少轮熔断复盘
    inbox_item: LineageInboxItem | None

def fold_lineages(
    visible_events: Sequence[Mapping[str, Any]],
    *,
    effective_from_seq: int | None,
    explicit_edges: Sequence[tuple[str, str]] = (),
    extra_reviews: Sequence[FormalReviewSummary] = (),
) -> Mapping[str, LineageState]: ...

def plan_lineage_block(
    lineages: Mapping[str, LineageState],
    *,
    task_key: str,
) -> tuple[dict[str, Any] | None, LineageInboxItem | None]:
    """当 (failures >= 6 or repairs >= 3) 先到且当前 epoch 尚未落活跃 BLOCK_LINEAGE_NONCONVERGENT 时，
    返回 task.blocked(code='BLOCK_LINEAGE_NONCONVERGENT', block_code_table='BLOCK_CODE_TABLE@3') payload 与唯一收件箱项；
    若已写过该阻塞事件，仅返回同一幂等 inbox_item、不再重复追加事件或第二条收件箱。"""

def verify_option_c_acceptance(
    state: LineageState,
    *,
    latest_review: FormalReviewSummary,
    p1_proofs: Sequence[P1UnreachableEvidence],
    visible_events: Sequence[Mapping[str, Any]],
    debt_recorded: bool,
) -> tuple[bool, str | None, str]:
    """校验选项 C 双条件：(1) 无未清 P0，且 latest_review.unresolved_p1_ids 每一条都有匹配 report_sha256 的 verified_unreachable=True 证明；
    (2) visible_events 含针对当前图/任务的合法 operator.override（operator@...）且带债登记（debt_recorded=True）。缺一即拒。"""

def render_retrospective_prompt(
    state: LineageState, *, frozen_write_set: Sequence[str] = (),
) -> dict[str, Any]:
    """生成选项 A 结构复盘题面；当 state.retrospective_count >= 2（第二次起）时，
    强制要求回答 recurring_layer（致复发架构层）与 recurring_design_mechanism（致复发设计机制），
    并显式声明允许提出 frozen_write_set 之外的跨模块/升 ARCH 方案。"""
```

**四个关键设计细节落地说明**：
1. **谱系连接与无关谱系隔离（`AC-237/c1, c4`）**：用确定性并查集（Union-Find，按首次出现最小 `(seq, task_key)` 定 `lineage_id`）维护任务节点等价类。仅当存在 `task.skipped(kind="superseded", superseded_by=...)`、同图未结任务上的 `repair` 承接、或显式承接边 `(src, dst)` 时合并；无关图/无关任务哪怕同名 `T01`（如 `DRW-0090/T01` vs `DRW-0063/T01`）因全限定键不同保持独立分量，一方 `task.accepted` 只使自身分量 `epoch += 1`、计数归零，绝不影响另一分量。
2. **`BLOCK_CODE_TABLE@3` 精确落点（`AC-237/c3`）**：
   - [flow_model.py:38-66, 287-303](src/codist/flow_model.py#L38-L66)：新增 `BLOCK_CODE_TABLE_V3 = "BLOCK_CODE_TABLE@3"` 与 `BLOCK_LINEAGE_NONCONVERGENT = "BLOCK_LINEAGE_NONCONVERGENT"`；`@1` 保持 8 码、`@2` 保持 9 码、`@3` 为 `@2 | {BLOCK_LINEAGE_NONCONVERGENT}`（10 码，作用域 `_TASK`）；`ladder(V3)` 补 1 条档 4 样本。
   - [ledger_shapes.py:405](src/codist/ledger_shapes.py#L405)：`BLOCK_CODE_TABLES` 扩为 `{V1, V2, V3}`。`@1/@2` 传入 `BLOCK_LINEAGE_NONCONVERGENT` 时 `flow_model.task_blocked_codes(version)` 不含该码，自动以 `E_FIELD_OUT_OF_RANGE` 拒绝；旧事件缺省按 `@1` 或原 `@2` 无缝回放。
3. **单条收件箱项的桥接落点（在 `inbox.py` 尚未落盘前如何闭环 `AC-237/c3`）**：
   - [ARCH-0001.md:2897-2900](arch/ARCH-0001.md#L2897-L2900) 的 `src/codist/inbox.py`（`REQ-199`）排在地基之后。因此在 M10C 地基图中：
     - **纯域权威生成与消解**：`supervisor_lineage` 从可见账本事件纯函数派生 `open_inbox_items: tuple[LineageInboxItem, ...]`（幂等键 `lineage:{lineage_id}:epoch-{epoch}`，当同谱系落 `task.accepted` 或合法 `task.unblocked` 进入选定 A/B/C 处置后自动从 `open_inbox_items` 消失，无需额外可变侧表）；
     - **运行态投递**：[supervisor_converge.py](src/codist/supervisor_converge.py#L360-L401) `GateDecision` / `wake_packet` 与 [supervisor_brief.py](src/codist/supervisor_brief.py#L204-L220) 停机简报直接嵌入该 `inbox_item`；后续 `REQ-199` 交付 `codist inbox` CLI 时直接调用 `supervisor_lineage.fold_lineages` 读取该类待决项，实现 **R3/R4 零重复逻辑**。
4. **第二次起结构复盘题面落点（`AC-237/c3`）**：
   - 生成函数位于 `supervisor_lineage.render_retrospective_prompt`；消费接线在 `supervisor_converge.py`（A 选项规划/唤醒包 `retrospective_prompt` 字段）及 [worker_prompt.py](src/codist/worker_prompt.py#L19-L25) / `supervisor adhoc run --readonly` 调查题面组装处：当 `retrospective_count >= 2` 时，拒绝渲染“仅限冻结写集最小补丁”约束，强制输出必答槽位 `致复发层（domain/service/io/cli）`、`致复发设计机制` 与 `跨冻结写集候选方案`。

---

## 7. 任务拆分/写集/行数预算

### 7.1 棘轮与 400 行上限实测预警表（关键受影响文件）

| 文件路径 | 当前行数 | rev67/现行上限 | 剩余余量 | 处置策略（严禁放宽门禁或改历史事件） |
|---|---:|---:|---:|---|
| `src/codist/ledger_time_view.py`（新建） | 0 | 400 | **+400** | 承载全部单调时间计算、可见前缀、区间谓词与时间异常扫描 |
| `src/codist/supervisor_lineage.py`（新建） | 0 | 400 | **+400** | 承载全部谱系并查集、6/3 阈值判定、收件箱项、C 校验与复盘题面 |
| [src/codist/ledger_store.py](src/codist/ledger_store.py) | 422 | 423 | **1** | 把时间计算迁入 `ledger_time_view` 并精简多行注释块可守住 ≤423；**推荐同时申请 M10C headroom (+20) 防压行风险** |
| [src/codist/ledger_shapes.py](src/codist/ledger_shapes.py) | 604 | 605 | **1** | `:138` `task.activated` 同行加 `succeeds=str`、`:405` 同行加 `BLOCK_CODE_TABLE_V3`，**净增 0 行** |
| [src/codist/flow_model.py](src/codist/flow_model.py) | 413 | 413 | **0** | 增 `V3` 与 `BLOCK_LINEAGE_NONCONVERGENT` 约 +5 行；折叠 `:32-54` 多行常量表可净增 ≤0，或申请 M10C headroom |
| [src/codist/supervisor_recovery_projection.py](src/codist/supervisor_recovery_projection.py) | 332 | 400 | **68** | 委托 `visible_prefix` 并删 `_timed_events` / `task_exclusions` 膨胀后**预计净减 60~80 行** |
| [src/codist/supervisor_converge.py](src/codist/supervisor_converge.py) | 412 | 412 | **0** | 删 `_parse_iso_aware` / `_partition_events`（15 行）与旧归零分支，改为调用 `ledger_time_view` + `supervisor_lineage`（净增 ≤0） |
| [src/codist/supervisor_authority.py](src/codist/supervisor_authority.py) | 400 | 400 | **0** | 删本地 `_parse_iso_aware` + `_ordered_events` 循环，委托 `ledger_time_view`（**净减 3~5 行**） |
| [src/codist/supervisor.py](src/codist/supervisor.py) / [supervisor_wake.py](src/codist/supervisor_wake.py) | 400 / 400 | 400 / 400 | **0 / 0** | 通过 `Ledger` 锁内自动盖章与 `ConvergenceAuthorityGate` 原接缝透传谱系阻塞，保持 ≤400 行 |
| `doctor.py` (1380/1380)、`worker.py` (464/464)、`next.py` (637/637)、`ledger_view.py` (400/400)、`supervisor_judge.py` (706/706)、`supervisor_brief.py` (414/414)、`supervisor_preview.py` (400/400)、`supervisor_adhoc.py` (400/400)、`supervisor_reconcile.py` (400/400)、`closure_debt.py` (428/428)、`dispatch.py` (791/791)、`review.py` (2089/2090) | 封顶 | 封顶 | **0~1** | 全部为**删除本地 `fromisoformat` 过滤辅助、单行平替为 `ledger_time_view.*`**，逐文件净增 ≤0 行 |

### 7.2 推荐拆分（优先 2 个任务，正交闭环）

> 新图建议编号：`DRW-0064`（注册激活时将 `DRW-0063/T01` 正式标记 `task.skipped(kind="superseded", superseded_by="DRW-0064/T01")`）。

#### `T01`：锁内单调有效时间、唯一可见账本与九类消费者迁移（`REQ-210` / `AC-236`）
- **依赖**：`depends_on: []`（首任务，正式承接并 superseded 挂起的 `DRW-0063/T01`）
- **允许写路径（`touches`）**：
  - 新建：`src/codist/ledger_time_view.py`、`tests/test_ledger_time_view.py`
  - 账本与写侧门禁：`src/codist/ledger_store.py`、`src/codist/_ledger_recover.py`、`src/codist/ledger_core.py`、`src/codist/ledger_codes.py`、`src/codist/registration_transaction.py`、`src/codist/drawing_rituals.py`、`src/codist/activation.py`、`src/codist/grant.py`、`src/codist/arch_headroom.py`、`src/codist/arch_ratchet.py`、`src/codist/evidence_waiver.py`、`src/codist/closure.py`、`src/codist/closure_debt.py`、`src/codist/drawing.py`、`src/codist/drawing_relations.py`、`src/codist/dispatch.py`、`src/codist/submit.py`、`src/codist/prd.py`、`src/codist/review.py`、`src/codist/review_inputs.py`、`src/codist/worker_runtime.py`、`arch/clock-allowlist.json`（若一并退役 `grant.py:136` 例外）
  - 九类消费者读侧：`src/codist/ledger_query.py`、`src/codist/ledger_view.py`、`src/codist/supervisor_recovery_projection.py`、`src/codist/supervisor_resume.py`、`src/codist/supervisor_authority.py`、`src/codist/supervisor_handover.py`、`src/codist/supervisor_judge.py`、`src/codist/gate_adjudication.py`、`src/codist/supervisor_converge.py`、`src/codist/supervisor_queue.py`、`src/codist/supervisor_brief.py`、`src/codist/supervisor_preview.py`、`src/codist/supervisor_adhoc.py`、`src/codist/supervisor_reconcile.py`、`src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、`src/codist/doctor.py`、`src/codist/worker.py`、`src/codist/next.py`
  - 回归边界测试更新（顺手清 DRW-0063 遗留 F-02）：`tests/test_supervisor_recovery_boundaries.py`
- **冻结路径**：`ledger/**`、`prd/**`、`arch/ARCH-0001.md`、`arch/ratchet-baselines/**`、`drawings/**`、`docs/plan.milestones.json`、`src/codist/clock.py`、`src/codist/arch_clock.py`、`src/codist/arch_cas.py`
- **验收 case 映射**：`AC-236/c1`（`test_writer_stamps_monotonic_time`）、`AC-236/c2`（`test_historical_inversions_use_prefix_max`）、`AC-236/c3`（`test_single_time_comparison_owner`）、`AC-236/c4`（`test_all_recovery_paths_share_visible_prefix`）。

#### `T02`：任务谱系不收敛累计、`BLOCK_CODE_TABLE@3`、收件箱项与结构复盘（`REQ-211` / `AC-237`）
- **依赖**：`depends_on: ["T01"]`（复用 `T01` 已落地的 `ledger_time_view.visible_prefix` 与 `foundation_activated_seq`）
- **允许写路径（`touches`）**：
  - 新建：`src/codist/supervisor_lineage.py`、`tests/test_supervisor_lineage.py`
  - 码表与形状：`src/codist/flow_model.py`、`src/codist/ledger_shapes.py`、`src/codist/drawing_codes.py`（若需同步补 `BLOCK_LINEAGE_NONCONVERGENT` 文档说明）
  - 谱系与评审/简报/提示词接线：`src/codist/supervisor_converge.py`、`src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、`src/codist/supervisor_brief.py`、`src/codist/worker_prompt.py`、`src/codist/review_channel.py`（或 `supervisor_bundle.py`，补宿主正式 `@2` 完成时的评审事实入账/桥接）
- **冻结路径**：`src/codist/ledger_time_view.py`、`src/codist/ledger_store.py`、`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`src/codist/clock.py`
- **验收 case 映射**：`AC-237/c1`（`test_repair_and_new_drawing_accumulate`）、`AC-237/c2`（`test_interventions_do_not_reset`）、`AC-237/c3`（`test_limit_blocks_and_creates_inbox_item`）、`AC-237/c4`（`test_accepted_resets_lineage`）。

*(注：若采用备选 3 任务拆分，则把上述 `T01` 沿写侧/读侧拆为 `T01` [写者+核心，`AC-236/c1,c2`] 与 `T02` [九类消费者+AST 门+恢复不变性，`AC-236/c3,c4`]，原 `T02` 顺延为 `T03` [`AC-237/c1..c4`]；详见 §8 对比。)*

---

## 8. 方案 A/B 与推荐

| 维度 | **方案 A（推荐）：2 任务正交拆分 + 既有事件扩展承载显式承接 + 净减行数辅以最小 M10C 棘轮授权** | **方案 B（备选）：3 任务渐进拆分 + 图纸 schema 新增任务级承接键 + 宽幅棘轮授权** |
|---|---|---|
| **任务结构** | **2 个任务**：`T01`（REQ-210 全闭环）→ `T02`（REQ-211 全闭环） | **3 个任务**：`T01`（REQ-210 写侧）→ `T02`（REQ-210 九消费者与 AST 门）→ `T03`（REQ-211 全闭环） |
| **红绿配对（REQ-195 A3）** | **零摩擦**：每个任务独占 1 条 REQ、1 条 AC 和 1 个测试模块（`test_ledger_time_view.py` / `test_supervisor_lineage.py`） | **有跨任务配对摩擦**：`AC-236` 的 4 个 case 同属 `tests/test_ledger_time_view.py`，跨 `T01/T02` 拆分需精细切分红绿收据 |
| **显式承接载体** | `ledger_shapes.py` 为既有 `task.activated` 增可选键 `succeeds: str` + 兼容 `operator.override.scope.succeeds`（不碰 1011/1011 零余量的 `drawing_schema.py`） | 在 `drawing_schema.py`（1011/1011）与 `drawing_checks.py`（2358/2358）新增 `codist/drawing@7` 任务可选键 `succeeds` |
| **代价与评审轮次** | 仅 2 轮派工 + 2 次宿主累计 `@2` 评审；但 `T01` 单轮写集较宽（约 35 个文件，其中 25 个为 1~5 行机械替换） | 3 轮派工 + 3 次宿主累计 `@2` 评审；每轮写集缩至 12~20 个文件，单轮 worker 负担较轻 |
| **风险面** | `T01` 文件数较多，需在派工指导中列出逐文件替换清单防漏改某个 `fromisoformat` | 多一轮正式评审通道消耗，且触碰 `drawing_schema.py`/`drawing_checks.py` 两个千行零余量模块，易引出图纸自证连锁 finding |
| **所需授权层级** | 若净减压缩守住 `ledger_store.py` (423) 与 `flow_model.py` (413)，**督导可直接代签图纸**（需操作员确认 `superseded` `DRW-0063/T01` 或沿用 11:59 A 方案授权）；若预留 +20 行安全棘轮余量，需**操作员补签 1 条 `M10C` `ratchet_headroom@1` 授权** | 必触 `drawing_schema.py` 等零余量文件，**必须操作员签发 `M10C` `ratchet_headroom@1` 授权** |

**明确推荐：方案 A**。理由：完全契合“优先 2 个任务”的约束、`AC-236` / `AC-237` 测试文件与 A3 红绿配对 1:1 对齐、不触碰千行零余量的图纸校验器，且把 M10C 地基收敛控制在最少正式评审轮次内。

---

## 9. 风险、待决与验收映射

### 9.1 关键风险与防护对策
1. **R-01（高危）：生效点后生产调用方遗留 `at=...` 自锁拒绝**
   - **成因**：现仓有 16 个模块习惯锁外算 `at = utc_now_ms()` 再调 `store.append(..., at=at)`；一旦生效点后 `Ledger.append` 拒绝非空 `at`，任何漏改的生产写路径都会在真实运行中抛错。
   - **对策**：按 §3.1 表格逐一清零内部生产调用方传给 `Ledger.append` 的外生 `at=`（统一改走 `Ledger` 锁内自动盖章或 `_WriteSession` 内部令牌），仅对外部调用者传 `at != None` 抛拒绝，并在单测覆盖注册、激活、授权、派工、裁决、收口六条主写链。
2. **R-02（高危）：正式代码评审失败未入账导致谱系 6 次阈值悬空**
   - **成因**：实盘 `seq 1743..1889` 证明现行 `supervisor_bundle` / `review_channel` 跑完正式 `@2` 失败后未向账本写 `review.received`。
   - **对策**：在 `T02` 中双保险落地——① 宿主正式代码评审收口时由督导/评审通道按既有 `review.received` 形状落账（或挂入终态对账记录）；② `supervisor_lineage.fold_lineages` 同时支持消费 `extra_reviews` 并以 `(dispatch_id, review_id/report_sha256)` 强幂等去重，排除通道瞬断无答卷的假失败。
3. **R-03（中危）：`M10C` 棘轮常设授权缺失**
   - **成因**：账本 `seq 1618` 的 `ratchet_headroom@1` 绑定 `milestone="M10B"`，而新地基图归属 `"M10C"`；`ledger_store.py` 仅余 1 行、`flow_model.py` 余 0 行。
   - **对策**：开工前请操作员决定是否签发一条 `M10C` 的 `ratchet_headroom@1` 授权（见 §9.2 待决项 D-01），避免 worker 为凑行数把多语句塞进单行触发可读性 P2。
4. **R-04（中危）：`arch_clock` 静态扫描误报注入时钟**
   - **成因**：[arch_clock.py:18](src/codist/arch_clock.py#L18) 拦截一切名为 `.now()` / `.today()` / `.time()` 的方法调用。
   - **对策**：注入时钟统一命名为 `clock_fn` / `read_clock()`，绝不使用 `.now()` 属性名。
5. **R-05（中危）：M10C 收口时 `planned` 模块转正**
   - **成因**：`ledger_time_view` 与 `supervisor_lineage` 在 ARCH rev74 中为 `planned`；施工期落盘 `arch check` 仅报 `W_ARCH_PLANNED_MATERIALIZED`（exit 0），但后续若要 `arch register` 新版或收口 `M10C` 时必须转正为 `existing`。
   - **对策**：施工期不改 `ARCH-0001.md`；待 `DRW-0064` `accepted` 后，在后续 ARCH 跟版中按 rev73→rev74 同一惯例将二者由 `planned` 转为 `existing`。

### 9.2 待决事项（督导代决 vs 操作员授权）
- **D-01（建议请操作员授权，可选但强烈推荐）**：是否为 `M10C` 录入一条 `ratchet_headroom@1` 授权（`python -m codist.grant record --actor-id supervisor --capability-ref "operator@..." --object-kind arch --object-id ARCH-0001 --revision 74 --expires-at "2026-12-31T23:59:59-05:00" --scope '{"kind":"ratchet_headroom@1","milestone":"M10C"}' --reason "M10C foundation headroom"`），供 `ledger_store.py` / `flow_model.py` 在必要时合法申请 10~20 行余量？若不签发，则必须在图纸 `must_not` 中写明两文件严格净增 ≤1 / ≤0 行。
- **D-02（督导可凭 2026-12-05T11:59-05:00 A 方案授权代决）**：新地基图定名为 `DRW-0064`（`milestone: "M10C"`），注册激活时用 `operator@2026-12-05T11:59-05:00:m10-drw0063-final-p1#M10C-foundation` 将 `DRW-0063/T01` 记 `task.skipped(kind="superseded", superseded_by="DRW-0064/T01")`，同时把该条作为新谱系的第 1 条真实承接边。
- **D-03（督导设计裁定）**：采用方案 A 的 **2 任务拆分**，显式承接采用 `task.activated` 可选键 `succeeds` + `operator.override.scope.succeeds`（不改 `codist/drawing@7` 顶层必选结构）。

### 9.3 验收条款全覆盖映射表

| 需求 / 验收条款 | 核心断言点 | 承载模块 | 目标任务 | 验证命令（PRD 权威绑定） |
|---|---|---|---|---|
| `REQ-210` / `AC-236/c1` | 生效后注入可计数时钟、拒任意显式 `at` 零追加、锁内恰读 1 次钟、`effective_at=max(读数,上条at)` 同判时间门（10:00/10:02 拒 10:01 到期授权）与盖章、CAS 不削弱 | `ledger_time_view.py`, `ledger_store.py` | `T01` | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` |
| `REQ-210` / `AC-236/c2` | 历史逆序（含 56 条实态同构夹具）按 `seq` 前缀最大有效时间折叠，事件原文零改写 | `ledger_time_view.py` | `T01` | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` |
| `REQ-210` / `AC-236/c3` | 全仓 AST 仅 `ledger_time_view` 比较事件 `at` 与时钟；九类消费者逐一断言经唯一模块读取；`doctor` 保留历史/外部未来告警 | `ledger_time_view.py` + 九类消费者 | `T01` | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` |
| `REQ-210` / `AC-236/c4` | 冷启动/常驻/裁决同可见前缀；`[10:00,10:02,09:59]` 在 `10:01->[1]`、`10:02->[1,2,3]`；活动图/当前任务/已受理集合/收口摘要逐字节不变；根治 DRW-0063 F-01 | `ledger_time_view.py`, `supervisor_recovery_projection.py`, `supervisor_resume.py`, `supervisor_authority.py` | `T01` | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` |
| `REQ-211` / `AC-237/c1` | `superseded_by`、`repair` 承接、新图显式承接三种连接均累计，无关谱系严格隔离 | `supervisor_lineage.py`, `ledger_shapes.py` | `T02` | `{python} -m unittest tests.test_supervisor_lineage.Lineage.test_repair_and_new_drawing_accumulate` |
| `REQ-211` / `AC-237/c2` | 生效后改图、换通道组、`repair`、独立图承接均不清零谱系计数 | `supervisor_lineage.py`, `supervisor_converge.py` | `T02` | `{python} -m unittest tests.test_supervisor_lineage.Lineage.test_interventions_do_not_reset` |
| `REQ-211` / `AC-237/c3` | 5 败+2 修未触发，第 6 败或第 3 修先到即写 `task.blocked(BLOCK_LINEAGE_NONCONVERGENT, BLOCK_CODE_TABLE@3)` + 唯一一条 A/B/C 收件箱；C 双条件缺一即拒；第二次起复盘定位致复发层与设计且允许超冻结写集；`@3` 可读写、`@1/@2` 拒新码且兼容旧记录 | `supervisor_lineage.py`, `flow_model.py`, `ledger_shapes.py`, `supervisor_converge.py` | `T02` | `{python} -m unittest tests.test_supervisor_lineage.Lineage.test_limit_blocks_and_creates_inbox_item` |
| `REQ-211` / `AC-237/c4` | 仅本谱系 `task.accepted` 清零本谱系计数与待决项，无关谱系 `accepted` 不清零 | `supervisor_lineage.py` | `T02` | `{python} -m unittest tests.test_supervisor_lineage.Lineage.test_accepted_resets_lineage` |
