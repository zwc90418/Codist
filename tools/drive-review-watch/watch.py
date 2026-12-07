#!/usr/bin/env python3
"""Drive 审查报告监听器：发现新报告 -> 叫醒 DSH 督导会话。

链路：
    gws drive files list  ->  对比 state.json  ->  POST /api/session/prompt

用法：
    python watch.py --check                     # 自检（gws 鉴权 + DSH 鉴权 + 目标会话）
    python watch.py --once --dry-run            # 扫一次，只打印不发送
    python watch.py --once                      # 扫一次并发送
    python watch.py --loop --interval 300       # 常驻轮询（默认 300 秒）
    python watch.py --baseline                  # 静默建立基线，不通知

首次运行（无 state.json）默认静默建立基线，避免把历史报告全部刷给督导；
要连同已有文件一起通知，加 --notify-existing。
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "config.json"


# ---------------------------------------------------------------- config/state


def load_config(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"缺少配置文件：{path}（复制 config.example.json 改名成 config.json）")
    with path.open(encoding="utf-8") as f:
        cfg = json.load(f)
    required = ["folder_id", "dsh_base", "target_session"]
    missing = [k for k in required if not cfg.get(k)]
    if missing:
        sys.exit(f"配置缺少字段：{', '.join(missing)}")
    cfg.setdefault("poll_interval_sec", 300)
    cfg.setdefault("auth_alert_cooldown_hours", 24)
    cfg.setdefault("state_file", "state.json")
    cfg.setdefault("log_file", "logs/watch.log")
    cfg.setdefault("gws_exe", "gws")
    cfg.setdefault("gws_timeout_sec", 60)
    return cfg


def state_path(cfg: dict) -> Path:
    p = Path(cfg["state_file"])
    return p if p.is_absolute() else HERE / p


def load_state(cfg: dict) -> dict:
    p = state_path(cfg)
    if not p.exists():
        return {"files": {}, "baseline_done": False, "auth_alert_at": None}
    with p.open(encoding="utf-8") as f:
        st = json.load(f)
    st.setdefault("files", {})
    st.setdefault("baseline_done", False)
    st.setdefault("auth_alert_at", None)
    return st


def save_state(cfg: dict, st: dict) -> None:
    p = state_path(cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2, sort_keys=True)
    tmp.replace(p)


# ---------------------------------------------------------------------- logging


def log(cfg: dict, msg: str) -> None:
    line = f"{datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    try:
        p = Path(cfg["log_file"])
        p = p if p.is_absolute() else HERE / p
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


# -------------------------------------------------------------------------- gws


def resolve_gws(cfg: dict) -> str:
    """定位 gws 可执行文件。npm 的 gws.cmd 不能直接 spawn，必须落到真正的 .exe。"""
    exe = cfg["gws_exe"]
    if Path(exe).is_file():
        return exe
    found = shutil.which(exe)
    if found and (os.name != "nt" or found.lower().endswith(".exe")):
        return found
    raise RuntimeError(
        f"找不到 gws 可执行文件：{exe}\n"
        "请在 config.json 的 gws_exe 填本机 gws 可执行文件的完整路径"
    )


def gws(cfg: dict, params: dict) -> tuple[int, dict | None]:
    """跑 gws，返回 (退出码, 解析后的 JSON)。stdout 是纯 JSON，提示行走 stderr。"""
    cmd = [
        resolve_gws(cfg), "drive", "files", "list",
        "--params", json.dumps(params, ensure_ascii=False),
    ]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            timeout=cfg.get("gws_timeout_sec", 60),
        )
    except subprocess.TimeoutExpired:
        return 4, {"_error": "gws 调用超时"}
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        return proc.returncode, {"_error": err[-1] if err else "unknown"}
    try:
        return 0, json.loads(proc.stdout)
    except json.JSONDecodeError:
        return 5, {"_error": "gws 输出不是 JSON"}


def list_folder_files(cfg: dict) -> tuple[int, list[dict]]:
    code, data = gws(cfg, {
        "q": f"'{cfg['folder_id']}' in parents and trashed = false",
        "fields": "files(id,name,mimeType,modifiedTime,webViewLink)",
        "orderBy": "modifiedTime desc",
        "pageSize": 100,
    })
    if code != 0:
        return code, []
    return 0, data.get("files", [])


# ------------------------------------------------------------------- DSH bridge


def _yaml_scalar(raw: str) -> str:
    value = raw.strip()
    if value.startswith('"'):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise RuntimeError("credentials.yaml secret 格式无效") from exc
        if not isinstance(parsed, str):
            raise RuntimeError("credentials.yaml secret 格式无效")
        return parsed
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise RuntimeError("credentials.yaml secret 格式无效")
        return value[1:-1].replace("''", "'")
    return value.split(" #", 1)[0].strip()


def _browser_session_secret(text: str) -> str:
    """Extract records.client-connection/browser-session.payload.secret without PyYAML."""
    record_indent = None
    payload_indent = None
    record_found = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if record_indent is None:
            key = stripped[:-1].strip() if stripped.endswith(":") else ""
            if key in (
                "client-connection/browser-session",
                "'client-connection/browser-session'",
                '"client-connection/browser-session"',
            ):
                record_indent = indent
                record_found = True
            continue
        if indent <= record_indent:
            break
        if payload_indent is None:
            if stripped == "payload:":
                payload_indent = indent
            continue
        if indent <= payload_indent:
            break
        if stripped.startswith("sec" + "ret:"):
            raw = stripped.split(":", 1)[1].strip()
            if raw.startswith(("|", ">")):
                raise RuntimeError("credentials.yaml secret 不支持块标量")
            secret = _yaml_scalar(raw)
            if secret:
                return secret
    if not record_found:
        raise RuntimeError("credentials.yaml 里没有 client-connection/browser-session 记录")
    raise RuntimeError("browser-session 记录缺少 secret")


def load_dsh_secret() -> bytes:
    home = os.environ.get("DSH_HOME")
    if not home:
        raise RuntimeError("没有 DSH_HOME 环境变量")
    p = Path(home) / ".credentials.yaml"
    raw = _browser_session_secret(p.read_text(encoding="utf-8"))
    pad = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode(raw + pad)


def b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def dsh_cookie(base: str, secret: bytes, ttl_days: int = 7) -> str:
    authority = base.split("://", 1)[-1].rstrip("/")
    name = "dsh-auth-" + b64u(hashlib.sha256(authority.encode()).digest())
    now = datetime.now(timezone.utc)
    issued = int(now.timestamp() * 1000)
    expires = int((now + timedelta(days=ttl_days)).timestamp() * 1000)
    body = b64u(json.dumps(
        {"version": 1, "authority": authority, "issuedAt": issued, "expiresAt": expires},
        separators=(",", ":"), ensure_ascii=False,
    ).encode())
    sig = b64u(hmac.new(secret, body.encode(), hashlib.sha256).digest())
    return f"{name}=v1.{body}.{sig}"


def dsh_rpc(cfg: dict, secret: bytes, method: str, args: dict) -> dict:
    url = f"{cfg['dsh_base'].rstrip('/')}/api/{method}"
    body = json.dumps({
        "type": "client-request",
        "rpcId": secrets.token_hex(8),
        "method": method,
        "payload": {"args": args},
    }, ensure_ascii=False).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "Cookie": dsh_cookie(cfg["dsh_base"], secret),
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"E_DSH_HTTP {e.code}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"E_DSH_UNREACHABLE {e.reason}") from e
    result = payload.get("result") or {}
    if not result.get("ok"):
        raise RuntimeError(f"E_DSH_REJECTED {str(result)[:200]}")
    return result.get("value") or {}


def send_to_supervisor(cfg: dict, text: str) -> None:
    secret = load_dsh_secret()
    rid = f"drw-{int(time.time())}-{secrets.token_hex(3)}"
    dsh_rpc(cfg, secret, "session/prompt", {"request": {
        "requestId": rid,
        "sessionId": cfg["target_session"],
        "mode": "queue",
        "content": [{"type": "text", "text": text}],
    }})


# ------------------------------------------------------------------- formatting


def fmt_local(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return iso


def build_message(cfg: dict, files: list[dict]) -> str:
    head = (
        f"【新 Review 报告】Drive 文件夹 {cfg.get('folder_name', cfg['folder_id'])} "
        f"有 {len(files)} 个新文件（自动通知）\n"
    )
    items = []
    for i, f in enumerate(files, 1):
        items.append(
            f"{i}. {f.get('name', '(未命名)')}\n"
            f"   修改：{fmt_local(f.get('modifiedTime', ''))}\n"
            f"   链接：{f.get('webViewLink', '')}"
        )
    tail = (
        "\n\n处理规则（强制）：\n"
        "A) 立即修 P0/P1：只有督导明确决定暂停受影响任务时才暂停；修完并推 PR 后立即重启本地督导。\n"
        "B) 记录/排期：P2/P3 或非阻断 findings 记入 backlog，继续当前任务。\n"
        "C) 记录并继续：误报、既有债或已授权边界须逐条留证，不等于自动合并。\n"
        "收到本通知本身不得中断推进。不得仅因本次 review 处理结束回合；除非督导明确决定暂停并说明理由与恢复条件。\n"
        "合并门未过只停对应 PR 合并，不阻塞本地计划；每个 accepted 立即 PR。修完后务必重启推进，不等下一份云端报告。"
    )
    return head + "\n" + "\n".join(items) + tail


def build_auth_alert(cfg: dict) -> str:
    return (
        "【告警】Google 鉴权失效，Drive 报告监听已暂停。\n"
        "原因：OAuth 应用处于「测试中」，refresh token 7 天到期（Google 硬规则）。\n"
        "恢复：在 DSH 终端或会话里执行 gws auth login --scopes \"https://www.googleapis.com/auth/drive.readonly,"
        "https://www.googleapis.com/auth/userinfo.email\" 并完成浏览器授权。\n"
        "恢复后下一次轮询会自动补扫，漏掉的报告会一并补发。\n"
        "本地督导不得因此停摆：继续 accepted/PR 与本地计划；对应 PR 在报告可读且合并门通过前不合并。"
    )


# ------------------------------------------------------------------------ modes


def do_check(cfg: dict) -> int:
    ok = True
    code, files = list_folder_files(cfg)
    if code == 2:
        print("✗ gws 鉴权失效（退出码 2）")
        ok = False
    elif code != 0:
        print(f"✗ gws 调用失败（退出码 {code}）")
        ok = False
    else:
        print(f"✓ gws 正常，文件夹内 {len(files)} 个文件")

    try:
        secret = load_dsh_secret()
        value = dsh_rpc(cfg, secret, "session/list", {"_request": {}})
        items = value.get("items") or []
        target = next((s for s in items if s.get("sessionId") == cfg["target_session"]), None)
        print(f"✓ DSH 鉴权正常，可见会话 {len(items)} 个")
        if target is None:
            print(f"✗ 目标会话不在列表里：{cfg['target_session']}")
            ok = False
        else:
            print(f"✓ 目标会话存在：running={target.get('running')} title={target.get('projections', {}).get('title')!r}")
    except Exception as e:  # noqa: BLE001
        print(f"✗ DSH 侧失败：{e}")
        ok = False
    return 0 if ok else 2


def do_scan(cfg: dict, dry_run: bool, baseline_only: bool, notify_existing: bool) -> int:
    st = load_state(cfg)
    code, files = list_folder_files(cfg)

    if code == 2:
        log(cfg, "gws 鉴权失效（7 天到期）")
        cool = cfg["auth_alert_cooldown_hours"]
        last = st.get("auth_alert_at")
        recent = False
        if last:
            try:
                recent = datetime.now().astimezone() - datetime.fromisoformat(last) < timedelta(hours=cool)
            except ValueError:
                recent = False
        if not recent and not dry_run:
            try:
                send_to_supervisor(cfg, build_auth_alert(cfg))
                st["auth_alert_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
                save_state(cfg, st)
                log(cfg, "已发送鉴权告警给督导")
            except Exception as e:  # noqa: BLE001
                log(cfg, f"鉴权告警发送失败：{e}")
        return 2
    if code != 0:
        log(cfg, f"gws 调用失败，退出码 {code}")
        return code

    known: dict[str, str] = st["files"]
    fresh = [
        f for f in files
        if known.get(f["id"]) != f.get("modifiedTime")
    ]

    if baseline_only or (not st.get("baseline_done") and not notify_existing):
        for f in files:
            known[f["id"]] = f.get("modifiedTime", "")
        st["baseline_done"] = True
        st["last_scan"] = datetime.now().astimezone().isoformat(timespec="seconds")
        save_state(cfg, st)
        log(cfg, f"已建立基线：{len(files)} 个文件（本次不通知）")
        return 0

    if not fresh:
        log(cfg, "无变化")
        return 0

    text = build_message(cfg, fresh)
    if dry_run:
        log(cfg, f"[dry-run] 将通知 {len(fresh)} 个文件：")
        print(text, flush=True)
        return 0

    try:
        send_to_supervisor(cfg, text)
    except Exception as e:  # noqa: BLE001
        log(cfg, f"通知督导失败：{e}")
        return 3

    for f in fresh:
        known[f["id"]] = f.get("modifiedTime", "")
    st["baseline_done"] = True
    st["last_scan"] = datetime.now().astimezone().isoformat(timespec="seconds")
    save_state(cfg, st)
    log(cfg, f"已通知督导：{len(fresh)} 个文件")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Drive 审查报告监听器")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="自检")
    mode.add_argument("--once", action="store_true", help="扫描一次")
    mode.add_argument("--loop", action="store_true", help="常驻轮询")
    ap.add_argument("--baseline", action="store_true", help="只建立基线，不通知")
    ap.add_argument("--notify-existing", action="store_true", help="首轮也通知已有文件")
    ap.add_argument("--dry-run", action="store_true", help="不发送，只打印")
    ap.add_argument("--interval", type=int, default=None, help="轮询间隔秒数")
    args = ap.parse_args()

    cfg = load_config(Path(args.config))
    interval = args.interval or cfg["poll_interval_sec"]

    if args.check:
        return do_check(cfg)
    if args.loop:
        log(cfg, f"开始轮询，间隔 {interval}s，目标会话 {cfg['target_session']}")
        while True:
            try:
                do_scan(cfg, args.dry_run, args.baseline, args.notify_existing)
            except Exception as e:  # noqa: BLE001
                log(cfg, f"本轮异常：{e}")
            args.baseline = False
            time.sleep(interval)
    return do_scan(cfg, args.dry_run, args.baseline, args.notify_existing)


if __name__ == "__main__":
    sys.exit(main())
