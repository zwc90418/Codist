# 评审契约（草稿）

> 状态：**草稿**。除 §8 外均已定。
> 依据：`reqdiscuss/codist/REQUIREMENTS.draft.md` §8、`docs/PRD.draft.md`、`reqdiscuss/codist/DRAWING.draft.md`、`reqdiscuss/codist/FLOW.draft.md`、2026-10-19 评审讨论。
> 读者：评审 worker（提示词直接引用本文）、校验器实现者、督导实现者。

## 0. 一句话

评审不是"看一眼"，是**三遍串行、逐条落盘、机器可验**的检查。报告本身就是证据，不是附言。

---

## 1. 三遍串行

### 1.1 为什么分三遍

三遍问的是三个不同的问题，依据的真相源也不同。混在一起查，结果就是"什么都像 finding"，上一代 10 份报告堆成分诊队列就是这么来的。

| 遍 | 问的问题 | 只读依据 | 每条 finding 必须带 |
|---|---|---|---|
| 1 `biz` | **真的实现了吗？接线接上了吗？** | PRD 的 `req_refs/ac_refs`、图纸 `traces`、任务 `steps`、e2e 实际输出 | `ac_refs[]` 或 `req_refs[]` |
| 2 `break` | **弄坏别人了吗？** 本轮改动有没有动到非主要范围 | 完整 diff、被改文件所属模块、相邻模块的检查 | `blast{files[], modules[], undeclared[]}` |
| 3 `arch` | **做法合规吗？** 分层、归属、上帝类型、错误分类…… | **本项目已确认的架构纪律**（开工前由 skill 要求用户确认；未指定时以工具内置 22 条为推荐基线）+ 图纸的 `layers/modules` | `rule`（本项目清单里的编号，不固定是 `R1`–`R22`） |

### 1.2 顺序与边界

- **同一个 worker、同一次派发内**按 `biz → break → arch` 串行完成三遍，不许分给三个 worker。
- 每遍必须有 `pass.start` / `pass.end`，顺序固定，各恰好一次。
- **发现即写**：每发现一条就追加一行，不是最后一次性补写。这样报告的顺序就是发现顺序。
- 评审者**只读、只写自己的报告目录**：不改代码、不改图纸、不改账本。

### 1.3 架构纪律从哪来：每个项目自己确认

架构纪律**不是工具内置的固定清单**，而是被开发的每个项目自己的一份规则。工具不能替项目决定"什么算合规"，也不能把上一代项目的 22 条当普适标准套到别人身上。

- **谁来定**：开工前由 skill 要求 agent 向用户确认：本项目适用哪些架构纪律。
- **怎么确认**：用户逐条接受、删除或新增；结果落成一份文件进 git，作为 pass 3 的唯一依据。
- **用户不知道怎么写时**：以工具内置的 22 条（`R1`–`R22`，另加 M1 元规矩）作为**推荐基线**，请用户在其上增删，而不是让用户从零起草。
- **没确认就不开 pass 3**：纪律清单缺失或未确认时，评审报 `BLOCK_CONFIRM_REQUIRED`，不默认套用基线。宁可停下问，不可静默代签。
- **机器管到哪一步**：纪律本身"对不对"不可机器判定，由用户确认承担；机器只校验"finding 引用的 `rule` 编号是否存在于这份已确认清单里"。
- **清单要稳定**：纪律清单进 git、有版本；改清单等于换判据，必须重新确认，已在途的报告仍按旧清单解释。

---

## 2. 报告格式

### 2.1 `reviews/RV-0007/review.jsonl`（唯一真值，append-only）

一行一条记录，`seq` 从 1 连续：

| type | 字段 |
|---|---|
| `review.start` | `review_id, dispatch_id, package{commit, hash}, rubric, checklist{source, hash}` |
| `pass.start` | `pass` |
| `finding` | `fid, pass, severity, code, object, rule?, locus{path,line?,symbol?}, message, evidence, ac_refs[] / blast{}` |
| `pass.end` | `pass, checked[]` |
| `review.end` | `verdict, counts{p0,p1,p2,p3}` |

- `fid` 形如 `F-01`，全报告唯一。
- `severity` ∈ `p0/p1/p2/p3`。
- `code` 取闭集（见 §5.3 的 finding 码）。
- `locus.path` 必须是**本轮改动范围内**的仓库相对路径；不在范围内 → 该条 finding 无效。
- `checklist.hash` 指向本轮使用的架构清单（用户提供或督导写），**清单本身进 git**。

### 2.2 样例

```jsonl
{"v":1,"seq":1,"at":"2026-10-19T14:02:11.003Z","type":"review.start","review_id":"RV-0007","dispatch_id":"D-014","package":{"commit":"a1b2c3d","hash":"9e0f11"},"rubric":"p0-p3@1","checklist":{"source":"user","hash":"4c1d22"}}
{"v":1,"seq":2,"at":"2026-10-19T14:02:12.140Z","type":"pass.start","pass":"biz"}
{"v":1,"seq":3,"at":"2026-10-19T14:09:31.884Z","type":"finding","fid":"F-01","pass":"biz","severity":"p1","code":"WIRING_STRICT_PARSE_MISSING","object":{"kind":"authority","id":"ledger.io#rotate"},"locus":{"path":"src/codist/ledger/io.py","line":88,"symbol":"rotate"},"message":"rotate 返回的 HEAD 没有经过严格解析就被 verify 消费","evidence":"tests/test_rotate_verify.py 只断言 exit 0","ac_refs":["AC-01"]}
{"v":1,"seq":4,"at":"2026-10-19T14:10:02.010Z","type":"pass.end","pass":"biz","checked":["AC-01","AC-02","AC-03"]}
{"v":1,"seq":5,"at":"2026-10-19T14:10:03.001Z","type":"pass.start","pass":"break"}
{"v":1,"seq":6,"at":"2026-10-19T14:16:44.522Z","type":"finding","fid":"F-02","pass":"break","severity":"p2","code":"BREAK_UNDECLARED_FILE","object":{"kind":"module","id":"ledger.domain"},"locus":{"path":"src/codist/cli/main.py","line":12},"message":"改了 cli 入口但任务未声明该模块","evidence":"git diff --name-only a1b2c3d^..a1b2c3d","blast":{"files":["src/codist/cli/main.py"],"modules":["ledger.cli"],"undeclared":["src/codist/cli/main.py"]}}
{"v":1,"seq":7,"at":"2026-10-19T14:18:20.000Z","type":"pass.end","pass":"break","checked":["diff","adjacent-tests"]}
{"v":1,"seq":8,"at":"2026-10-19T14:18:21.000Z","type":"pass.start","pass":"arch"}
{"v":1,"seq":9,"at":"2026-10-19T14:24:07.301Z","type":"finding","fid":"F-03","pass":"arch","severity":"p3","code":"ARCH_NAMING","object":{"kind":"symbol","id":"ledger.domain#fold_head"},"rule":"R3","locus":{"path":"src/codist/ledger/domain.py","line":41,"symbol":"fold_head"},"message":"fold_head 实际做的是 fold-up-to-head，名字容易误解","evidence":"domain.py:41","ac_refs":[]}
{"v":1,"seq":10,"at":"2026-10-19T14:25:00.000Z","type":"pass.end","pass":"arch","checked":["R1-R22"]}
{"v":1,"seq":11,"at":"2026-10-19T14:25:02.000Z","type":"review.end","verdict":"findings","counts":{"p0":0,"p1":1,"p2":1,"p3":1}}
```

### 2.3 人类可读版是派生物

`review.md` 由校验器从 `review.jsonl` 生成：按 pass 分组、按 severity 排序。**它不是真值，删了可再生**。评审者不手写 md。

---

## 3. p0–p3 口径（必须原文写进评审提示词）

| 级 | 定义 | 例子 | 对 accepted 的影响 |
|---|---|---|---|
| `p0` | 错误行为、数据损坏、安全，或核心验收完全没实现 | 事件链不校验 hash；归档段可被删 | **阻塞** |
| `p1` | 功能不正确、接线缺失、验收条目失败 | e2e 没跑通；consumer 没严格解析 | **阻塞** |
| `p2` | 有问题但可延后：边界未处理、错误分类缺失、性能隐患 | 半行截断没处理 | 不阻塞，记债，项目收口前必须清 |
| `p3` | 优化建议：命名、可读性、可选重构 | 函数名容易误解 | 不阻塞，归档可检索，可选派工 |

**裁决总纲：跨门槛原则**（三条边界共同的理由，写在提示词最前面）

> 当不确定落在**门槛不同**的两侧时，选**有门槛**的那一侧；门槛相同时，才按代价权衡。
> 一句话：**让不确定性落在看得见的一边**——可见的错误可以争、可以降；不可见的错误没人能纠正。

| 边界 | 门槛一样吗 | 判低的后果 | 选哪边 |
|---|---|---|---|
| p0 / p1 | 一样（都阻塞 accepted） | 只影响处理优先级 | p0 |
| p1 / p2 | **不一样**：p1 阻塞，p2 不阻塞 | 问题被推到"以后"，本轮照样过关 | **p1** |
| p2 / p3 | **不一样**：p2 有收口债务、p3 没有 | **没有门槛，永远沉底** | **p2** |

**给评审 worker 的三句话**（照抄进提示词）：

1. 按上面的总纲判：p0/p1 边界选 p0，p1/p2 边界选 p1，p2/p3 边界选 p2。
   判高了最多多一条可争的待办；判低了 p2 会滑成 p3、**永远沉底**——p2 有项目收口门槛，p3 没有。
2. 每条 p3 必须写清"改成什么会更好"，只写"不太好"的 p3 视为无效。
3. 不要为了凑数写 p3；也不要因为"反正不阻塞"就不写。

**p3 的唯一正当用途是"改了更好，但不改也对"。** 凡是"不改会留下问题"的，都不是 p3。判高不是问题（可以争、可以降），判低才是问题（没人看见、没有门槛）。

> 判高的代价由两道闸兜住：p0/p1 必须带**可复现证据或精确 locus**；worker 有权 dispute 一次，由裁判裁决。所以"一律往高判"不会变成噪声，只会让争议可见。

---

## 4. pass 2：越界改动怎么查（没有写集也能查）

写集已经取消，所以"非主要写集文件"改用一个**可计算**的口径：

```
changed   = git diff --name-only <base>..<commit>
declared  = 本任务 authority 所在模块的 path_prefix 下的文件
            ∪ 与本任务有 wiring 关系的模块的 path_prefix 下的文件
undeclared= changed - declared
```

判定规则：

| 情况 | 要求 |
|---|---|
| `undeclared` 非空 | pass 2 **必须**至少一条 finding 覆盖它（`blast.undeclared` 列出），否则 `E_REVIEW_BLAST_UNREPORTED` |
| 改动命中图纸 `forbidden[]` | 必须给出 p0 finding，否则 `E_REVIEW_FORBIDDEN_HIT` |
| 删除了 `tests/` 下的文件 | 必须给出 finding（p1 起） |
| 改了相邻模块的公开契约 | 必须给出 finding，并注明影响面 |

这条把"顺手改坏了别处"从"靠人看"变成了"没写就报错"。

---

## 5. 机器校验与 json

### 5.1 入口

```
{python} -m codist.review check reviews/RV-0007/
```

退出码 `0` pass / `2` reject / `3` 内部错误（**不产生 json**）。

### 5.2 `reviews/RV-0007/review.json`

```
{schema:"codist/review@1", review_id, dispatch_id,
 package{commit, hash}, rubric, checklist{source, hash},
 passes:[{pass, started_at?, ended_at?, checked[], findings[]}],
 findings:[{fid, pass, severity, code, object, rule?, locus, message,
            blocking:bool, blast?}],
 counts{p0,p1,p2,p3}, verdict, report_hash, validator{name,version}}
```

- `blocking = severity in {p0,p1}`。
- `report_hash` = `review.jsonl` 的原始字节 sha256。
- **确定性**：按 `fid` 排序、无时间戳、LF、无 BOM；重复校验字节一致。
- 失败不写 json。

### 5.3 码表（17 个）

| 组 | 码 | 触发 | fix |
|---|---|---|---|
| 结构 | `E_REVIEW_FILE_MISSING` | 目录里没有 `review.jsonl` | 建文件，第一条写 `review.start` |
| 结构 | `E_REVIEW_LINE_NOT_JSON` | 某行不是合法 JSON | 修该行；一条记录只占一行 |
| 结构 | `E_REVIEW_SEQ_GAP` | `seq` 不是 1..N | 重新编号，保持发现顺序 |
| 生命周期 | `E_REVIEW_NO_START` | 第一条不是 `review.start` | 在行首补 `review.start` |
| 生命周期 | `E_REVIEW_NO_END` | 没有 `review.end` | 三遍都结束后补 `review.end` |
| 生命周期 | `E_REVIEW_PASS_ORDER` | 三遍顺序不是 biz→break→arch，或重复/缺失 | 按固定顺序重跑并补记录 |
| 生命周期 | `E_REVIEW_PASS_UNCLOSED` | 有 `pass.start` 没有 `pass.end` | 补 `pass.end`，写清 `checked` |
| 生命周期 | `E_REVIEW_FINDING_OUTSIDE_PASS` | finding 落在 pass 之外或已结束的 pass 里 | 把该 finding 移到正确的 pass 段 |
| 内容 | `E_REVIEW_DUP_FID` | `fid` 重复 | 重新编号 |
| 内容 | `E_REVIEW_SEVERITY_INVALID` | severity 不是 p0–p3 | 按 §3 表重判 |
| 内容 | `E_REVIEW_PASS_FIELD_MISSING` | biz 缺 ac/req；break 缺 blast；arch 缺 rule | 补该 pass 的必填字段 |
| 内容 | `E_REVIEW_LOCUS_INVALID` | 路径非仓库相对，或不在本轮改动范围 | 改成本轮 diff 里的路径 |
| 内容 | `E_REVIEW_CODE_UNKNOWN` | finding code 不在闭集 | 改用闭集里的码 |
| 一致性 | `E_REVIEW_BLAST_UNREPORTED` | 有越界改动但没有对应 finding | 补一条 pass 2 finding，`blast.undeclared` 列全 |
| 一致性 | `E_REVIEW_FORBIDDEN_HIT` | diff 命中 `forbidden[]` 但没给 p0 | 补 p0 finding |
| 一致性 | `E_REVIEW_VERDICT_MISMATCH` | `verdict`/`counts` 与 findings 不符 | 重算 counts；有 p0/p1 时 verdict 必须是 `findings` |
| 输入 | `E_REVIEW_PACKAGE_MISMATCH` | `package.hash` 与 `review.requested` 不一致 | 用本轮的包重开评审 |

> 每个码必须带 `fix`，由 `tests/test_review_codes_have_fix.py` 强制（与图纸校验器同一套规则）。

### 5.4 finding code 闭集（12 个）

| 组 | 码 |
|---|---|
| 业务 | `BIZ_NOT_IMPLEMENTED`、`BIZ_AC_MISMATCH`、`BIZ_WIRING_MISSING`、`BIZ_WIRING_STRICT_PARSE_MISSING` |
| 破坏性 | `BREAK_UNDECLARED_FILE`、`BREAK_API_CHANGED`、`BREAK_TEST_REMOVED`、`BREAK_FORBIDDEN_HIT` |
| 架构 | `ARCH_LAYER_VIOLATION`、`ARCH_GOD_TYPE`、`ARCH_DUPLICATE_TRUTH`、`ARCH_NAMING` |

闭集之外一律 `E_REVIEW_CODE_UNKNOWN`——不让评审自己发明分类。

---

## 6. p3 的一生

1. **记录**：p3 是 finding，不是便条；写进 `review.jsonl`，进账本，`blocking:false`。
2. **不阻塞**：有 p3 也能 `accepted`。
3. **归档可检索**：报告留在 `reviews/RV-0007/`（进 git）；`codist findings --severity p3 --open` 可跨评审查。
4. **可选派工**：你要求时，督导发 `polish.requested{scope:"all"|"selected", findings[]}` → 出新图纸 revision（加 fix 任务）→ 校验 → 派工 → 修完发 `finding.resolved`。

> 这样 p3 既不会淹没缺陷，也不会被静默丢掉。

**p2 的牙齿**：`codist findings --severity p2 --open` 是收口前的债务清单，必须清零。p2 只有两条出路——被修（`finding.resolved`），或被你显式豁免（`operator.override`，带理由）。没有"自动降级成 p3"这条路径。

---

## 7. 与账本的接口

| 事件 | payload |
|---|---|
| `review.requested` | `review_id, dispatch_id, package{commit_range, files[], commands[], drawing_task_hash}, channels[], rubric, checklist{source,hash}` |
| `review.received` | `review_id, dispatch_id, verdict, counts, findings[{fid,severity,code,object,rule?,locus,message,blocking}], report{path,sha256}` |
| `polish.requested` | `scope, findings[], by, capability_ref?` |

- `report.path` 指向 `reviews/RV-0007/review.json`，**必须已提交进 git**。
- 账本只存 findings 的结构化摘要与报告哈希，不存报告正文。
- `package.commands` 与报告里的路径同样必须可移植：命令用 `{python}`，路径用仓库相对 POSIX（见 `reqdiscuss/codist/REQUIREMENTS.draft.md` §3.4）。

---

## 8. 已定（2026-10-19 第二轮）

| # | 问题 | 决定 |
|---|---|---|
| 1 | 评审者能否跑只读命令 | **能**；白名单写在 `package.commands`，越界命令不算检查证据 |
| 2 | 三遍是否设最短时长 | **不设**；只记录时间，强制时长会诱导磨洋工 |
| 3 | `fingerprint` 谁算 | **督导**在摄入时算，评审者不填 |

fingerprint 公式（机器无关）：

```
fingerprint = sha256("v1\n" + code + "\n" + repo_relative_path + "\n" + symbol)
```

- 路径是**仓库相对 POSIX**；不含行号（行号会漂）、不含时间、不含机器名。
- `symbol` 为空时用空串，**不许拿行号代替**。

## 9. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-19 | 初稿：三遍串行、review.jsonl、p0–p3 口径、越界检测、17 码、p3 生命周期 |
| 2026-10-19 | 三条待确认落地：评审可跑只读命令、不设最短时长、fingerprint 由督导算；命令改 `{python}` |
| 2026-10-19 | 修正 p2/p3 边界：拿不准一律判高（p2），不再判低；补 p3 的正当用途与判高闸门 |
| 2026-10-19 | 补 p2 的牙齿：`findings --severity p2 --open` 为收口债务清单，只能被修或被 operator.override 豁免，不许自动降级 |
| 2026-10-19 | 补裁决总纲「跨门槛原则」：不确定时选有门槛的一侧，含三条边界对照表 |
| 2026-10-21 | 修正架构纪律的归属：不再是"工具内置 23 条"，改为**每个项目自己确认**的清单，22 条只作推荐基线；新增 §1.3，pass 3 的 `rule` 只引用已确认清单里的编号 |
