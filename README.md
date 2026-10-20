# codist

施工链工具：需求（PRD）→ 图纸 → 账本 → 督导 → 派工 → 评审。

- 目标与设计结论见 `docs/HANDOFF.md`
- 项目规则见 `AGENTS.md`
- 已知待办见 `docs/TODO.md`

## 状态

M1（PRD + 账本）：PRD 校验、确认与注册已落地；账本可追加事件并校验哈希链。图纸校验器待做。

## 开发

```text
{python} -m unittest discover -s tests -t . -v     # 从仓库根目录，无需安装
{python} -m codist.prd check prd/PRD-0001.md       # 只读校验，安装本包后
{python} -m codist.prd register prd/PRD-0001.md    # 校验通过后注册
```

## 目录

| 路径 | 用途 |
|---|---|
| `prd/` | PRD 正文 |
| `drawings/` | 施工图纸（md）与其校验产物（json） |
| `ledger/` | 事件流水（追加写） |
| `src/codist/` | 代码 |
| `tests/` | 离线测试与假 worker/评审夹具 |
| `docs/` | 设计、交接、格式说明 |
