# FIX-UTF8 验证收据

从仓库根目录执行。`py` 找不到已注册的解释器，改用已安装的 Python 3.12.9。环境：

```powershell
$python = Join-Path $HOME 'AppData/Local/Programs/Python/Python312/python.exe'
$env:PYTHONPATH = 'src'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
```

| 命令 | 退出码 | 证据（相对此收据） |
| --- | --- | --- |
| `& $python -m unittest tests.test_skills_inventory -v` | 0 | `run/01-skills-inventory.out:70`（C11）；`run/01-skills-inventory.out:86`（65 项） |
| `& $python -m codist.doctor --skills` | 0 | `run/02-doctor-skills.out:4`（168 行，上限 200） |
| `$probe \| & $python -` | 0 | `run/03-slice-contract.out:1`（无内联契约）；`run/03-slice-contract.out:2`（168 行）；`run/03-slice-contract.out:3`（无 BOM） |

只读探针（置入 PowerShell 的单引号 here-string `$probe`，通过 stdin 执行）：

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
raise SystemExit(int(bool(offenders) or lines > doctor.SLICE_MAX_LINES or has_bom))
```

用 `(Get-Content -Encoding UTF8 -LiteralPath skills/codist-drawing/SKILL.md | Measure-Object).Count` 独立复算，退出码 0，结果同为 168。变更位置：`skills/codist-drawing/SKILL.md:105`、`tests/test_skills_inventory.py:139`。
