## 总结

**P0=0 / P1=5 / P2=1。ARCH-0001 rev20 不能签字注册。** r1 的 8 条 P1 中，4 条关闭，4 条未关：minimal 的推进门、时钟扫描范围、旧债审批、实际层依赖。另发现 1 条新 P1：ARCH 已经返回的拒绝码，图纸校验器却不认识。

已独立复算候选：104289 字节，文件 SHA-256 为 `2bbce66c…`，`arch_hash` 为 `546f9ec6…`，无 `confirmation`。只读检查得到 **0 阻塞、19 告警**；启用占位检查后，唯一阻塞为 `E_PLACEHOLDER_MISSING`，与 `dispatch/C4/run/03-arch-check-after.out:72` 一致。下表区分了本次只读探针与 worker 的双入口收据；未执行注册、重建或全量测试，未写文件。

## r1 P1 逐条复核

| 编号 | 关掉了？ | 证据 | 残留问题 |
|---|---|---|---|
| P1-1 | **部分，未关** | `src/codist/arch_contract.py:44`；`dispatch/C4/run/02-gate-probes.out:17`。实测 4 组件、缺理由、两部署、有并发全部拒；合法 minimal 和真实 standard 均放行。 | 这是 ARCH 字段门。r1 要求的是“项目已选 minimal，但权威记录缺失或不符”时，**里程碑确认和出图都拒**。worker 明确未改下游，不能用字段负例替代推进负例。见 `dispatch/C4/review-r1.md:59`、`dispatch/C4/report-r4.md:16`。 |
| P1-2 | **已关** | `src/codist/arch_evidence.py:22`、`src/codist/arch_contract.py:83`。只读实测：`dispatch/` 和大写 `DOCS/` 冒充 code 均报 `E_ARCH_EVIDENCE_KIND`；显式 docs 报 `E_ARCH_PLAN_ONLY_CLAIM`；清空现状报 `E_ARCH_EVIDENCE_MISSING`。 | 正例也成立：同一真实文件 `docs/plan.milestones.json` 声明为 artifact 即通过。见 `dispatch/C4/run/02-gate-probes.out:34`。 |
| P1-3 | **已关** | `src/codist/arch_drivers.py:19`。独立探针确认空数组报 `E_ARCH_DRIVER /drivers`；`dispatch/C4/run/07-pair-through-entry.out:3` 记录同时删冲突规则后两入口同码、零事件、零快照。 | 无。 |
| P1-4 | **部分，未关** | 独立扫描得到 53 个模块：含 `prd`，不含 `drawing_task`。9 条例外都有理由；缺失导入、缺理由、过期均拒。见 `dispatch/C4/run/05-clock-scan.out:1`、`dispatch/C4/run/05-clock-scan.out:12`。 | 真实路径 `drawing_checks` 调用 `check_task_contracts`，仍能走到两处 `date.today()`，而扫描不看它。见 `src/codist/drawing_checks.py:149`、`src/codist/drawing_task.py:61`、`src/codist/drawing_task.py:379`。**ctx 未注入记 G-3 是如实披露，不等于这条静态门已关。** |
| P1-5 | **已关** | 缺目录、空目录、只有 `__init__.py` 均拒，见 `dispatch/C4/run/06-module-completeness.out:6`。另在内存中令 `iterdir()` 抛 `PermissionError`，实得 `E_ARCH_MODULE_UNREADABLE /modules`，见 `src/codist/arch_model.py:60`。 | 无；不可枚举也不会让全 planned 块通过。 |
| P1-6 | **部分，未关** | 逐项对照 HEAD：46 项仅 `ownership.py` 按要求保留历史上限；`arch_register` 为 470→493、`arch_schema` 为 482→483。增长须有足额审批；`current_rev > due` 且仍超 400 即拒，审批不能盖过到期。见 `dispatch/C4/run/10-ratchet-baseline.out:3`、`src/codist/arch_review.py:286`。 | 机器规则与收据一致；`ownership.py` 的 **审批权限依据**不成立，见下。 |
| P1-7 | **部分，未关** | `code_registry` 归 `tooling/cli` 有出向依赖依据：它确实导入 `closure`、`milestones`、`plan`。两处 domain 读盘和缺少真实源码越层门也已分别挂 `supervisor/M3`。见 `src/codist/code_registry.py:34`、`arch/ARCH-0001.md:1686`、`arch/ARCH-0001.md:2421`。 | 漏核调用方：`drawing_checks`（service）和 `review_channel`（io）都导入现在标作 cli 的 `code_registry`。另有新增的 `arch_clock`（io）导入 `drawing`（cli）。三条边都违反候选自己的规则；“将来做扫描”没有登记这些具体违反。见 `src/codist/drawing_checks.py:27`、`src/codist/review_channel.py:74`、`src/codist/arch_clock.py:42`、`arch/ARCH-0001.md:347`。 |
| P1-8 | **已关** | 对照 `arch/ARCH-0001.rev19.md:630`、`arch/ARCH-0001.md:2407`：G-2 是 ADR 接线 S2/A5，G-3 是 ctx 迁移 S3/M3，保留 V5 原 M2 已逾期。 | 机器块六个切片确为 S1–S6，依次 A4、A5、B2、B3、B5、M3，不是把 T 目标改名。见 `arch/ARCH-0001.md:2444`。 |

原 **P2-1 已关**：`register_file` 的成功和拒绝结果均带独立 `warnings`，告警不改变 `ok`；见 `src/codist/arch_register.py:400`、`src/codist/arch_register.py:478`。原 **P2-2 已关**：收据已改为 JSON 分栏、旧 `09` 为 23 项通过且 exit 0；见 `dispatch/C4/receipt.md:16`、`dispatch/C4/run/08-json-split.out:2`、`dispatch/C4/run/09-target-tests.out:4`。

## 三个额外判断

1. **`ownership.py`：越出已出示的授权范围。** HEAD 和候选均为 1207 行，本轮增量是 **0**；898→1207 是历史债。派工文写的是“允许本轮增长”，配置却将旧债记成 `by: operator` 的获批增长，rev20 只告警。rev19 已明确记载旧债逾期。不能仅把 `by` 换成 `supervisor`：除非有该角色结转旧债的独立授权，否则只是换署名。见 `dispatch/C4/prompt-r4.md:45`、`arch/ratchet.json:155`、`arch/ARCH-0001.rev19.md:534`、`dispatch/C4/run/10-ratchet-baseline.out:29`。
2. **不要求先认领 14 条 REQ，但不能整体接受 19 条告警。** 已比对 rev19 与 rev20，组件 `req_refs` 并集未变；规范明确“未被任何组件承载只告警”，而且这 14 条已有逐项清单、owner 和 M7 期限。预算未校准也可保留为告警。4 条增长告警中，不能接受的是把 `ownership.py` 历史债算作本轮获批；这与 REQ 覆盖无关。见 `src/codist/arch_schema.py:298`、`arch/ARCH-0001.md:578`、`dispatch/C4/report-r4.md:8`。
3. **事件封套 `@3`、快照内容 `@4`：仍然成立。** 生产者明确写 `@3` 封套；账本要求该封套有快照，快照和影响面消费者仍按 `@3` 识别。测试分别断言事件为 `@3`、落盘快照解析为 `@4`。见 `src/codist/arch_register.py:458`、`src/codist/ledger_core.py:681`、`src/codist/arch_impact.py:820`、`tests/test_arch_register.py:97`、`tests/test_arch_register.py:104`。

## 新发现

- **P1：新增拒绝码未进入图纸消费的权威码表。** 独立调用 `is_known_reject_code`，`E_ARCH_MODE`、`E_ARCH_MINIMAL_LIMIT`、`E_ARCH_MINIMAL_WAIVER` 全部返回 `False`，对照码 `E_ARCH_MODULE_UNREADABLE` 返回 `True`。结果是图纸引用真实 minimal 拒绝码作负例，会反被 `E_WIRING_NEGATIVE_CODE_UNKNOWN` 拒绝。见 `src/codist/arch_contract.py:46`、`src/codist/code_registry.py:63`、`src/codist/drawing_checks.py:1628`。
- **P2：注册文本 CLI 在 API 分栏后丢失告警。** 注册成功分支的注释要求打印 warning，实际仍只打印 `findings`；失败的文本分支也只读 `findings`。JSON 不受影响。这是返回契约变更造成的用户可见回归，不是原 P2-1 未修。见 `src/codist/arch_register.py:258`、`src/codist/arch.py:88`、`src/codist/arch.py:98`。

## 最小修复面

1. 让里程碑确认、出图共用同一份 minimal 选择及豁免判定，分别证明缺记录和记录不符时拒绝，standard 不受影响。
2. 将实际执行的 `drawing_checks → drawing_task` 纳入时钟扫描；两处历史回退逐点注入或登记有期限的例外，ctx 整体迁移仍留 G-3。
3. 为 898→1207 取得明确覆盖旧债结转的授权，保留原逾期事实；拿不到就撤掉该审批，让 rev20 报阻塞。
4. 调整共享码表与时钟种子声明的位置，消除已定位的 service/io→cli 依赖；用实际导入关系验证，不只改层标签。
5. 把三条 minimal 拒绝码登记到权威分表，用 ARCH 的真实输出通过一次图纸负例校验；注册文本 CLI 同步打印 `warnings`。
6. 修复后重算候选哈希，针对新字节重新评审，再办理签字和评审记录；不要沿用本轮候选的收据。