# F04：`deliverables[].consumes` 不查层方向（假消费边的温床）

<!-- preflight: task=REPAIR-01/F04 order=dispatch/M8/REPAIR-01/F04/order.json stage=build write=src/codist/drawing_arch.py,tests/test_drawing_arch_layers.py,tests/test_drawing_arch_pin.py -->
你是施工 worker。按 `dispatch/M8/REPAIR-01/SPEC.md` 的 **F04** 施工。**先读 SPEC。**

## 缺陷（已由督导复现）

`src/codist/drawing_arch.py` 的层方向判定 `_check_layer_edge`（L239–L271）**只有一个调用点**：
`check_wiring` 的 wiring 循环（L222）。图里的另一类依赖声明
——`tasks[].deliverables[].consumes`（以及 `architecture.entrypoints[].consumes` 的模块端点）——
**完全不查层方向**。

后果是具体发生过的：DRW-0024 的 `T02/D-01`（`infrastructure.owner = review_lenses`，**domain** 层）
声明 `consumes: code_bundle#CodeBundle`（**service** 层），`--stage full` **零报错**。
起草者为什么这么写：`drawing_artifact` 的 `E_ARTIFACT_UNUSED` 要求 T01 产出的 `code_bundle#CodeBundle`
必须有消费者，而真正的消费者是存量 CLI（`src/codist/review.py`，在 `declarations.modified` 里），
`deliverables[]` 里没有合法槽位，只好硬挂给新建的 domain 模块——**校验器缺一条边，就逼出一条假边**。

## 本单裁定

**R1 同一条规则，多一个入口**：把 `_check_layer_edge` 的判定体抽成按"源模块 / 目标模块 / 路径"判定的
单一函数，wiring 与 consumes 两个调用点共用。wiring 的既有 finding 路径与文案**逐字不变**
（`/architecture/wiring/{i}/to`，`E_LAYER_VIOLATION`），避免既有用例与门禁输出漂移。

**R2 consumes 的源是谁**：`deliverables[].consumes` 的源模块 = 该 deliverable 的
`infrastructure.owner`（这是图里已登记的权威，不许猜、不许按任务推断）；
目标模块 = `ref` 的 `module#Symbol` 左半。两端都能在 `architecture.modules` 里解析出 layer 才判，
任一端解析不出 → **跳过**（不报错，`entrypoint:EP-xx` 这类端点本来就没有层）。

**R3 entrypoints.consumes**：同样的解析规则；源端解析不出模块就跳过。不许为它新造"入口层"。

**R4 不新造码**：沿用 `E_LAYER_VIOLATION`，路径写 `/tasks/{i}/deliverables/{j}/consumes/{k}`。
message 要能定位：`{owner 的 layer} 不得依赖 {target layer}：违反 may_depend_on / must_not_depend_on / forbidden_edges`。

**R5 只加严、不放宽**：`forbidden_edges` 里同时存在 `(from_layer, to_layer)` 与 `(source_id, target_id)` 两种写法，
两条都照旧判。

## 授权写集（越界先 propose）

- `src/codist/drawing_arch.py`
- `tests/test_drawing_arch.py`（不存在就新建 `tests/test_drawing_arch_layers.py`，二选一，回执说明）
- `tests/test_drawing_arch_pin.py`（仅当既有夹具因新增检查变红，且只许补合法声明，不许放宽断言）

**不许**碰 `drawings/**`、`dispatch/**`、`arch/ARCH-0001.md`、`src/codist/drawing_artifact.py`
（`entrypoints[].consumes` 这个槽位**已经存在**，见 `drawing_artifact.py:319` 与 `:587`，不需要你加）。

## 必须的用例（成对）

1. `test_domain_deliverable_cannot_consume_service_artifact`
   —— domain 层 owner 的 deliverable `consumes` service 层产物 → `E_LAYER_VIOLATION`，
   路径是 `/tasks/.../deliverables/.../consumes/0`。**改之前必须是绿的（0 finding）**，把这条红证据贴回执。
2. `test_service_deliverable_may_consume_domain_artifact` → 不报。
3. `test_layer_check_skips_unresolvable_endpoint`（`entrypoint:EP-01` 或不存在模块）→ 不报、不抛。
4. `test_consumes_check_does_not_change_wiring_findings`
   —— 同图同时有 wiring 违规与 consumes 违规：wiring 那条的路径与文案与改之前**逐字相同**。
5. `test_entrypoint_consumes_module_endpoint_is_checked`
   —— `architecture.entrypoints[].consumes` 写 `domain#X` 且入口挂在 service 层的图上 → 报
   （源端解析得出时也判；解析不出就跳过，按 R3）。

## 真仓影响（必须如实报，不要救）

```
$env:PYTHONPATH="F:\codist\src"; py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage full
```

DRW-0024 是**已知有这条假边**的图（债务 `M8B-DRW0024-REV2`）。你修完之后它大概率变红，
**这是预期结果**：回执里贴出码名与路径即可，**不要**去改 `drawings/DRW-0024.md`——rev2 由督导升。

## 绿证据

```
py -X utf8 -m unittest tests.test_drawing_arch_layers   （或你实际用的文件名）
py -X utf8 -m unittest tests.test_drawing_arch_pin tests.test_drawing_relations tests.test_artifact_closure
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```

## 自评审与回执

自评审同上（`--out dispatch/M8/REPAIR-01/F04/review-rN.json`），P0/P1/P2 清零再写回执。

回执 `dispatch/M8/REPAIR-01/F04/report.md`：结论 → 红证据（改前 0 finding 的命令与输出）→
判定函数抽成什么样、两个调用点在哪（行号）→ 5 条用例逐条 → 真仓 DRW-0024 的新码名与路径 →
既有用例迁移（有则逐条）→ 自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。
