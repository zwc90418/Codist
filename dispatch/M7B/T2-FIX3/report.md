# M7B T2-FIX3 回执

STATUS: partial

> 说明：`dispatch/M7B/T2-FIX/review/codex-r1.md` 全部 4 P1 / 2 P2 已在 T2 写集内关闭并补齐回归；但 `tests.test_m6_review` 仍有 4 条夹具不兼容失败位于写集外（`tests/test_m6_review.py:_seed_registries`），按评审要求**未恢复同版错误放行**，故标 `partial` 并列为验收未决。

## 改动文件（均在 T2-FIX3 写集内）

- `src/codist/slice_digest.py`（345 行，相对 HEAD +345）
- `src/codist/review_checks.py`（1829 行，相对 HEAD -2）
- `src/codist/drawing_arch_pin.py`（716 行，相对 HEAD +1；承接并复核 T2-FIX2 改动）
- `src/codist/arch_evidence.py`（195 行，相对 HEAD +90；只读复核，未改动禁区）
- `tests/test_slice_digest.py`（补充 T2-FIX3 回归断言）
- `tests/fixtures/slice-digest/history-golden.json`（同步 `existing_reviews` 在当前仓库 HEAD `62c84c8` / PRD rev36 下的实算基线）
- `dispatch/M7B/T2-FIX3/report.md`（本报告）

未触碰禁区文件，未写 Git。

## 4 P1 / 2 P2 修法与复核

### P1-1：`drawing_arch_pin.py` 同版不短路 + `review_checks.py` 投影缺正文不可核

- `src/codist/drawing_arch_pin.py`：`_stale_applies` 去掉 `pinned_revision >= newest` 直接返回 `False` 的短路；`latest_hash is None` 时仅保留旧图生效点豁免（`_registered_before_latest_arch`），否则一律经 `_content_verdict -> slice_digest.verify_upstream_pin("arch", left, right, slice_digest.drawing_arch_subscription(block))` 核对；`pinned_revision >= newest` 或 `verdict.reason != "slice_changed"` 时一律判不可放行（返回 `True`）。
- `src/codist/review_checks.py`：`_block_for` 在 `kind == "drawing"` 且 `require_text=True`（即 `c_kind == "drawing" and kind == "arch" and not pin_only`）时，找不到与登记 `drawing_hash` 匹配的正文且快照不是 `codist/drawing@*` 完整块时返回 `None`，使 `_check_pins` 传 `sub=None` 显式报 `invalid_subscription` / `E_REVIEW_RECORD_STALE`，不再拿缺顶层 `tech` 的 `codist/drawing-json@1` 投影冒充“未声明”。同时在 `require_text=False`（如跨图上游对比）时直接返回 `snap`，避免历史 `.rev<n>.json` 与现行 `.md` 混用导致的伪 `schema` 漂移。
- `src/codist/slice_digest.py`：新增 `_sub_set`，显式 `None` 字段（含 `drawing_arch_subscription` 对 `codist/drawing-json@1` 返回的全 `None` 字典）统一判 `(None, False)` → `invalid_subscription`，不再被 `_str_set(None)` 误转成空集。

### P1-2：`slice_digest.py` 散列前按 schema 核两侧订阅行必填字段与显式 ADR 存在性

- `_prd_slice`：订阅的每条 REQ 核对非空 `statement`、合法 `acceptance` 字符串数组、合法 `source_refs` 字符串数组；关联/订阅 AC 核对非空 `criterion` 与合法 `verify`（非空 dict 或非空 str）；正文命中的 `glossary` 词条核对非空 `definition`。任一缺失返回 `None` → `missing_subscribed_item`。
- `_arch_slice`：每条显式订阅的 ADR 必须存在于 `adrs` 且带非空 `decision` 与 `gap`；订阅模块核对 `layer` / `component`（`codist/arch@4` 追加 `status`）；所属组件在 `codist/arch@4` 核对 `req_refs` 为列表且 `rejects` 非空（历史 `@2/@3` 不强制）；`layers` 核对非空且每项带非空 `id`。

### P1-3：`review_checks.py` 显式必需 pin 核完整 4 元组 + 消费图不可读即拒

- `_extra_drawing_pins`（`review_checks.py:400`）：消费图纸块不是 `Mapping` 时立即追加 `E_FIELD_MISSING`（不把不可读当成“无跨图依赖”）；同时在 `slice_digest.drawing_cross_refs` 中对非列表的 `entrypoints` / `tasks` / `depends_on` 也返回 `([], False)`。
- `_check_claimed_binding`（`review_checks.py:1748-1761`）：`seen_explicit` 记录完整 4 元组 `(kind, id, rev, hash)`；对图上派生的跨图 pin（如 `DRW-0002.rev23` 的 `ref` 钉 `DRW-0001.rev25`），若与显式清单中同 `(kind, id)` 的 `(rev, hash)` 冲突（如均传 `rev30`），立即报 `E_FIELD_MISSING`，pin-only 绑定返回 `False`。

### P1-4：`slice_digest.py` 里程碑事件同时核 `object.kind == "milestone"`

- `latest_milestone_event`（`slice_digest.py:167-183`）：对每条 `milestones.confirmed` 事件同时核对 `object.kind == "milestone"`、`object.id == "PLAN"`、合法正整数 `object.rev`；任一身份错误即置 `corrupt=True`，返回 `{"id": "PLAN", "revision": None, "plan_digest": None}`，不回退到旧版本。

### P2-1：`slice_digest.py` 已选技术名解析

- `_NEG_CUT` 增加 `do\s+not|don't|cannot|can't`（及原有 `rather\s+than` / `instead\s+of` / `over` 等），`_LEAD_VERB` 增加 `only|prefer|preferring`；对 `portalocker rather than flock`、`only stdlib; do not introduce pydantic`、`prefer portalocker over flock` 均只抽取已选技术名，不把否定项或说明文字拆成候选。已在 `tests/test_slice_digest.py` 补齐正反例。

### P2-2：如实记录本轮测试与未决问题

- 不照抄旧 `02/03` 收据，全部以本轮在当前 HEAD `62c84c8` 下实跑结果为准；同时解释 `history-golden.json` 的更新原因（T0 在 `62c84c8` 将仓库 `PRD-0001` 登记至 `rev36`，`rev34→rev36` 改动 `REQ-126`/`REQ-129`/`REQ-66`，被 `ARCH-0001 rev21..25` 订阅，导致 `reviews/ARCH-0001.rev21..25.review.json` 的 `pin_check` 从 `ok` 转为合法 `slice_changed` 拒绝）。

## 本轮测试命令与退出码

> 仓库环境无裸 `python`（退出码 `9009`），统一按项目规范使用单一解释器 `py -3.12`。

| 命令 | 结果 | 退出码 |
|---|---|---|
| `py -3.12 -m unittest tests.test_slice_digest -v` | 6/6 OK（1.392s） | `0` |
| `py -3.12 -m unittest tests.test_slice_digest_backfill -v` | 1/1 OK（11.781s） | `0` |
| `py -3.12 -m unittest tests.test_m6_review -v` | 66 项：62 OK / 4 FAIL（3.542s） | `1` |

（未跑全量套件。）

## 剩余未决问题（验收未决，非 T0/T1 归因）

`tests.test_m6_review` 的 4 条失败均由 **T2 新语义（去掉同版短路 + 投影缺正文不可核）与 `tests/test_m6_review.py:_seed_registries`（758–854 行，写集外）骨架夹具不兼容** 引起：

1. `ReviewGates.test_c12_required_pins_cannot_be_omitted`（`tests/test_m6_review.py:3390`）
2. `ReviewInput.test_c2`（`tests/test_m6_review.py:1472`）
3. `ReviewInput.test_c3`（`tests/test_m6_review.py:1587`）
4. `ReviewInput.test_c4`（`tests/test_m6_review.py:1622`）

**共同根因证据**：`_seed_registries` 构造的夹具中：
- `prd/PRD-0001.rev1.json` 的 `machine` 缺少 `schema` 且 `requirements=[]`、`acceptance=[]` → 同版切片校验报 `/input/pins/0` `E_REVIEW_RECORD_STALE`（`incomplete_snapshot`）；
- `arch/ARCH-0001.rev1.md` 为 `codist/arch@3` 但缺 `modules`/`components`/`layers`/`technology`/`build_buy`，且 `drawings/DRW-0001.rev1.json` 为 `codist/drawing-json@1` 投影、无 `tasks`/`modules` 且无匹配 `.md` 正文 → 同版切片校验报 `/input/pins/1` `E_REVIEW_RECORD_STALE`（`invalid_subscription`）。

**处置说明**：`tests/test_m6_review.py` 不在 T2-FIX3 写集内，且按 `codex-r1` 要求不得为绿测恢复同版放行或弱化 fail-closed；需后续在开放 `tests/test_m6_review.py` 写集时将 `_seed_registries` 补齐为合法最小 PRD/ARCH/图纸正文夹具。
