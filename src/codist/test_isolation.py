"""Process-scoped unittest gate; a regression guard, not a hostile-code sandbox."""

import os
import re
import runpy
import subprocess
import sys
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from pathlib import Path
from shutil import rmtree
from tempfile import TemporaryDirectory, mkdtemp

SOURCE = Path(__file__).resolve()
PROJECT = SOURCE.parents[2]
DENIED = "E_TEST_ISOLATION"
DENIED_EXIT = 42
_expected = ContextVar("expected_isolation_denial", default=None)

@contextmanager
def expect_denial(argv):
    """Acknowledge one exact launch after its isolation exit has been checked."""
    token = _expected.set((tuple(argv), matches := []))
    try: yield
    finally: _expected.reset(token)
    if not matches: return
    (child, marker, children), = matches
    if child.poll() != DENIED_EXIT: raise AssertionError(f"expected isolation exit {DENIED_EXIT}")
    rmtree(marker.parent)
    children.remove(child)

def command(argv, root):
    if argv and (argv[0] == sys.executable or (name := Path(argv[0]).stem.casefold()) == "py" or name.startswith("python")):
        flags, entry, unsupported = _entrypoint(argv[1:])
        if entry[:2] == ["-m", "unittest"]:
            if unsupported:
                detail = f"{DENIED}: unsupported Python options: {unsupported!r}"
                return [sys.executable, "-I", "-S", "-c", f"import sys; print({detail!r}, file=sys.stderr); sys.exit({DENIED_EXIT})"]
            return _bootstrap((Path(root).resolve(),), entry, flags)
    return argv

def _entrypoint(args):
    remaining, flags, unsupported = iter(args), [], []
    for arg in remaining:
        if arg in {"-", "--"} or not arg.startswith("-"): return flags, [arg, *remaining], unsupported
        if not (match := re.fullmatch(r"-([bBdEiIOPqRsSuvx]*)(?:([cmWX])(.*))?", arg)):
            unsupported.append(arg)
            if arg == "--check-hash-based-pycs": next(remaining, None)
            continue
        prefix, mode, value = match.groups()
        if prefix: (unsupported if {"i", "x"} & set(prefix) else flags).append(f"-{prefix}")
        if not mode: continue
        value = value or next(remaining, "")
        if mode in {"c", "m"}: return flags, [f"-{mode}", value, *remaining], unsupported
        if mode == "X" and value not in {"utf8", "utf8=0", "utf8=1"}: unsupported.append(f"-X {value}")
        else: flags.extend((f"-{mode}", value))
    return flags, [], unsupported

def _bootstrap(roots, args, flags, marker=""):
    return [sys.executable, "-I", "-B", "-X", "utf8", *flags, str(SOURCE), str(marker), *map(str, roots), "--", *args]

def _install(roots, marker):
    protected = {root / name for root in roots for name in ("ledger", "drawings")}
    protected |= {path.resolve() for path in protected}
    children = set()
    launching, resolving = (ContextVar(name, default=False) for name in ("isolated_python_launch", "isolated_path_resolution"))
    popen = subprocess.Popen.__init__
    def deny(detail):
        marker.touch()
        raise PermissionError(f"{DENIED}: {detail}")
    def check(event, path, dir_fd=None):
        if resolving.get() or not isinstance(path, (str, bytes, os.PathLike)): return
        path = Path(os.fsdecode(path))
        if dir_fd not in (None, -1) and not path.is_absolute():
            try: path = Path(os.readlink(f"/proc/self/fd/{dir_fd}")) / path
            except OSError: deny(f"{event}: unverified directory descriptor")
        absolute = Path(os.path.abspath(path))
        token = resolving.set(True)
        try: resolved = path.resolve()
        finally: resolving.reset(token)
        if any(absolute.is_relative_to(base) or resolved.is_relative_to(base) for base in protected): deny(f"{event} {absolute}")
    def guard_path(event, operation):
        def guarded(path, *args, **kwargs):
            check(event, path, kwargs.get("dir_fd"))
            return operation(path, *args, **kwargs)
        return guarded
    def audit(event, args):
        if event in {"open", "os.listdir", "os.scandir", "os.chdir"}:
            check(event, args[0] if args and args[0] is not None else ".")
        elif event in {"os.remove", "os.rmdir", "os.rename", "os.mkdir", "os.chmod", "os.link", "os.symlink"}:
            for path in args[:2 if event in {"os.rename", "os.link", "os.symlink"} else 1]: check(event, path)
        elif event in {"os.system", "os.exec", "os.spawn", "os.posix_spawn", "subprocess.Popen", "os.fork",
                       "os.forkpty", "_winapi.CreateProcess", "os.startfile", "os.startfile/2"} and not launching.get():
            deny(f"unmanaged process via {event}")

    def guarded_popen(self, args, *options, **kwargs):
        if (options or kwargs.get("shell") or kwargs.get("executable") is not None or kwargs.get("pass_fds")
                or not isinstance(args, (list, tuple)) or not args or not isinstance(args[0], (str, os.PathLike))
                or Path(args[0]).resolve() != Path(sys.executable).resolve()):
            deny("only argument-vector Python subprocesses are supported")
        flags, child, unsupported = _entrypoint(args[1:])
        if unsupported: deny(f"unsupported Python options: {unsupported!r}")
        child_roots = roots
        if child[:2] == [str(SOURCE), ""] and "--" in child:
            split = child.index("--")
            child_roots, child = (*roots, *(Path(root).resolve() for root in child[2:split])), child[split + 1:]
        if not child or child[0] in {"-", "--"}: deny("unsupported Python entrypoint")
        child_marker = Path(mkdtemp(dir=marker.parent)) / marker.name
        token = launching.set(True)
        try: popen(self, _bootstrap(child_roots, child, flags, child_marker), **kwargs)
        finally: launching.reset(token)
        children.add(self)
        if (expected := _expected.get()) and tuple(args) == expected[0]: expected[1].append((self, child_marker, children))
    sys.addaudithook(audit)
    for name in ("stat", "lstat", "open"): setattr(os, name, guard_path(f"os.{name}", getattr(os, name)))
    subprocess.Popen.__init__ = guarded_popen
    return children

def _run(args):
    sys.argv = args[1:] if args[0] == "-m" else args[:1] + args[2:] if args[0] == "-c" else args
    if args[0] == "-m": runpy.run_module(args[1], run_name="__main__", alter_sys=True)
    elif args[0] == "-c": exec(compile(args[1], "<string>", "exec"), {"__name__": "__main__"})
    else:
        sys.path.insert(0, str(Path(args[0]).resolve().parent))
        runpy.run_path(args[0], run_name="__main__")

def main():
    split = sys.argv.index("--")
    roots = tuple(dict.fromkeys(Path(value).resolve() for value in [*sys.argv[2:split], PROJECT]))
    sys.path[:0] = [str(Path.cwd()), str(PROJECT / "src")]
    with nullcontext() if sys.argv[1] else TemporaryDirectory(prefix="codist-unittest-") as temp:
        marker = Path(sys.argv[1]) if temp is None else Path(temp) / "denied"
        children = _install(roots, marker)
        try: _run(sys.argv[split + 1:])
        finally:
            if any(child.poll() in (None, DENIED_EXIT) for child in children) or next(marker.parent.rglob(marker.name), None):
                marker.touch()
                print(f"{DENIED}: forbidden operation or unfinished Python subprocess", file=sys.stderr)
                raise SystemExit(DENIED_EXIT)

if __name__ == "__main__":
    sys.modules["codist.test_isolation"] = sys.modules[__name__]
    main()
