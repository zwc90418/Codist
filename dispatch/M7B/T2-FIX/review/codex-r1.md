**T2-FIX r1 不通过：P0=0 / P1=4 / P2=2 / P3=0。** 原审的跨图多跳导出和独立 scope 回填已修复；以下按未关闭的判据计数。T0 未注册和 T1 既有失败未计入。

| 级别 | 位置与复核结果 | 最小修法 |
|---|---|---|
| P1 | `src/codist/drawing_arch_pin.py:201`：`_check_pins` 已去掉同版短路，但图纸门仍在 `pinned_revision >= newest` 时直接返回不 stale；同版、订阅不可核也能 clean。`src/codist/review_checks.py:273` 在找不到匹配登记 hash 的正文时仍返回缺顶层 `tech` 的投影，无法区分“未声明”和“读不到”。 | 同版也核订阅；对需要正文才能确定的订阅显式返回不可核。保留旧图生效点豁免，不恢复同版放行。 |
| P1 | `src/codist/slice_digest.py:206`、`src/codist/slice_digest.py:239`：删除整个关联 AC 或所属组件已能拒绝；但从真实 PRD rev34 删除订阅 REQ 的 `statement` 和关联 AC 的 `criterion`，两份残本仍为 `slice_equal`。真实 ARCH rev25 显式订阅不存在的 ADR 也为 `slice_equal`。 | 散列前按对应 schema 检查两侧订阅行的必填字段，并确认每个显式 ADR 都存在；历史版可选字段不强制。 |
| P1 | `src/codist/review_checks.py:1760`：显式必需 pin 仅按 `(kind,id)` 去重。真实 `DRW-0002.rev23` 的 `ref` 钉 `DRW-0001.rev25`；显式清单与报告都给 rev30 时，pin-only 绑定实测返回 `True`、零 finding。另在 `src/codist/review_checks.py:407`，消费图不可读也被当成没有跨图依赖。 | 对图上派生的 pin 始终核完整 `(kind,id,rev,hash)`；冲突或无法读取生效范围内的消费图即拒绝。历史记录沿用既有生效点。 |
| P1 | `src/codist/slice_digest.py:177`：错误 pin ID、较新确认事件缺 digest 均已拒绝，但事件只核 `object.id` 和 `rev`。仅把真实 PLAN rev24 事件的 `object.kind` 从 `milestone` 改为 `drawing`，仍判严格等价。 | 同时核 `object.kind == "milestone"`；对象身份错误按不可核处理，不回退旧版。 |
| P2 | `src/codist/slice_digest.py:216`：原例 `portalocker, not flock` 已修，但仍把决策文本中的英文词当作已选技术名。对 `portalocker rather than flock`，只订阅 `flock`，改该行说明仍得到 `slice_changed`。 | 匹配已选技术名，不把否定项和说明文字拆成候选名；补该负例。 |
| P2 | `dispatch/M7B/T2/draft-report.md:7`：仍写旧 `02` 两败都是债务覆盖，实际一条是 ARCH25 对工作稿 26，另一条才是债务覆盖。新 `02` 为 **189 项、5 败**：4 条 M6 pin/快照断言，1 条债务覆盖；新 `03` 为 **3405 项、57 败、19 错、3 跳过**，含 ARCH stale、未引用术语和 `out_of_scope` 的 T2 语义断言。 | 分开记录两轮收据；把 T2 的夹具或断言不兼容列为验收未决，不归入 T0/T1，也不为绿测恢复错误放行。 |

**已核通过：** `tests/test_slice_digest.py:798` 用真实 `DRW-0021.rev1` 对照，新增可达第二跳判 stale、只改不可达边仍 clean。`tests/test_slice_digest_backfill.py:90` 从被评制品取 scope；用同一独立输入复算 51 份历史报告，改前改后均为绑定 0 过、51 拒。`01` 收据 6/6；`04` 仅报 PRD rev35 未登记，不计 T2。

**行数与写集：** `slice_digest` 349 行；相对 HEAD，`prd_revision` −99、`review_checks` −3、`drawing_arch_pin` 0，均合规。未见 `ledger/`、`reviews/` 差异；共享工作树已有 PRD、ARCH、图纸等并行差异，不能据此归责 T2，也不能据此证明 T2 从未触碰。本次只读，未改文件、未写 Git、未跑全量套件。