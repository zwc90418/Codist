# DRW-0056/T02 · R35 施工合同（回归复原：test_m6_review 10 项红）

本班职责：把 `tests.test_m6_review` 的 10 项红灯修绿，**不动** T02 自己的 12 项文档行为红灯。
图纸：`DRW-0056` rev4（`drawing_hash=309720e6…`）。仓库根：`F:\codist`。

## 0. 环境与命令（照抄，不要自创入口）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_m6_review          # 你的判据：0 红
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run     # 冻结点：必须仍是这 12 个名字
git diff --check
```

**必须先设 `TEMP`/`TMP`（重要）**：你的运行沙箱只允许写工作区，系统临时目录会被拒
（`PermissionError: [WinError 5] ...\Packages\sandbox.{…}\AC\Temp\tmp...`），
一旦落到系统 TEMP，几乎每个测试都会报错，你会把“沙箱拒绝”误当成产品缺陷去修。
所以**每条命令都先 `cd F:\codist` + 设上面那两个变量**，再做别的。

基线清单（逐字相同才叫“同一失败集合”）：

- 你要清的 10 项：`dispatch/DRW-0056/T02/baseline-r35-m6.txt`
- 你必须保持不变的 12 项：`dispatch/DRW-0056/T02/baseline-r35-doc.txt`

## 1. 这 10 项红是什么（已定位，按此修，不要重新大规模重构）

背景：T02 把事实层拆到了 `doc_facts` / `doc_materials` / `doc_snapshot`，`review_checks` 变成编排与门禁。
这次改动把**既有已受理行为**（`tests.test_m6_review` 在 HEAD `967f835f` 上是 66 项全绿）弄红了 10 项。
本班只负责把这 10 项复原成绿；**不需要也不允许**再拆文件或改 T02 自己的 12 项行为。

### 1.1 `ArchReview.test_c3`、`ArchReview.test_c5` —— 公开 API 被删（2 项 ERROR）

现象：`AttributeError: module 'codist.review_checks' has no attribute 'arch_omission_candidates'`。
真身已下沉为 `doc_facts.arch_omission_candidates(prd_block, arch_block, drawings=())`。
`review_rubric.py:1177` 的文档字符串、`tests/test_m6_review.py:1955` 都还按旧名字调用它。

裁定（按此做，不要改调用方）：在 `review_checks` 里恢复同名薄包装（签名保持
`(prd_block, arch_block, drawings=()) -> list[dict]`，直接委托 `doc_facts.arch_omission_candidates`）。
它是已发布契约（R12：不得原地删语义），下沉不等于改名。

### 1.2 `PrdDelta.test_c1..c5`、`PrdBaseline.test_c3` —— 夹具自相矛盾（6 项）

现象：`check_prd_delta` / PRD baseline 结果里多出 3 条 `E_RUBRIC_FACTS_UNREADABLE`
（“注册表 a2bec85… 与账本 aaaa… 不符”、“已注册 ARCH ARCH-0001 rev1 读不到” ×2），
测试断言的是精确 code 列表，于是红。

根因（已核实）：`tests/test_m6_review.py` 的 `_stage_root` 夹具写出的仓库**本身违反注册一致性**：

- `docs/plan.milestones.json` 的 `prd.hash` 写死 `"a"*64`、`arch.hash` 写死 `"b"*64`，与真实注册哈希不符；
- `drawings/<id>.rev1.json` 快照没有 `drawing_hash`，与注册表/账本的 drawing_hash 不符。

**裁定：修夹具，不放宽代码。** 理由：`PrdDelta.test_c5` 自己就要求
`result["ok"] is True`、`payload["impact"]["drawings"] == ["DRW-0007"]` —— 机器事实必须可读才可能成立；
一个“注册事实自相矛盾”的夹具无法表达它声称要测的东西。`E_RUBRIC_FACTS_UNREADABLE` 在真实仓库里
必须继续硬阻断，不许改成 warning、不许在 delta 路径吞掉。

修法：让夹具用**真实哈希**铺数据（PRD 用 `canonical.prd_hash`／`review_store` 已有的同一套函数；
ARCH 用 `arch_schema.content_digest`；drawing 快照补 `drawing_hash`，取值与注册表、账本事件三处一致）。
只改夹具与铺数据处的字面量，**不改任何测试断言**。

### 1.3 `MilestoneReview.test_c1` —— 断言指向旧位置（1 项）

现象：`assertIn("l0_closure", inspect.getsource(review_checks.milestone_to_state))`，
而 `review_checks.milestone_to_state` 现在是薄委托（判定在 `doc_facts.milestone_to_state`）。

裁定：断言跟着判定走 —— 改成断言 **`doc_facts.milestone_to_state`** 的源码含 `l0_closure`
（必要时再加一条：`review_checks.milestone_to_state` 确实是委托到 `doc_facts`，防止有人把它改成空壳）。
断言语义不得削弱：仍然要求“可证性由闭包判定，不是 delta 一律拒”。

### 1.4 `ReviewAxes.test_c1` —— 诊断文案退化（1 项）

现象：`arch/REGISTRY.json` 是目录时，`check_axes` 报
`arch 注册表读不了（… PermissionError: [Errno 13] …）`，测试要求文案含 `普通文件`
（原语义：路径存在但不是普通文件 → 拒，不能说成“没有注册记录”）。

裁定：在 `review_store` 读注册表处补一条**显式校验**：路径存在且 `not path.is_file()` →
`StoreError`，detail 形如 `<label> 不是普通文件（目录或特殊文件），注册表不可读`。
不能只靠 `OSError`/`PermissionError` 的原文透传：那样会把“结构不合法”说成“读不了”，
错误分类退化（R6）。Windows 上打开目录会抛 `PermissionError`，所以判定要**先 stat 再看 is_file**。

## 2. 硬规矩

1. **不动账本、图纸、ARCH、`reviews/`**：不 append 任何 ledger 事件，不跑 `codist.arch register`，
   不改 `drawings/*`、`reviews/*`、`arch/*`。
2. **不 commit**。本轮不写 Git。
3. **不碰别人的在途改动**：`src/codist/cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、
   `tests/test_m10_cross_dispatch.py` 属 0058/T03，一行都不要动。
4. **不削弱判据**：除了 §1.3/§1.4 明确授权的“断言跟着判定走/补显式校验”，
   不许删断言、不许把精确列表断言改成子集断言、不许把 block 降成 warning。
5. **T02 的 12 项文档红不在本班范围**：不许为了让它们变绿去改实现；那 12 个名字必须原样红着。
   如果某个改法会顺带改掉它们的数量或名字，先停下在报告里说明。
6. **不许开宿主 Goal / Stop-Hook**；本班是一次性施工，做完写报告即结束。
7. 修一项就跑一次单项测试，最后整跑；**每项最多试 2 次**，仍不绿就写 `blocked-r35.md`
   说清“卡在哪个函数的哪条规则 + 你试过什么 + 下一步”，不要空转。

## 3. 收口判据（写进报告，逐条给命令与输出）

| 判据 | 要求 |
|---|---|
| `tests.test_m6_review` | `Ran 66 tests` → `OK`（0 失败 0 错误） |
| `tests.test_doc_review_run` | 仍是 12 个失败、0 错误，名字与 `baseline-r35-doc.txt` 逐行相同 |
| 五套关联回归 | `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` 全 `OK` |
| `git diff --check` | exit 0（允许 `review_store.py`/`tests/test_doc_review_run.py` 的既有 CRLF warning） |

## 4. 报告格式（`dispatch/DRW-0056/T02/report-r35.md`）

1. 结论一行：`test_m6_review` 是否 0 红；12 项冻结点是否原样。
2. 逐项表：`测试 → 根因 → 改法（文件:行）→ 证据（命令输出关键行）`。
3. 证据段落：四条判据的实际输出尾部（`Ran … OK`／失败清单 diff）。
4. 明确写出：未改账本/图纸/ARCH/reviews、未 commit、未碰 0058/0059 文件。
5. 若动过测试：逐条列出改了哪一行、为什么这不等于削弱判据。
