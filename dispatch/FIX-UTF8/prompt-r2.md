# FIX-UTF8 r2：把“64 条”限定为 RUN10B 首轮实例

只改 `skills/codist-drawing/SKILL.md` 的一行，不动测试、不跑实验、不写 Git。
改完写 `dispatch/FIX-UTF8/report-r2.md` 与 `receipt-r2.md`，停。

## astra r1 的 P2

`skills/codist-drawing/SKILL.md:107` 写“编码写坏会报 64 条”，会被读成所有图纸的固定报错数。
实际 `checklist.py` 按固定位置逐字比较 `q`，坏一项只报一条。

## 要改的一行

把：

```text
  八问的 `q` 按中文逐字比较；编码写坏会报 64 条 `E_CHECKLIST_MISSING`，先查编码再改内容。
```

改成：

```text
  八问的 `q` 按固定位置逐字比较；RUN10B 首轮因编码损坏报了 64 条 `E_CHECKLIST_MISSING`，遇到同类错误先查编码再改内容。
```

不要动 105/106 的编码规则，不要动 C11/C12，不要改行数以外的东西。

## 验证

1. `py -m unittest tests.test_skills_inventory -v` → `run/04-skills-inventory-r2.out`
2. `py -m codist.doctor --skills` → `run/05-doctor-skills-r2.out`
3. 只读探针行数/offenders/BOM → `run/06-slice-contract-r2.out`

`py` 不可用时用 Python 3.12，`PYTHONPATH=src`；收据写明。
