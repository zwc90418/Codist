# DRW-0019 rev4 只读自评审（第 3 轮）

第 2 轮评审（`dispatch/DRW-0019/rev4/codex-r2.md`）结论：**fail，P0 0 / P1 2 / P2 2**。
本轮只读复审这四条是否修掉，并回归六条判据。仍然：不改文件、不跑测试套件、不跑
`drawing check`/`amend`。

工作区：`F:\codist`。对象：`drawings/DRW-0019.md`（rev4 候选，`--stage list` 已 pass，
`audit` 0 findings）。rev3 备份：`dispatch/DRW-0019/rev4/tmp/DRW-0019.rev3.md`。
前两轮原文：`codex-r1.md` / `codex-r2.md`；缺口提议：`propose.md`。

## 第 2 轮的 P1 与修法

**P1.1（W-08 仍复用语义不匹配的码）**：`E_STEP_CMD_UNRESOLVED` 是图纸步骤命令的语义。
修法：W-08 改成 `codist.doctor --skills --root tests/fixtures/skills/over-limit` →
`E_FIELD_OUT_OF_RANGE`。负例输入是“skill 片超过 200 行 / 路由超过 50 行”，码的登记
语义就是“长度、条数或取值范围”越界，字面成立。SKILL_DRIFT 本身没有已登记码，改由
C-11 的清单测试证明，并写进 `propose.md` 的 `E_SKILL_DRIFT`。

**P1.2（W-02 把业务拒绝绑到结构码）**：`E_REVIEW_DEBT_SHAPE` 是 `codist/review-debt@1`
的字段/类型/结构错误。修法：W-02 的负例改为“p2 欠账记录缺 `owner`/`due`（或 status 不在
闭集）”，即**欠账记录形状**反例，`E_REVIEW_DEBT_SHAPE` 字面成立；“合法 p1/p2 未关闭 →
收口拒绝”的业务规则改由 C-06 原样执行的 PRD `verify.cmd`
（`-m unittest tests.test_review_closure`）证明，不再由产品负例冒充。`propose.md` 新增
`E_REVIEW_DEBT_OPEN`。

## 第 2 轮的 P2 与修法

**P2.1（W-04 的 `E_TYPE_MISMATCH` 需字段级类型错）**：W-04 的夹具改成
`tests/fixtures/review-channel/config-type`，`negative_case` 点名
“`reviewers.json` 的 `channels` 是对象（期望数组）或 `priority` 是字符串（期望整数）”；
该负例只证明类型拒绝，合法配置之间的复用漂移由 C-04 测试证明。

**P2.2（D-06 与 DRW-0016 T07 重叠）**：删除 T02 的 D-06（不再声称 T02 交付
`src/codist/review.py`）。改为：`review#main`（T07）保有命令解析、type 与能力表权威；
T02 只提供 `review_channel#probe/backoff/reuse`，由 T07 的 `run`/`tick` 调用。§4.1 把
`--root` / `--artifact` 明确写成 **T07 侧必须满足的消费前置**（不是本图的修改权）：
前置不满足则施工停住、由 DRW-0016 侧 repair，T02 的步骤保持红。`propose.md` 增了这条
决定项。入口 `created_by=T02` 保留，因为 REQ-113 的属主按 wiring 落点判，并已在正文
写明“不表示 T02 创建 review CLI”。

## 请判

1. 这四个修法是否真的把 r2 的四条修掉？还有没有别的负例是“近似码”？
2. W-02 / W-08 这种“窄码只证字面拒绝，业务面交给测试”的处置，是否可接受？如果不，
   请指出还缺什么，以及是否只能靠 `propose(repair)` 承接。
3. D-06 删除后，T02 与 T07 的分工、消费前置是否已写清？有没有新的归属漏洞
   （例如入口 `created_by`、`E_ENTRY_RELABELED`、`E_ENTRY_CREATOR_*` 的语义）？
4. 回归六条：真实产品面 / 负例码 / covers / manual-file 隔离 / 不可变项 / 步骤与残留。

## 输出格式

同前两轮（`VERDICT` + P0/P1/P2/P3 计数 + 分节 + 已核对项），位置到文件 + § 或 JSON
path；没有发现写 0。
