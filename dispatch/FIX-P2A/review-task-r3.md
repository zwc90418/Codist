# FIX-P2A 第 3 轮只读复审

你是同一任务的**只读**复审者。只读本仓文件、不跑测试套件、不修改任何文件；
结论写到 stdout（由 `codex exec -o dispatch/FIX-P2A/codex-r3.md` 落盘）。

## 上一轮结论与已做的修法

`dispatch/FIX-P2A/codex-r2.md` 给出 `P0=0 P1=0 P2=1 P3=0`，唯一 P2：

> 类型过滤发生在校验之前，@2 报告的 `type=""`、`custom` 或未知字符串会被五类
> `review check` 全部跳过并返回 0；`.report.md` 与 `.review.json` 两条路径都有此问题。

本轮修法（`src/codist/review.py`）：

- `_report_findings` 与 `_record_findings` 的 @2 分支都改成：只有
  `review_schema.is_supported_type(declared) and declared != artifact_type` 才按类型
  过滤；`custom` / `""` / 未知值**不跳过**，交给 `validate_report` 的 `check_type` 拒。
- `tests/test_worker_contract.py::ReviewEntry.test_c2` 新增两条 CLI 回归：
  `*.report.md` 的 `type="custom"`、`*.review.json` 的 `type=""` 都必须 exit 2
  （分别命中“不支持”与 `/type`）。
- 辅助证据 `run/07-review-check-five.out`：根目录五类 `review check` 均 exit 0
  （不是改完只跑单测就宣称通过）。

## 需要你复核的

1. r2 的 P2 是否真的修掉；是否还有别的“非法 type 被过滤洗白”的入口。
2. 合法但不同 type 的 @2 记录仍应跳过（五类 check 互不误报）；三种非法值
   （`custom` / 空 / 未知）必须 exit 2。
3. AC-152 c1–c5 与「已收口图不追溯」是否仍成立；三个夹具退出码仍为 2/2/2/0。
4. 证据：`run/01` … `run/07`、`run/03b`、`run/gates.log` 的 sha256 与文件一致；
   `run/04-unittest-all.out` 只剩指定那条 P2 债红；`report.md` 仍不存在。
5. 硬规矩：范围、不伪造、不删旧测试、不 Git（复审者本人也不要跑 Git）。

## 输出格式

先给结论行：`P0=<n> P1=<n> P2=<n> P3=<n>`。
每条 finding 写成 `[P0|P1|P2|P3] file:line 一句话` 并给可执行修法；没有就写 0。
P3 只记录、不阻塞。不要跑测试套件。
