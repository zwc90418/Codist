# 裁定六：通道正文接口、预筛红判据、delta 绑定归属（2026-11-24T00:35+08:00）

你第 6 轮的三条都成立，且第一条是我裁定五说漏的：我只说"一次通道调用、JSON-only 作答"，
没说**调用哪个函数、正文从哪读**。现在定死。

## 1. 通道正文字面合同（AC-18/c1 的"假通道"就是这个接缝）

**调用**：`channel_adapter.Adapter.execute(group, ExecRequest(request_id=…, prompt=<透镜题面>,
log_dir=<本次运行目录>, read_only=True))`，**恰好一次**。

- 层：`review` 是 **cli**，`channel_adapter` 是 **io**（`arch/ARCH-0001.md` 机器块已如此登记），
  cli→io 合法，不需要新开层、不需要 service→adapter 的边。
- **正文来源**：`ExecResult.stdout` 指向的文件内容（次选 `output_file`）。`ExecResult` 不搬运字符串，
  你**不要**改它的形状；加一个只读辅助（如 `read_body(result) -> str`）即可。
- **解析**：从正文里提取**第一个完整 JSON 对象**（裁定五）；提取失败/截断/非对象 → 空作答 `{}`。
- **假通道**：测试里传一个实现 `execute` 的假 Adapter（返回 `ok=True, terminal="succeeded"`、`stdout=`
  指向临时正文文件），并记录调用次数。**不许**打桩 `review_lenses.evaluate`、报告组装或 `check`。
- 「假评审会话内测试命令数为 0」：由"正文是文件、执行器只读"这条实现保证；测试断言你的执行器
  不跑 `unittest`（用假 Adapter 时它根本不会执行命令）。

**授权写集新增**：`src/codist/channel_adapter.py`（只许加只读辅助，不改执行语义）、
`src/codist/review_channel.py`（只许加"由配置解析出 Adapter/Group 的薄函数"，若确实需要）、
`tests/review_fakes.py`（新，测试用假 Adapter 与正文夹具）。`arch/ratchet.json` 的额度我已给到
`channel_adapter.py` 520 行 / `review_channel.py` 1450 行，**别超**。

## 2. 预筛红的判据（AC-18/c3）

**红 = `code_facts` 里 `arch_check.exit != 0` 或 `tests.exit != 0`。** 就这两条。

- `undeclared` 非空**不是**预筛红：它是透镜的职责（AC-18/c5），预筛放行。
- 红时：`review run` 打印拒绝、**退出非 0**、`execute` 调用次数 **0**，不写 `review.requested`。
- 你若发现 `code_facts` 里没有可直接读的 `exit` 字段：回执里点名缺哪几个键、在哪个文件哪个函数生成；
  **不要**自己造收据，也**不要**改 `code_bundle`（那是 T01 的模块，不在你写集）。我会按你的点名补授权。

## 3. delta 绑定的归属（你说的 `E_REVIEW_RECORD_STALE`）

**`prior_report_sha256` 与 `delta_diff_sha256` 属于报告，不属于束。**

- 束哈希口径不变：`code_bundle.verify_bundle` 只覆盖 `dispatch/<图>/<任务>/code-bundle.json` 的清单内容
  （受审文件哈希集、diff 哈希、code_facts），加上受审材料字节。
- 报告在**同任务第二轮**（存在 `prior_report`）时才带这两个哈希；`check` 校验"两个哈希都对得上"
  ——对不上即 `E_REVIEW_RECORD_STALE`，这是**正确行为**。
- 所以**不该**在你只加字段、没换受审材料的情况下出现 stale。若你复现出它：回执给出最小复现
  （哪两个字段、哪条断言、哪一行代码判的），我来定归属；**不许**为了绿去放宽 stale 判据或改束哈希。

## 4. 交付不变

6 条 case、6 个方法名照旧；追加两条计数断言：c1 里 `execute == 1`、c3 里 `execute == 0`。
回执的「通道协议证据」一节要含：题面前 10 行、`execute` 调用计数、坏应答三条（空/截断/非 JSON）各自被拒的输出。
