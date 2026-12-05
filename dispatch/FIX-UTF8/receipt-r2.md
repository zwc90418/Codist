# FIX-UTF8 r2 验证收据

从仓库根目录执行。`py -V` 报 `No installed Python found!`，改用已安装的 Python 3.12.9（下表中的 `$python`），设置 `PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。日志合并记录标准输出和标准错误。

| 命令 | 退出码 | 证据（相对此收据） |
| --- | --- | --- |
| `& $python -m unittest tests.test_skills_inventory -v` | 0 | `run/04-skills-inventory-r2.out:70`（C11）、`:71`（C12）、`:86`（65 项） |
| `& $python -m codist.doctor --skills` | 0 | `run/05-doctor-skills-r2.out:4`（168 行，上限 200） |
| `$probe \| & $python -` | 0 | `run/06-slice-contract-r2.out:1`（`contract_offenders=[]`）、`:2`（168 行，上限 200）、`:3`（`has_bom=False`） |

只读探针（通过 stdin 执行）：

```python
from pathlib import Path
from codist import doctor

raw = Path('skills/codist-drawing/SKILL.md').read_bytes()
text = raw.decode('utf-8')
lines = len(text.splitlines())
offenders = doctor._contract_offenders(text)
has_bom = raw.startswith(bytes.fromhex('efbbbf'))
print(f'contract_offenders={offenders}')
print(f'lines={lines} (limit={doctor.SLICE_MAX_LINES})')
print(f'has_bom={has_bom}')
raise SystemExit(int(bool(offenders) or lines != 168 or lines > doctor.SLICE_MAX_LINES or has_bom))
```

将改前内容仅替换第 107 行后的预期字节与改后文件逐字节比对，结果一致。另用 `(Get-Content -Encoding UTF8 -LiteralPath skills/codist-drawing/SKILL.md | Measure-Object).Count` 独立复算，结果同为 168 行。
