# PRD-0001 rev35 独立只读评审

你是独立只读评审者。仓库 `F:\codist`。不要修改任何文件，不要运行全量测试套件，不要改 Git。

## 对象

- `prd/PRD-0001.md` 的机器块 **rev35**（当前已注册）。
- 对照上一版 `prd/PRD-0001.rev34.json`（或 `prd/PRD-0001.md` 的 rev34 记录）。
- 需求来源 `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md`（#01–#05）与设计 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md`（Rev5）。

## 必须核对

1. 新增 REQ-153..157 是否逐条给出可执行规范句，且各自 `source_refs` 指向 #01–#05；是否覆盖：impact@2 钉死输入、上游切片等价、对齐流与 kind:align、双锚债务与收口、旧图 legacy_schema/planned 模块。
2. 新增 AC-179..183 是否各为 `cases` 型，case 编号连续、命令可解析、没有把尚未交付的测试写成已通过；未交付的必须写明“由 T1–T5 交付后生效”。
3. REQ-66 / REQ-126 / REQ-129 的修订是否与设计语义一致，是否引入与既有条款的冲突。
4. 是否有与 PRD rev34 不一致的删除/改写；`prd check` 的 warning 是否都应保留为存量债。
5. 只报真实问题，按 P0/P1/P2/P3 分组，每条给 `file:line`、证据、最小修法。

## 输出

只写最终答案。最后一行固定写 `P0=n P1=n P2=n P3=n`，并给 `CONCLUSION: pass|pass-with-notes|fail`。没有 P0/P1 才能 pass。
