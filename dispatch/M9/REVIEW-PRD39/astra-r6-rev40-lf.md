{
  "verdict": "fail",
  "content_equivalence": {
    "only_expected_changes": false,
    "evidence": "r5→r6 已证实只改行尾；但逐字段比较 rev39 快照与当前机器块，两版均为 181 条 REQ、207 条 AC，前 171 条 REQ、197 条 AC 完全相同，末 10 条 REQ、10 条 AC 是修订而非新增，另有 confirmation 三个字段变化。"
  },
  "p0_fixes": [
    {"item":"P0-1","still_fixed":true,"evidence":"AC-198 c3/c6 明定无信封且子进程已死时补 dispatch.reconciled，「不写入 dispatch.ended」「fold 仅关闭在途派生，attempts 与退避档位与中断前一致」；未给 REQ-08 的 ended 计数增加豁免。"},
    {"item":"P0-2","still_fixed":true,"evidence":"AC-200 c1 限定「一个 tick 内识别 .done.json 并推进首个合法动作，验收与派工分 tick 依序」，符合 REQ-08 和 AC-13 的单 tick 一动作上限。"},
    {"item":"P0-3","still_fixed":true,"evidence":"REQ-174 明定沿 completed→reviewing→accepted 推进；AC-200 c1 要求「保留首次进入 reviewing 所需的 review.requested 事件」。免的是新增评审调用，不是状态或事件。"},
    {"item":"P0-4","still_fixed":true,"evidence":"REQ-178 明定「禁写码/测试/制品正文」，并把「按 REQ-38 执笔已授权repair改图」列为唯一例外，受冻结字段、改图预算与 capability_ref 约束。"},
    {"item":"P0-5","still_fixed":true,"evidence":"REQ-178 限定 PRD 代签「只核授权串」与账本一致，「范围/有效期归纪律与审计，不增机器强检」；AC-204 c1 拒无效串、c5 放行合法串，未把实质授权交给校验器裁定。"}
  ],
  "findings": [
    {"severity":"P1","path":"prd/PRD-0001.md:3","message":"相对指定的 rev39 快照，REQ-172…181 的 statement 全部改写，AC-198…207 的 criterion 和 verify.cases 全部变更，case 数从 30 增至 46；没有新增 REQ 或 AC ID。版本记录及送审预期的「新增」不能描述这次版本差异。","fix":"将 rev39→rev40 的版本记录和复审口径改为「修订 10 条 REQ、10 条 AC，case 从 30 增至 46」；将 r5→r6 的纯行尾刷新作为单独结论。"},
    {"severity":"P1","path":"prd/PRD-0001.md:6121","message":"除 revision、REQ 和 AC 外，confirmation.at、digest、authorization 也与 rev39 快照不同；其中 authorization 从以 #PRD39 结尾变为以 #PRD42 结尾，未列入允许差异。","fix":"在复审差异清单中显式列出三个字段，由操作员确认 #PRD42 授权是否覆盖重编号后的 rev40，并记录依据。"}
  ],
  "notes": [
    "当前文件为 298881 字节，SHA-256 为 a3c07cd6492c68d280fea664421be51a30d46c57d56f0a524b72f5ffe9b9c6c4。只把第 1–99 行（第 3 行除外）及第 6128 行的 LF 还原为 CRLF，共 99 处，即得 298980 字节，SHA-256 精确命中 r5 绑定值 730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8。当前 CR 为 0，未吞行或粘行，5 个二级标题前均有空行。",
    "与 rev39 的 Markdown 正文比对，机器块外仅新增第 3 行版本记录。AC-198…207 的 46 个 cN 与各自 cases.id 逐项一一对应，无重号或遗漏；REQ-172…181 的 source_refs 依序命中 2026-11-24-m9-supervisor.md 的真实二级标题锚点 #02…#11。"
  ]
}
VERDICT: fail P0=0 P1=2 P2=0