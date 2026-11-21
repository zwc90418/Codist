你是 FIX-REVIEW-STATUS 的独立只读评审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存到指定原文。

## 对象

`git diff HEAD -- src/codist/teaching.py tests/test_worker_contract.py docs/WORKER.md docs/DISPATCH-TEMPLATE.md`，
以及 `dispatch/FIX-REVIEW-STATUS/report.md`、`receipt.md`、`run/01`–`04`。

## 背景

`run-baseline@2` 在 `outcome=registered` 时强制 `review{rounds,p0,p1,p2,p3}`，
`rounds>=1`、`p0/p1=0`。RUN10B 注册成功但两轮自评审都没发生，只能写
`rounds=2,p0..p3=0`，读起来像零缺陷；事后 P1 也无法写进 `review`。
本轮加可选 `status`：`completed`（缺省）/ `attempted` / `not_run`。

## 必须回答

1. 状态语义是否准确：`completed` 与 `attempted` 都要求 `rounds>=1`，
   `not_run` 要求 `rounds==0`；`p0/p1` 仍必须 0；`review` 仍必须在 registered 时存在。
   有没有让 `attempted` 变成“可以写任意计数”的漏洞。
2. 旧记录缺 `status` 是否真按 `completed` 兼容；已有 `docs/teaching/M7.json` 与夹具是否仍通过。
3. 五条断言是否覆盖：缺省、attempted/2、not_run/0、completed/0 拒、未知 status 拒；
   有没有把 `p2` 夹具的 4 改成 0 后掩盖了原断言。
4. 文档两处是否与代码一致；有没有把“未运行”说成“零缺陷”。
5. `run/03` / `run/04` 的 M7 `ok:true`、`gaps:[]`、`event_digest_matches:false`
   分别说明什么；不要把它当成收口重签。
6. 残余 P0/P1/P2/P3；P3 可只记录。明确说明没有跑测试套件、没有改文件。
7. 最后一句：是否建议督导提交。
