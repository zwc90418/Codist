# 独立评审任务：PRD-0001 rev39（M9 立项版）

你是本仓的**独立评审者**（只读）。不要改任何文件，不要跑测试套件，不要 `git` 写操作。

## 评审对象（只评这次变更，不要重审整本 PRD）

- 文件：`prd/PRD-0001.md`，`revision` 38 → **39**。
- 变更：`requirements` 尾部新增 **REQ-172…REQ-181**（10 条），`acceptance` 尾部新增 **AC-198…AC-207**（10 条）。
- 自述的"零改动"：既有 171 条 REQ、197 条 AC 逐条未改；`goal` / `out_of_scope` / `undecided` / `schema` / `prd_id` / `title` 未改。
- 来源锚点：`reqdiscuss/codist/2026-11-24-m9-supervisor.md` 的 `#02`–`#11`；判定表 `reqdiscuss/codist/coverage.json`
  （10 个 `prd` + 3 个 `out_of_scope`：`#01`/`#12`/`#13`）。
- PRD 自身的 10 条新 REQ 与 10 条新 AC 全文见机器块（```codist-prd，line ~97 起）。

## 要看什么（按优先级）

1. **需求可验收性**：每条 `REQ-172…181` 的 `statement` 是否可判、是否自相矛盾、是否与其他 9 条职责重叠；
   每条 `AC-198…207` 的 `cases` 是否真能证明该 REQ（而不是证明别的东西）。
2. **零冲击是否成立**：diff 里除上述新增外，是否真的没有改动既有 REQ/AC/`out_of_scope`/`undecided`。
3. **来源回指**：每条新 REQ 的 `source_refs` 是否指向真实锚点；`coverage.json` 的 3 条 `out_of_scope` 理由是否成立。
4. **与既有条款的冲突**：新 10 条是否与 `REQ-08/11/12/13/17/38/39/127/139/160/162/163/164/169` 等冲突或重复。
5. **验收命令的可达性**：`cases` 指向 `tests.test_supervisor_*`（M9 施工才会落地）——这是**已知的**
   `E_AC_UNREACHABLE` warn，不作为缺陷；但若某条 case 指向的模块名明显拼错或与 REQ 主题不符，要指出来。

## 输出格式（**严格**，评审记录要能直接落成 `reviews/PRD-0001.rev39.review.json`）

先给一段人读的结论，然后给一个 ```json 代码块，形状如下（字段名照抄）：

```json
{
  "verdict": "pass | pass-with-notes | fail",
  "findings": [
    {"severity": "P0|P1|P2", "path": "<PRD 机器块 JSON path，如 /requirements/171/statement>", "message": "<一句话>", "fix": "<一句话>"}
  ],
  "notes": ["<可选>"],
  "reviewed_scope": {"requirements": ["REQ-172", "..."], "acceptance": ["AC-198", "..."]}
}
```

判定口径：
- **P0**：需求自相矛盾 / 与已注册条款直接冲突 / 零冲击不成立（改了既有条款）。
- **P1**：某条 REQ 不可验收、或 AC 证明不了它、或 source_refs 指错。
- **P2**：措辞、粒度、可读性问题。
- 只报你真在文件里看到的；**不要编造行号或 REQ 编号**。

## 收尾

最后一行写：`VERDICT: <pass|pass-with-notes|fail> P0=<n> P1=<n> P2=<n>`。
