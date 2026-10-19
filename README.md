# codist

施工链工具：需求（PRD）→ 图纸 → 账本 → 督导 → 派工 → 评审。

- 目标与设计结论见 `docs/HANDOFF.md`
- 项目规则见 `AGENTS.md`

## 状态

M1（PRD 校验）：`codist.prd` 可解析并校验一份 PRD；注册（json / registry / 事件）在下一提交。

## 开发

```text
{python} -m unittest discover -s tests -t . -v     # 从仓库根目录，无需安装
{python} -m codist.prd check prd/PRD-0001.md       # 安装本包后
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
