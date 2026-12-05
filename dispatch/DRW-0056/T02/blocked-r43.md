STATUS: blocked

R43 第 2 步的凭据迁移与现有结构断言直接冲突。按施工合同 §3.3 停手，请督导裁定。

## 冲突

- `test_document_fact_boundaries` 在第 6198–6205 行扫描四个旧模块，要求唯一的 `SealedBytes` 构造点必须是 `doc_snapshot.seal_prior_bytes`。扫描范围没有 `doc_receipt_binding`。[测试](../../../tests/test_doc_review_run.py#L6198)
- R42 §3 要求删除 `doc_snapshot.seal_prior_bytes` 裸三元组工厂，并把结构检查迁到新所有者，扫描新增模块和工厂调用点。R43 §2.4 要求与两入口切换同批退役，§3.3 则禁止修改这条断言并明确要求遇到冲突时停手。[调查](investigation-r42-result.md#3-哪些旧判断退役) · [合同](prompt-repair-r43.md)
- 删除旧构造点后，现有扫描会得到 `[]`。即使扫描加入新模块，原固定期望仍要求旧位置。保留旧构造点会违反同批退役要求。[现有工厂](../../../src/codist/doc_snapshot.py#L34)

## 已验证

按合同配置 `TEMP`、`TMP` 和 `PYTHONPATH`，运行 `E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run`，退出码 0。基线输出保存在 `.tmp/r43-baseline.out`。

```text
Ran 38 tests in 24.207s

OK
```

发现冲突后即停止，未新增用例、修改生产代码或尝试绕过断言。66 项、93 项、分层检查和轮内自评审均未运行。未修改账本、图纸、ARCH、`reviews/` 或 0058 文件，未提交。

## 提请督导裁定

`propose(fix-only)`。请授权迁移这一条结构检查的扫描范围和固定所有者期望，继续要求全仓只有一个 `SealedBytes` 构造点，且位于 `doc_receipt_binding` 的核算函数。其余断言继续按合同执行。裁定后先回到步骤 1 采集真实包副本的红灯证据，再同批切换两个入口和迁移该结构检查。
