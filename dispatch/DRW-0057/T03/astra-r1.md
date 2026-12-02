VERDICT: fail  
COUNTS: P0=1 P1=6 P2=0 P3=0

FINDINGS
- [P0] `src/codist/closure_debt.py:196` — 没跑过检查也能判为 `cleared`。实现从提交者写的 JSON 读取 `outcome`、`exit_code` 和 `check`，对 `source` 只验字节哈希，不核其内容或签发来源。`tests/test_m10_debt.py:119` 正是手写一行 `offline command: exit 0` 来销账；换成失败输出并同步更新引用哈希，判据仍成立。这同时击穿 c2 和 c4。应只消费可信执行器或有权验收方签发、绑定本债与输入快照的结果，并增加“失败原证、引用哈希全对，仍拒绝”的反例。
- [P1] `src/codist/closure_debt.py:178` — 四笔分别有文件，不等于操作员分别授权。`by="operator"` 或以 `operator@` 开头的自报字符串即可通过；`tests/test_m10_debt.py:107` 没有任何操作员动作便生成全部授权。应逐笔核验有权主体签发的授权事件或签名，绑定债 ID、原行哈希、理由和 M10 目标；同一提交者改写四份、各份哈希都正确，也必须拒绝。
- [P1] `src/codist/closure_debt.py:205` — REQ-188 裁决没有绑定到**本笔债实际触发的门禁和制品**。代码把事件与处置 JSON 自报的 `artifact`、`code` 互比，没有从债或原 finding 独立取得期望值。`tests/test_m10_debt.py:125` 用 `{"fixture": key}` 当制品，仍可构造通过的裁决。应从实际 finding 解析制品、版本、哈希和门禁码，再匹配事件；增加“另一笔债的有效裁决首次被用在本债”反例，不能只防重复使用。
- [P1] `src/codist/closure_debt.py:214` — REQ-185 分支把非空 `review_id`、`decided_by`、`capability_ref` 当作独立性质评审和豁免授权，没有解析这两次决定。`tests/test_m10_debt.py:56` 还替换了整个 `verified_events()`，使未经过真实账本契约的豁免及 `@2` 裁决都能进入成功路径；当前裁决形状仍要求 `fid/verdict/reason`（`src/codist/ledger_shapes.py:217`）。不把 M10B 尚未实现算作 T03 的缺陷，但不能据此认定“三种合规凭证可判”。应消费权威校验结果；前件未接通时保持阻断，用真实读者验收合法事件及缺第二次授权的反例。
- [P1] `src/codist/closure_debt.py:309` — 缺整本账时，无法确认的到期条件会被当成未到期。真实读者对缺失账本返回空事件（`src/codist/ratchet_inputs.py:151`）；随后 `closed` 为空、`arch_rev` 为 `None`。依靠已收口里程碑或旧 ARCH 版号判到期的债因而可能被跳过，违反 c2 的“漏一项即拒”。应要求可验证的收口账本及必要基准事件；用删除账本后仍有此类原债的夹具断言拒绝。
- [P1] `tests/test_m10_debt.py:55` — c3 全程替换 `_frozen`。生产代码即使改为“Git 对象不可读时拿活表顶替”，现有批量顺延测试仍会绿。应保留现有三表改期反例，另让真实 `_frozen` 走成功读固定对象、对象缺失但活表齐全两条路径，后者必须非零退出。
- [P1] `tests/test_m10_debt.py:178` — “逐条”测试只遍历实现自己返回的 `dispositions`；例如实现漏掉 manual 债，只要其他表仍覆盖三种状态，用例就不会检查漏掉的那笔。c4 也从生产常量生成急债夹具，再与同一常量比较（`tests/test_m10_debt.py:29`、`tests/test_m10_debt.py:219`）。应在测试中独立列出应处置键及 `AC-40/43/46/47`，先断言集合完全相等，再逐笔移除凭证并断言**总出口非零**。

CHECKED
- c1：真实调用了 `prd.main(["check", …, "--now", …])`，非零结果不能被处置凭证覆盖；测试有跨日变红、修复变绿、分别删除 PRD 基线与三张 ARCH 表并核 `E_FIELD_MISSING` 的断言。依据：`src/codist/closure_debt.py:295`、`src/codist/closure_debt.py:316`、`tests/test_m10_debt.py:152`。核到的是**传入日期**；没有把预查或夹具日期认作实际收口。
- c2：直接读取冻结 Git 对象，数得历史 `placeholder` **46** 条；实现对它们只验日期和整行原状，未重跑。`debt_sha256` 实际是 **UTF-8** JSON、键排序、紧凑分隔符、不转义 Unicode。依据：`src/codist/closure_debt.py:53`、`src/codist/closure_debt.py:238`、`src/codist/closure_debt.py:253`。普通债虽有删凭证、改一字节反例，但不能证明清偿事实及逐条完整性。
- c3：**实现有固定锚，测试没锁住锚。** `src/codist/closure_debt.py:19` 固定完整对象 ID，`src/codist/closure_debt.py:57` 使用 `git --no-replace-objects show`，读取失败即拒，无活表回退；`src/codist/closure_debt.py:258` 在判断是否到期前比对旧、新 `due`。`tests/test_m10_debt.py:198` 确有三表同时移到未来仍被拒的断言。
- c4：已覆盖逐笔缺授权、仅有顺延无处置、缺理由或目标、串用另一笔授权、仅有普通裁决；未证明签发者有权，也未证明另件真实清偿。依据：`src/codist/closure_debt.py:269`、`tests/test_m10_debt.py:212`。
- 施工证据：`dispatch/DRW-0057/T03/console.log:6819` 记录了四次隔离执行为 `0/False`；同一日志 `:6881` 记录了当时预查为 `2/0/46`。**这不是当前树的完整阻断清单**：现表还包含冻结对象中没有的 `DRW-0057 rev1`，目标为 `M10A`（`reviews/REVIEW-DEBT.json:1046`），且当前处置索引不存在。按实现它也应阻断。本次未运行测试套件或收口命令。

READONLY
- 写账本／写文件／注册路径：**无**。业务入口只走 PRD `check`、Git 对象读、源表及证据读、已验证事件读，最后输出到 stdout；依据 `src/codist/closure_debt.py:57`、`src/codist/closure_debt.py:158`、`src/codist/closure_debt.py:290`、`src/codist/closure_debt.py:327`。`tests/test_m10_debt.py:94` 比较了调用前后夹具内全部文件路径与字节；该断言不覆盖被 mock 的 Git 和账本读者。

SCOPE
- 可归属 T03 的施工改动与允许清单：**一致**。新建 `src/codist/closure_debt.py`、`tests/test_m10_debt.py`、`docs/M10A-debt-reconciliation.md`、`dispatch/DRW-0057/T03/report.md`；修改 `src/codist/plan_inputs.py`。未发现 T03 修改既有测试、放宽其断言或新增 `skip`、`expectedFailure`、`xfail`。未将两项已知仓库红项计入本次判定；静态核对未发现可归因于 T03 的其他既有测试回归。

COUNTS-TABLE
- `src/codist/closure_debt.py`：**332** 行；`tests/test_m10_debt.py`：**239** 行；`src/codist/plan_inputs.py`：**230** 行。已用逐行读取和原始字节 `splitlines()` 复算；直接读取 HEAD blob 也是 **230** 行，净变化 **0**。