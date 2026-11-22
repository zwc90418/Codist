# 通道冒烟（worker 侧）

这是连通性与写权限冒烟，不是施工任务。请严格按下面三步做完，不要读其它文件、不要动 Git：

1. 用 shell 在仓库根 `F:\codist` 下执行：`python -c "print('worker-shell-ok')"`，把输出记下来。
2. 新建文件 `dispatch/M8/_smoke/worker-marker.txt`，内容恰好一行：`WORKER_WRITE_OK 2026-11-23`。
3. 回执只用下面这个格式，不要写别的：

```
CHANNEL_OK
shell=<第 1 步 stdout 去掉首尾空白>
wrote=dispatch/M8/_smoke/worker-marker.txt
cwd=<你执行命令时的工作目录绝对路径>
```
