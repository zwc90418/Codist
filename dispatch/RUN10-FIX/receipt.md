# RUN10-FIX 收据

环境：现有 Python 3.12.9（以下命令的 `$python`），`PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。本会话的 `py --version` 退出 1（未发现已注册解释器），因此以现有解释器直接运行相同的模块命令。

| 命令 | 退出码 | 摘要与输出 |
| --- | --- | --- |
| `& $python -m unittest tests.test_worker_contract.Teaching -v` | 0 | 8 项通过；`dispatch/RUN10-FIX/run/01-teaching.out` |
| `& $python -m unittest tests.test_worker_contract -v` | 0 | 178 项通过；`dispatch/RUN10-FIX/run/02-worker-contract.out` |
| `& $python -c <下方正式 M7 投影探针>` | 0 | 正式材料缺少 `/rerun/record`，投影为 L1 `E_FIELD_MISSING`；`dispatch/RUN10-FIX/run/03-real-m7-teaching-gap.out` |
| `Get-FileHash -Algorithm SHA256 -LiteralPath <三份夹具文件>`，逐项与材料及记录中声明值比对 | 0 | r1 夹具快照 3 条均一致；历史输出 `dispatch/RUN10-FIX/run/04-fixture-sha256.out`，新版夹具见下表 |
| `git --no-optional-locks diff --check` | 0 | 无差异空白错误；只读检查 |

正式 M7 投影探针（只读，不复跑收口证据）：

```python
import json
from codist import teaching
gaps = teaching.closure_gaps('.', 'M7')
print(json.dumps(gaps, ensure_ascii=False))
assert any(gap['subject'] == 'teaching:M7' and gap['code'] == 'E_FIELD_MISSING' and '/rerun/record' in gap['detail'] for gap in gaps)
```

以下是 r2 更新后夹具的文件字节哈希，路径相对 `tests/fixtures/worker/teaching/`，不是正式 RUN10 实验制品：

| 路径 | 文件字节 SHA-256 |
| --- | --- |
| `dispatch/RUN10/run.json` | `44988ec1d1610fc0c54a6291d6a706a6b98834efcdd4071ce260f6734a985e07` |
| `dispatch/RUN10/run/gates.log` | `b1bb1441774c941b19ee6a13f5a1fa95bda013c6d9fa6bb6eb76ff62c669eff4` |
| `dispatch/RUN10/worker-report.md` | `3c9ad58142c852f32c655dadd6632001bb687d8c5482780ea457883a88a7271d` |
