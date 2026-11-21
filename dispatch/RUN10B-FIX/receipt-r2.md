# RUN10B-FIX r2 验证收据

## 修改范围

- `skills/codist-drawing/SKILL.md:105`、`skills/codist-drawing/SKILL.md:108`：只替换两行 `@7` 判据。
- `tests/test_skills_inventory.py:126`：C11 词项元组新增 `E_STEP_INTENT`、`E_RED_EXPECT_ZERO`、`run.id`、`交付物级`；仅锁定教学词存在，不是语义测试。保留原断言、C12 和 S-02/review 片。

## 命令与结果

仓库根执行 `py --version` 退出 `112`（`No installed Python found!`）。改用已安装的 Python `3.12.9` 直接执行；下表以 `{python}` 指代该解释器，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`、`PYTHONIOENCODING=utf-8`。

| 命令 | 退出码 | 证据与结果 |
|---|---:|---|
| `{python} -m unittest tests.test_skills_inventory -v` | 0 | `run/07-skills-inventory-r2.out`：65 项通过，含 C11、C12 |
| `{python} -m codist.doctor --skills` | 0 | `run/08-doctor-skills-r2.out`：清单通过，32 条 CLI 引用受支持 |
| `{python} -c <下方只读探针>` | 0 | `run/09-slice-contract-r2.out`：drawing `165/200`、review `137/200` 行，均 `_contract_offenders=[]` |

```python
from codist import doctor
entries = {entry.name: entry for entry in doctor.skills_inventory()}
for name in ('codist-drawing', 'codist-review'):
    entry = entries[name]
    offenders = doctor._contract_offenders(entry.text)
    print(f'{name}: lines={entry.lines}/{doctor.SLICE_MAX_LINES} _contract_offenders={offenders}')
    assert entry.exists and 0 < entry.lines <= doctor.SLICE_MAX_LINES and not offenders
```

另用 PowerShell 的 `[System.IO.File]::ReadAllLines(...).Length`（含空行）独立复核：drawing `165` 行、review `137` 行。未写 Git、未跑 RUN10B 或其他实验、未发起评审。
