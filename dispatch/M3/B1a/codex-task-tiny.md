# codex review (tiny)：B1a 候选

只读，不修改文件、不写账本、不写 Git。**不要读整个候选文件**；只读 `dispatch/M3/B1a/report.md`，并用 python/grep 读候选机器块的 `scope`、`architecture.arch`、`tasks[].task_id`、`architecture.entrypoints[].id` 这几个键即可。

只回答 3 个问题，每条 1 句：
1. `scope.req_refs` 是否正好 REQ-06/07/09/10、`ac_refs` 是否覆盖 AC-10/11/12/14/15？
2. `architecture.arch` 是否 `{ARCH-0001,3,42e3bd4f…}`、`schema` 是否 `codist/drawing@6`？
3. 任务 T01–T05、入口 EP-01…EP-05 有没有明显缺/重/顺序错（集成任务是否最后）？

输出第一行 `P0=n / P1=n / P2=n`，然后 3 条短答。不要探索其它文件。
