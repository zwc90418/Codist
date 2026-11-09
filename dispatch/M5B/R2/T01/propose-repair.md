# propose(repair)：DRW-0017 / M5B R2 / T01

日期：2026-11-10 01:55（Asia/Shanghai）
提出方：T01 worker（DRW-0017）
状态：**停在这里，等督导批准**。本文件不改任何受保护对象。

## 1 结论

- RV-17（`kind=test` 归宿：父目录段、子目录链接、`tests` 根链接、路径链 reparse point）已修，
  r8 评审确认 **RV-17 fixed**（7 场景、14 次 full/direct 检查全过）。
- RV-18（畸形 `ref` 触发 `AttributeError`）已修，`tests/test_m5b_checks.py` 52 条全绿。
- **唯一阻塞：RV-19（p1），不在 T01 的授权文件内**。修复它需要改
  `tests/test_next_stage.py`（或回退已关闭的 M5B 状态），两者都超出 worker 权限。

## 2 阻塞事实（可复现）

```text
$ git log --oneline -1
05de1ff M5B R3: close milestone (seq218, gaps 0, 35 cases ok); ...

$ py -m unittest discover -s tests -p test_*.py -t .
FAIL: test_real_root_starts_the_m5b_drawing_after_rev29
  tests/test_next_stage.py:251: assertEqual(facts["milestone"], "M5B")
  AssertionError: 'M6' != 'M5B'
Ran 2474 tests in 501.431s
FAILED (failures=1)
```

`tests/test_next_stage.py` 与 HEAD 字节一致；失败来自仓库阶段已由 M5B 推进到 M6，
而测试仍固定断言 M5B。该测试在 r7 之前（HEAD 还停在 d1154df）是绿的；M5B 关闭提交
`05de1ff` 之后变红。不是 RV-17 路径链改动引入。

## 3 建议的最小修复（需授权）

方案 A（推荐，一行断言）：把测试改成从真实计划读取当前阶段，或显式断言 M6（若该测试
只为“真实根当前阶段”服务）：

```diff
-        self.assertEqual(facts["milestone"], "M5B")
+        self.assertEqual(facts["milestone"], "M6")
```

方案 B（保留历史语义）：把该用例改成“用固定账本夹具复现 seq217 时刻的 M5B 场景”，
真实根只断言“阶段/动作与当前里程碑一致”，不再固定具体里程碑名。改动大于一行。

方案 C（不改测试）：确认该用例是 M5B 专属、允许在 M6 收口后由督导另开任务处理，
在 T01 的验收里显式豁免该条（需要督导书面口径；worker 不自裁）。

## 4 我需要的授权

- 授权方案 A：我只改 `tests/test_next_stage.py:251` 这一行，然后重跑四条命令 + 全量，
  再跑一轮评审直到 pass。
- 或授权方案 B/C 的具体做法。

未获授权前，我不改该文件、不动账本/图纸，也不再跑无意义的评审轮次。
