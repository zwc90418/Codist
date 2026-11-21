# RUN10B-FIX 验证收据

## 修改定位

- S-01：`skills/codist-drawing/SKILL.md` 第 103–113 行；五项 `@7` 写图对照，正文按含空行计 11/20 行。
- S-02：`skills/codist-review/SKILL.md` 第 44–55 行；只读计算三轴并分开核对四件事，正文按含空行计 12/18 行。
- 锁定测试：`tests/test_skills_inventory.py` 第 126 行与第 139 行；未改原有断言。

## 命令与结果

在仓库根预检 `py -m codist.review --help`，退出 `112`（`No installed Python found!`）；直接用已安装的 Python 3.12 重跑帮助，退出 `0`，确认没有 `axes` 子命令，所以评审片指向只读函数签名。以下 `{python}` 均为该解释器，`PYTHONPATH` 指向本仓 `src/`，`PYTHONDONTWRITEBYTECODE=1`。

| 序号 | 命令 | 退出码 | 摘要与证据 |
|---|---|---:|---|
| 01 | `{python} -m codist.doctor --skills` | 0 | 六片通过，32 条 CLI 引用可解析；`run/01-doctor-skills.out` |
| 02 | `{python} -m unittest tests.test_skills_inventory -v` | 0 | 65 项通过，含新增 C11、C12；`run/02-skills-inventory.out` |
| 03 | `{python} -m unittest tests.test_skill_tutorial_matches_tool -v` | 0 | 26 项通过；`run/03-skill-tutorial.out` |
| 04 | `{python} -m unittest tests.test_worker_contract -v` | 0 | `Ran 178 tests`，`OK (skipped=1)`，跳过原因为 `symlink unavailable`；`run/04-worker-contract.out` |
| 05 | `{python} -c <下方探针>` | 0 | drawing `165/200`、review `137/200`，均 `_contract_offenders=[]`；`run/05-slice-contract.out` |

05 的探针原文：

```python
from codist import doctor
entries = {entry.name: entry for entry in doctor.skills_inventory()}
for name in ('codist-drawing', 'codist-review'):
    entry = entries[name]
    offenders = doctor._contract_offenders(entry.text)
    print(f'{name}: lines={entry.lines}/{doctor.SLICE_MAX_LINES} _contract_offenders={offenders}')
    assert entry.exists and 0 < entry.lines <= doctor.SLICE_MAX_LINES and not offenders
```

另用 PowerShell 逐行计数，得到相同的两片行数；核对新增小节顺序、正文长度和合同锚点均符合要求。未发起评审、未运行 RUN10B，也未写 Git。
