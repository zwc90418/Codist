# DRW-0009 干跑记录

## 编号缺口

1. 生成器与注册门的位置

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 门的位置 | 生成器只出候选，注册口跑全量校验 |

rev1

## rev2 缺口（升 `codist/drawing@4`）

2. D-01/D-02 两个交付物没有回指 REQ（`@2` 的字段代差）
3. W-01 从 EP-01 出发，但 T01 的步骤没有任何一条真跑 EP-01 的 invoke

## rev2 处置

| # | 缺口 | 处置 |
|---|---|---|
| 2 | 交付物不回指 REQ | D-01/D-02 补 `req_refs:["REQ-67"]`（REQ-62 要求交付物回指它服务的需求） |
| 3 | 入口没人走 | T01 加 C-02：`{python} -m codist.scaffold propose --milestone M2`（不带 `--write`，只读跑一次入口） |

rev2 未新增任务、未改 scope、未动 wiring 的 from/to 与负例；只补 `@4` 要求的追溯字段与一条真走入口的步骤。

## rev3（2026-11-18）

A2-1r5 重跑后，实算 `drawing_hash` 前缀仍为 `4324391c`（图纸未改，本轮未重签）。

| 步骤 / 接线 | 命令 | 退出码与结果 | 证据 |
|---|---|---|---|
| C-01 | `python -m unittest tests.test_scaffold_gate` | 0，8 个定向测试通过；引号和反斜杠参数只登记缺口，仍含模块级路径及 AC-86 临时根真实注册正反例 | `dispatch/A2-DRW-0009/run/dryrun/C-01.out` |
| C-02 | `python -m codist.scaffold propose --milestone M2` | 0，EP-01 只读产出 M2 草稿 JSON；24 个任务中 23 个有交付物，路径均为 `tests/*.py`，唯一缺口为 AC-55；REQ-67 的交付物回指 AC-86 | `dispatch/A2-DRW-0009/run/dryrun/C-02.out` |
| W-01 | `python -m codist.scaffold propose --milestone M2 --prd docs/plan.milestones.json` | 2，入口拒绝缺 PRD 机器块的输入，报 `E_BLOCK_MISSING` | `dispatch/A2-DRW-0009/run/negatives/W-01.out` |
| W-02 | `python -m unittest tests.test_scaffold_gate.ScaffoldTest.test_missing_model_dependency_rejected_by_graph` | 0，负例断言通过；真实图检查报 `E_ENTRY_UNREACHABLE`，定位 `/tasks/1/depends_on` | `dispatch/A2-DRW-0009/run/negatives/W-02.out` |

4. 规范干跑记录还未绑定 rev3。
5. W-02 的图检查不能证明 AC-86 所要求的真实注册结果。
6. A2-R1-01：骨架生成器未产交付物草稿，临时根正例用了夹具交付物。
7. A2-R1-02：图纸对临时根注册的表述与 C-01 实跑相反。
8. A2-R1-01 复评 r2：解析命令时先移除反斜杠，导致非法模块名被当成交付物。

| # | 缺口 | 处置 |
|---|---|---|
| 4 | 干跑记录稿次 | 本节登记 rev3 与未签稿哈希，逐条附上两步和两条接线负例的实跑证据。 |
| 5 | AC-86 真实注册 | C-01 新增隔离用例：骨架补成完整机器块后用正式入口注册，临时账本写入 `drawing.validated`；在同一前置状态的临时副本移除 T02 的依赖，正式入口返回 `E_ENTRY_UNREACHABLE`，不写事件、图纸 JSON 或索引。 |
| 6 | 生成器交付物 | 按 AC 命令派生交付物并列出不可推导项；C-01 直接断言 C-02 命令的原始 stdout，临时根正例使用生成的交付物装配候选。 |
| 7 | 注册判据 | 同步图纸文首、C-01 与 X-01：临时根恰好新增与候选匹配的 `drawing.validated`，缺依赖拒绝且无注册写入；仓库图纸未执行 full 注册。 |
| 8 | 命令切分 | 与正式执行器一样用 `split()`，不去引号、不转义；引号和反斜杠参数均记入 `deliverable_gaps`，不为该 AC 推导路径。 |

相对 `@4`，rev3 重钉 PRD rev33 和 ARCH rev19，补齐 `@7` 的步骤判据、接线负例和交付物归属，并补跑 AC-86 的注册正反例。验收语义未变：仍是 T01、REQ-67 / AC-86，`must_not` 与 `done_when` 不变。真实注册仅发生在测试临时根；仓库图纸未注册，既有签字块原样保留，待操作员重签。

