# T5 评审假死诊断（2026-11-22）

## 现象

worker（agy）派 codex 评审时偶发「进程活着、CPU 空闲、一条 socket 都没有、`-o` 文件 0 字节」，
表现为模型或中继挂死；最长等过 15 分钟。

## 对照实验

| 实验 | 结果 |
|---|---|
| 督导前台 `codex exec`（带代理） | 6s 返回 |
| 督导前台 `codex exec`（去掉代理） | 6s 返回 |
| 督导前台跑 27KB 真实评审提示词 | ~2 分钟落盘 6.4KB 评审 |
| worker 那个 codex 进程 | 15 分钟 0 字节、CPU 1.4s、0 socket |

无 socket ⇒ 请求从未发出，排除中继、额度、模型。

## 根因

`codex exec` 会往 stdout 打整段过程输出：本目录 `probe-reviewed.attempt2.log` = **323,795 字节**。
worker 把 codex 当后台任务起，子进程 stdout 收进管道；管道缓冲（64KB 量级）写满而父进程不排空时，
codex 阻塞在 write 上 —— 正好是「0 字节 `-o` + 无 socket + CPU 空闲」。
这也解释了间歇性：输出量小的评审（T4-FIX2 两次 40–50s）不堵，长评审必堵。

## 对策

评审统一走 `scripts/review.py`：提示词从文件读、显式关 stdin、**stdout 落文件**、5 分钟超时重试、
超时杀整棵进程树（`codex` 是 `cmd /c` 的孙进程，只杀父进程会留孤儿继续占输出文件）。

## 目录内容

- `probe-reviewed.md`：用该入口跑出的 T5 首轮评审（即 `dispatch/M7B/T5/review/codex-r1.md`）。
- `probe-reviewed.attempt2.log`：证明单次评审 323KB 输出（管道压力来源）。
- `probe-supervisor.*`、`probe-noproxy.*`：带/不带代理的连通性对照。
