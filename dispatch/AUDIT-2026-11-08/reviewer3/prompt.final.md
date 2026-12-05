你是**独立评审者**（第三轮），与 PRD 作者不是同一侧。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer3`。

`F:\codist\prd\PRD-0001.md` 从 rev24 改成了 **rev25**。这一轮**没有改任何一条旧需求**，只做两件事：

1. **换验收的表达方式**：`verify` 新增 `cases` 形态（可选 `setup` + 若干条 case，每条有唯一编号、可移植 `cmd`、整数 `expect_exit`），`criterion` 必须逐字点名每个 case 编号。AC-132…AC-138 从「一条命令一个退出码」改写成带 case 编号的双向判据；新增 REQ-115/AC-139（契约本身）与 REQ-116/AC-140（收口按 case 逐条执行、逐条留痕）。
2. **收掉一处冲突**：REQ-114 改成「下游认的是它自己引用的那一版注册登记」，图纸按自己钉住的版本取 hash（REQ-37 保留），历史图纸不因 PRD 升版失效；只禁止把未注册工作稿当上游事实。

## 上一轮的 8 项（判它们关没关，不要默认作者说的都对）

- RV-11（P1）REQ-109 四角色契约不完整：实际签署者 / 授权代签者 / 写账本 validator / 只读校验者。
- RV-12（P0）AC-132 用 `prd check`，而 `prd check` 从不调用评审门（只有注册路径调）——验收测的是空气。
- RV-13（P0）AC-134 只验既有账本的形状闭集，没有任何"事件真的被写入"的断言。
- RV-14（P1）AC-135 单次 `confirm --resign` 只判退 0，没有摘要、历史与幂等的观察面。
- RV-15（P0）AC-136 只有"缺 src 判不出就拒"的负例，缺"声明足以判定时放行"的正例。
- RV-16（P0）AC-137 缺"声明了没覆盖 / 覆盖了没声明"两向，且没判 `is_new` 是否绕过属主。
- RV-17（P0）AC-138 用 `milestones check`，按合同它不读账本，判不出 pin 陈旧。
- RV-18（P0）REQ-114 把"下游消费点"扩到派工/收口，与 REQ-37（历史图纸按自己钉住的版本取 hash）冲突。

## 这一轮你必须判的四件事

1. **RV-11…RV-18 是否真的关掉**（不是改措辞糊过去）。判据看 AC-132…AC-138 的 case 是否各自对应上一轮的具体要求。
2. **cases 契约本身是否可判定**：`criterion` 点名编号的规则、编号唯一性、可移植性与可解析性、`setup` 的语义，是否足以让"正例过 + 反例拒"被机器判住；有没有留下「一条 case 什么也没断，但退出 0」的空子。
3. **红夹具的正当性**：`tests/test_audit_fixes.py` 里这些 case 指向的方法目前都是 `raise NotImplementedError`（施工前的刻意红，不是假绿）。请判：这种「先把验收方法名与判据写进 PRD、由施工轮把方法体写成断言」的安排，是否构成**作者自己给自己出题**的漏洞？如果构成，请指出该补什么约束（例如要求方法体必须断言真实退出码/账本副作用、评审要在施工后逐条比对方法体与 criterion）。
4. **新引入的冲突**：REQ-115/116 与既有的收口契约（`closure_model.py` 的 L0/L1 定义、`manual` 验收的处置、`ac_deferred`）、与 `docs/DRAWING-CODES.md` 码表、与 ARCH rev10 之间有没有冲突或重复。

需要时可以把 `src/codist/*.py` 当合同读（只读），特别是 `prd_checks.py`、`prd_consistency.py`、`closure_model.py`、`closure.py`。

## 产出

写 `PRD-0001.rev25.review.json`（合法 JSON），至少含：

```json
{
  "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 25, "hash": "fa9722df070d8ed2c377a9cea826d8e8daff63bffa27dff681bb289819555218"},
  "reviewer": {"id": "codex-gpt-6-astra-r3", "read_prd": false, "read_first_extraction": false},
  "review": {"role": "independent-reviewer", "at": "2026-11-08T18:20:00+08:00",
             "conclusion": "pass | pass-with-notes | fail", "unresolved_count": 0},
  "blind_extraction": {"at": "2026-11-08T18:20:00+08:00", "independence_declared": true,
                       "snapshot": "extraction.json",
                       "diff": [{"kind": "missed|extra|misread", "target": "...", "note": "..."}]},
  "issues": [{"id": "RV-20", "severity": "p0|p1|p2", "target": "REQ-xxx|AC-xxx", "note": "..."}]
}
```

`blind_extraction` 要真做：只读 `reqdiscuss/codist/2026-11-08-ac-contract.md`、`reqdiscuss/codist/2026-11-08-audit-gaps.md` 与 `dispatch/AUDIT-2026-11-08/MERGED.md`，自己推一遍「这一轮该有哪些 REQ 与哪些判据」，再与 rev25 对照，差异写进 `diff`，快照另存 `extraction.json`。

## 纪律

- 只写本目录；不改 `F:\codist` 任何文件。
- 不许为了让流程走下去写 pass；也不许为了显得严格而写 fail。判不了的写 p2 并说清判不了的原因。
- 最后 ≤12 行回报：结论 / 未解决项数 / RV-11…RV-18 逐项关没关（一行一项）/ 最重的新问题。
