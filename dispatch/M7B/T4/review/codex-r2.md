复审不通过。已确认 `HEAD=e672b80`，仅静态核对指定文件；未运行测试、未改文件、未写 Git。以下给出触发条件和实际判定，便于逐项复核。

**P1：冻结或收口判据失效**
- `src/codist/alignment.py:130`：`pending(cone, events)` 把“钉住当前 PRD 且理由不是 `repair`”当成 `align` 证据。锥内图普通 `scope` 升版只新增一个 `build` 任务时，受理该任务就会清掉整张图。反过来，同版新增一个 `align` 和一个 `build` 时，只受理真正的 `align` 又不会解冻。`src/codist/drawing.py:811` 确实把 `align` 落账为 `scope` 或无理由，因此两参数接口不能从该事件可靠区分任务种类。
- `src/codist/alignment.py:157`：即使提供已注册图纸，也只核对 `align` 任务 ID 是否受理，不核对它覆盖哪项变化。沿用 `test_c2` 的对象，给 `DRW-0001` 新增只认领锥外 `REQ-03/AC-03` 的 `align` 任务；受理后，尚未对齐的 `REQ-01` 所在图及其全部锥内任务都会从 pending 消失。
- `src/codist/impact_points.py:359`：校验失败未必全冻结。对于不强制 `impact@2` 的版本对，一份 `status=complete` 的 `impact@2` 记录若缺少 `rationale`，会产生 `E_IMPACT_SHAPE`，但 `v2_blocked` 为假，且该码不在 `CONE_BLOCK_CODES`。门禁随后按 pending 判定，锥外普通派工可获放行，而非返回 `E_ALIGNMENT_REQUIRED`。
- `src/codist/impact_points.py:377`：`complete` 分支在检查 pending 交集**之前**放行命中的 grant。以 `test_c1` 尚未对齐的 `DRW-0001/T01` 为目标，只要授权命中该普通 `build` 任务，派工就返回空 hold，无须先受理对齐任务。
- `src/codist/impact_points.py:371`：`drawing_closed=True` 绕过非 `complete` 的全冻结。把 `test_c1` 的 `degraded_unknown` 派工判定改为已收口图，代码回落到旧 `point_hold`；其 `major` 分支明确放行已收口图，不返回 `E_ALIGNMENT_REQUIRED`。
- `src/codist/impact_points.py:339`：收敛动作未包括 `milestone_confirm`。在 `test_c1` 已有 PRD 改动但尚无影响面记录的状态请求确认，`v2_blocked` 分支会返回 `E_IMPACT_HOLD`；操作员被挡在硬要求明确应放行的动作上。
- `src/codist/alignment.py:307`：`absent_symbol` 会把仍可调用的旧符号判为已退役。将 `test_c4` 的 `old_fn` 定义保留在模块级 `if True:` 内，Python 仍会绑定该函数，但扫描只检查直接函数、类、赋值和导入，不进入 `ast.If`；该收口谓词会误通过。

**P2：误冻结或校验异常**
- `src/codist/alignment.py:165`：只要还有一张图 pending，就保留全锥模块。用 `tests/test_alignment_flow.py:828` 已有的部分对齐状态：只剩 `DRW-0002/T01`，但已对齐图的 `m1` 仍在 pending；只涉及 `m1` 的普通派工因此继续被冻结。
- `src/codist/alignment.py:214`：既有图升版检查候选图的**全部** REQ/AC，而非本次增改。`test_c2` 允许记录后新建 `DRW-0003` 认领 `REQ-01`；它下一版原样保留该认领、只新增锥外 `REQ-03`，仍会因旧 `REQ-01` 报 `E_ALIGNMENT_REQUIRED`。
- `src/codist/alignment.py:240`：`retires=[{"kind":[]}]` 会在 `frozenset` 成员检查处抛 `TypeError`，而不是返回 `E_ALIGN_RETIRE_REQUIRED`。这是合法 JSON 输入，注册校验不能给出约定的拒绝码。
- `src/codist/closure.py:951`：`absent_file` 先 `resolve()` 再检查 `is_symlink()`。若声明退役的路径仍是指向仓库内已删除目标的悬空链接，检查的是解析后的目标；原路径明明还在，谓词却通过。

P0=0 P1=7 P2=4 P3=0
CONCLUSION: fail