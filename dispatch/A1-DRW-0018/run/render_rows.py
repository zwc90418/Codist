import json

rows = json.load(open("dispatch/A1-DRW-0018/run/steps.json", encoding="utf-8"))
for item in rows:
    tail = " ".join(item["tail"]).replace("|", "/")[:110]
    cmd = item["cmd"].replace("|", "/")
    print(
        "| {task} | {n} | {run} | `{cmd}` | {exit} | {tail} |".format(
            task=item["task"],
            n=item["n"],
            run=item["run"],
            cmd=cmd,
            exit=item["exit"],
            tail=tail,
        )
    )
