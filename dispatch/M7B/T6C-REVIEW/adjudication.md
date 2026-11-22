# 对 astra-r1 两条 P1 的裁决（督导）

评审原文：`dispatch/M7B/T6C-REVIEW/astra-r1.md`。裁决日期 2026-11-23。两条 P1 均**驳回**，理由如下；剩下 1 条 P2 已派 worker 修。

---

## P1-1 `drawings/DRW-0022.md:3729`（X-06 的 `assert` 随 C-19 改写）→ 驳回

**驳回理由**：X-06 不是独立字段，它带 `kind: "machine"` 与 `run: "C-19"`（`drawings/DRW-0022.md:3723`–`3729`），是**绑定到 C-19 这条命令**的机器验收项。C-19 的 `cmd` 一旦改成 `tests.test_gate_decoupling.DebtDue.test_c3`，X-06 的 `assert` 若仍写「真实 M7B 的 `closure check` 退出 0」，就变成「验收项声明的事实」与「它实际调用的命令」不一致 —— 这正是 rev1 出问题的那种错位（`closure check` 在本里程碑内跑自己 = 自指，被 `_is_self_closure_run` 拒绝）。

按评审建议「恢复 X-06 对真实 M7B 外部终验的要求」，只有两种实现：①保留旧文案而 `run` 仍指 C-19 → 验收项说谎；②把 X-06 的 `kind` 改成 manual/external → 需要 `why/judge/due` 三件套（见 `E_PRD_CONTRACT_DEBT` 对 manual 的既有要求，`prd/PRD-0001.md` AC-02 的债就是这个），属于结构性改动，远超「修 C-19」的范围。两者都比现状差。

**真实 M7B 收口门去哪里了**：它是**外部终验第 9 道**，由督导在收口后独立运行并留证 —— `dispatch/M7B/T6C/gates/09-closure.json`（`gaps=0, closed=true, event_digest_matches=true`）。设计文档 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md:258` 的第 9 道正是这条命令，它从来不是图纸内的机器证据。rev2 的 C-19 `do` 已写明「M7B 本体 closure check 由外部终验独立运行」（`drawings/DRW-0022.md:3607`），语义完整。

**结论**：rev2 对 X-06 的改写是**唯一自洽形式**，属于「一次语义修复的必须连带」，不是额外扩范围。不改。

---

## P1-2 `dispatch/M7B/T6C/gates/01-full-suite.out:41`（14 处本机绝对路径）→ 驳回

**驳回理由**：`src/codist/portability.py:29` 定义 `EXCLUDED_PREFIXES = ("dispatch/", "reqdiscuss/")`，扫描集是 `git ls-files` **排除这两个前缀**。`dispatch/**` 存放的是派工回执与真实命令输出，排除它就是让「原始输出的本机路径」有合法去处；否则每一份含命令输出的回执都要逐条申请豁免。实测 `python -m codist.portability check --all` 在本提交上 **exit 0（清理 0 处，冻结 74 处）**，与此一致。

AGENTS.md 的「仓库内不写机器路径」约束的是**被扫描的集合**（`src/`、`docs/`、`prd/`、`arch/`、`drawings/` 等），`dispatch/**` 的输出归档按工具定义不在其内。为迎合这条误读去手改一份证据文件，会让「归档输出 = 当时真实输出」不再成立，代价大于收益。

**结论**：不改归档文件。

---

## 已采纳

`[P2] src/codist/closure.py:40`：`>1.5x` 与 3454 tests 已失真 —— 采纳，派 `dispatch/M7B/T6C-FIX1` 修注释（不动常量、不加行数）。
