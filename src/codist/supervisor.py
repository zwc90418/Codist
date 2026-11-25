"""python -m codist.supervisor：机器督导 CLI 入口。"""

from __future__ import annotations

import argparse
import io
import json
import sys
from collections.abc import Sequence
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from . import activation, agents_config, arch_register, arch_schema, clock, drawing, drawing_arch_pin
from . import drawing_registry, drawing_schema, ledger_core, ledger_store, milestones
from . import next as next_route
from . import next_model, plan_inputs, supervisor_loop, supervisor_wake, worker
from . import supervisor_queue as queue_model
from .drawing_codes import is_blocking

COMMANDS = ("check-config", "run", "logs", "queue", "wait", "intervene")
IMPLEMENTED = ("check-config", "run", "logs", "queue", "wait")
USAGE = "usage: python -m codist.supervisor {" + ",".join(COMMANDS) + "} ..."


class _ParserError(ValueError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _ParserError(message)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--project", default="current")


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m codist.supervisor", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command")
    check_config = sub.add_parser("check-config", allow_abbrev=False)
    _add_common(check_config)
    run = sub.add_parser("run", allow_abbrev=False)
    _add_common(run)
    run.add_argument("--max-ticks")
    logs = sub.add_parser("logs", allow_abbrev=False)
    _add_common(logs)
    logs.add_argument("--tail")
    logs.add_argument("--since")
    logs.add_argument("--level")
    wait = sub.add_parser("wait", allow_abbrev=False); _add_common(wait); wait.add_argument("--timeout-s")
    queue = sub.add_parser("queue", allow_abbrev=False)
    actions = queue.add_subparsers(dest="queue_action")
    for action in ("add", "drop", "list"):
        command = actions.add_parser(action, allow_abbrev=False)
        _add_common(command)
        if action != "list":
            command.add_argument("drawing_id")
        if action == "add":
            command.add_argument("--repair", action="store_true")
    return parser


def _parse_positive_int(raw: str | None, path: str) -> int | None:
    if raw is None:
        return None
    try:
        value = int(raw) if raw.isascii() and raw.isdigit() else 0
    except ValueError:
        value = 0
    if value < 1:
        raise supervisor_loop.SupervisorLoopError("E_FIELD_OUT_OF_RANGE", path, "expected a positive integer")
    return value


_SUPERVISOR = {"id": "supervisor", "role": "supervisor"}


class _QueueRuntime:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.queue = queue_model.SupervisorQueue(root, now_fn=clock.utc_now)
        self.store = ledger_store.Ledger(root)
        self.events: list[dict] = []
        self.closed: dict[str, queue_model.DrawingPin] = {}
        self.registered: dict[tuple[str, int], queue_model.DrawingPin] = {}
        self.registry: dict[tuple[str, int], queue_model.DrawingPin] | None = None
        self.blocks: dict[queue_model.DrawingPin, dict] = {}

    def facts(self) -> queue_model.DrawingFacts:
        self.events = (self.store.verified_events() if (self.root / "ledger").exists()
                       and not ledger_store.empty_skeleton(self.root) else [])
        snapshot = queue_model.drawing_facts(self.events)
        self.closed, self.registered, self.active = snapshot.closed, snapshot.registered, snapshot.active
        return snapshot

    def registrations(self) -> dict[tuple[str, int], queue_model.DrawingPin]:
        if self.registry is None:
            self.registry = {(row["drawing_id"], row["revision"]): queue_model.DrawingPin(
                row["drawing_id"], row["revision"], row["drawing_hash"])
                for row in drawing_registry.load_registry(self.root)}
        return self.registry

    def select(self, drawing_id: str, *, repair: bool) -> queue_model.DrawingPin:
        if not queue_model.DRAWING_ID.fullmatch(drawing_id):
            raise queue_model.QueueError(queue_model.CYCLE, f"{drawing_id!r} is not a registered drawing", "business_reject")
        pin = max((pin for pin in self.registrations().values() if pin.drawing_id == drawing_id),
                  key=lambda pin: pin.revision, default=None)
        if pin is None:
            raise queue_model.QueueError(queue_model.CYCLE, f"{drawing_id} is not registered", "business_reject")
        tasks = self.block(pin)["tasks"]
        if repair and (not tasks or any(task["kind"] not in drawing_schema.REPAIR_TASK_KINDS for task in tasks)):
            raise queue_model.QueueError(queue_model.INVALID, "--repair requires an independent repair drawing", "business_reject")
        return pin

    def block(self, pin: queue_model.DrawingPin) -> dict:
        if pin not in self.blocks:
            key = pin.drawing_id, pin.revision
            if (not queue_model.DRAWING_ID.fullmatch(pin.drawing_id)
                    or any(row is None or row.drawing_hash != pin.drawing_hash
                           for row in (self.registrations().get(key), self.registered.get(key)))):
                raise queue_model.QueueError(queue_model.CYCLE, f"{pin.drawing_id} rev{pin.revision} is not registered",
                                             "business_reject")
            block = drawing_registry._registered_text_block(self.root, pin.drawing_id, pin.revision, pin.drawing_hash)
            if block is None or not isinstance(block.get("tasks"), list):
                raise queue_model.QueueError(queue_model.INVALID, f"registered drawing source is unavailable for {pin.drawing_id}")
            self.blocks[pin] = block
        return self.blocks[pin]

    def dependencies(self, pin: queue_model.DrawingPin) -> frozenset[str]:
        return queue_model.dependencies(self.block(pin), pin.drawing_id)

    def activate(self, pin: queue_model.DrawingPin, at: datetime) -> None:
        activation.activate(self.root, pin.drawing_id, pin.revision, actor=_SUPERVISOR, at=at.isoformat(), ledger=self.store)

    def exhausted(self) -> queue_model.TickDecision:
        try:
            plan = plan_inputs.read_milestone_json(self.root)
        except FileNotFoundError:
            return queue_model.TickDecision("standby")
        return queue_model.exhaustion(plan, self.events, self.closed, self.block)

    def tick(self, *, expected: queue_model.DrawingPin | None = None) -> queue_model.TickDecision:
        self.registry, self.blocks = None, {}
        return self.queue.tick(self.facts, self.dependencies, self.activate, self.exhausted, expected=expected)

    def design_confirmation(self, at: datetime) -> dict | None:
        snapshot = self.facts()
        if snapshot.active or snapshot.closed or not any(event["type"] == "prd.registered" for event in self.events):
            return None
        facts = next_route.collect_facts(self.root, events=self.events)
        stage = next_model.select_stage(facts)
        state = self.queue.read() if stage in ("drawing", "dispatch", "close") else queue_model.QueueState()
        if (target := queue_model.confirmation_target(stage, facts, state, milestones.next_rev(self.events))) is None:
            return None
        stage, identity = target
        pending = state.pending[0] if state.pending else None
        grant = queue_model.stage_grant(stage, identity, self.events, at)
        if grant is None:
            return {"stage": stage, "blocker": "BLOCK_CONFIRM_REQUIRED"}
        blocked = {"stage": stage, "grant_seq": grant["seq"], "blocker": "BLOCK_CONFIRM_REQUIRED"}
        if stage == "arch":
            with self.store.locked():
                current_grant = queue_model.stage_grant(stage, identity, self.store.verified_events(), at)
                if current_grant != grant or not arch_schema.ID.fullmatch(identity["id"]):
                    return blocked
                source = self.root / "arch" / f"{identity['id']}.md"
                raw = source.read_bytes()
                text = raw.decode("utf-8")
                block, findings = arch_schema.parse(text)
                if not block or findings or (block.get("arch_id"), block.get("revision")) != (identity["id"], identity["revision"]):
                    return {**blocked, "findings": findings}
                signed = queue_model.signed_arch(text, block, grant, at)
                validated, findings = arch_register.load_text(signed, self.root, path=source, review_snapshot=raw)
                if validated is None or is_blocking(findings):
                    return {**blocked, "findings": findings}
                report = arch_register._commit_registration(self.root, validated, signed, arch_register._split_findings(findings), self.store)
                if not report["ok"]:
                    return {**blocked, "findings": report["findings"]}
        elif stage == "milestones":
            if not (self.root / "docs/MILESTONES.draft.md").is_file():
                return blocked
            with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
                status = milestones.main(["confirm", "--root", str(self.root), "--now", at.isoformat(), "--json"])
            if status:
                return {**blocked, "detail": output.getvalue() or errors.getvalue()}
        else:
            if not all(facts["pins"].values()):
                return blocked
            if pending is None and facts["drawing"] is None:
                findings = self.register_candidate(identity, grant, at)
                if is_blocking(findings):
                    return {**blocked, "findings": findings}
                self.facts()
            pin = pending or self.registered.get((identity["id"], identity["revision"]))
            if pin is None:
                return blocked
            registered = next_route._read_drawing(self.root, asdict(pin))
            if (registered["drift"] or registered["milestone"] != facts["milestone"]
                    or not next_route._drawing_pin_ok(registered, facts["prd"], facts["arch"])):
                return blocked
            if pending is not None:
                self.tick(expected=pending)
            else:
                queue_model.check_order((pin,), self.closed, self.dependencies)
                self.activate(pin, at)
        updated = next_route.collect_facts(self.root)
        return {"stage": next_model.select_stage(updated), "from_stage": stage, "grant_seq": grant["seq"]}

    def register_candidate(self, identity: dict, grant: dict, at: datetime) -> list[dict[str, str]]:
        owner, revision = identity["id"], identity["revision"]
        if not queue_model.DRAWING_ID.fullmatch(owner):
            raise queue_model.QueueError(queue_model.INVALID, "invalid candidate drawing ID")
        text = (self.root / "drawings" / f"{owner}.md").read_text(encoding="utf-8")
        block, findings = queue_model.candidate_block(text, owner, revision)
        if block is None:
            return findings
        findings = drawing_arch_pin._review_findings(block, self.root, owner, revision, now=at.isoformat())
        if is_blocking(findings):
            return findings
        with TemporaryDirectory(dir=self.queue.path.parent) as temp:
            signed = Path(temp) / f"{owner}.md"
            signed.write_text(queue_model.signed_drawing(text, block, grant, at), encoding="utf-8")
            return drawing.check_file(signed, root=self.root, now=at.isoformat())

class SupervisorCli:
    def __init__(self, argv: Sequence[str] | None = None) -> None:
        self.argv = list(sys.argv[1:] if argv is None else argv)

    def run(self) -> int:
        parser = _parser()
        if not self.argv:
            parser.parse_args([])
            print(USAGE, file=sys.stderr)
            return 2
        command = self.argv[0]
        if command in ("-h", "--help"):
            try:
                parser.parse_args(self.argv)
            except SystemExit as exc:
                return int(exc.code or 0)
            return 0
        if command not in COMMANDS:
            print(f"E_FIELD_OUT_OF_RANGE: /command: unknown subcommand {command!r}", file=sys.stderr)
            return 2
        if command not in IMPLEMENTED:
            print(f"E_FIELD_OUT_OF_RANGE: /command: subcommand {command!r} is not implemented yet", file=sys.stderr)
            return 2
        try:
            args = parser.parse_args(self.argv)
        except _ParserError as exc:
            print(f"E_FIELD_OUT_OF_RANGE: /args: {exc}", file=sys.stderr)
            return 2
        except SystemExit as exc:
            return int(exc.code or 0)
        if command == "check-config":
            return self._check_config(args)
        if command == "run":
            return self._run(args)
        if command == "queue":
            return self._queue(args)
        if command == "wait":
            try:
                root, timeout = agents_config.project_root(args.project, args.root), _parse_positive_int(args.timeout_s, "/timeout-s")
                if args.root is None and args.project == "current" and not (root / supervisor_wake.WAKE_PATH.parent).is_dir(): raise ValueError("implicit wait is not implemented for an uninitialized supervisor; use --root to wait before startup")
                print(json.dumps(packet := supervisor_wake.wait(root, timeout_s=timeout), ensure_ascii=False, sort_keys=True)); return 0 if packet else 1
            except (OSError, ValueError) as exc:
                print(f"{supervisor_wake.WAKE_INVALID}: {exc}", file=sys.stderr); return 2
        return self._logs(args)

    def _queue(self, args: argparse.Namespace) -> int:
        if args.queue_action is None:
            print("E_FIELD_OUT_OF_RANGE: /args: bare queue is not implemented; specify add, drop or list", file=sys.stderr)
            return 2
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                runtime = _QueueRuntime(root)
                queue = runtime.queue
                if args.queue_action == "add":
                    def select() -> queue_model.DrawingPin:
                        return runtime.select(args.drawing_id, repair=args.repair)

                    if args.repair:
                        queue.push_repair(select, runtime.facts, runtime.dependencies, runtime.activate)
                        state = queue.read()
                    else:
                        state = queue.add(select, runtime.facts, runtime.dependencies, by=_SUPERVISOR["id"])
                elif args.queue_action == "drop":
                    state = queue.drop(args.drawing_id, runtime.facts, runtime.dependencies)
                else:
                    state = queue.read()
                active = runtime.facts().active
            print(json.dumps({**state.document(), "active": asdict(active) if active else None, "ok": True}, sort_keys=True))
            return 0
        except queue_model.QueueError as exc:
            if args.json:
                print(json.dumps({"ok": False, "code": exc.code, "message": exc.detail, "kind": exc.kind,
                                  "fix": exc.fix}, ensure_ascii=False, sort_keys=True), file=sys.stderr)
            else:
                print(exc, file=sys.stderr)
            return 3 if exc.kind == "system_error" else 2
        except (agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError,
                activation.ActivationError) as exc:
            print(exc, file=sys.stderr)
            return 3 if getattr(exc, "code", None) == "E_INTERNAL" else 2
        except (OSError, ValueError, RuntimeError) as exc:
            error = queue_model.QueueError(queue_model.INVALID, str(exc), "system_error")
            print(error, file=sys.stderr)
            return 3

    def _check_config(self, args: argparse.Namespace) -> int:
        try:
            root = agents_config.project_root(args.project, args.root)
            resolved = agents_config.resolve(root)
        except agents_config.ConfigError as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        print(json.dumps({
            "ok": True,
            "config_digest": resolved.config_digest,
            "supervisor": resolved.supervisor.view(),
        }, ensure_ascii=False, sort_keys=True))
        return 0

    def _run(self, args: argparse.Namespace) -> int:
        try:
            max_ticks = _parse_positive_int(args.max_ticks, "/max-ticks")
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id):
                resolved = agents_config.resolve(root)
                runtime = _QueueRuntime(root)
                progress: dict = {}

                def on_tick(tick_number: int, at: datetime) -> None:
                    nonlocal progress
                    runtime.queue.now_fn = lambda: at
                    try:
                        if not (root / supervisor_wake.WAKE_PATH).is_file() and (confirmation := runtime.design_confirmation(at)) is not None:
                            progress = confirmation
                            loop.ops_log.append("info", "supervisor.queue.design_confirmation", at=at, data=confirmation)
                            if "blocker" in confirmation:
                                loop.request_stop()
                            return
                        if (action := wake.tick(at, runtime.events, drawing_active=runtime.active)) is not None:
                            progress = action
                            return
                        progress = supervisor_wake.queue_tick(runtime, wake, tick_number, at) or progress
                    except queue_model.QueueError as exc:
                        loop.ops_log.append("warn", "supervisor.queue.rejected", at=at,
                                            data={"code": exc.code, "fix": exc.fix, "kind": exc.kind})
                        if exc.kind != "conflict":
                            loop.request_stop()
                        return

                loop = supervisor_loop.SupervisorLoop(root, resolved.supervisor, expected_root_id=root_id, on_tick=on_tick, lifetime=lambda: wake)
                def start(run, at, pool):
                    return supervisor_wake.start_dispatch(root, runtime.store, run, at, pool, clock.utc_now, worker.execute_prepared)
                wake = supervisor_wake.WakeService(root, loop, runtime.store, start=start, prepare=worker.prepare,
                                                   collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts, push=supervisor_wake.dsh_transport())
                summary = loop.run(max_ticks=max_ticks)
        except (agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        except (OSError, ledger_core.LedgerError, activation.ActivationError, queue_model.QueueError) as exc:
            print(exc, file=sys.stderr)
            return 3
        if args.json:
            print(json.dumps({**progress, "heartbeat_writes": summary.heartbeat_writes, "ok": True,
                              "stopped_by": summary.stopped_by, "ticks": summary.ticks}, ensure_ascii=False, sort_keys=True))
        else:
            print(f"ok: ticks={summary.ticks} heartbeat_writes={summary.heartbeat_writes} stopped_by={summary.stopped_by}")
        return 0

    def _logs(self, args: argparse.Namespace) -> int:
        try:
            tail = _parse_positive_int(args.tail, "/tail")
            supervisor_loop.validate_log_filters(tail=tail, since=args.since, level=args.level)
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id):
                entries = supervisor_loop.read_ops_logs(
                    root, tail=tail, since=args.since, level=args.level, expected_root_id=root_id,
                )
        except (agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        if args.json:
            print(json.dumps({"count": len(entries), "entries": entries, "ok": True}, ensure_ascii=False, sort_keys=True))
        else:
            for entry in entries:
                print(json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return 0


def main(argv: Sequence[str] | None = None) -> int:
    return SupervisorCli(argv).run()
if __name__ == "__main__":
    raise SystemExit(main())
