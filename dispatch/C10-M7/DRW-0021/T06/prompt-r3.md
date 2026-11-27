# C10-M7 · DRW-0021/T06 r3：doctor 按目标根核对模块

r2 复审只剩一条 P1：`doctor --skills --root` 用 `find_spec()` 检查当前解释器可见的 `codist`，目标根 `src/codist/` 缺 `submit.py` 时仍报绿。

## 改动

- `doctor` 的五个 worker 模块检查：
  - 若 `(root/"src/codist").is_dir()`：逐个检查 `(root/"src/codist"/f"{name}.py").is_file()`；缺任一 → `E_DOCTOR_MISSING`，path `src/codist/<name>.py`。
  - 否则（轻量夹具根）：才回退 `importlib.util.find_spec`。
- 补测试：临时根保留完整 ARCH，但删掉 `src/codist/submit.py`；`doctor --skills --root <temp>` 退出 2，stderr 首行 `E_DOCTOR_MISSING`，消息含 `submit`。
- 现有无 `src/` 夹具仍不报。

## 验证

```
py -m unittest tests.test_worker_contract.Regression
py -m codist.doctor --skills
py -m codist.doctor --skills --root <临时根>
```

不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T06/receipt.md` 追加「r3」一节；保留 r1/r2。日志追加到 `run/`。

最后一行 `STATUS: done`。
