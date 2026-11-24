# 通道自检：读三个事实，写一段回执

你是一次**只读自检**。仓库 `F:\codist`。**不要修改任何文件**，不要跑测试套件。

请按顺序读这三个文件，然后只用中文写回执：

1. `arch/ratchet.json`（棘轮基线）——数一下有多少行条目，以及其中有多少行带 `due`、多少行带 `approval`。
2. `ledger/current.jsonl` 的最后 3 条事件——给 `seq`、`type`、`object.id`。
3. `docs/teaching/M8.json`——给出 `increments` 的条数，以及 `debt` 里每条的 `id` 与 `status`。

## 回执格式（直接写进最终消息）

```
结论：<一句话，说明这三个文件是否可读、数字是否自洽>
棘轮：<条数> 条；due <n>；approval <n>
账本末 3 条：<seq type object.id> ×3
教学：increments <n> 条；debt <id/status> 列表
不确定项：<有就写，没有写"无">
```

只写你真的读到的数字；读不到就写"读不到 + 原因"。不要猜。
