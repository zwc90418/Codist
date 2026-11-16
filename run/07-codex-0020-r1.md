P0=0 P1=0 P2=0 P3=0

- 文件字节数、SHA256 与题目一致；rev1 备份 hash 与原评审记录一致。
- 机器块仅 `revision`、`confirmation` 改变；剔除后二者规范化 JSON 完全相同，无其他差异。正文仅修改标题、开头版本引用及新增重出说明。
- 7 REQ／7 AC／31 case／6 任务、T06 的 AC-171 复跑及五处跨图改动均未改变。
- `confirmation` 符合四键闭集；授权与重出理由完整，`drawing_hash` 与重算值一致。
- 重出说明与账本、原干跑时间吻合，明确记录越权及 C② 裁决，并承诺“评审记录 → 干跑 → 督导注册”；未声称 rev2 已干跑、已注册或 AC 已通过。
- `--stage list` 仅返回题目预期的两项阻断，不计 finding。

VERDICT: pass