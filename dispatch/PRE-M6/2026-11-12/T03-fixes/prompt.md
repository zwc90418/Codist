# 任务 A：PRE-M6 修补三件（一条失败测试 + 两个 RUN6 暴露的真缺陷）

仓库 `F:\codist`，当前 HEAD `bd9ebf8`。三件事都是**已定位**的，按顺序做；每件事各自可独立
复跑验证。不要顺手改别的东西。

## A1 唯一一条失败测试：rev17 评审记录夹具（P0，先做）

```
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0   (report["machine"]["failed"])
```

machine 明细（督导已复现）：`{"id": "drawing.scope_refs", "status": "fail",
"detail": "DRW-0018 的 scope.req_refs 指不到 PRD 条目"}`。

根因：`tests/test_review_record.py::test_real_root_with_real_record_has_zero_findings` 在临时根里
把 `prd/PRD-0001.md` 换回 **rev17 快照**，再整份 `copytree(ROOT / "drawings")`，只
`ignore_patterns("DRW-0014.md", "DRW-0015.md", "DRW-0016.md", "DRW-0017.md")`。
`DRW-0018`（rev3，`@7`，scope 认领 REQ-124/125/126，pin PRD rev30）同样是 rev17 之后的世界，
rev17 里没有那三条 REQ，于是判红。

修法：把 rev17 之后的新图排除在临时根之外。**优先按事实过滤**（例如只保留 pin 的
`prd.rev <= 17` 的图），因为「每加一张新图就往 ignore 列表里塞一个文件名」会一直烂下去；
如果按事实过滤会牵连别的断言（注册表、hash、文件数），退回把 `DRW-0018.md` 加进
`ignore_patterns` 也行，但要在收据里说明为什么选它。不许改 `codist.evaluate`、不许动
`drawings/`、`prd/`、`ledger/`、`REVIEW-DEBT.json`、不许把 `assertEqual(..., 0)` 放宽。

## A2 `REF_TOKEN` 只认两位编号，三位编号被误判悬空（P1，RUN6 实测暴露）

`src/codist/checklist.py:41` 是 `REF_TOKEN = re.compile(r"(?:REQ|AC|DEC)-\d{2}")`，第 115 行用
`fullmatch`；而 `src/codist/prd_schema.py:56` 早就是 `AC-\d{2,3}`，PRD 里已有 `AC-101…AC-164`。
结果是图纸的 checklist 只要引用 `AC-101/106/107/108` 就被判 `E_CHECKLIST_DANGLING`。
RUN6 的冷启动 agent 因此被迫绕开这些引用（它自己的图就被误报过）。

要做的：

1. 让 checklist 的编号识别与 `prd_schema` 同一口径：**优先直接复用
   `prd_schema.AC_ID_PATTERN` 那一个字符串**，不要在两处各写一份 regex（R4 单一事实来源）；
   `REF_TOKEN` 接受 `REQ-/AC-/DEC-` + 2–3 位数字。
2. 顺带核 `checklist.py:1177` 的 `AC_ID_PATTERN.fullmatch(ac_id)`（manual 记录的 ac_id）
   是否也要同样的三位支持——它现在用的是本模块的 `AC-\d{2}`，与 A2 一起改。
3. 加测试（`tests/test_contract_checklist.py` 里加 case，或同名新类）：
   - 正例：checklist 引用 `AC-101`、`REQ-100`、`DEC-16` 时不报 `E_CHECKLIST_DANGLING`；
   - 反例：`AC-1`、`AC-1234`（超三位）、`AC-abc` 仍被拒；
   - manual 记录用 `AC-101` 合法。
4. 不许放宽「引用必须能解析到真实 AC/REQ/DEC」这条判据本身——只改编号位宽。

## A3 skill 说 `full` 会跑证据命令，实际不跑（P2，文档）

`skills/codist-flow/SKILL.md:143` 写「`full` 会跑证据命令并通过后才落产物」。冻结代码里
`codist.drawing check --stage full` **不执行任何 steps 命令**（证据执行在收口阶段）。改成如实描述：
`full` 校验结构、签名、六项检查器与注册门，**不执行证据命令**；证据命令的执行与逐 case
留痕属于收口。措辞要短，不要顺手重写整节。

## 证据与交付

```bat
py -m unittest tests.test_review_record -v
py -m unittest tests.test_contract_checklist -v
py -m unittest tests.test_m5c_rules -v
py -m codist.drawing check drawings/DRW-0018.md
py -m unittest discover -s tests -t .
```

期望：前四条 exit 0；全量 **2494 + 新增 case 条数**、**0 失败**。若全量条数变化与新增 case
数不符，说明动到了别的测试，要解释。

- 收据：`dispatch/PRE-M6/2026-11-12/T03-fixes/receipt.md`（结论先行、逐条命令+退出码、
  三件事各自的改动清单与判据、未能证明的事项）；
- 报告：`dispatch/PRE-M6/2026-11-12/T03-fixes/report.md`（`STATUS: done` 开头，≤1 屏：
  失败数、全量条数、三件事是否都成立、自评审最终 P0/P1/P2）。

## 自评审

codex 只读评审一轮（评审者**不许跑测试套件**）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/2026-11-12/T03-fixes/codex-r1.md -
```

题目：① A1 的过滤判据会不会把该测的图漏掉；② A2 是否只改了位宽、有没有放宽解析；③ A3 是否
与实际行为一致；④ 新增 case 是否真能失败（把修复回退后应红）。P0/P1/P2 修完复审
（`codex-r2.md`），P3 记下。不要自己 `git commit`。
