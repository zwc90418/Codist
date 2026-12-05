# M7B T2-FIX4 回执

STATUS: partial

> 说明：`dispatch/M7B/T2-FIX3/review/codex-r2.md` 的全部 **3 P1 / 1 P2** 已在 T2-FIX4 写集内关闭并补齐真实反例回归（`tests.test_slice_digest` + `tests.test_slice_digest_backfill` 8/8 OK，`src/codist/slice_digest.py` 350 ≤ 350 行）；但写集外 `tests/test_m6_review.py:_seed_registries` 骨架夹具引起的 4 条失败仍存在，按要求未放宽生产门禁，故标 `partial` 并如实列为写集外验收未决。

## 改动文件（均在 T2-FIX4 写集内）

- `src/codist/slice_digest.py`（350 行，≤ 350 行上限）
- `src/codist/review_checks.py`（1868 行）
- `tests/test_slice_digest.py`（修正不合法正例夹具，新增 `test_r2_fix4_regressions`）
- `dispatch/M7B/T2-FIX4/report.md`（本回执）

未触碰 `prd_revision.py` / `arch_evidence.py` / `drawing_arch_pin.py` 以外的禁区，未碰 `arch/**`、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`、T0/T1/T3 源码，未写 Git。

## 3 P1 / 1 P2 修法与复核

### P1-1：`review_checks.py` 要求消费图正文时不再凭 schema 前缀接受快照

- 新增 `_registered_drawing_hash(root, aid, rev)`（`src/codist/review_checks.py:258`），从已验证账本 `drawing.validated` 与 `drawings/REGISTRY.json` 核对权威登记 `drawing_hash`（冲突或不可读即 fail-closed 返回 `(None, False)`）。
- 重写 `_block_for(..., kind="drawing", require_text=True)`（`src/codist/review_checks.py:278`）：删除原按 `snap["schema"].startswith("codist/drawing@")` 直接返回快照的旁路；已登记版本必须先核对快照身份 `(drawing_id, revision, drawing_hash)` 与登记 hash 一致，再只接受与登记 hash 匹配的 `.md` 正文（`drawing_registry._registered_text_block` 或 `_parse_md_block`），找不到匹配正文即返回 `None`；未登记但存在盘上快照时同样返回 `None`。
- 回归验证（`test_r2_fix4_regressions`）：将真实 `DRW-0001.rev28.json` 的 `schema` 改为 `codist/drawing@7` 后，`_block_for(..., require_text=True)` 返回 `None`，同版 ARCH pin 走 `_check_pins` 报 `E_REVIEW_RECORD_STALE`（`invalid_subscription`）。

### P1-2：`slice_digest.py` 按版本 schema 核全订阅行必填字段/类型/非空

- `_valid_prd` / `_prd_slice`（`src/codist/slice_digest.py:191-219`）：按 `codist/prd@<v>` 版本判定。`@2` 及以上对订阅 REQ 核对 `statement` 非空、`origin in {"user", "inferred"}`（`prd_schema.py:35`）、`acceptance` / `source_refs` 为非空非空白字符串数组；对订阅/关联 AC 核对 `criterion` 非空且 `verify` 必须是非空对象（`prd_schema.py:241`，不再接受字符串）；对正文命中的 `glossary` 词条核对七个必填字段（六项非空字符串 + 非空 `source_refs` 字符串数组）。
- `_valid_arch` / `_arch_slice`（`src/codist/slice_digest.py:193-267`）：按 `codist/arch@<v>` 版本判定。`@3+` 核对 `layers` 角色/定义/`depends_on`/`rejects` 及入选 `technology`/`build_buy` 行必填形状（且拒绝数组中的非对象元素）；`@4+` 追加核对订阅模块 `status in {"existing", "planned"}`、所属组件 `req_refs` 为非空非空白字符串数组（`arch_schema.py:365`）且 `rejects` 为非空非空白字符串数组（`arch_contract.py:68`）、相关 `target_state` 行必填字段。历史 `@2` / `@3`（如真实 `ARCH-0001.rev3` / `rev4`）不追加 `@4` 新要求。
- 修正 `tests/test_slice_digest.py` 中原不合法的正例夹具（`_sample_prd` 补齐 `origin`、dict `verify`、完整 `glossary` 词条；`_sample_arch` 修正 `@4` `layers.role`/`rejects` 与 `components.rejects` 为列表；`_sample_drawing` 补齐 `tasks[].depends_on` 与匹配 `.md` 正文）。
- 回归验证：真实 `PRD-0001.rev34` 删除 `REQ-01.origin` 或改 `AC-01.verify` 为字符串、真实 `ARCH-0001.rev25` 清空所属组件 `req_refs` 为 `[]`，两侧相同残本均返回 `equivalent=False` / `missing_subscribed_item`；历史 `PRD rev1..34` 与 `ARCH rev3..25` 全量回填与 golden 完全一致。

### P1-3：`slice_digest.py` + `review_checks.py` 区分合法空数组与缺依赖字段，不可恢复即拒

- `slice_digest.drawing_cross_refs`（`src/codist/slice_digest.py:127`）：要求 `drawing_id` 非空、`architecture` 为对象、`architecture.entrypoints` 为列表、`tasks` 为列表、每条任务带列表型 `depends_on` 且条目非空字符串。`entrypoints: []` + `tasks: []` 返回 `([], True)`；任一依赖字段缺失或不可解析一律返回 `([], False)`，不再派生成空依赖。
- `review_checks._extra_drawing_pins`（`src/codist/review_checks.py:427`，由 `_required_pins` 与 `_check_claimed_binding` 共用）：当快照缺少依赖字段或不可解析时，先经 `_block_for(root, "drawing", aid, rev, path_hint, require_text=True)` 尝试从与登记 hash 匹配的正文恢复跨图依赖；恢复不了则明确追加 `E_FIELD_MISSING` 拒绝。
- 回归验证：删除真实 `DRW-0002.rev23.json` 的 `architecture.entrypoints` 并重算 `sha256` / `materials` 后，`_check_claimed_binding(..., required_pins=[pin_rev30], pin_only=True)` 返回 `False` 且带 `E_FIELD_MISSING`；存在匹配 `.md` 正文的残缺投影可准确恢复跨图 `DRW-0010 rev1` pin。

### P2：`slice_digest.py` 先切分句/否定/说明边界再拆已选技术名

- `_chosen_names`（`src/codist/slice_digest.py:18-21, 222-231`）：按分句符 `[;；。\n]+` 切分后，先用 `_TAIL_CUT`（在否定词如 `rather than` / `instead of` / `not` / `over` / `vs` 与说明引导词如 `for` / `to` / `with` / `because` / `as` / `用于` / `以便` / `:` 等处截断，并以前后非技术名字符边界保护连字符包名如 `click-to-run`）确定已选项边界，再按 `[,，、+/]` 与 `and`/`与`/`和` 拆分技术名并滤掉后置否定词 `_NEG_POST`。
- 回归验证：`portalocker rather than flock/fcntl` 仅抽出 `{"portalocker"}`（订阅 `fcntl` 改 `reason` 仍 `slice_equal`）；`portalocker for portability and performance` 仅抽出 `{"portalocker"}`（订阅 `performance` 改 `reason` 仍 `slice_equal`）；订阅 `portalocker` 均正确判 `slice_changed`。

## 本轮验收命令与实测结果

> 环境单一解释器为 `py -3.12`；未跑全量套件。

| 命令 | 结果 | 退出码 |
|---|---|---|
| `py -3.12 -c "import pathlib; print('slice_digest lines:', len(pathlib.Path('src/codist/slice_digest.py').read_text('utf-8').splitlines()))"` | `slice_digest lines: 350` | `0` |
| `py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill -v` | 8/8 OK（`test_slice_digest` 7/7 + `test_slice_digest_backfill` 1/1，17.440s） | `0` |
| `py -3.12 -m unittest tests.test_m6_review -v` | 66 项：62 OK / 4 FAIL（4.135s） | `1` |

## 写集外未决：`tests.test_m6_review` 4 条夹具失败（未放宽生产门）

4 条失败与 T2-FIX3 完全相同，均来自写集外 `tests/test_m6_review.py:_seed_registries`（758–854 行）的骨架夹具（PRD 缺 `schema` 且空数组、ARCH 缺必需段、图纸投影缺 `entrypoints`/`tasks` 且无匹配 `.md` 正文）：

1. `ReviewGates.test_c12_required_pins_cannot_be_omitted`（`tests/test_m6_review.py:3390`）
2. `ReviewInput.test_c2`（`tests/test_m6_review.py:1472`）
3. `ReviewInput.test_c3`（`tests/test_m6_review.py:1587`）
4. `ReviewInput.test_c4`（`tests/test_m6_review.py:1622`）

按本轮合同与 `codex-r2` 意见，未修改写集外文件，亦未放宽生产门禁；待另开写集补齐 `_seed_registries` 最小合法夹具即可关闭。
