# DRW-0020 rev2 记录与干跑自评审（r2b，只读）

上一轮 `dispatch/DRW-0020/codex-r2.round1.md` 判 `P0=0 P1=0 P2=0 P3=0`（pass）。本轮只做一件事：
复核上一轮通过后、记录里唯一改过的一处措辞，并确认没有引入新问题。

## 改了什么

`reviews/DRW-0020.rev2.review.json` 的 `brief` 原文写「正文差异只有标题/开头版本引用、**开头干跑记录一句**
与新增《rev2 重出说明》」。0020 的正文实际没有改「开头干跑记录一句」（那是 0021 的差异），已删去该短语，
改为「正文差异只有标题/开头版本引用与新增《rev2 重出说明》」。其余字段一字未动。

## 请核对

1. `brief` 现在是否与 `drawings/DRW-0020.md` 相对 `dispatch/DRW-0020-REV2/run/DRW-0020.rev1.md.bak` 的
   正文差异一致（只有标题/开头版本引用 + 新增 `## rev2 重出说明`）？是否还有把 0021 的事实混进 0020 的表述？
2. `reviews/DRW-0020.rev2.review.json` 的 `input.artifact.sha256` / `bytes_len` 是否仍等于当前
   `drawings/DRW-0020.md`（`c28fccac…` / 110816 字节）？`confirmation.drawing_hash` 是否仍是
   `b0fbcd5f…`？`coverage` / `pins` 是否未变？
3. `py -m codist.review check --type drawing --root .` 是否退 0（若 `py` 启动器不可用，用已安装的
   Python 3.12 执行同一模块，只读）？
4. 干跑记录 `## rev2 干跑` 是否仍是上一轮核对过的版本（`at=2026-11-17T01:18:48+08:00`、22 步、
   末条账本 seq249 / 最后里程碑确认 seq248、缺口 1–13、无未决词）？本轮没有改它。

只读，不写文件，不跑完整测试套件，不跑 `drawing check --stage full`。输出 P0/P1/P2/P3 与
`VERDICT: pass|changes-requested`。
