"""``codist.review``：评审的唯一命令面（REQ-127 / AC-152，DRW-0016/T07）。

七个（且只有七个）子命令：``run / check / status / request / tick / argue / waive``。
命令解析、type 闭集与能力表**只在本模块 +** :mod:`codist.review_schema` 判定一次：
``review#main`` 是入口，``review_schema#check_type`` / ``#check_capability`` 是判据。

主体边界（REQ-127）：

- **评审者只读**：``run`` 只写 ``<root>/reviews/`` 下的报告文件；任何子命令都不许写
  被评制品，也不许绕过能力表写账本。``check`` / ``status`` 是纯只读。
- **worker 不直接写账本**：只能经 ``argue`` 入口（``finding.disputed``，REQ-03 的能力表
  本来就只允许 worker 产生该事件），或按合同 ``propose``；其余落账事件由督导经本命令面
  产生（``review.requested`` / ``review.waived``）。
- ``request / tick / argue / waive`` 的允许角色**不在本模块另写一份**：取自
  :func:`codist.ledger_core.allowed_roles`，见 :mod:`codist.review_schema` 的能力表。

DRW-0019/T02 的消费前置（写死，先核再施工）：

- ``run --type <闭集> --artifact <仓库相对 POSIX 路径> --root <树根>``；
- ``tick --root <树根>``；
- ``--root`` 是配置 / 账本 / 报告的唯一读取基（缺省 ``"."``）；``--artifact`` **不**从
  root 解析（同一条命令换 root 只换被读的树，不换被评的字节，见 :func:`artifact_bytes`）。

通道探针 / 退避 / 复用的判定属 ``review_channel``（本轮不存在），这里**惰性导入**：

    review_channel.probe(*, root: str, type: str, artifact: str,
                         artifact_hash: str) -> dict
    review_channel.reuse(*, root: str, type: str, artifact: str,
                         artifact_hash: str) -> dict
    review_channel.backoff(*, root: str, at: str = "") -> dict

返回值合同：``{"ok": bool, "code": str, "message": str, "payload": dict}``；``ok=False``
时 ``code`` 必须是已登记的拒绝码，CLI 原样以 ``E_<CODE>: …`` 打到 stderr 并退出 2。
模块或函数缺失 / 签名不符 / 返回结构不符时，``run``/``tick`` **退出 2 并点名缺哪个
接口**，不抛裸 ``ImportError``，也不静默放行（见 :func:`_invoke_channel`）。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import stat
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Sequence

from . import review_schema
from .ledger_core import PRD_AUTHORIZATION, review_fact_payload

REPORT_DIR = "reviews"
#: 报告里记的 rubric 版本；常量只在 :mod:`codist.review_schema` 定义一次。
RUBRIC = review_schema.RUBRIC
#: 子命令 → 落账事件的必要角色由 review_schema 从 REQ-03 能力表取；这里只放事件。
_CHANNEL_NAMES = ("probe", "reuse", "backoff")
#: 惰性导入接口的签名合同（写进 receipt，T02 按这个形状实现）。
CHANNEL_SIGNATURES = {
    "probe": "probe(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict",
    "reuse": "reuse(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict",
    "backoff": 'backoff(*, root: str, at: str = "") -> dict',
}
CHANNEL_KEYS = ("ok", "code", "message", "payload")
#: type → 豁免事件 ``object.kind``（``ledger_core.REVIEW_FACT_OBJECT_KINDS`` 的子集）。
WAIVE_KINDS = {"prd": "prd", "arch": "arch", "milestones": "milestone", "drawing": "drawing"}
#: argue 的 review_id / fid 只允许**单个安全文件名**（ASCII，无路径分隔符/`.`/`..`）。
ARGUE_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
#: Windows 设备名不能做文件名/目录名；`CON` 与 `con` 在 NTFS 上是同一个别名。
WINDOWS_RESERVED = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{number}" for number in range(1, 10)}
    | {f"lpt{number}" for number in range(1, 10)}
)


def _slug_problem(value: Any, *, label: str) -> str:
    """argue 标识符的路径/键安全判定；返回空串即可用。"""
    if not isinstance(value, str) or not value.strip():
        return f"{label} 必须是非空字符串"
    if not ARGUE_SLUG.fullmatch(value):
        return (
            f"{label}={value!r} 必须是单个安全文件名（ASCII 字母/数字/._-，"
            "不得含路径分隔符、盘符、空白或 . / ..）"
        )
    if value in (".", "..") or ".." in value:
        return f"{label}={value!r} 不得含 `..` 段（路径别名会撞同一份反证）"
    if value.endswith(".") or value.endswith(" "):
        return f"{label}={value!r} 不得以点或空格结尾（Windows 会把它折成另一个名字）"
    if value.casefold() in WINDOWS_RESERVED or value.split(".", 1)[0].casefold() in WINDOWS_RESERVED:
        return f"{label}={value!r} 是 Windows 设备名，不能做文件名/目录名"
    return ""


def _canonical_slug(value: Any) -> str:
    """路径与幂等键统一用 ASCII casefold：`F-01` 与 `f-01` 不得落成两份事件。"""
    return value.casefold() if isinstance(value, str) else ""


# --------------------------------------------------------------------------- #
# 输出与拒绝
# --------------------------------------------------------------------------- #


def _emit(findings: list[dict[str, str]], *, as_json: bool = False) -> int:
    """拒绝：stderr 第一条必须是 ``E_<CODE>: …``；``--json`` 另把机器面打到 stdout。"""
    for item in findings:
        print(
            f"{item['code']}: {item['path']}: {item['message']}",
            file=sys.stderr,
        )
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2, sort_keys=True))
    return 2


def _reject(code: str, message: str, *, path: str = "/") -> int:
    return _emit([review_schema.finding(code, path, message)])


def _internal(message: str, *, as_json: bool = False) -> int:
    print(f"E_INTERNAL: {message}", file=sys.stderr)
    if as_json:
        print(json.dumps(
            [{"code": "E_INTERNAL", "path": "/", "message": message}],
            ensure_ascii=False, indent=2, sort_keys=True,
        ))
    return 3


def _same_bytes(path: Path, data: bytes) -> bool:
    try:
        return path.is_file() and not _is_reparse_link(path) and path.read_bytes() == data
    except OSError:
        return False


def _publish_no_clobber(temp: Path, target: Path, data: bytes) -> str:
    """发布报告：**绝不覆盖**已有文件；返回 ``published`` / ``same`` / ``occupied``。

    用同目录硬链接代替 ``os.replace``：目标已存在时 ``os.link`` 直接失败，不会
    截断/替换任何既有文件（包括被 junction 换进来的制品）。临时文件由调用方在
    确认 inode 不变后清理；本函数不做任何删除。
    """
    try:
        if target.exists():
            return "same" if _same_bytes(target, data) else "occupied"
        os.link(temp, target)
        return "published"
    except FileExistsError:
        return "same" if _same_bytes(target, data) else "occupied"


def _reconfigure() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


class ReviewParser(argparse.ArgumentParser):
    """用法错误也走统一拒绝面：首行 ``E_FIELD_MISSING: …``，退出 2。"""

    #: ``main`` 在 parse 前根据 argv 设置；只影响用法错误的 --json 机器面。
    as_json = False

    def error(self, message: str) -> None:  # noqa: D401 - argparse 约定
        print(f"E_FIELD_MISSING: /argv: {message}", file=sys.stderr)
        if type(self).as_json:
            print(json.dumps(
                [{"code": "E_FIELD_MISSING", "path": "/argv", "message": message}],
                ensure_ascii=False, indent=2, sort_keys=True,
            ))
        raise SystemExit(2)


# --------------------------------------------------------------------------- #
# 参数解析（review#main 的唯一命令面）
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    """七个（且只有七个）子命令；参数语义只在这里登记一次。"""
    parser = ReviewParser(
        prog="python -m codist.review",
        description="评审的唯一入口：run/check/status/request/tick/argue/waive（REQ-127）",
    )
    common = ReviewParser(add_help=False)
    common.add_argument("--root", default=".", help="配置/账本/报告的唯一读取基（缺省 .）")
    common.add_argument("--json", action="store_true", help="机器输出（排序固定）")
    common.add_argument("--actor", default="", choices=review_schema.ROLE_NAMES,
                        help="执行者角色；缺省按子命令取，仍过同一张能力表")
    common.add_argument("--at", default="", help="注入时钟（ISO-8601 带时区；不读墙钟）")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", parents=[common],
                         help="跑一轮评审：只写 reviews/ 下的报告")
    run.add_argument("--type", required=True, choices=review_schema.TYPE_CHOICES)
    run.add_argument("--artifact", required=True, help="仓库相对 POSIX 路径（不从 --root 解析）")
    run.add_argument("--report", default="", help="报告文件（必须落在 <root>/reviews/）")

    check = sub.add_parser("check", parents=[common],
                           help="只读校验指定 type 的评审记录/占位")
    check.add_argument("--type", required=True, choices=review_schema.TYPE_CHOICES)

    status = sub.add_parser("status", parents=[common], help="只读状态汇总")
    status.add_argument("--type", default="", choices=("",) + review_schema.TYPES)

    request = sub.add_parser("request", parents=[common],
                             help="督导申请一轮评审（落 review.requested）")
    request.add_argument("--type", required=True, choices=review_schema.TYPE_CHOICES)
    request.add_argument("--artifact", required=True, help="仓库相对 POSIX 路径")
    request.add_argument("--review-id", default="", help="评审标识；缺省取制品 stem")
    request.add_argument("--dispatch-id", default="", help="派工标识")
    request.add_argument("--rubric", default=RUBRIC, help="rubric 版本")

    sub.add_parser("tick", parents=[common], help="按退避到期重试（落 review.requested）")

    argue = sub.add_parser("argue", parents=[common],
                           help="worker 经 argue 入口申请（落 finding.disputed）")
    argue.add_argument("--fid", required=True, help="finding 的稳定 id")
    argue.add_argument("--reason", required=True, help="反证：为什么这条不成立/不该这个级别")
    argue.add_argument("--review-id", default="", help="评审标识；决定反证文件的目录")

    waive = sub.add_parser("waive", parents=[common],
                           help="督导按 operator 授权落豁免（落 review.waived）")
    waive.add_argument("--type", required=True, choices=review_schema.TYPES)
    waive.add_argument("--artifact-id", required=True, help="被豁免对象的 id")
    waive.add_argument("--revision", required=True, type=int, help="被豁免版本（≥1）")
    waive.add_argument("--expires-at", required=True, help="到期（ISO-8601 带时区）")
    waive.add_argument("--authorization", required=True,
                       help="operator 授权来源，形如 operator@<时点或决定号>:<理由>")
    waive.add_argument("--reason", required=True, help="豁免理由")
    return parser


# --------------------------------------------------------------------------- #
# 共用校验：type / actor / root / artifact / 报告目标
# --------------------------------------------------------------------------- #


def artifact_bytes(value: str) -> bytes:
    """``--artifact`` 的解析基是**当前工作目录**，不是 ``--root``。

    签名刻意不接收 root：同一条命令换 root 只换被读的树，不换被评的字节。
    """
    return Path(value).read_bytes()


def artifact_digest(value: str) -> str:
    """被评字节的 sha256；同样不接收 root。"""
    return hashlib.sha256(artifact_bytes(value)).hexdigest()


def check_artifact(value: str) -> list[dict[str, str]]:
    """仓库相对 POSIX 路径；盘符、绝对路径、反斜杠与 ``..`` 一律拒。"""
    if not isinstance(value, str) or not value.strip():
        return [review_schema.finding(
            "E_FIELD_MISSING", "/artifact",
            "缺 --artifact：必须是仓库相对 POSIX 路径（如 drawings/DRW-0001.md）",
        )]
    if "\\" in value or ":" in value or Path(value).is_absolute():
        return [review_schema.finding(
            "E_CMD_NOT_PORTABLE", "/artifact",
            f"--artifact={value!r} 不是仓库相对 POSIX 路径：去掉盘符/绝对路径/反斜杠",
        )]
    if any(part in ("", ".", "..") for part in value.split("/")):
        return [review_schema.finding(
            "E_CMD_NOT_PORTABLE", "/artifact",
            f"--artifact={value!r} 含空段/./..：路径口径必须是仓库相对 POSIX 路径",
        )]
    return []


def _check_root(root: str) -> list[dict[str, str]]:
    if not isinstance(root, str) or not root.strip():
        return [review_schema.finding("E_FIELD_MISSING", "/root", "缺 --root（缺省是 .）")]
    if not Path(root).is_dir():
        return [review_schema.finding(
            "E_FIELD_MISSING", "/root",
            f"--root={root!r} 不是目录：配置/账本/报告的唯一读取基必须存在",
        )]
    return []


def report_path(root: str, artifact: str, requested: str = "", suffix: str = "") -> Path:
    """报告文件的唯一推导：``<root>/reviews/<artifact stem>[.<suffix>].report.md``。

    ``root`` 只拼接一次；显式 ``--report`` 相对路径按同一个 ``root`` 解析，
    且必须落在 ``<root>/reviews/`` 内。默认名带内容后缀，避免同一命令的重跑
    用不同内容撞同一文件（no-clobber 发布不允许覆盖）。
    """
    base = Path(root).resolve()
    if requested:
        target = Path(requested)
        return target if target.is_absolute() else base / target
    marker = f".{suffix}" if suffix else ""
    return base / REPORT_DIR / f"{Path(artifact).stem}{marker}.report.md"


def _within(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _is_reparse_link(path: Path) -> bool:
    """符号链接 / Windows junction / 其它 reparse point：写入边界一律不跟随。"""
    try:
        if path.is_symlink():
            return True
    except OSError:
        return True
    if os.name != "nt":
        return False
    try:
        attributes = path.lstat().st_file_attributes
    except (OSError, AttributeError):
        return False
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _dir_identity(path: Path) -> tuple[int, int] | None:
    """目录的 ``(st_dev, st_ino)``；写入前后比较，检测父目录被换掉。"""
    try:
        info = path.stat(follow_symlinks=False)
    except OSError:
        return None
    return (info.st_dev, info.st_ino)


def _dir_changed(path: Path, identity: tuple[int, int] | None) -> bool:
    return identity is None or _dir_identity(path) != identity


def _bind_directory(path: Path) -> tuple[tuple[int, int] | None, str]:
    """把写入绑定到一个**已验真实目录**；返回 ``(identity, problem)``。

    绑定动作本身不可被链接重定向：先 ``lstat`` 拒 reparse，再要求 ``S_ISDIR``，
    再复查一次 identity。调用方在发布前/后继续用 :func:`_dir_changed` 比较。
    """
    if _is_reparse_link(path):
        return None, f"{path} 是符号链接/junction：目录绑定拒绝"
    try:
        info = path.stat(follow_symlinks=False)
    except OSError as exc:
        return None, f"{path} 无法 stat：{exc}"
    if not stat.S_ISDIR(info.st_mode):
        return None, f"{path} 不是目录"
    identity = (info.st_dev, info.st_ino)
    if _is_reparse_link(path):
        return None, f"{path} 在绑定期间变成符号链接/junction"
    if _dir_changed(path, identity):
        return None, f"{path} 在绑定期间被替换"
    return identity, ""


def reviews_container(root: str) -> Path:
    """``<root>/reviews`` 的**真实**容器；调用方不得再用未解析的路径判边界。"""
    return Path(root).resolve() / REPORT_DIR


def check_reviews_container(root: str) -> list[dict[str, str]]:
    """``reviews/`` 必须是 root 内的真实目录；链接/junction 直接拒（c3 的只读边界）。"""
    container = reviews_container(root)
    if not container.exists():
        return []
    if _is_reparse_link(container):
        return [review_schema.finding(
            "E_CAPABILITY", f"/{REPORT_DIR}",
            f"{REPORT_DIR}/ 是符号链接/junction：报告容器不得指向制品、账本或 root 外",
        )]
    if not container.is_dir():
        return [review_schema.finding(
            "E_CAPABILITY", f"/{REPORT_DIR}",
            f"{REPORT_DIR}/ 必须是目录（实际是文件或其它类型）",
        )]
    try:
        if container.resolve() != container:
            return [review_schema.finding(
                "E_CAPABILITY", f"/{REPORT_DIR}",
                f"{REPORT_DIR}/ 解析后不在 <root>/{REPORT_DIR}/：报告容器不得逃逸",
            )]
    except OSError as exc:
        return [review_schema.finding(
            "E_CAPABILITY", f"/{REPORT_DIR}", f"{REPORT_DIR}/ 无法解析：{exc}",
        )]
    return []


def check_path_links(root: str, target: Path) -> list[dict[str, str]]:
    """目标自身与 ``reviews/`` 到目标父目录的每一段都不得是链接/junction。"""
    container = reviews_container(root)
    if _is_reparse_link(target):
        return [review_schema.finding(
            "E_CAPABILITY", "/path",
            f"写入目标 {target} 是符号链接/junction：不得借链接写回制品或账本",
        )]
    if not _within(target, container):
        return []
    current = container
    for part in target.relative_to(container).parts[:-1]:
        current = current / part
        if current.exists() and _is_reparse_link(current):
            return [review_schema.finding(
                "E_CAPABILITY", "/path",
                f"写入路径上的 {current} 是符号链接/junction：报告不得逃逸 {REPORT_DIR}/",
            )]
    return []


def check_report_target(root: str, artifact: str, requested: str = "") -> list[dict[str, str]]:
    """只读证据：报告只能落在 ``<root>/reviews/``；写制品或账本一律拒。

    写权限本身归 :func:`review_schema.check_write_target`（能力表一处判定）；
    这里补“报告路径”的容器约束、链接逃逸与制品同文件（含硬链接）检查。
    """
    problems = check_reviews_container(root)
    if problems:
        return problems
    target = report_path(root, artifact, requested)
    try:
        resolved = target.resolve()
    except OSError as exc:
        return [review_schema.finding("E_CAPABILITY", "/report", f"报告路径无法解析：{exc}")]
    artifact_path = Path(artifact)
    artifact_target = (artifact_path if artifact_path.is_absolute()
                       else Path.cwd() / artifact_path).resolve()
    ledger_target = (Path(root).resolve() / "ledger").resolve()
    container = reviews_container(root)
    if resolved == artifact_target:
        return review_schema.check_write_target("run", "artifact") + [review_schema.finding(
            "E_CAPABILITY", "/report",
            f"报告不得指向被评制品 {artifact!r}：评审者只读，只写 "
            f"{REPORT_DIR}/ 下的报告文件",
        )]
    if _within(resolved, ledger_target):
        return review_schema.check_write_target("run", "ledger")
    if not _within(resolved, container):
        return [review_schema.finding(
            "E_CAPABILITY", "/report",
            f"报告只能写 <root>/{REPORT_DIR}/ 下的文件，实际目标 {resolved}",
        )]
    if resolved.parent != container:
        return [review_schema.finding(
            "E_CAPABILITY", "/report",
            f"报告必须是 <root>/{REPORT_DIR}/ 的直接子文件（不得写子目录）：{resolved}",
        )]
    problems = check_path_links(root, target)
    if problems:
        return problems
    if resolved.exists():
        try:
            if os.path.samefile(resolved, artifact_target):
                return review_schema.check_write_target("run", "artifact") + [
                    review_schema.finding(
                        "E_CAPABILITY", "/report",
                        "报告路径与制品是同一个文件（硬链接）：评审不得改制品",
                    )
                ]
            if resolved.stat().st_nlink > 1:
                return [review_schema.finding(
                    "E_CAPABILITY", "/report",
                    f"报告目标 {resolved} 已有多个硬链接：不得借共享 inode "
                    "覆盖其它制品或账本",
                )]
        except OSError as exc:
            return [review_schema.finding(
                "E_CAPABILITY", "/report", f"报告目标无法做链接检查：{exc}",
            )]
    return []


def _check_actor(name: str, args: argparse.Namespace) -> tuple[str, list[dict[str, str]]]:
    actor = review_schema.actor_for(name, args.actor)
    return actor, review_schema.check_capability(name, actor)


def _common(name: str, args: argparse.Namespace) -> tuple[list[dict[str, str]], str]:
    """name/type/actor 的共用判定；返回 ``(findings, actor)``。"""
    findings = list(review_schema.check_type(getattr(args, "type", ""))) \
        if hasattr(args, "type") and args.type else []
    actor, actor_findings = _check_actor(name, args)
    findings.extend(actor_findings)
    if any(item["code"] == "E_CAPABILITY" for item in actor_findings):
        # REQ-03：被拒的发起动作本身要留痕；复用账本既有的 capability.denied 审计。
        _audit_capability_denial(name, args, actor)
    return findings, actor


def _audit_capability_denial(name: str, args: argparse.Namespace, actor: str) -> None:
    """把越权的事件申请写进既有 ``capability.denied`` 审计；尽力而为，不掩盖原拒绝。"""
    event = review_schema.ledger_event(name)
    if event is None:
        return
    try:
        root = getattr(args, "root", ".")
        if not _ledger_exists(root):
            return
        identity = (
            str(getattr(args, "review_id", "") or "")
            or str(getattr(args, "artifact_id", "") or "")
            or Path(str(getattr(args, "artifact", "") or "review")).stem
            or "review"
        )
        _ledger(root)._record_denial(  # noqa: SLF001 - 复用账本唯一审计入口
            event,
            {"role": actor, "id": "codist.review"},
            {"kind": "review", "id": identity},
            "role not allowed: review capability table（REQ-03）",
        )
    except Exception:  # noqa: BLE001 - 存在性检查/审计写入失败都不得掩盖原始拒绝
        return


# --------------------------------------------------------------------------- #
# 惰性导入 review_channel（DRW-0019/T02 的消费合同）
# --------------------------------------------------------------------------- #


def _interface_problem(module: Any, name: str) -> list[dict[str, str]]:
    function = getattr(module, name, None) if module is not None else None
    if callable(function):
        return []
    missing = "codist.review_channel" if module is None else f"review_channel.{name}"
    return [review_schema.finding(
        "E_FIELD_MISSING", f"/channel/{name}",
        f"缺接口 {missing}：run/tick 的通道判定属 review_channel（DRW-0019/T02），"
        f"合同是 {CHANNEL_SIGNATURES[name]}；模块/函数缺失时退 2，不静默放行",
    )]


def _load_channel() -> tuple[Any, list[dict[str, str]]]:
    try:
        module = importlib.import_module("codist.review_channel")
    except ImportError as exc:
        return None, [review_schema.finding(
            "E_FIELD_MISSING", "/channel",
            f"缺接口 codist.review_channel（"
            + " / ".join(f"review_channel.{name}" for name in _CHANNEL_NAMES)
            + f"）：{exc}；run/tick 需要 "
            + " / ".join(CHANNEL_SIGNATURES[name] for name in _CHANNEL_NAMES)
            + "（T02 的消费合同，见 receipt）",
        )]
    except Exception as exc:  # noqa: BLE001 - 通道模块自身坏了也是缺接口，不是静默放行
        return None, [review_schema.finding(
            "E_FIELD_MISSING", "/channel",
            f"codist.review_channel 不可用：{type(exc).__name__}: {exc}",
        )]
    return module, []


def _invoke_channel(name: str, **kwargs: Any) -> tuple[dict[str, Any] | None, list[dict[str, str]], int]:
    """调用一个通道接口；返回 ``(result, findings, exit)``，空 findings 才算成功。"""
    module, problems = _load_channel()
    if problems:
        return None, problems, 2
    problems = _interface_problem(module, name)
    if problems:
        return None, problems, 2
    try:
        result = getattr(module, name)(**kwargs)
    except TypeError as exc:
        return None, [review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 签名不符：{exc}；合同是 {CHANNEL_SIGNATURES[name]}",
        )], 2
    except Exception as exc:  # noqa: BLE001 - 接口内部错误是系统故障（3），不是放行
        return None, [review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 抛了 {type(exc).__name__}: {exc}",
        )], 3
    problems = _check_channel_result(name, result)
    return result, problems, 2 if problems else 0


def _write_problem(name: str, target: str) -> list[dict[str, str]]:
    """能力表判“这个子命令能不能写这种目标”；所有写路径先过这里。"""
    return review_schema.check_write_target(name, target)


def _check_backoff_result(result: dict[str, Any]) -> list[dict[str, str]]:
    """``backoff.payload`` 的严格合同（T02 必须按这个形状返回，tick 才敢落账）。

    - ``due``：数组；每项是**非空** ``review_id`` 字符串，或含非空 ``review_id`` 的对象；
    - ``retry_after``：恰好三段非负整数秒（AC-28 的 15m / 1h / 3h）。
    缺字段/形状不符 → 2 并点名 ``review_channel.backoff.payload.*``，不静默当成 0 条。
    """
    payload = result.get("payload")
    if not isinstance(payload, dict):
        return [review_schema.finding(
            "E_FIELD_MISSING", "/channel/backoff/payload",
            "review_channel.backoff 的 payload 必须是对象（含 due / retry_after）",
        )]
    findings: list[dict[str, str]] = []
    due = payload.get("due")
    if not isinstance(due, list):
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/channel/backoff/payload/due",
            "backoff.payload.due 必须是数组（没有到期任务也要返回 []）",
        ))
    else:
        for index, item in enumerate(due):
            identifier = item if isinstance(item, str) else (
                item.get("review_id") if isinstance(item, dict) else None
            )
            if not isinstance(identifier, str) or not identifier.strip():
                findings.append(review_schema.finding(
                    "E_TYPE_MISMATCH", f"/channel/backoff/payload/due/{index}",
                    "due 的每一项必须是非空 review_id 字符串，或含非空 review_id 的对象",
                ))
    retry_after = payload.get("retry_after")
    if (
        not isinstance(retry_after, list)
        or len(retry_after) != 3
        or any(
            not isinstance(value, int) or isinstance(value, bool) or value < 0
            for value in retry_after
        )
    ):
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/channel/backoff/payload/retry_after",
            "backoff.payload.retry_after 必须是恰好三段非负整数秒（15m / 1h / 3h）",
        ))
    return findings


def _check_channel_result(name: str, result: Any) -> list[dict[str, str]]:
    """返回结构合同：``{ok: bool, code: str, message: str, payload: dict}``。"""
    if not isinstance(result, dict):
        return [review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 必须返回 {list(CHANNEL_KEYS)}，实际 {type(result).__name__}",
        )]
    problems: list[dict[str, str]] = []
    missing = [key for key in CHANNEL_KEYS if key not in result]
    if missing:
        problems.append(review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 的返回缺 {missing}；合同是 {list(CHANNEL_KEYS)}",
        ))
    if "ok" in result and not isinstance(result["ok"], bool):
        problems.append(review_schema.finding(
            "E_TYPE_MISMATCH", f"/channel/{name}/ok", "ok 必须是布尔",
        ))
    for key in ("code", "message"):
        if key in result and not isinstance(result[key], str):
            problems.append(review_schema.finding(
                "E_TYPE_MISMATCH", f"/channel/{name}/{key}", f"{key} 必须是字符串",
            ))
    if "payload" in result and not isinstance(result["payload"], dict):
        problems.append(review_schema.finding(
            "E_TYPE_MISMATCH", f"/channel/{name}/payload", "payload 必须是对象",
        ))
    return problems


def _registered_code_problem(code: Any) -> str:
    """通道返回的拒绝码必须是全仓已登记码，且不能带换行（首行协议）。"""
    from .code_registry import is_known_reject_code

    if not isinstance(code, str) or not code or "\n" in code or "\r" in code:
        return "code 必须是非空单行字符串"
    if not is_known_reject_code(code):
        return f"code={code!r} 不是已登记的拒绝码（codist.code_registry）"
    return ""


def _channel_refusal(name: str, result: dict[str, Any], *, as_json: bool = False) -> int:
    """``ok=False`` 时把通道的拒绝码原样作为首行输出（W-03/W-04/W-05 的口径）。"""
    code = result.get("code")
    message = result.get("message")
    problems: list[dict[str, str]] = []
    problem = _registered_code_problem(code)
    if problem:
        problems.append(review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}/code",
            f"review_channel.{name} 的拒绝结构不成立：{problem}",
        ))
    if not isinstance(message, str) or "\n" in message or "\r" in message:
        problems.append(review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}/message",
            f"review_channel.{name} 的 message 必须是单行字符串（首行协议）",
        ))
    if problems:
        return _emit(problems, as_json=as_json)
    print(f"{code}: /channel/{name}: {message}", file=sys.stderr)
    if as_json:
        print(json.dumps(
            [{"code": code, "path": f"/channel/{name}", "message": message}],
            ensure_ascii=False, indent=2, sort_keys=True,
        ))
    return 2


# --------------------------------------------------------------------------- #
# 账本落账（只经 REQ-03 的能力表）
# --------------------------------------------------------------------------- #


def _ledger(root: str):
    from .ledger_store import Ledger

    return Ledger(root)


def _ledger_exists(root: str) -> bool:
    """账本当前段是否存在；**查询失败不能当成“没有账本”**。

    权限/元数据故障返回 ``True``，让真实读写路径暴露错误并按内部故障（3）处理；
    这样存在性检查本身不会抛裸异常、也不会把“查不了”误判成“没有”。
    """
    try:
        return _ledger(root).path.is_file()
    except OSError:
        return True


def _append_event(
    root: str, event: str, review_id: str, payload: dict[str, Any], *, actor: str, at: str
) -> int:
    """按能力表落一条事件；调用方负责先把 ``actor`` 过 review_schema。"""
    appended = _ledger(root).append(
        event,
        {"role": actor, "id": "codist.review"},
        {"kind": "review", "id": review_id, "rev": 1},
        payload,
        at=at or None,
    )
    return int(appended["seq"])


def _ledger_refusal(exc: Exception, *, as_json: bool = False) -> int:
    """只有既有的账本/封套拒绝错误才映射 2/4；其余异常一律内部故障（3）。"""
    from .code_registry import is_known_reject_code
    from .ledger_core import EnvelopeError, LedgerError

    detail = getattr(exc, "detail", "") or str(exc)
    if isinstance(exc, (LedgerError, EnvelopeError)):
        code = getattr(exc, "code", "")
        if is_known_reject_code(code):
            print(f"{code}: /ledger: {detail}", file=sys.stderr)
            if as_json:
                print(json.dumps(
                    [{"code": code, "path": "/ledger", "message": detail}],
                    ensure_ascii=False, indent=2, sort_keys=True,
                ))
            return 4 if code == "E_LEDGER_BUSY" else 2
    return _internal(
        f"账本写入失败（非账本拒绝，{type(exc).__name__}）：{detail}", as_json=as_json,
    )


def _requested_payload(
    review_id: str, *, source: str, artifact: str = "", type: str = "",
    dispatch_id: str = "", rubric: str = RUBRIC,
) -> dict[str, Any]:
    """``review.requested`` 的形状（``ledger_shapes`` 的六个必填面）。"""
    package: dict[str, Any] = {"source": source}
    checklist: dict[str, Any] = {"source": source}
    if artifact:
        package["artifact"] = artifact
    if type:
        package["type"] = type
        checklist["type"] = type
    return {
        "review_id": review_id,
        "dispatch_id": dispatch_id,
        "package": package,
        "channels": ["auto"],
        "rubric": rubric,
        "checklist": checklist,
    }


# --------------------------------------------------------------------------- #
# 七个子命令
# --------------------------------------------------------------------------- #


def command_run(args: argparse.Namespace) -> int:
    findings, _actor = _common("run", args)
    findings.extend(check_artifact(args.artifact))
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("run", "report"))
    findings.extend(check_report_target(args.root, args.artifact, args.report))
    if findings:
        return _emit(findings, as_json=args.json)

    try:
        digest = artifact_digest(args.artifact)
    except OSError as exc:
        return _emit([review_schema.finding(
            "E_FIELD_MISSING", "/artifact", f"读不到 --artifact={args.artifact!r}：{exc}",
        )], as_json=args.json)

    probe, problems, code = _invoke_channel(
        "probe", root=args.root, type=args.type,
        artifact=args.artifact, artifact_hash=digest,
    )
    if problems:
        return _emit(problems, as_json=args.json) if code == 2 else _internal(
            "; ".join(item["message"] for item in problems), as_json=args.json,
        )
    assert probe is not None
    if not probe["ok"]:
        return _channel_refusal("probe", probe, as_json=args.json)
    reuse, problems, code = _invoke_channel(
        "reuse", root=args.root, type=args.type,
        artifact=args.artifact, artifact_hash=digest,
    )
    if problems:
        return _emit(problems, as_json=args.json) if code == 2 else _internal(
            "; ".join(item["message"] for item in problems), as_json=args.json,
        )
    assert reuse is not None
    if not reuse["ok"]:
        return _channel_refusal("reuse", reuse, as_json=args.json)

    # 报告正文先算出来（默认文件名带内容后缀），再对真实目标做写前复检。
    channel = {
        "probe": probe.get("payload") or {},
        "reuse": reuse.get("payload") or {},
    }
    document, problems = _run_report(args, digest, channel)
    if problems:
        return _emit(problems, as_json=args.json)
    body = _render_report(args, digest, channel, document)
    suffix = "" if args.report else hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]
    target = report_path(args.root, args.artifact, args.report, suffix)
    problems = check_report_target(
        args.root, args.artifact,
        args.report or f"{REPORT_DIR}/{target.name}",
    )
    if problems:
        return _emit(problems, as_json=args.json)
    container = reviews_container(args.root)
    if target.parent.resolve() != container:
        return _emit([review_schema.finding(
            "E_CAPABILITY", "/report",
            "报告必须是 <root>/reviews/ 的直接子文件；子目录会被拒绝",
        )], as_json=args.json)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        # 绑定已验目录的 (dev, ino)：绑定前后都拒链接；父目录被换掉就丢弃临时文件、不发布。
        identity, problem = _bind_directory(container)
        if identity is None:
            return _emit([review_schema.finding(
                "E_CAPABILITY", "/report", f"无法绑定报告目录：{problem}",
            )], as_json=args.json)
        if target.exists():
            if _is_reparse_link(target):
                return _emit([review_schema.finding(
                    "E_CAPABILITY", "/report", f"报告目标 {target} 是链接/junction",
                )], as_json=args.json)
            if target.stat().st_nlink > 1:
                return _emit([review_schema.finding(
                    "E_CAPABILITY", "/report",
                    f"报告目标 {target} 已有多个硬链接：不得借共享 inode 覆盖其它文件",
                )], as_json=args.json)
        problems = check_path_links(args.root, target)
        if problems:
            return _emit(problems, as_json=args.json)
        body_bytes = body.encode("utf-8")
        try:
            descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError:
            # 目标已存在：同字节幂等；不同字节拒绝，绝不覆盖/删除。
            if not _same_bytes(target, body_bytes):
                return _emit([review_schema.finding(
                    "E_CAPABILITY", "/report",
                    f"报告目标 {target} 已存在且内容不同：评审不得覆盖既有文件",
                )], as_json=args.json)
        else:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(body_bytes)
                handle.flush()
                os.fsync(handle.fileno())
        if _dir_changed(container, identity) or target.parent.resolve() != container:
            return _internal("报告发布后目录标识变化：结果不可信，请重跑", as_json=args.json)
    except (OSError, TypeError, ValueError) as exc:
        return _internal(f"写报告 {target} 失败：{type(exc).__name__}: {exc}",
                         as_json=args.json)
    container = reviews_container(args.root)
    relative = target.relative_to(container) if _within(target, container) else target
    payload = {
        "type": args.type, "artifact": args.artifact, "sha256": digest,
        "report": relative.as_posix(), "channel": channel,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"review run: type={args.type} artifact={args.artifact} "
            f"sha256={digest} report={relative.as_posix()}"
        )
    return 0


def _run_report(
    args: argparse.Namespace, digest: str, channel: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """把一次 ``run`` 落成 ``codist/review@2`` 文档（写报告路径的唯一入口）。

    三轴（``mode`` / ``stage``）来自 :func:`codist.review_model.axes`——**机器算**，
    不是命令行声明。报告随后过 :func:`codist.review_schema.validate_report`（上限/
    排序/形状只在那一处），因此 ``review.py`` 不复制任何上限常量。

    这样产生的运行记录**不是放行依据**：``coverage`` 为空、``reviewer`` 没有声明
    独立性、``at`` 在未注入时钟时是 :data:`review_schema.AT_UNSPECIFIED`；
    :func:`review_schema.check_release_basis` 会拒绝它。真实评审结论由后续
    rubric 任务写进 ``reviews/*.review.json``。
    """
    from . import review_model

    try:
        machine = review_model.axes(args.root, args.type, args.artifact)
    except review_model.AxisError as exc:
        return {}, [review_schema.finding(exc.code, exc.path, exc.detail)]
    try:
        size = len(artifact_bytes(args.artifact))
    except OSError as exc:
        return {}, [review_schema.finding(
            "E_FIELD_MISSING", "/artifact", f"读不到 --artifact={args.artifact!r}：{exc}",
        )]
    document: dict[str, Any] = {
        "schema": review_schema.SCHEMA,
        "type": args.type,
        "mode": machine["mode"],
        "stage": machine["stage"],
        "input": {
            "artifact": {
                "kind": machine["kind"],
                "id": machine["artifact_id"],
                "rev": machine["revision"],
                "label": args.artifact,
                "sha256": digest,
                "bytes_len": size,
                "path": args.artifact,
            },
            "pins": [],
            "rubric": RUBRIC,
            "materials": {
                "channel": hashlib.sha256(
                    review_schema.canonical_bytes(channel)
                ).hexdigest(),
            },
        },
        "coverage": {field: [] for field in review_schema.COVERAGE_FIELDS},
        "findings": [],
        "exits": [],
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "codist.review",
            "role": "reviewer",
            "independence_declared": False,
        },
        "at": args.at or review_schema.AT_UNSPECIFIED,
        "brief": (
            f"{args.type} 评审运行记录：mode={machine['mode']} "
            f"stage={machine['stage']}；本轮只完成通道探针与报告落盘，"
            "rubric 结论由后续评审任务产生；coverage 为空、未声明独立性，"
            "本报告不作为放行依据。"
        ),
    }
    problems, _canonical = review_schema.validate_report(document)
    return document, problems


def _render_report(
    args: argparse.Namespace, digest: str, channel: dict[str, Any],
    document: dict[str, Any],
) -> str:
    """确定性报告（不读墙钟）：同一输入快照 + 同一参数 → 同一字节。

    人读部分是头部 + 通道 JSON 围栏（T02 的消费者按 `` ```json `` 解析）；
    机器面是第二段围栏里的 ``codist/review@2`` 报告本身。
    """
    header = [
        f"# 评审报告：{args.artifact}",
        "",
        f"- schema: {document['schema']}",
        f"- type: {document['type']}",
        f"- mode: {document['mode']}",
        f"- stage: {document['stage']}",
        f"- artifact: {args.artifact}",
        f"- artifact_sha256: {digest}",
        f"- root: {args.root}",
        f"- at: {document['at']}",
        f"- rubric: {RUBRIC}",
        f"- conclusion: {document['conclusion']}",
        "",
        f"brief: {document['brief']}",
        "",
        "```json",
        json.dumps(channel, ensure_ascii=False, indent=2, sort_keys=True),
        "```",
        "",
        f"```{review_schema.SCHEMA}",
        json.dumps(
            review_schema.normalize_report(document),
            ensure_ascii=False, indent=2, sort_keys=True,
        ),
        "```",
        "",
    ]
    return "\n".join(header)


def command_check(args: argparse.Namespace) -> int:
    findings, _actor = _common("check", args)
    findings.extend(_check_root(args.root))
    if findings:
        return _emit(findings, as_json=args.json)
    findings = _record_findings(Path(args.root), args.type)
    if findings:
        return _emit(findings, as_json=args.json)
    payload = {"type": args.type, "root": args.root, "records": "ok"}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review check: type={args.type} root={args.root} records=ok")
    return 0


def _record_findings(root: Path, artifact_type: str) -> list[dict[str, str]]:
    """只校验与 type 有关的占位/记录形状；结论是否可放行归注册门（T02/T12）。"""
    from . import review_placeholder

    findings: list[dict[str, str]] = []
    directory = root / REPORT_DIR
    for path in sorted(directory.glob("*.placeholder.json")):
        data, error = _load_json(path)
        if error:
            findings.append(review_schema.finding(
                "E_PLACEHOLDER_SHAPE", path.as_posix(),
                f"{path.name} 不是合法 JSON 对象：{error}",
            ))
            continue
        assert data is not None
        artifact = data.get("artifact") if isinstance(data.get("artifact"), dict) else {}
        if artifact.get("kind") != artifact_type:
            continue
        findings.extend(_relocate(review_placeholder.validate_placeholder(data), path))
    for path in sorted(directory.glob("*.review.json")):
        data, error = _load_json(path)
        if error:
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(),
                f"{path.name} 不是合法 JSON 对象：{error}",
            ))
            continue
        assert data is not None
        artifact = data.get("artifact")
        if not isinstance(artifact, dict):
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(),
                f"{path.name} 缺 artifact{{kind,id,rev,hash}}",
            ))
            continue
        if artifact.get("kind") != artifact_type:
            continue
        if not isinstance(artifact.get("id"), str) or not artifact.get("id", "").strip():
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(), f"{path.name} 的 artifact.id 必须是非空字符串",
            ))
    return findings


def _load_json(path: Path) -> tuple[dict[str, Any] | None, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    if not isinstance(data, dict):
        return None, f"顶层是 {type(data).__name__}，不是 JSON 对象"
    return data, ""


def _relocate(findings: list[dict[str, str]], path: Path) -> list[dict[str, str]]:
    return [
        {"code": item["code"], "severity": item.get("severity", "block"),
         "path": f"{path.as_posix()}{item['path']}", "message": item["message"]}
        for item in findings
    ]


def command_status(args: argparse.Namespace) -> int:
    findings, _actor = _common("status", args)
    findings.extend(_check_root(args.root))
    if findings:
        return _emit(findings, as_json=args.json)
    directory = Path(args.root) / REPORT_DIR
    placeholders = sorted(directory.glob("*.placeholder.json"))
    records = sorted(directory.glob("*.review.json"))
    reports = sorted(directory.glob("*.report.md"))
    if args.type:
        placeholders = [path for path in placeholders if _file_kind(path) == args.type]
        records = [path for path in records if _file_kind(path) == args.type]
    counts = {
        "type": args.type or "*",
        "placeholders": len(placeholders),
        "reviews": len(records),
        "reports": len(reports),
    }
    if args.json:
        print(json.dumps(counts, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review status: root={args.root}")
        print(
            f"type={counts['type']} placeholders={counts['placeholders']} "
            f"reviews={counts['reviews']} reports={counts['reports']}"
        )
    return 0


def _file_kind(path: Path) -> str:
    data, error = _load_json(path)
    if error or data is None:
        return ""
    artifact = data.get("artifact")
    return str(artifact.get("kind", "")) if isinstance(artifact, dict) else ""


def command_request(args: argparse.Namespace) -> int:
    findings, actor = _common("request", args)
    findings.extend(check_artifact(args.artifact))
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("request", "ledger"))
    event = review_schema.ledger_event("request")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/request",
            "能力表里 request 没有落账事件：命令面与能力表漂移",
        ))
    if findings:
        return _emit(findings, as_json=args.json)
    review_id = args.review_id.strip() or Path(args.artifact).stem
    payload = _requested_payload(
        review_id, source="request", artifact=args.artifact, type=args.type,
        dispatch_id=args.dispatch_id, rubric=args.rubric,
    )
    return _land(args, event or "", review_id, payload, actor)


def command_tick(args: argparse.Namespace) -> int:
    findings, actor = _common("tick", args)
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("tick", "ledger"))
    event = review_schema.ledger_event("tick")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/tick",
            "能力表里 tick 没有落账事件：命令面与能力表漂移",
        ))
    if findings:
        return _emit(findings, as_json=args.json)
    result, problems, code = _invoke_channel("backoff", root=args.root, at=args.at)
    if problems:
        return _emit(problems, as_json=args.json) if code == 2 else _internal(
            "; ".join(item["message"] for item in problems), as_json=args.json,
        )
    assert result is not None
    if not result["ok"]:
        return _channel_refusal("backoff", result, as_json=args.json)
    problems = _check_backoff_result(result)
    if problems:
        return _emit(problems, as_json=args.json)
    payload = result.get("payload") or {}
    due = payload.get("due") or []
    identifiers = [
        item if isinstance(item, str) else item["review_id"]
        for item in due
    ]
    if identifiers and not _ledger_exists(args.root):
        return _emit([review_schema.finding(
            "E_LEDGER_MISSING", "/ledger",
            f"tick 有 {len(identifiers)} 条到期评审要落 {event}，但 <root> 下没有账本；"
            "不创建账本，也不静默丢任务",
        )], as_json=args.json)
    landed: list[int] = []
    if _ledger_exists(args.root):
        for review_id in identifiers:
            try:
                landed.append(_append_event(
                    args.root, event or "", review_id,
                    _requested_payload(review_id, source="tick"), actor=actor, at=args.at,
                ))
            except Exception as exc:  # noqa: BLE001 - 账本拒绝有自己的码，不吞
                return _ledger_refusal(exc, as_json=args.json)
    output = {
        "root": args.root,
        "due": len(identifiers),
        "landed": landed,
        "ledger": "present" if _ledger_exists(args.root) else "absent",
        "retry_after": payload.get("retry_after", []),
    }
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"review tick: root={args.root} due={len(identifiers)} "
            f"landed={len(landed)} ledger={output['ledger']}"
        )
    return 0


def _find_verified_event(
    ledger: Any, event: str, fid: str, review_id: str
) -> dict[str, Any] | None:
    """锁内按**规范化** ``(fid, review_id)`` 找既有事件；必须过哈希链验证后才算权威。"""
    wanted_fid = _canonical_slug(fid)
    wanted_review = _canonical_slug(review_id)
    for item in ledger.verified_events():
        if item.get("type") != event:
            continue
        payload = item.get("payload") or {}
        if (
            _canonical_slug(payload.get("fid")) == wanted_fid
            and _canonical_slug(payload.get("review_id")) == wanted_review
        ):
            return item
    return None


def _render_argue(
    fid: str, review_id: str, actor: str, at: str, reason: str
) -> str:
    return (
        f"# argue {fid}\n\n"
        f"- review: {review_id}\n"
        f"- actor: {actor}\n"
        f"- at: {at or 'unspecified'}\n\n"
        f"## 反证\n\n{reason}\n"
    )


def command_argue(args: argparse.Namespace) -> int:
    findings, actor = _common("argue", args)
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("argue", "ledger"))
    findings.extend(_write_problem("argue", "argue"))
    event = review_schema.ledger_event("argue")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/argue",
            "能力表里 argue 没有落账事件：命令面与能力表漂移",
        ))
    # 只有真正省略（空串）才用默认；首尾/全空白是非法输入，必须原样拒。
    review_id = "argue" if args.review_id == "" else args.review_id
    if not args.reason.strip():
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/reason",
            "argue 必须带 fid 与反证：只写“我不同意”不算可核的申请（REQ-127）",
        ))
    for label, value in (("fid", args.fid), ("review_id", review_id)):
        problem = _slug_problem(value, label=label)
        if problem:
            findings.append(review_schema.finding(
                "E_FIELD_OUT_OF_RANGE", f"/{label}", problem,
            ))
    findings.extend(check_reviews_container(args.root))
    if findings:
        return _emit(findings, as_json=args.json)

    container = reviews_container(args.root)
    # 路径与幂等键都用 casefold 后的稳定 slug：大小写/`.` 别名不会撞同一份反证。
    raw_target = (
        container
        / _canonical_slug(review_id)
        / "argue"
        / f"{_canonical_slug(args.fid)}.md"
    )
    problems = check_path_links(args.root, raw_target)
    if problems:
        return _emit(problems, as_json=args.json)
    target = raw_target.resolve()
    if not _within(target, container):
        return _emit([review_schema.finding(
            "E_CAPABILITY", "/path", "argue 的反证文件只能写 <root>/reviews/ 下",
        )], as_json=args.json)
    if not _ledger_exists(args.root):
        return _emit([review_schema.finding(
            "E_LEDGER_MISSING", "/ledger", "argue 必须落在账本里；<root> 下没有账本",
        )], as_json=args.json)
    body = _render_argue(args.fid, review_id, actor, args.at, args.reason)
    pending = target.with_name(f".{target.name}.pending")
    from .ledger_core import EnvelopeError, LedgerBusy, LedgerError

    ledger = _ledger(args.root)
    try:
        # 临界区从“取锁”开始：恢复文件只由持锁者创建；落账与发布同一把锁。
        with ledger.locked():
            for candidate in (raw_target, pending):
                problems = check_path_links(args.root, candidate)
                if problems:
                    return _emit(problems, as_json=args.json)
            for candidate in (pending, target):
                if candidate.exists():
                    if candidate.is_dir() or _is_reparse_link(candidate):
                        return _emit([review_schema.finding(
                            "E_CAPABILITY", "/path",
                            f"{candidate} 是目录/链接：恢复文件与反证都必须是普通文件",
                        )], as_json=args.json)
            existing = _find_verified_event(ledger, event or "", args.fid, review_id)
            if existing is not None:
                # 一条 finding 只落一次事件；重放/并发时以账本事实为准，文件跟随事件。
                recorded = existing.get("payload") or {}
                recorded_actor = (existing.get("actor") or {}).get("role") or actor
                sequence = int(existing["seq"])
                body = _render_argue(
                    str(recorded.get("fid") or args.fid),
                    str(recorded.get("review_id") or review_id),
                    str(recorded_actor),
                    args.at,
                    str(recorded.get("reason") or args.reason),
                )
            else:
                appended = ledger.append(
                    event or "",
                    {"role": actor, "id": "codist.review"},
                    {"kind": "review", "id": review_id, "rev": 1},
                    {"fid": args.fid, "reason": args.reason, "review_id": review_id},
                    at=args.at or None,
                    locked=True,
                )
                sequence = int(appended["seq"])
            target.parent.mkdir(parents=True, exist_ok=True)
            argue_dir = target.parent
            container_identity, problem = _bind_directory(container)
            argue_identity, argue_problem = _bind_directory(argue_dir)
            if container_identity is None or argue_identity is None:
                return _emit([review_schema.finding(
                    "E_CAPABILITY", "/path",
                    f"无法绑定反证目录：{problem or argue_problem}",
                )], as_json=args.json)
            body_bytes = body.encode("utf-8")
            try:
                descriptor = os.open(
                    pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600,
                )
            except FileExistsError:
                if not _same_bytes(pending, body_bytes):
                    return _emit([review_schema.finding(
                        "E_CAPABILITY", "/path",
                        f"恢复材料 {pending} 已存在且内容不同：不得覆盖，请人工处理",
                    )], as_json=args.json)
            else:
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(body_bytes)
                    handle.flush()
                    os.fsync(handle.fileno())
            if (
                _dir_changed(container, container_identity)
                or _dir_changed(argue_dir, argue_identity)
                or pending.parent.resolve() != argue_dir
            ):
                return _internal(
                    f"反证目录在写入期间被替换：恢复材料 {pending} 保留，不发布、不删除",
                    as_json=args.json,
                )
            outcome = _publish_no_clobber(pending, target, body_bytes)
            if outcome == "occupied":
                return _emit([review_schema.finding(
                    "E_CAPABILITY", "/path",
                    f"既有反证 {target} 与账本事件不同：不得覆盖，恢复材料保留",
                )], as_json=args.json)
            # .pending 是恢复材料：成功发布后也保留（同字节可复用），不做路径删除。
            if (
                _dir_changed(container, container_identity)
                or _dir_changed(argue_dir, argue_identity)
                or target.parent.resolve() != argue_dir
            ):
                return _internal(
                    "反证发布后目录标识变化：结果不可信，请重跑", as_json=args.json,
                )
    except LedgerBusy as exc:
        return _ledger_refusal(exc, as_json=args.json)  # 未触碰共享文件
    except (LedgerError, EnvelopeError) as exc:
        return _ledger_refusal(exc, as_json=args.json)  # 先输出原始码，不按可疑路径清理
    except OSError as exc:
        return _internal(
            f"发布 argue 反证失败（账本事件已落；恢复材料 {pending}）："
            f"{type(exc).__name__}: {exc}",
            as_json=args.json,
        )
    except Exception as exc:  # noqa: BLE001 - 非账本异常统一走 E_INTERNAL/3
        return _ledger_refusal(exc, as_json=args.json)
    output = {"fid": args.fid, "seq": sequence, "evidence": target.name}
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review argue: fid={args.fid} seq={sequence} evidence={target.name}")
    return 0


def _offset_time(value: Any) -> bool:
    """带时区的 ISO-8601；没有时区就判不了到期，按不可核处理（fail-closed）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def command_waive(args: argparse.Namespace) -> int:
    findings, actor = _common("waive", args)
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("waive", "ledger"))
    findings.extend(_write_problem("waive", "waiver"))
    event = review_schema.ledger_event("waive")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/waive",
            "能力表里 waive 没有落账事件：命令面与能力表漂移",
        ))
    if args.revision < 1:
        findings.append(review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/revision", "revision 必须是 ≥1 的整数",
        ))
    if not args.artifact_id.strip():
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/artifact-id", "waive 必须点名被豁免对象的 id",
        ))
    if not _offset_time(args.expires_at):
        findings.append(review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/expires-at",
            f"expires_at={args.expires_at!r} 必须是带时区的 ISO-8601（到期判不了就不许入账）",
        ))
    if not args.reason.strip():
        findings.append(review_schema.finding("E_FIELD_MISSING", "/reason", "waive 必须写理由"))
    if PRD_AUTHORIZATION.fullmatch(args.authorization.strip()) is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/authorization",
            "waive 必须带 operator 授权来源（operator@<时点或决定号>:<理由>）；"
            "督导不能自己豁免（REQ-110）",
        ))
    if findings:
        return _emit(findings, as_json=args.json)
    payload = review_fact_payload(
        object_kind=WAIVE_KINDS[args.type],
        object_id=args.artifact_id,
        revision=args.revision,
        reason=args.reason,
        expires_at=args.expires_at,
        authorization=args.authorization,
    )
    try:
        ledger = _ledger(args.root)
        actor_value = {"role": actor, "id": "codist.review"}
        if event == "review.waived":
            appended, created = ledger.record_waiver(
                payload, actor=actor_value, at=args.at or None,
            )
        else:
            appended = ledger.append(
                event or "",
                actor_value,
                {"kind": WAIVE_KINDS[args.type], "id": args.artifact_id,
                 "rev": args.revision},
                payload,
                at=args.at or None,
            )
            created = True
    except Exception as exc:  # noqa: BLE001 - 五事实/时区/越权都有自己的码
        return _ledger_refusal(exc, as_json=args.json)
    output = {
        "event": event,
        "type": args.type,
        "artifact_id": args.artifact_id,
        "revision": args.revision,
        "seq": appended["seq"],
        "created": created,
    }
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"review waive: {args.type} {args.artifact_id} rev{args.revision} "
            f"seq={appended['seq']} created={'yes' if created else 'no'}"
        )
    return 0


def _land(
    args: argparse.Namespace, event: str, review_id: str,
    payload: dict[str, Any], actor: str,
) -> int:
    """request 的落账路径：没有账本就不伪造事件。"""
    if not _ledger_exists(args.root):
        return _emit([review_schema.finding(
            "E_LEDGER_MISSING", "/ledger",
            f"{event} 必须落在账本里；<root> 下没有账本",
        )], as_json=args.json)
    try:
        sequence = _append_event(args.root, event, review_id, payload, actor=actor, at=args.at)
    except Exception as exc:  # noqa: BLE001
        return _ledger_refusal(exc, as_json=args.json)
    output = {"event": event, "review_id": review_id, "seq": sequence}
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review {args.command}: {event} review_id={review_id} seq={sequence}")
    return 0


_HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "run": command_run,
    "check": command_check,
    "status": command_status,
    "request": command_request,
    "tick": command_tick,
    "argue": command_argue,
    "waive": command_waive,
}


def main(argv: Sequence[str] | None = None) -> int:
    """``review#main``：先解析（doctor 的漂移判定要在 parse_args 处截获），再分派。"""
    values = list(sys.argv[1:] if argv is None else argv)
    ReviewParser.as_json = "--json" in values
    parser = build_parser()
    args = parser.parse_args(values)
    _reconfigure()
    handler = _HANDLERS.get(args.command)
    if handler is None:  # pragma: no cover - argparse 已保证闭集
        return _reject("E_FIELD_OUT_OF_RANGE", f"未知子命令 {args.command!r}")
    return handler(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
