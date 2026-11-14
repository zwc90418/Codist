# propose(repair)：DRW-0019 rev4 的领域码缺口与跨图消费前置

## 提议

`propose(repair)` —— 需要两类决定：(A) 码表补登记四个领域拒绝码；(B) DRW-0016 T07 的
`run` / `tick` 是否接受本图假定的 `--root` 与仓库相对 `--artifact`（消费前置）。

本 propose **不阻塞 rev4 注册**：8 条负例都绑了字面成立的已登记窄码，`drawing check`
能过；缺口只在“负例是否足以证明整条 AC 的业务面”这一层。

## A. 码表缺口（四个领域码）

| 建议码 | 语义 | 现在绑的窄码 | 为什么不替用 |
|---|---|---|---|
| `E_REVIEW_DEBT_OPEN` | p1/p2 未关闭，收口被拒 | W-02 绑 `E_REVIEW_DEBT_SHAPE`（欠账记录形状） | 形状码是 `codist/review-debt@1` 的字段/类型/结构错误；合法记录中仍有未清债务不是形状错。业务拒绝面目前由 C-06 的 PRD verify 命令证明 |
| `E_RULE_STALE` | 规则块 `version` / `digest` 与工具不一致（STALE） | W-06 绑 `E_FIELD_MISSING`（缺 version/digest） | `E_CONFIRMATION_STALE` 是 PRD/图纸 confirmation 投影或确认哈希失效，不是规则块 |
| `E_SKILL_DRIFT` | skill 引用了工具不支持的 `{python} -m codist.X` | W-08 绑 `E_FIELD_OUT_OF_RANGE`（超过 200/50 行） | `E_TRACE_UNKNOWN` 是 PRD REQ/AC 引用不到；`E_STEP_CMD_UNRESOLVED` 是图纸步骤命令解析不到，都不是 skill 内容漂移 |
| `E_PROGRESS_STALE` | `docs/PROGRESS.md` 与派生结果不一致 | W-07 绑 `E_DOC_BOM`（编码拒绝） | `plan --check` 现在真的会打印 `E_PROGRESS_STALE`（`src/codist/plan.py`），但它**不在** `KNOWN_REJECT_CODES` |

理由：rev4 的负例必须绑“已登记且这条命令真会返回”的码；上面四个业务面在
REQ-18 / REQ-29 / REQ-31 / REQ-33 里是独立判据，码表里没有对应码。当前只能把负例绑到
字面成立的**窄码**，把业务面留给测试步骤（C-02/C-06/C-11）。这不是把近似码当成已解决。
rev3 的 `report.md` 已记过同一缺口；rev4 仍没有码表写权（本图 `forbidden` 也不含
`src/**`，但码表是全局表，不该由一张图纸顺手改）。

## B. 跨图消费前置（review run/tick）

§4.1 写死了 T02 消费 T07 的 `run` / `tick` 时假定的接口：

- `run --type <REQ-127 闭集> --artifact <仓库相对 POSIX 路径> --root <树根>`；
- `tick --root <树根>`；
- `--root` 是配置/账本/报告的唯一读取基（缺省 `.`），`--artifact` 不从 root 解析。

DRW-0016 T07 的 D-01 只写“七个子命令”，没有登记 run/tick 的旗标；`docs/M6-REVIEW-REQUIREMENTS.md`
§12.1 给了 `run --type --artifact`，没有 `--root`。所以这三条是**本图对 T07 的消费
前置**，不是本图对 `review.py` 的修改权，也不是从 `review check --root` 类推。

## 需要的决定

1. 是否在下一轮由 operator 授权一次**码表补登记**（四个码，各带可执行 fix）？
2. 若登记，rev4 升 rev5 把 W-02/W-06/W-07/W-08 换回领域码，还是保留 rev4 的窄码另开
   修复图？
3. 若决定**不登记**：rev4 的现状即最终口径——负例只证窄拒绝，p1/p2 未关闭、STALE、
   DRIFT、PROGRESS 过期的业务面由测试与人工记录证明。验收请按这条口径判，不要按
   “负例已证明 AC-41/48/73”。
4. T07 的 `run`/`tick` 是否接受 `--root` 与仓库相对 `--artifact`？
   - 接受：T02 直接消费，按 C-07/C-08 验证。
   - 不接受：由 **DRW-0016 侧** repair 补这两个旗标（或给出等价的根选择面），DRW-0019
     不代改；在此之前 T02 的 C-07/C-08 与 W-03/W-04/W-05 保持红，施工停在该前置上。
5. 若既不想给 T07 加旗标、也不想等：可把 AC-27/AC-28 的 CLI 面降为“仅 `review status`
   只读观察”，但那样 0/6 组、退避、复用都无法用真 CLI 证伪——本图不建议，需要 operator
   明确接受“cases 只有测试证据”。

## 不做什么

- 不新增码、不改 `src/codist/drawing_codes.py` / `docs/DRAWING-CODES.md`；
- 不改 `drawings/DRW-0016.md`、不改 `src/codist/review.py`；
- 不用 `-m unittest` 当入口或负例；
- 不把“闭集里有这个码”当成“这条命令真会这么拒”。
