#!/usr/bin/env python3
"""Windstorm Tardigrade: bring Claude Code sessions back after a reboot or a crash, and say what is running.

  record              write down every live session (a timer runs this every 5 minutes)
  record --accept NAME   for one running session: its row takes the login it runs on now (your word for it)
  let-go              where no session runs: move every recorded session to the down list (your word for it)
  revive [--boot]     start every recorded session that is not running (runs once after boot)
  revive --only NAME  bring back just that one
  revive --dry-run --all   show the start line of every recorded session, as if none ran
                      (add --start-file to also print each start file, to the screen only)
  trust on|off        opt in (or out): after a restart, answer Claude Code's "trust this folder?"
                      for a session's own folder. Off unless you switch it on.
  census [--json]     what is running, what runs with no window open, what is down
  report              the last restore's timeline, and what still needs a person
  adopt NAME          keep one running session on the record that a loose_skip pattern leaves out
                      (adopt --undo NAME takes it back out)
  open                open a terminal window for each hidden session
  setup / uninstall   install or remove the boot service and the record timer
  --dry-run           with record, revive, let-go, open or setup: say what would happen, change nothing
                      (not yet on Windows: open, trust, report, adopt, and the wake-up note)

Rules it keeps:
  * A session comes back as itself: `claude --resume <its own id>` in its own folder, with its own
    model, effort and permission mode. Its name and its whole conversation come back with it.
  * Never a second copy. A session id that any live process on this machine holds is never started.
  * It never ends a session and never answers a dialog for you (one exception, only if you switch it
    on: `trust on`). It types one thing into a session, and only into one it started itself: its
    wake-up note, once that session is loaded and idle. `"wake": "idle"` switches the note off.
  * Nothing but the start command is ever on a command line: the note is typed, and the settings a
    session needs are in a start file that only your account and this computer's administrators can
    read. A command line is what a broad, match-by-text
    kill command is matched against.
  * It never stores a token or a key. For a login token it keeps the variable's name and an 8-digit
    one-way fingerprint, so it can tell whether a session came back on the same login.
  * The record is never overwritten by a half-started machine, and never by an empty list. Sessions
    that vanish together (a crash) stay on the record for some hours, so they still come back.
  * Other users' sessions on a shared machine are counted by program name; nothing else of them is read by
    this code (on Linux the system's ps, run for the process list, opens more of every process).

Standard library only. Record: ~/.config/windstorm-tardigrade/lanes.json
Log: ~/.local/state/windstorm-tardigrade/tardigrade.log
"""
import sys

FLOOR = (3, 9)      # G5.11 (T58): the lowest Python this runs on (Apple's developer tools on macOS 13 bring 3.9.6)


def too_old(found, floor=FLOOR, windows=None):
    """G5.11: the words for a Python below the floor; None at the floor or above. Asked before anything else is
    loaded or made. The whole file keeps to Python 3.6's grammar, so that an older python3 gets as far as this
    and says so, instead of a SyntaxError that names no cause. G5.55 (T192): on Windows the words never name
    python3, Windows' own stand-in from the Store, which runs nothing. G5.74 (T250): there
    they lead with the Python launcher, py -3 (python.org's installer with its defaults puts only py on PATH),
    with the install manager's setting first in PowerShell's form, so the step installs no Python by itself;
    python only for a Python on PATH."""
    if tuple(found[:2]) >= tuple(floor):
        return None
    if windows is None:
        windows = sys.platform.startswith("win")
    py = "python" if windows else "python3"
    said = ("Windstorm Tardigrade stopped before doing anything: it runs on Python %d.%d or newer, and this %s "
            "(%s) is Python %s. Nothing was made or changed. "
            % (floor[0], floor[1], py, sys.executable or "its path is not known", ".".join(str(x) for x in found[:3])))
    if windows:
        return said + ("Next step: start it with a Python that is %d.%d or newer, by the Python launcher `py -3`; in "
                       "PowerShell `$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='0'; py -3 --version` says which one it "
                       "finds (`python --version` only for a Python on PATH, with the same setting first)."
                       % (floor[0], floor[1]))
    return said + ("Next step: start it with a python3 that is %d.%d or newer (`python3 --version` says which one a "
                   "command line finds)." % (floor[0], floor[1]))


if too_old(sys.version_info):
    if sys.stderr is None:  # G2.83 (T208, family rule 55 (g)): stderr closed before the run (`2>&-`): the line is
        import os           # dropped, as for a reader already gone, and the exit is still 2
        sys.stderr = open(os.devnull, "w", encoding="utf-8", errors="backslashreplace")
    try:
        sys.stderr.write(too_old(sys.version_info) + "\n")
        sys.stderr.flush()
    except OSError as e:    # G2.83 (T208): a reader that stopped (EPIPE; EINVAL on Windows) still gets the exit 2
        if not isinstance(e, BrokenPipeError) and e.errno not in (32, 22):
            raise
        import os
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stderr.fileno())
        except (AttributeError, OSError, ValueError):
            sys.stderr = open(os.devnull, "w", encoding="utf-8", errors="backslashreplace")
    sys.exit(2)

VERSION = "0.1.12"
# G5.71 (T242): what does not run on Windows yet, each with what a person does there meanwhile
WINDOWS_NOT_YET = {
    "open": "Each session Tardigrade brings back there has a window of its own, so none is hidden.",
    "wait": "On Linux and macOS it is a step of a start, not a command for you.",
    "held": "On Linux and macOS it is a step of a start, not a command for you.",
    "trust": "Where Claude Code asks whether you trust a folder, answer it in that session's window.",
    "report": "census says which sessions run and which are down.",
    "adopt": "To keep a session that a loose_skip pattern leaves out, take that pattern out of the setting.",
}

def stopped_reader(e):
    """G2.83 (T208, family rule 55): a write failed because the program reading it stopped reading: BrokenPipeError,
    or errno EPIPE, or EINVAL (what Windows gives for the same write). Nothing else is: a full disk is not."""
    import errno
    return isinstance(e, BrokenPipeError) or getattr(e, "errno", None) in (errno.EPIPE, errno.EINVAL)


def closed_before(stream):
    """G2.83 (T208, family rule 55 (g)): a stream closed before the run (`cmd >&-`) is None in Python, and a write to
    None is AttributeError. Such a stream counts as a reader already gone: it gets a writer on the null device, so its
    lines are dropped and each keeps its own exit code. Made before anything else opens a file, so the null device
    takes the closed descriptor itself, and a program the run starts writes there, never into a file of the run's."""
    if stream is not None:
        return stream
    import os
    return open(os.devnull, "w", encoding="utf-8", errors="backslashreplace")


class ReaderGuard:
    """G2.83 (T208): stdout or stderr, with one change. A write or flush that fails because its reader stopped points
    the stream's file at the null device (so what Python still holds for it, and its own flush at exit, go there
    too), and the run goes on to its end and its own exit code: nothing is left part way. Any other failed write
    is raised as before."""

    def __init__(self, stream):
        self._stream = stream

    def _gone(self):
        import os
        try:
            fd = os.open(os.devnull, os.O_WRONLY)
            os.dup2(fd, self._stream.fileno())
            os.close(fd)
        except (AttributeError, OSError, ValueError):
            self._stream = open(os.devnull, "w", encoding="utf-8", errors="backslashreplace")

    def write(self, text):
        try:
            return self._stream.write(text)
        except OSError as e:
            if not stopped_reader(e):
                raise
            self._gone()
            return len(text)

    def flush(self):
        try:
            self._stream.flush()
        except OSError as e:
            if not stopped_reader(e):
                raise
            self._gone()
            try:
                self._stream.flush()
            except OSError as e2:
                if not stopped_reader(e2):
                    raise

    def __getattr__(self, name):
        return getattr(self._stream, name)


# G5.51 (T185), G5.71 (T242): on Windows a command that does not run there yet stops here, at its first act: before any
# folder, lock, log line, record or setting is made. --version and help are answered here too. Every other command goes on.
if __name__ == "__main__" and sys.platform.startswith("win"):
    # G5.54 (T191, family rule 52 (i)): Windows' Python writes a pipe in the code page (cp1252), not UTF-8, and
    # reads stdin the same way, so all three are UTF-8 before anything prints. The handler is the run's own (T115):
    # under UTF-8 it replaces only a lone surrogate (a byte of a name that was not UTF-8), as a backslash form that
    # names the byte where "?" would hide it, and it never raises.
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        try:
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    sys.stdout, sys.stderr = closed_before(sys.stdout), closed_before(sys.stderr)   # G2.83 (T208, rule 55 (g))
    sys.stdout, sys.stderr = ReaderGuard(sys.stdout), ReaderGuard(sys.stderr)      # G2.83 (T208)
    if sys.argv[1:2] == ["--version"]:
        print(VERSION)
        sys.exit(0)
    if sys.argv[1:2] in (["-h"], ["--help"], ["help"]):
        print(__doc__)
        sys.exit(0)
    if sys.argv[1:2] and sys.argv[1] in WINDOWS_NOT_YET:
        print("`%s` is not yet on Windows: nothing was made or changed. %s" % (sys.argv[1], WINDOWS_NOT_YET[sys.argv[1]]))
        sys.exit(1)

import errno
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import tempfile
import time

if sys.platform == "win32":     # G1.38 (T237): Windows has no fcntl; the record lock is msvcrt's there
    import msvcrt
    fcntl = None
else:
    import fcntl
    msvcrt = None

HOME = os.path.expanduser("~")
MAC = sys.platform == "darwin"
WIN = sys.platform == "win32"   # G1.38 (T237); the tests' stand-in for Windows sets it on Linux, with a stand-in WinApi
CFG_DIR = os.path.join(HOME, ".config", "windstorm-tardigrade")
STATE = os.path.join(HOME, ".local", "state", "windstorm-tardigrade")
TABLE = os.path.join(CFG_DIR, "lanes.json")
RECORD_LOCK = os.path.join(STATE, "record.lock")    # G1.27 (T168): held by every write of the record, read to write
PASS_PATH = os.path.join(STATE, "record-pass.json")      # on Windows: when a record last read what runs (G3.60, T241)
SKIP_PATH = os.path.join(STATE, "record-skipped.json")   # a record skipped on a failed read: since when, and why (T55)
BOOT_WIN_FILE = os.path.join(STATE, "boot-windows.txt")   # G1.38 (T237): this boot's start as first read (Windows)
LOG = os.path.join(STATE, "tardigrade.log")
INSTALL_DIR = os.path.join(HOME, ".local", "share", "windstorm-tardigrade")
ARGS = sys.argv[2:]
DRY = "--dry-run" in ARGS
# G5.15 (T78), family rule 27: the test behaviour (shorter waits, stand-in facts) takes two keys, the setting AND the
# marker the test suite writes in the scratch home it made. The setting alone changes nothing, and the run says so.
TEST_MARK = os.path.join(HOME, "tardigrade-test-home")
TEST_MARK_TEXT = "made by Windstorm Tardigrade's test suite for one run in this scratch home"


def test_marked():
    try:
        st = os.lstat(TEST_MARK)
        if not stat.S_ISREG(st.st_mode) or (hasattr(os, "getuid") and st.st_uid != os.getuid()) or st.st_size > 4096:
            return False
        with open(TEST_MARK, encoding="utf-8") as f:
            return f.read().startswith(TEST_MARK_TEXT)
    except (OSError, UnicodeDecodeError):
        return False


TESTING = os.environ.get("TARDIGRADE_TESTING") == "1" and test_marked()
TESTING_IGNORED = "TARDIGRADE_TESTING" in os.environ and not TESTING
PASSED = {}             # G2.53, tests only: how often this run passed each planted point


def planted_stop(point):
    """G2.53 (T85), tests only (both keys): TARDIGRADE_FAKE_STOP_AT="<point>:<n>" ends this process at its n-th pass
    of that point, at once and with nothing tidied or written out, the way a run is left when it is stopped from
    outside. Outside the tests this does nothing."""
    if not TESTING:
        return
    PASSED[point] = PASSED.get(point, 0) + 1
    if TESTING and os.environ.get("TARDIGRADE_FAKE_STOP_AT", "") == f"{point}:{PASSED[point]}":
        os._exit(137)


def planted_refusal(point, path):
    """G2.73 (T160), tests only (both keys): TARDIGRADE_FAKE_REFUSE="<point>:<ERRNO>[,...]" has the system refuse the
    write at that point, as a full disk (ENOSPC) or a folder that cannot be written (EACCES) would. Outside the tests
    this does nothing."""
    if not TESTING:
        return
    asked = os.environ.get("TARDIGRADE_FAKE_REFUSE", "") if TESTING else ""
    for item in asked.split(","):
        at, _, name = item.partition(":")
        if at == point and isinstance(getattr(errno, name, None), int):
            code = getattr(errno, name)
            raise OSError(code, os.strerror(code), path)


def planted_pause(point):
    """G1.27 (T168), tests only (both keys): TARDIGRADE_FAKE_PAUSE_AT="<point>:<seconds>" holds this run at that point
    for that long, and first writes HOME/paused-<point> with its process number, so that a test can make a second
    write inside the window. Outside the tests this does nothing."""
    if not TESTING:
        return
    at, _, secs = os.environ.get("TARDIGRADE_FAKE_PAUSE_AT", "").partition(":") if TESTING else ("", "", "")
    if at == point:
        with open(os.path.join(HOME, "paused-" + point), "w", encoding="utf-8", errors="strict") as f:
            f.write(f"{os.getpid()}\n")
        time.sleep(float(secs or 0))


HOLD_MOST = 300       # G5.19: the longest any planted hold waits, whatever seconds the test asked for


def planted_hold(point):
    """G5.19 (T198's test), tests only (both keys): TARDIGRADE_FAKE_HOLD_AT="<point>:<seconds>:<file>" holds this run
    at that point until <file> is there, then takes it away, so the next pass waits for a new one; at most <seconds>,
    and never more than HOLD_MOST. A hold that runs out goes on and writes HOME/held-out-<point> with the seconds it
    waited, so the test that asked fails and says so. Outside the tests this does nothing."""
    if not TESTING:
        return
    at, _, rest = os.environ.get("TARDIGRADE_FAKE_HOLD_AT", "").partition(":") if TESTING else ("", "", "")
    if at != point:
        return
    secs, _, path = rest.partition(":")
    most = min(float(secs or 0), HOLD_MOST)
    end = time.time() + most
    while not os.path.exists(path):
        if time.time() >= end:
            with open(os.path.join(HOME, "held-out-" + point), "w", encoding="utf-8", errors="strict") as f:
                f.write(f"{most:g}\n")
            return
        time.sleep(0.05)
    os.remove(path)


# G5.76 (T275), G5.78 (T280): what a read of a path can answer on Windows, as seen on Windows 11 over an ssh logon
# (Python 3.9 and 3.13; a junction and a folder link the account made itself; the maintainer's sighting log of
# 2026-12-15, sha256 dde5af7e): under such a link lstat, stat, listdir, scandir and mkdir raise
# OSError (errno 22, winerror 448); exists, isfile, isdir, lexists, islink and access answer False with no error;
# open raises errno 22 with no winerror. So no read here takes those False answers for "not there": path_state reads
# by lstat itself, with three answers.
JUNCTION_TAG = 0xA0000003       # IO_REPARSE_TAG_MOUNT_POINT: what lstat gives a junction on Windows (st_reparse_tag)


def unread_why(e):
    """the words for an OSError that is not FileNotFoundError: the path could not be read"""
    return e.strerror or type(e).__name__


def path_state(path):
    """G5.76 (T275), G5.78 (T280): what stands at path, read by lstat alone, never by a False from exists, isdir or
    lexists: ("dir" | "file" | "link" | "other" | "none", "") or ("unread", why). "link" is a symbolic link or a
    junction (a junction is not a link to islink, seen on Windows 11: it gives False there). Any OSError but
    "not there" is unread."""
    try:
        st = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return "none", ""
    except OSError as e:
        return "unread", unread_why(e)
    if stat.S_ISLNK(st.st_mode) or getattr(st, "st_reparse_tag", 0) == JUNCTION_TAG:
        return "link", ""
    if stat.S_ISDIR(st.st_mode):
        return "dir", ""
    return ("file", "") if stat.S_ISREG(st.st_mode) else ("other", "")


def is_link(path):
    """G5.78 (T280): a symbolic link or a junction (islink alone misses a junction on Windows)"""
    return path_state(path)[0] == "link"


def planted_windows_reads():
    """G5.78 (T280), G5.79 (T281), tests only (both keys): TARDIGRADE_FAKE_WINDOWS names a file of lines
    "unread <path>", "junction <path>" and "unread-once-removed <path>", read again at each call, so a test can lift a
    line while the run goes on. A path on an unread
    line, and every path under it, answers as a path under a folder link answered on Windows 11 over an ssh logon
    (see JUNCTION_TAG's note): lstat, stat, listdir, scandir and mkdir raise errno 22 with winerror 448; open and
    os.open raise errno 22 with no winerror; access answers False; so exists, isdir, isfile, lexists and islink
    answer False with no error, through the real os.path. A path on a junction line is read by lstat as a junction
    (not a link to islink); what is under it reads as it is. A path on an unread-once-removed line reads as it is
    until os.remove has removed it, and from then on as on an unread line. G5.82 (T284): realpath raises errno 22 with
    winerror 448 there too, as it did on Windows 11 (the posix realpath this stands on never raises on a failed lstat).
    Outside the tests this does nothing."""
    spec = os.environ.get("TARDIGRADE_FAKE_WINDOWS", "") if TESTING else ""
    if not spec:
        return
    real = {n: getattr(os, n) for n in ("lstat", "stat", "listdir", "scandir", "mkdir", "open", "access", "remove")}
    real_open, real_realpath = open, os.path.realpath
    fallen = set()          # the unread-once-removed paths os.remove has removed

    def planted():
        try:
            with real_open(spec, encoding="utf-8") as f:
                lines = [x.split(" ", 1) for x in f.read().split("\n") if " " in x]
        except OSError:
            return [], [], []
        return ([os.path.normpath(p) for k, p in lines if k == "unread"] + sorted(fallen),
                [os.path.normpath(p) for k, p in lines if k == "junction"],
                [os.path.normpath(p) for k, p in lines if k == "unread-once-removed"])

    def key(path):
        if isinstance(path, int):
            return None
        return os.path.normpath(os.path.abspath(os.fsdecode(path)))

    def under(path):
        p = key(path)
        return p is not None and any(p == r or p.startswith(r + os.sep) for r in planted()[0])

    def e448(path):
        e = OSError(errno.EINVAL, "The path cannot be traversed because it contains an untrusted mount point", path)
        e.winerror = 448
        return e

    class Junction:
        def __init__(self, st):
            self._st = st
        st_mode = property(lambda self: stat.S_IFDIR | stat.S_IMODE(self._st.st_mode))
        st_reparse_tag = JUNCTION_TAG

        def __getattr__(self, name):
            return getattr(self._st, name)

    def lstat(path, *a, **k):
        if under(path):
            raise e448(path)
        st = real["lstat"](path, *a, **k)
        return Junction(st) if key(path) in planted()[1] else st

    def follow(name):
        def f(path=".", *a, **k):
            if under(path):
                raise e448(path)
            return real[name](path, *a, **k)
        return f

    def os_open(path, *a, **k):
        if under(path):
            raise OSError(errno.EINVAL, "Invalid argument", path)
        return real["open"](path, *a, **k)

    def b_open(file, *a, **k):
        if not isinstance(file, int) and under(file):
            raise OSError(errno.EINVAL, "Invalid argument", file)
        return real_open(file, *a, **k)

    def remove(path, *a, **k):         # a removal itself is not planted: what Windows does there is not seen yet
        real["remove"](path, *a, **k)
        if key(path) in planted()[2]:
            fallen.add(key(path))

    os.lstat, os.open, os.remove = lstat, os_open, remove
    for n in ("stat", "listdir", "scandir", "mkdir"):
        setattr(os, n, follow(n))
    os.access = lambda path, *a, **k: False if under(path) else real["access"](path, *a, **k)

    def realpath(path, *a, **k):
        if under(path):
            raise e448(path)
        return real_realpath(path, *a, **k)

    os.path.realpath = realpath
    globals()["open"] = b_open      # the tool's own open(), read from its globals before the builtins


planted_windows_reads()


CFG = {
    "shell": None,            # "bash" or "zsh"; default: your login shell
    "tmux": None,             # path to tmux; default: found on PATH
    "herdr": None,            # path to herdr, if you use it
    "path": None,             # PATH for revived sessions; default: a standard one plus ~/.local/bin
    "tmux_tmpdir": None,      # set this if your shell sets TMUX_TMPDIR
    "boot_window_min": 40,    # "just booted" means: up for less than this
    "boot_wait_s": 45,        # the boot service waits this long before its run (written into the unit by setup)
    "stagger_s": 3,           # pause between two session starts
    "settle_s": 8,            # wait this long before checking that a start worked
    "starts_at_once": 4,      # at most this many sessions started and not yet seen up; the waits overlap
    "retry_min": 25,          # keep retrying failed starts this long (the network may lag at boot)
    "retry_gap_s": 60,        # between retry rounds; a late start is looked at in every pass meanwhile (G2.44)
    "wake": "note",           # "note": tell each revived session what happened; "idle": say nothing
    "wake_names": [],         # patterns: sessions whose name matches get the note even with "wake": "idle"
    "wake_skip": [],          # patterns: sessions whose name matches never get the note
    "wake_text": "",          # your own words for the note; {when} is the time it came back; "" = the default
    "notes_per_min": 6,       # at most this many notes typed in any one minute, so they do not all take a turn at once
    "auto_revive": False,     # set by setup: the boot service is installed
    "service_python": "",     # set by setup: the Python and the copy's path as it wrote them into the service
    "service_script": "",     # files (G5.31): the read back compares with these, never with this terminal's own
    "service_copy_size": 0,   # set by setup (G3.42, T158): the installed copy as it wrote it, its size and its sha256;
    "service_copy_sha256": "",    # the census and setup read the copy whole and say yes only for that copy
    "herdr_tabs": True,       # re-attach Herdr tabs after a revive
    "attach_wait_min": 30,    # wait this long for the Herdr server after boot
    "down_keep_days": 14,     # how long a session that went down stays on the "down" list
    "skip_tmux_sockets": [],  # tmux socket names to leave alone, when another tool brings those sessions back
    "skip_cwd_prefix": [],    # folders to leave alone: of a claude process working inside one, only its folder is read
    "answer_trust": False,    # opt-in (`trust on`): answer "trust this folder?" for a revived session's own folder
    "watch_min": 15,          # after a boot, keep looking at the started sessions this long (slow machines load late)
    "claude_command": "claude",   # the command that starts Claude Code; the flags and --resume are added to it
    "account_env": "",        # name of a variable that holds a session's account label (a label, never a secret)
    "account_command": "",    # used in place of claude_command for a session with a label, e.g. "my-wrapper use {account}"
    "start_command": "",      # your own whole start line, in place of the three above; see the README for {placeholders}
    "env_file": "",           # NAME=value lines (or NUL-separated) added to a revived session's environment
    "tmux_conf": "",          # a tmux config file for a tmux server that Tardigrade has to start
    "python": "",             # the python the boot service and the record timer run with; default: setup chooses (G5.26)
    "server_command": "",     # your own command that starts the tmux server, run when none is up; {socket}
    "server_socket": "",      # the tmux socket name server_command is for; "" = any
    "carry_env": ["CLAUDE_CODE_AUTO_COMPACT_WINDOW"],   # settings variables a session keeps across a revive
    "loose_socket": "tardigrade",   # tmux socket name where sessions that were not in tmux come back
    "loose_prefix": "",       # put before the tmux name of such a session
    "loose_skip": [],         # patterns: a session outside tmux whose name matches is not recorded ("^$" = no name)
    "loose_keep": [],         # session ids recorded although a loose_skip pattern matches them (tardigrade adopt)
    "herdr_default_workspace": "",  # Herdr workspace for a session that has a tab label and no workspace
    "tsv_path": "",           # also write the record as a tab-separated table (eight columns) at this path
    "tsv_socket": "",         # only sessions on this tmux socket name go in that table; "" = all of them
    "load_max": 0,            # 0 = off; else wait before each start while the 1-minute load is above this
    "load_wait_s": 120,       # the longest such wait, per session
    "lost_keep_h": 12,        # sessions that vanished together stay revivable this long
    "on_done": "",            # a command run when a restore ends, with the counts: {started} {loaded} {not_loaded} {down} {failed}
                              # {needs_you} {not_started}
}

CFG_SHIPPED = dict(CFG)     # what the tool ships with: the kind each key wants (G5.36)

WAKE_NOTE = (
    "Windstorm Tardigrade: this machine restarted and your session was brought back at {when}. "
    "Your conversation is intact. Anything you had running in the background is gone: timers, "
    "watchers, background commands and booked slots. Read your handoff or notes if you keep them, "
    "check what was in progress, start again only what is still needed, then carry on where you "
    "left off. If nothing was in progress, say so in one line and wait."
)

TOKEN_KEYS = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
# a variable whose name looks like this is never recorded, carried or copied, whatever the settings say
SECRET_NAME = re.compile(r"TOKEN|SECRET|PASSW|CREDENTIAL|API_?KEY|PRIVATE_?KEY", re.I)
NAME_OK = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SAFE_VALUE = re.compile(r"[\w.:/@%+,=~ -]{1,200}")
# set by a Claude session for the programs it starts; CLAUDE_CODE_CHILD_SESSION turns transcript saving off
CHILD_VARS = ("CLAUDECODE CLAUDE_CODE_CHILD_SESSION CLAUDE_CODE_SESSION_ID CLAUDE_PID CLAUDE_EFFORT "
              "CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_EXECPATH CLAUDE_CODE_SESSION_ATTENDED "
              "CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN")
# set by systemd for a service; a boot service's tmux server can carry them, and they are no session's own
UNIT_VARS = ("INVOCATION_ID JOURNAL_STREAM SYSTEMD_EXEC_PID MANAGERPID NOTIFY_SOCKET LISTEN_PID LISTEN_FDS "
             "LISTEN_FDNAMES WATCHDOG_PID WATCHDOG_USEC")
COLS = ["session", "session_id", "cwd", "model", "effort", "mode", "tab_label", "workspace_label"]
# never taken from an env_file: they belong to the shell that is starting, not to the one the file came from
NEVER_CARRY = {"PWD", "OLDPWD", "UID", "EUID", "PPID", "SHLVL", "_", "TERM", "TMUX", "TMUX_PANE", "BASHOPTS", "SHELLOPTS"}
TERMINALS = ("gnome-terminal", "konsole", "kitty", "alacritty", "wezterm", "xterm", "tilix", "xfce4-terminal",
             "ptyxis", "kgx", "foot", "ghostty", "terminator", "iTerm", "Terminal", "Warp", "warp", "tabby")
IDES = ("code", "Code", "cursor", "Cursor", "zed", "idea", "pycharm", "webstorm", "goland", "windsurf")
SHELLS = ("bash", "zsh", "sh", "-bash", "-zsh", "fish", "dash")


# ---------- small tools ----------
READS = [False]     # this run only reads (a census, a report, a dry run, a setup before its first write): G3.30


def make_private(d):
    """makes one of Tardigrade's own folders, 0700. G1.45 (T296): on Windows with no mode, so that its access list comes
    from the folder above it: a Python with the fix for CVE-2024-4030 turns 0700 there into a list of SYSTEM, the
    administrators and the owner alone, and made from an elevated window the owner is the administrators"""
    if WIN:
        os.makedirs(d, exist_ok=True)
    else:
        os.makedirs(d, mode=0o700, exist_ok=True)


def private_dirs():
    """Tardigrade's own two folders are open to this user and the administrators only (0700): the record, the log, the start files and the
    boot agent's output hold start flags word for word, and a home folder is not always closed (a Mac's is 755).
    On Windows a mode says nothing of who may open a folder (G5.86, T297): none is asked for, judged or changed."""
    for d in (STATE, CFG_DIR):
        state, why = path_state(d)
        if state == "unread":       # G5.82 (T284): isdir answers False with no error there on Windows 11: said
            print(f"Whether {d} is open to others could not be read ({why}); it holds what Tardigrade keeps of your "
                  "sessions.", file=sys.stderr if "--json" in ARGS else sys.stdout, flush=True)
            continue
        try:
            if not READS[0]:        # G3.30 (T81): a command that only reads makes no folder
                make_private(d)
            if not WIN and os.path.isdir(d) and not is_link(d) and os.stat(d).st_mode & 0o7777 != 0o700:
                if READS[0]:        # G5.29 (T125): a read changes no mode; it says so, with the command that does
                    print(f"{d} is open to others (mode {os.stat(d).st_mode & 0o7777:o}); it holds what Tardigrade "
                          "keeps of your sessions. `tardigrade record` closes it (mode 700).",
                          file=sys.stderr if "--json" in ARGS else sys.stdout, flush=True)
                    continue
                os.chmod(d, 0o700)
        except OSError:
            pass


def up_to_min(s):
    """G2.86: seconds as minutes for a line that says "for up to": rounded UP to a tenth, so the run never takes longer
    than the figure it printed (15 and 3 minutes print as 15 and 3)"""
    return f"{-(-round(s, 6) // 6) / 10:g}"


def log(msg, bare=False):
    """bare: a command the person is to type, printed alone on its line so its ends are the line's ends (T110); the
    log file keeps its time in front, as on every line there"""
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} {msg}"
    if READS[0]:        # G3.30 (T81): a run that only reads says its lines on the screen and writes no log
        print(msg if bare else line, flush=True)
        return
    refused = None
    try:
        planted_refusal("log", LOG)
        os.makedirs(STATE, exist_ok=True)
        fd = os.open(LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        if hasattr(os, "fchmod"):       # G1.38 (T237): Windows' Python has none before 3.13
            os.fchmod(fd, 0o600)
        # G2.57 (T114): a line may name a folder, and a byte of a folder's name that is not UTF-8 is a lone surrogate
        # here. Written strictly it raised, and a boot's revive ended at its first start line with nothing brought back.
        with os.fdopen(fd, "a", encoding="utf-8", errors="backslashreplace") as f:
            f.write(line + "\n")
    except OSError as e:
        # G2.73 (T160): a log the system refuses (a full disk) never ends the run; its lines are still printed (a
        # boot run has no screen: they go where the service manager keeps its output), and the first refusal says so once
        if not LOG_REFUSED:
            LOG_REFUSED.append(e)
            refused = e
    # G2.83 (T208): the log first, the screen after, so a reader that stopped never costs the log a line
    print(msg if bare else line, flush=True)
    if refused is not None:
        print(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} the log could not be written "
              f"({refused.strerror or refused}): {LOG}; this run's lines are printed and not kept in the log", flush=True)


LOG_REFUSED = []


def as_text(data):
    """T114: another program's output as text, byte for byte. A byte that is not UTF-8 becomes a lone surrogate (it
    goes back out as the byte it was), and a carriage return stays one: Python's text mode hands a lone carriage
    return over as a line feed, so a name that holds one would arrive as two lines."""
    return (data or b"").decode("utf-8", "surrogateescape")


def cut_lines(text):
    """G2.61 (T118): what another program wrote, cut into its lines at the line feed alone; text or bytes. Python's
    splitlines() cuts a text at nine more characters (the carriage return, VT, FF, FS, GS, RS, NEL, U+2028, U+2029):
    a JSON writer leaves the last three as they are inside a string and tmux leaves them in a name, so a line that
    held one was cut in two, neither half could be read, and both were passed over. Like splitlines(), a text that
    ends with its line feed has no empty last line."""
    lines = text.split(b"\n" if isinstance(text, bytes) else "\n")
    if lines and not lines[-1]:
        lines.pop()
    return lines


# G5.69 (T239): on Windows a program started by a run that has no window of its own (a scheduled task) gets none either
NO_WINDOW = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def run(argv, timeout=30, env=None):
    try:
        r = subprocess.run(argv, capture_output=True, timeout=timeout, env=env, **NO_WINDOW)
        return r.returncode, as_text(r.stdout)
    except (subprocess.TimeoutExpired, OSError):
        return 99, ""


def run_err(argv, timeout=30, env=None):
    """run(), with what the program wrote to stderr as a third answer"""
    try:
        r = subprocess.run(argv, capture_output=True, timeout=timeout, env=env, **NO_WINDOW)
        return r.returncode, as_text(r.stdout), as_text(r.stderr)
    except (subprocess.TimeoutExpired, OSError):
        return 99, "", ""


PATH_SET = [False]      # the path setting was given: then it is used exactly as written


# ---------- the settings file (G5.36, T143) ----------
CFG_FILE = os.path.join(CFG_DIR, "config.json")
CFG_COPY = os.path.join(STATE, "settings-last-read.json")   # the settings as last read whole; the tool's own, mode 600
CFG_KINDS = {bool: "true or false", int: "a number from 0 to 1000000000", str: "a text", list: "a list of texts"}
CFG_PATTERNS = ("wake_names", "wake_skip", "loose_skip")     # lists whose texts are patterns
CFG_LEAVES = ("skip_cwd_prefix", "skip_tmux_sockets", "loose_skip", "wake_skip")     # what the tool is to leave alone
# two texts whose shipped value does more than most written ones: with no value from before, the one that does least
CFG_LEAST = {"wake": ("wake", "idle", "no wake note is typed but to the names in wake_names"),
             "tsv_socket": ("tsv_path", "", "no table is written")}
# a command line of the person's own: it can hold a key or a token, so the copy keeps only the names of those that held
# text; and where one of them is not known, nothing is started (never the shipped line in place of the person's)
CFG_LINES = ("claude_command", "account_command", "start_command", "server_command", "on_done")
CFG_MOST = 1000000000       # no wait, count or keep time is longer: past it time's own functions raise
CFG_READ = {"state": "not there", "why": "", "copy": "", "date": "", "wrong": {}, "good": None, "held": [],
            "raw": None, "lines": []}       # lines: the command lines that are not known


def kind_wanted(key):
    """the kind a setting wants, from the value the tool ships with: (kind, may it be null)"""
    v = CFG_SHIPPED[key]
    if v is None:
        return str, True
    return (bool if isinstance(v, bool) else int if isinstance(v, (int, float)) else type(v)), False


def kind_ok(key, v):
    k, null = kind_wanted(key)
    if v is None:
        return null
    if k is bool:
        return isinstance(v, bool)
    if k is int:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= CFG_MOST
    if k is list:
        return isinstance(v, list) and all(entry_ok(key, x) for x in v)
    return isinstance(v, str) and "\0" not in v


def entry_ok(key, x):
    """one entry of a list setting: a text, and a pattern where the setting's texts are patterns"""
    if not isinstance(x, str) or "\0" in x:
        return False
    try:
        re.compile(x if key in CFG_PATTERNS else "")
    except (re.error, RecursionError, OverflowError):
        return False
    return True


def kind_said(key):
    return "a list of patterns" if key in CFG_PATTERNS else CFG_KINDS[kind_wanted(key)[0]]


UTF8_MARK = b"\xef\xbb\xbf"     # G5.77 (T276): the UTF-8 byte-order mark, which Windows PowerShell 5.1 writes


def read_json_whole(path):
    """a JSON file's object with three answers: ("read", object, ""), ("not there", None, ""), ("unread", None, why).
    The words of why name where the read stopped (line and column), and never a value from the file. G5.77 (T276): a
    file saved with the UTF-8 byte-order mark reads as the same file without it; one saved as UTF-16 is named so."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return "not there", None, ""
    except OSError as e:
        return "unread", None, f"it cannot be opened ({e.strerror or type(e).__name__})"
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "unread", None, ("it is saved as UTF-16 (its first two bytes say so), and Tardigrade reads only UTF-8: "
                                "save it again as UTF-8")
    try:
        text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError as e:
        return "unread", None, f"it holds a byte that is not text (byte {e.start + 1})"
    try:
        d = json.loads(text)
    except ValueError as e:
        at = f"line {e.lineno}, column {e.colno}" if isinstance(e, json.JSONDecodeError) else "a place it cannot say"
        return "unread", None, ("it is empty (0 bytes)" if not raw else
                                f"it holds only a UTF-8 byte-order mark ({len(raw)} bytes) and no JSON" if not text else
                                f"it is not JSON, and the read stopped at {at}")
    except RecursionError:
        return "unread", None, "it is JSON nested too deep to be read"
    if not isinstance(d, dict):
        return "unread", None, "it is not a table of keys"
    return "read", d, ""


def not_set(d, k):
    """a key that is not there, or null: not set, the tool's own value. Not so for what is to be left alone, and for the
    two texts whose shipped value does more than most written ones: there null is a value of the wrong kind"""
    return k not in d or d[k] is None and k not in CFG_LEAVES and k not in CFG_LEAST


def settings_wrong(d):
    """what is wrong in a whole settings file: {key: ""} where the value as a whole is of the wrong kind,
    {key: [places]} where entries of a list are (counted from 1); never a value"""
    out = {}
    for k in list(CFG_SHIPPED) + ["trust_wait_min"]:
        like = "watch_min" if k == "trust_wait_min" else k
        if not not_set(d, k) and not kind_ok(like, d[k]):
            lst = isinstance(d[k], list) and kind_wanted(like)[0] is list
            out[k] = [n for n, x in enumerate(d[k], 1) if not entry_ok(k, x)] if lst else ""
            if lst and k in CFG_LEAVES and len(out[k]) == len(d[k]):      # no entry of it reads: as a value that is no list
                out[k] = ""
    return out


def settings_clean(d, was):
    """a whole settings file's keys as they are used: a list without its wrong entries, a key of the wrong kind at its
    value last read whole, or left out (a command line always: its value is kept nowhere)"""
    out = {k: v for k, v in d.items() if not not_set(d, k)}
    for k, places in settings_wrong(d).items():
        if places:
            out[k] = [x for n, x in enumerate(d[k], 1) if n not in places]
        elif k in (was or {}) and k not in CFG_LINES:
            out[k] = was[k]
        else:
            del out[k]
    return out


def lines_set(d):
    """the names of the command lines a settings file holds something in: a text that is not empty, or what is no text"""
    return [k for k in CFG_LINES if not not_set(d, k) and d[k] != ""]


def copy_form(d, was):
    """what the copy keeps of a whole settings file: the settings the tool knows, as they are used, but the command
    lines (only their names); so it holds nothing a secret has a place in"""
    use = settings_clean(d, was)
    return ({k: v for k, v in use.items() if k in CFG_SHIPPED and k not in CFG_LINES or k == "trust_wait_min"}, lines_set(d))


def read_copy():
    """the copy of the settings as last read whole, by the same three answers: (answer, its settings, its date, why, the
    names of the command lines that were set)"""
    st, c, why = read_json_whole(CFG_COPY)
    if st != "read":
        return st, None, "", why, []
    d, date, lines = c.get("settings"), c.get("date"), c.get("lines")
    if not isinstance(d, dict) or not isinstance(date, str) or not isinstance(lines, list) or any(
            x not in CFG_LINES for x in lines):
        return "unread", None, "", "it is not as the tool writes it", []
    if settings_wrong(d) or any(k in CFG_LINES for k in d):
        return "unread", None, "", "a key in it holds a value of the wrong kind", []
    return "read", d, date, "", lines


def read_settings():
    """CFG from the settings file, by its three answers. A file that could not be read leaves the settings as last
    read whole in use (the copy); with no copy, the ones that do least. A value of the wrong kind leaves that one key
    at its value last read whole."""
    st, d, why = read_json_whole(CFG_FILE)
    cst, good, date, cwhy, lines = read_copy()
    CFG_READ.update(state=st, why=why, copy=cst, copy_why=cwhy, date=date, wrong={}, good=None, held=[], raw=d, lines=[])
    if st == "read":
        wrong = settings_wrong(d)
        use = settings_clean(d, good)
        # a setting of what to leave alone is never replaced by the shipped value, which leaves nothing alone: with no
        # value from before, what the person wants left alone is not known, as where the file could not be read
        held = [k for k in CFG_LEAVES if wrong.get(k) == "" and k not in use]
        CFG_READ.update(wrong={k: v for k, v in wrong.items() if k not in held}, good=use, held=held,
                        lines=[k for k in CFG_LINES if k in wrong])
        if held:
            CFG_READ.update(state="unread", why="; ".join(f"the setting {k} in it does not hold {kind_said(k)}" for k in held))
            use = dict(use, wake="idle", wake_names=[], answer_trust=False)
        for k, (what, least, _) in CFG_LEAST.items():
            if wrong.get(k) == "" and k not in use:
                use = dict(use, **{what: least})
    elif st == "unread" and good is not None:
        use = good
        CFG_READ.update(lines=lines)
    elif st == "unread":
        use = dict(wake="idle", wake_names=[], answer_trust=False)
    else:
        use = {}
    CFG.update(use)


def settings_lines():
    """what a command says first while the settings file or their copy could not be read, or a key holds a wrong kind"""
    out, copy = [], CFG_READ["copy"]
    if CFG_READ["held"]:
        out.append(f"Your settings file {CFG_FILE} could not be read whole: {CFG_READ['why']}, and no value for it from "
                   "before is kept. What you want left alone is not known, so record writes nothing, no wake note is "
                   "typed and no trust question is answered; the file's other keys are in use.")
    elif CFG_READ["state"] == "unread":
        out.append(f"Your settings file {CFG_FILE} could not be read: {CFG_READ['why']}. "
                   + (f"The settings last read on {CFG_READ['date']} are in use; nothing of that file was changed."
                      if copy == "read" else
                      f"There is no copy of settings read before ({CFG_COPY} "
                      + (f"could not be read: {CFG_READ['copy_why']}" if copy == "unread" else "is not there")
                      + "), so the settings that do least are in use: no wake note is typed and no trust question is "
                      "answered."))
    elif copy == "unread":
        out.append(f"Tardigrade's own copy of your settings, {CFG_COPY}, could not be read: {CFG_READ['copy_why']}. "
                   "Nothing of it is used.")
    if starts_nothing():
        out.append(starts_nothing())
        out += ["That is what this version does. " + copy_line()] if copy_line() and not COPY_LATER[0] else []
    for k, places in CFG_READ["wrong"].items():
        if k in CFG_LINES:          # named with the kind wanted in the line above
            continue
        if places:
            kind = "a pattern" if k in CFG_PATTERNS else "a text"
            out += [f"The setting {k} in {CFG_FILE}: entry {n} of its list is not {kind}, so that entry is left out; the "
                    "entries that read stay in force." for n in places]
            continue
        out.append(f"The setting {k} in {CFG_FILE} does not hold {kind_said(k) if k in CFG_SHIPPED else CFG_KINDS[int]}, "
                   "so it is left out: it " + (
                       "stays at the value last read whole." if k in (CFG_READ["good"] or {}) else
                       f"has no value from before, so {CFG_LEAST[k][2]}." if k in CFG_LEAST else
                       "stays at the value the tool ships with."))
    return out


def starts_nothing():
    """"" when the tool knows how the person's sessions start; else the line that says why nothing is brought back, and
    the one step. Never the shipped command line in place of one the person wrote: that could be another login."""
    names = CFG_READ["lines"]
    unknown = CFG_READ["state"] == "unread" and CFG_READ["raw"] is None and CFG_READ["copy"] != "read"
    if not names and not unknown:
        return ""
    which = " and ".join(names)
    why = ("it could not be read, and with no copy of it that reads, whether it held a command line of your own is not "
           "known." if unknown else
           f"it could not be read, and when it was last read {which} held a command line of your own, which Tardigrade "
           "keeps no copy of." if CFG_READ["raw"] is None else
           f"{which} in it does not hold a text, so your own command line is not known.")
    return (f"Nothing will be brought back until {CFG_FILE} is mended: {why} Next step: mend that file, then run "
            "tardigrade revive.")


def installed_copy():
    """the installed copy, by three answers: ("cured", version) has starts_nothing(), ("older", version) does not,
    ("unread", why) could not be read; and ("not there", ""). Setup stops at a settings file it cannot read before it
    puts this version in place, and a restart runs the installed copy, not this one."""
    script = os.path.join(INSTALL_DIR, "tardigrade.py")
    try:
        if not stat.S_ISREG(os.stat(script).st_mode):
            return "unread", "it is not a file"
        with open(script, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except (FileNotFoundError, NotADirectoryError):
        return "not there", ""
    except OSError as e:
        return "unread", e.strerror or "it could not be opened"
    m = re.search(r'^VERSION = "([0-9]+(?:\.[0-9]+)*)"', text, re.M)
    if not m:
        return "unread", "it does not say which version it is"
    return ("cured" if re.search(r"^def starts_nothing\(", text, re.M) else "older"), m.group(1)


def copy_line():
    """what is said beside starts_nothing() of an installed copy that is not known to keep to it; else "" """
    said, what = installed_copy()
    if said == "unread":
        return f"The copy installed on this computer, {os.path.join(INSTALL_DIR, 'tardigrade.py')}, could not be read: {what}."
    if said != "older":
        return ""
    runs = "sign-in task" if WIN else "boot service"
    if CFG_READ["raw"] is not None:     # G5.45 (T167): the file reads, so what an older copy does with it was not seen whole
        return (f"The copy installed on this computer is version {what}: if its {runs} is on, a restart runs that copy, "
                "not this version, and whether that brings your sessions back is not known.")
    does, seen = ("starts", "") if what == "0.1.10.4" else ("may start", " (seen with version 0.1.10.4)")
    return (f"The copy installed on this computer is version {what}: if its {runs} is on, a restart runs that copy, "
            f"not this version, and it {does} your sessions with the command line it ships with, whatever your settings "
            f"file holds{seen}.")


COPY_LATER = [False]        # setup left the line on an older copy out of its first lines: it is about to replace that copy


def to_replace():
    """setup, and no dry run of it, with a settings file it does not stop at: it is about to put this version in an
    older copy's place, so it says nothing of that copy before it has stopped without doing so (G5.45)"""
    return (sys.argv[1:2] == ["setup"] and not DRY and "--print-units" not in ARGS
            and CFG_READ["state"] != "unread" and CFG_READ["raw"] is not None and installed_copy()[0] == "older")


BREW_AT = {"arm64": "/opt/homebrew/bin/brew", "x86_64": "/usr/local/bin/brew"}    # Homebrew's own place on each Mac


def mac_machine():
    return os.uname().machine


def tmux_install():
    """T174 (seen 2026-12-03 on a fresh desktop): the line that installs tmux as typed, each command alone on its line,
    typed in a terminal of the person's own, where a password can be typed. T293 (seen 2026-12-18 on a new Mac): on a
    Mac the line works as typed in each Homebrew world: brew on the PATH; Homebrew's file there but not on the PATH (its
    whole path); Homebrew not installed (its page named, never its installer, then the whole path). Setup finds a
    tmux in Homebrew's folder off the PATH too (load_cfg)."""
    if MAC:
        head = "Install it in a terminal of your own, then run setup again."
        if shutil.which("brew"):
            return head + " With Homebrew:\nbrew install tmux"
        there = next((b for b in BREW_AT.values() if os.access(b, os.X_OK)), None)
        if there:
            return head + " Homebrew is installed but is not on this PATH, so type its whole path:\n" + there + " install tmux"
        return (head + " Homebrew, which installs tmux, is not installed: its page, https://brew.sh, gives the line that "
                "installs it, typed in a terminal of your own because it asks for your password. Then:\n"
                + BREW_AT.get(mac_machine(), BREW_AT["arm64"]) + " install tmux")
    return ("Install it in a terminal of your own, because it asks for your password (typed after ! in Claude Code it "
            "finds no terminal to ask in), then run setup again. On Debian or Ubuntu:\nsudo apt install tmux\n"
            "On Fedora:\nsudo dnf install tmux")


def of_the_copy():
    """for a stop of setup, beside "Nothing was installed": what was left out of its first lines, read now; else "" """
    line = copy_line() if COPY_LATER[0] else ""
    return f" Until {CFG_FILE} is mended this version brings nothing back. {line}" if line else ""


# in a line of the census: a step or a promise that is not true while nothing is started
HINTS = re.compile(r"tardigrade revive|`revive`|revive (?:gives|starts|brings|attaches|tries|ends)|brings? (?:it|them|one|back)\b|run setup"
                   r"|setup again|trust on\b|tardigrade record|record --|next record|restart now"
                   r"|come back after a reboot:")      # G3.57 (T233): adopt writes nothing while the file is unread
ONCE_MENDED = " (That holds only once the settings file is mended.)"


def settings_first(cmd):
    """say it first, before anything else of the command: on the screen, and in the log where the command acts. With
    --json the words go to stderr, so the output stays whole."""
    COPY_LATER[0] = bool(starts_nothing()) and to_replace()
    if cmd == "held":       # T261: its one printed line is read by the start file; the settings are the revive's to say
        return
    for line in settings_lines():
        if cmd in ("record", "revive", "wait", "open") and not READS[0]:
            log(line)
        else:
            print(line, file=sys.stderr if "--json" in ARGS else sys.stdout, flush=True)


def set_aside(path):
    """a file of the tool's own that could not be read is set aside whole under a name with the time (UTC), and never
    removed. Bounded: one in an hour. True when the path is free now; the words are said here."""
    now, stem = time.time(), os.path.basename(path) + ".unread-"
    hour = [time.strftime("%Y%m%dT%H%M%S", time.gmtime(now + x)) for x in (-3600, 3600)]     # UTC, so they sort
    try:
        for n in os.listdir(os.path.dirname(path)):
            m = re.fullmatch(re.escape(stem) + r"([0-9]{8}T[0-9]{6})Z", n)
            if m and hour[0] < m[1] < hour[1]:
                log(f"{path} could not be read, and one was set aside within the last hour ({n}): it is left as it "
                    "is, and nothing is written in its place")
                return False
        to = path + time.strftime(".unread-%Y%m%dT%H%M%SZ", time.gmtime(now))
        os.rename(path, to)
    except OSError as e:
        log(f"{path} could not be read and could not be set aside ({e.strerror}): it is left as it is")
        return False
    log(f"{path} could not be read: set aside whole as {to}")
    return True


def keep_settings(d=None):
    """the tool's own copy of the settings as last read whole: written only by a command that acts, only where the
    file was read whole and the copy differs. A copy that could not be read is set aside first, never written over."""
    if READS[0] or (CFG_READ["state"] != "read" and d is None):
        return
    st, was, _, _, had = read_copy()
    keep, lines = copy_form(CFG_READ["raw"] if d is None else d, was)
    if st == "read" and (was, had) == (keep, lines) or st == "unread" and not set_aside(CFG_COPY):
        return
    try:
        os.makedirs(STATE, exist_ok=True)
        date = time.strftime("%Y-%m-%d %H:%M %z")
        write_json(CFG_COPY, {"date": date, "settings": keep, "lines": lines})
        CFG_READ.update(copy="read", date=date)
    except OSError as e:
        log(f"the copy of the settings could not be written ({e.strerror}): {CFG_COPY}")


def load_cfg():
    read_settings()
    dirs = [os.path.join(HOME, ".local", "bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]
    for k in ("tmux", "herdr"):
        if not CFG[k]:
            CFG[k] = shutil.which(k) or next(
                (os.path.join(d, k) for d in dirs if os.access(os.path.join(d, k), os.X_OK)), None)
    if not CFG["shell"]:
        sh = os.path.basename(os.environ.get("SHELL") or "")
        CFG["shell"] = sh if sh in ("bash", "zsh") else ("zsh" if MAC else "bash")
    PATH_SET[0] = bool(CFG["path"])
    if not CFG["path"]:
        CFG["path"] = ":".join(dirs + ["/usr/sbin", "/sbin"])
    if "trust_wait_min" in CFG:      # its name in 0.1.6
        CFG["watch_min"] = CFG["trust_wait_min"]


def plain_names(names):
    """the names from a setting that are safe to read from an environment: plain, and not a secret's"""
    return [n for n in (names or []) if isinstance(n, str) and NAME_OK.fullmatch(n) and not SECRET_NAME.search(n)]


def load_now():
    if TESTING and os.environ.get("TARDIGRADE_FAKE_LOAD"):
        return float(os.environ["TARDIGRADE_FAKE_LOAD"])
    try:
        return os.getloadavg()[0]
    except (OSError, AttributeError):       # G2.122 (T330): Python on Windows has no getloadavg: no load is read there
        return 0.0


def write_settings(d):
    """write the settings file whole from d. G5.77 (T276), ruled 2026-12-17 (a): the file is the person's, so a UTF-8
    byte-order mark at its head stays there; the tool's own files are written with none"""
    try:
        with open(CFG_FILE, "rb") as f:
            mark = "\ufeff" if f.read(3) == UTF8_MARK else ""
    except OSError:
        mark = ""
    write_private(CFG_FILE, mark + json.dumps(d, indent=1, sort_keys=True) + "\n")


def save_cfg_key(key, value):
    """write one key into the settings file, and nothing else. G5.36 (T143): a file that is there and could not be read
    is the person's as it is: it is never written over, and the answer is False"""
    os.makedirs(CFG_DIR, exist_ok=True)
    st, d, _ = read_json_whole(CFG_FILE)
    if st == "unread" or CFG_READ["held"]:
        return False
    CFG[key] = value
    d = d or {}
    if key in d and d[key] == value:
        return True     # G5.23 (T96): nothing changes, so the person's file is not written again (it keeps its layout)
    d[key] = value
    write_settings(d)
    keep_settings(d)
    return True


def drop_cfg_keys(keys):
    """take keys the tool wrote for itself out of the settings file; the file is written only where one was there,
    and never where it could not be read"""
    p = os.path.join(CFG_DIR, "config.json")
    if CFG_READ["held"]:
        return
    try:
        with open(p, encoding="utf-8-sig") as f:      # G5.77 (T276)
            d = json.load(f)
    except (OSError, ValueError):
        return
    if isinstance(d, dict) and any(k in d for k in keys):
        left = {k: v for k, v in d.items() if k not in keys}
        write_settings(left)
        keep_settings(left)
    for k in keys:
        CFG[k] = ""


def write_whole(path, data, mode):
    """G3.25 (T72): write a file whole or not at all: into a new file in the same folder, renamed over the old one
    only once it is written. A write the system refuses (no room, a size limit, a folder that cannot be written)
    raises OSError; the old file is then as it was, and the new one is taken away.
    G1.24 (T140, T146, T158): the new file is flushed with fsync before the rename, so the rename never names a
    file whose bytes the system has not yet written; a refused fsync is a refused write (raised as above). After
    the rename the folder is flushed too (flush_folder), so that the rename itself is written."""
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    tmp = path + ".new"
    data = data.encode("utf-8", "surrogateescape") if isinstance(data, str) else data
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
        with os.fdopen(fd, "wb") as f:
            if hasattr(os, "fchmod"):           # G1.38 (T237): Windows' Python has none before 3.13
                os.fchmod(f.fileno(), mode)      # a .new left from before keeps its old mode otherwise
            f.write(data[:len(data) // 2])
            planted_refusal("write " + os.path.basename(path), path)    # tests only: refused part-way
            f.write(data[len(data) // 2:])
            f.flush()
            planted_refusal("fsync " + os.path.basename(path), path)    # tests only: the flush refused
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        # a refused write names no file of its own; the file it was for is the one to name
        raise OSError(e.errno, e.strerror, path) from e
    flush_folder(folder, path)


def flush_folder(folder, path):
    """G1.24: flush a folder after a file was renamed into it, so the rename is written too (POSIX). On Windows a
    folder cannot be opened to be flushed: that is skipped there by design (the file itself was flushed before its
    rename). A refusal here is neither a failed write nor a missing file: the file is in place, whole; one log line
    names what the system said, and the run goes on. -> "flushed", "skipped" (Windows) or "refused"."""
    if sys.platform.startswith("win"):
        return "skipped"
    try:
        planted_refusal("fsync folder " + os.path.basename(path), folder)     # tests only
        fd = os.open(folder, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return "flushed"
    except OSError as e:
        log(f"{path} is written and in place; the system refused to flush its folder {folder} afterwards "
            f"({errno.errorcode.get(e.errno, e.errno)}: {e.strerror or e}), so that rename may not be written to the "
            "disk yet")
        return "refused"


def write_private(path, text):
    """Write a file that only this user and the administrators can read (0600), whole or not at all. The record holds start flags
    word for word, and a home folder or ~/.config is not always closed to other users (a Mac's is 755)."""
    write_whole(path, text, 0o600)


def write_table(t):
    """G3.25 (T72): every record names the version of the program that wrote it ("version" is the table's format)"""
    if TESTING and not WRITE_LET[0]:
        raise AssertionError("G1.27 (T168): a write of the record without the record lock")
    # T140 (G2.68): a row the last read could not use is written back as it was, in the list it stood in
    t = dict(t, **{k: list(t.get(k) or []) + [r for _, r, _ in BAD_ROWS[k]] for k in ("lanes", "down")})
    # G5.46 (T170): the record as it is now is read whole, with three answers. Where it cannot be read, what a newer
    # version kept there is not known, so nothing is written over it: an error is never an absence
    st, was, why = read_json_whole(TABLE)
    if st == "read":
        why = next((f"its {said} is not a list" for k, said in (("lanes", "list of sessions"), ("down", "down list"))
                    if k in was and not isinstance(was[k], list)), "")
    if st == "unread" or why:
        line, cmds = record_unread_lines("Tardigrade", why, "this run did not write over it: what a newer version kept "
                                         "there would be lost")
        log(line)
        for c in cmds:
            log(c, bare=True)
        return False
    write_json(TABLE, with_unknown(t, was if st == "read" else {}))
    return True


# G5.46 (T170): every field this version writes into the record. One it finds there that is not among them is a newer
# version's: it is written back as it was found, so a rewrite by an older copy loses nothing. A field a version adds
# must be one whose absence an older copy reads as before.
TABLE_KEYS = ("version", "recorded_at", "boot", "lanes", "down", "tardigrade", "newest")
ROW_KEYS = ("name", "session_id", "cwd", "model", "effort", "mode", "add_dirs", "flags", "dropped", "host", "tmux_socket",
            "tmux_session", "herdr_tab", "herdr_workspace", "config_dir", "token_keys", "token_print", "account",
            "carry_env", "last_seen", "mount", "mount_unread", "flags_unread", "proc_created", "env_read", "login_seen",
            "login_changed", "env_unread_since", "unread_at", "not_started_since", "not_started_why", "lost_since",
            "untold_since", "down_since", "ended", "ended_at", "name_before", "name_before_unread", "copied_to")
NEWEST_IS_MINE = [False]        # setup puts this version in the newest one's place: a word of the person's (setup --downgrade)


def with_unknown(t, was):
    """the record as it is written: t, what a newer version keeps there (was: the record as read whole just before),
    this version's number, and the newest one's that ever wrote it ("newest"; a rewrite by an older copy does not take
    it down)"""
    rows = {r["session_id"]: r for k in ("down", "lanes") for r in (was[k] if isinstance(was.get(k), list) else [])
            if isinstance(r, dict) and isinstance(r.get("session_id"), str)}
    out = dict({k: v for k, v in was.items() if k not in TABLE_KEYS}, **t)
    for k in ("lanes", "down"):
        out[k] = [dict({x: v for x, v in rows.get(r.get("session_id"), {}).items() if x not in ROW_KEYS}, **r)
                  if isinstance(r, dict) and isinstance(r.get("session_id"), str) else r for r in out[k]]
        if TESTING:
            new = {x for r in out[k] if isinstance(r, dict) and isinstance(r.get("session_id"), str) for x in r
                   if x not in ROW_KEYS and x not in rows.get(r["session_id"], {})}
            if new:
                raise AssertionError(f"G5.46 (T170): fields of a row that ROW_KEYS does not name: {sorted(new)}")
    return dict(out, tardigrade=VERSION, newest=VERSION if NEWEST_IS_MINE[0] else newer_writer(was) or VERSION)


# the commands that say it first where a newer version wrote the record, and whether an older copy stops there
OLDER_COPY = {"record": False, "revive": False, "census": False, "status": False, "adopt": False, "trust": True, "let-go": True}


def is_newer(v):
    """is v a version (numbers and dots) newer than this copy?"""
    return isinstance(v, str) and re.fullmatch(r"[0-9]{1,6}([.][0-9]{1,6}){0,5}", v) is not None and vkey(v) > vkey(VERSION)


def newer_writer(t=None):
    """G5.46 (T170): the newest version that wrote the record, where it is newer than this copy; else "". A record that is
    not there, could not be read or names no version says nothing here: what reads it says that in its own words."""
    t = read_json(TABLE, {}) if t is None else t
    vs = [v for v in ((t.get("newest"), t.get("tardigrade")) if isinstance(t, dict) else ()) if is_newer(v)]
    return max(vs, key=vkey) if vs else ""


def older_copy_line(v):
    return (f"This copy of Tardigrade is version {VERSION}, and version {v} wrote the record. It goes on, and keeps what "
            f"the newer one wrote. Next step: run setup from the version {v} copy, so that one version runs here; where "
            "that is the plugin, update the plugin first.")


REPORT_FILE = os.path.join(STATE, "last-revive.json")
REPORT_OLDER = os.path.join(STATE, "last-revive-older.json")     # an older copy's, beside a newer one's


def read_report():
    """the last revive's report: of the two files the one whose run is the later; {} where there is none that reads"""
    found = [r for r in (read_json(REPORT_FILE, {}), read_json(REPORT_OLDER, {})) if isinstance(r, dict) and r]

    def at(r):
        return r["at"] if isinstance(r.get("at"), (int, float)) else 0
    return max(found, key=at) if found else {}


def write_report(report):
    """G5.46 (T170): a copy older than the one that wrote the report there leaves that file and writes its own beside it"""
    there = read_json(REPORT_FILE, {})
    older = isinstance(there, dict) and is_newer(there.get("tardigrade"))
    write_json(REPORT_OLDER if older else REPORT_FILE, dict(report, tardigrade=VERSION))


RECORD_LOCK_WAIT_S = 30
# G1.27 (T168): a write of the record may be made now: the record lock is held, or it could not be taken for an error and
# the writer goes on as before the lock, as it says. In the tests a write made otherwise raises, so a writer to come
# that takes no lock fails the suite.
WRITE_LET = [False]


def record_lock():
    """G1.27 (T168): ONE LOCK FOR EVERY WRITE OF THE RECORD, held from the writer's read of the record to its write, so
    that two writes never cross (a record's write made from a read taken before another's write would undo it). It is
    an flock on a file of the tool's own (0600, nothing written into it): the system frees it with its holder, so a
    holder that was killed holds nothing. Where a revive's lock is held too, that one is taken first. -> (fd, "") taken;
    (None, "held") another writer held it for the whole wait; (None, why) it could not be taken for an error."""
    try:
        planted_refusal("record_lock", RECORD_LOCK)
        os.makedirs(STATE, exist_ok=True)
        fd = os.open(RECORD_LOCK, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError as e:
        return None, f"its lock {RECORD_LOCK} could not be made ({e.strerror or e})"
    wait = RECORD_LOCK_WAIT_S
    if TESTING and os.environ.get("TARDIGRADE_FAKE_LOCK_WAIT_S"):
        wait = float(os.environ["TARDIGRADE_FAKE_LOCK_WAIT_S"])
    end = time.monotonic() + wait
    while True:
        try:
            planted_refusal("record_flock", RECORD_LOCK)
            lock_now(fd)
            WRITE_LET[0] = True
            return fd, ""
        except OSError as e:
            if e.errno not in LOCK_HELD or time.monotonic() >= end:
                os.close(fd)
                return (None, "held") if e.errno in LOCK_HELD else \
                    (None, f"the system refused its lock {RECORD_LOCK} ({e.strerror or e})")
            time.sleep(0.2)


# G1.38 (T237): what a lock another holds raises: flock's EWOULDBLOCK; on Windows msvcrt's EACCES (or EDEADLOCK)
LOCK_HELD = (errno.EWOULDBLOCK, errno.EAGAIN) + ((errno.EACCES, errno.EDEADLK) if msvcrt is not None else ())


def lock_now(fd):
    """G1.27 (T168), G1.38 (T237): take the record lock on fd at once, or raise OSError. flock where there is fcntl; on
    Windows msvcrt.locking of the file's first byte (the file stays empty: a lock may lie past its end). Both are freed
    by the system when their holder closes the file or ends."""
    if msvcrt is not None:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def record_unlock(fd):
    WRITE_LET[0] = False
    if fd is not None:
        try:
            os.close(fd)        # closing the last descriptor frees the flock
        except OSError:
            pass


def write_json(path, obj):
    write_private(path, json.dumps(obj, indent=1, sort_keys=True) + "\n")


def read_json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:      # G5.77 (T276): a byte-order mark is taken off
            return json.load(f)
    except (OSError, ValueError):
        return default


def ago(seconds):
    s = max(0, int(seconds))
    if s < 90:
        return f"{s} s"
    if s < 5400:
        return f"{s // 60} min"
    if s < 172800:
        return f"{s // 3600} h"
    return f"{s // 86400} days"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:48]


# ---------- processes ----------
class Procs(dict):
    """A process list. ok is False when the read failed (ps gave an error, or no answer within 30 s): then it is
    empty, and empty there means "cannot tell", never "nothing runs" (T52, T53). why says what failed. at: when the
    read began, on moment()'s clock (T261: a start file's look counts what began after its start's read)."""
    ok, why, at = True, "", None


class WinApi:
    """G1.38 (T237): THE FEW WINDOWS CALLS THE TOOL MAKES, through ctypes (standard library only). Every read has three
    answers: what was read; gone (Windows says there is no such process); could not be read, with why. A read that
    failed is never "gone" and never "running". No call here sends a signal, a console event or ends anything: on
    Windows os.kill(pid, 0) ends a process (TerminateProcess), so liveness is read with OpenProcess and a wait."""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    SYNCHRONIZE = 0x00100000
    TOKEN_QUERY = 0x0008
    STILL_ACTIVE = 259
    WAIT_OBJECT_0, WAIT_TIMEOUT = 0x0, 0x102
    ERROR_INVALID_PARAMETER = 87
    ERROR_ACCESS_DENIED = 5
    TH32CS_SNAPPROCESS = 0x2
    EPOCH_AS_FILETIME = 116444736000000000      # 1970-01-01 in 100 ns steps since 1601-01-01

    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.ct, self.w = ctypes, w
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        a = self.a = ctypes.WinDLL("advapi32", use_last_error=True)
        n = self.n = ctypes.WinDLL("ntdll")
        s = self.s = ctypes.WinDLL("shell32", use_last_error=True)
        self.sec = ctypes.WinDLL("secur32")

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                        ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", w.LONG), ("dwFlags", w.DWORD),
                        ("szExeFile", w.WCHAR * 260)]

        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", w.DWORD), ("HighPart", w.LONG)]

        class TOKEN_STATISTICS(ctypes.Structure):
            _fields_ = [("TokenId", LUID), ("AuthenticationId", LUID), ("ExpirationTime", ctypes.c_longlong),
                        ("TokenType", ctypes.c_int), ("ImpersonationLevel", ctypes.c_int), ("DynamicCharged", w.DWORD),
                        ("DynamicAvailable", w.DWORD), ("GroupCount", w.DWORD), ("PrivilegeCount", w.DWORD),
                        ("ModifiedId", LUID)]

        class LSA_UNICODE_STRING(ctypes.Structure):
            _fields_ = [("Length", w.USHORT), ("MaximumLength", w.USHORT), ("Buffer", w.LPWSTR)]

        class LOGON_DATA(ctypes.Structure):     # SECURITY_LOGON_SESSION_DATA, as far as LogonTime
            _fields_ = [("Size", w.ULONG), ("LogonId", LUID), ("UserName", LSA_UNICODE_STRING),
                        ("LogonDomain", LSA_UNICODE_STRING), ("AuthenticationPackage", LSA_UNICODE_STRING),
                        ("LogonType", w.ULONG), ("Session", w.ULONG), ("Sid", ctypes.c_void_p),
                        ("LogonTime", ctypes.c_longlong)]
        self.PE, self.LUID, self.TS, self.LD = PROCESSENTRY32W, LUID, TOKEN_STATISTICS, LOGON_DATA
        k.CreateToolhelp32Snapshot.argtypes, k.CreateToolhelp32Snapshot.restype = [w.DWORD, w.DWORD], w.HANDLE
        k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32FirstW.restype = k.Process32NextW.restype = w.BOOL
        k.OpenProcess.argtypes, k.OpenProcess.restype = [w.DWORD, w.BOOL, w.DWORD], w.HANDLE
        k.CloseHandle.argtypes, k.CloseHandle.restype = [w.HANDLE], w.BOOL
        k.WaitForSingleObject.argtypes, k.WaitForSingleObject.restype = [w.HANDLE, w.DWORD], w.DWORD
        k.GetExitCodeProcess.argtypes, k.GetExitCodeProcess.restype = [w.HANDLE, ctypes.POINTER(w.DWORD)], w.BOOL
        k.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4
        k.GetProcessTimes.restype = w.BOOL
        k.GetCurrentProcess.argtypes, k.GetCurrentProcess.restype = [], w.HANDLE
        k.GetTickCount64.argtypes, k.GetTickCount64.restype = [], ctypes.c_ulonglong
        k.LocalFree.argtypes, k.LocalFree.restype = [w.HLOCAL], w.HLOCAL
        k.ProcessIdToSessionId.argtypes = [w.DWORD, ctypes.POINTER(w.DWORD)]
        k.ProcessIdToSessionId.restype = w.BOOL
        k.GetSystemDirectoryW.argtypes, k.GetSystemDirectoryW.restype = [w.LPWSTR, w.UINT], w.UINT
        k.GetOEMCP.argtypes, k.GetOEMCP.restype = [], w.UINT
        k.SetConsoleTitleW.argtypes, k.SetConsoleTitleW.restype = [w.LPCWSTR], w.BOOL
        a.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
        a.OpenProcessToken.restype = w.BOOL
        a.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
        a.GetTokenInformation.restype = w.BOOL
        a.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.LPWSTR)]
        a.ConvertSidToStringSidW.restype = w.BOOL
        a.GetNamedSecurityInfoW.argtypes = [w.LPCWSTR, ctypes.c_int, w.DWORD, ctypes.POINTER(ctypes.c_void_p),
                                            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                            ctypes.POINTER(ctypes.c_void_p)]
        a.GetNamedSecurityInfoW.restype = w.DWORD
        n.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG,
                                                ctypes.POINTER(w.ULONG)]
        n.NtQueryInformationProcess.restype = w.LONG
        s.CommandLineToArgvW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
        s.CommandLineToArgvW.restype = ctypes.POINTER(w.LPWSTR)
        self.sec.LsaGetLogonSessionData.argtypes = [ctypes.POINTER(LUID), ctypes.POINTER(ctypes.POINTER(LOGON_DATA))]
        self.sec.LsaGetLogonSessionData.restype = w.LONG
        self.sec.LsaFreeReturnBuffer.argtypes = [ctypes.c_void_p]
        self.sec.LsaFreeReturnBuffer.restype = w.LONG
        self._me = None

    def _err(self, what, e=None):
        e = self.ct.get_last_error() if e is None else e
        return f"{what} failed (Windows error {e}: {self.ct.FormatError(e).strip() or 'no text'})"

    def snapshot(self):
        """-> ({pid: (parent pid, program name)}, "") or (None, why): the whole list, from one snapshot"""
        h = self.k.CreateToolhelp32Snapshot(self.TH32CS_SNAPPROCESS, 0)
        if not h or h == self.w.HANDLE(-1).value:
            return None, self._err("CreateToolhelp32Snapshot")
        try:
            e = self.PE()
            e.dwSize = self.ct.sizeof(self.PE)
            if not self.k.Process32FirstW(h, self.ct.byref(e)):
                return None, self._err("Process32FirstW")
            out = {}
            while True:
                out[int(e.th32ProcessID)] = (int(e.th32ParentProcessID), e.szExeFile)
                if not self.k.Process32NextW(h, self.ct.byref(e)):
                    break       # ERROR_NO_MORE_FILES: the end of the list
            return (out, "") if out else (None, "the process snapshot listed no process")
        finally:
            self.k.CloseHandle(h)

    def _open(self, pid, extra=0):
        h = self.k.OpenProcess(self.PROCESS_QUERY_LIMITED_INFORMATION | extra, False, pid)
        if h:
            return h, ""
        e = self.ct.get_last_error()
        return (None, "gone") if e == self.ERROR_INVALID_PARAMETER else (None, self._err("OpenProcess", e))

    def state(self, pid):
        """-> ("alive", its creation time in seconds since 1970), ("gone", None) or ("unread", why). Whether it has
        ended is read by waiting on it for no time at all: an exit code of 259 (STILL_ACTIVE) alone could be a process
        that ended with that code."""
        h, why = self._open(pid, self.SYNCHRONIZE)
        if h is None:
            return ("gone", None) if why == "gone" else ("unread", why)
        try:
            r = self.k.WaitForSingleObject(h, 0)
            if r == self.WAIT_OBJECT_0:
                return "gone", None
            if r != self.WAIT_TIMEOUT:
                return "unread", self._err("WaitForSingleObject")
            code = self.w.DWORD()
            if not self.k.GetExitCodeProcess(h, self.ct.byref(code)):
                return "unread", self._err("GetExitCodeProcess")
            if code.value != self.STILL_ACTIVE:
                return "unread", f"the process has not ended and gives exit code {code.value}"
            t = [self.w.FILETIME() for _ in range(4)]
            if not self.k.GetProcessTimes(h, *(self.ct.byref(x) for x in t)):
                return "unread", self._err("GetProcessTimes")
            return "alive", (((t[0].dwHighDateTime << 32) | t[0].dwLowDateTime) - self.EPOCH_AS_FILETIME) / 1e7
        finally:
            self.k.CloseHandle(h)

    def _token(self, h):
        tok = self.w.HANDLE()
        if not self.a.OpenProcessToken(h, self.TOKEN_QUERY, self.ct.byref(tok)):
            return None, self._err("OpenProcessToken")
        return tok, ""

    def _sid(self, h):
        tok, why = self._token(h)
        if tok is None:
            return None, why
        try:
            need = self.w.DWORD()
            self.a.GetTokenInformation(tok, 1, None, 0, self.ct.byref(need))      # 1: TokenUser
            buf = self.ct.create_string_buffer(need.value or 256)
            if not self.a.GetTokenInformation(tok, 1, buf, len(buf), self.ct.byref(need)):
                return None, self._err("GetTokenInformation")
            sid = self.ct.cast(buf, self.ct.POINTER(self.ct.c_void_p))[0]        # TOKEN_USER.User.Sid
            text = self.w.LPWSTR()
            if not self.a.ConvertSidToStringSidW(sid, self.ct.byref(text)):
                return None, self._err("ConvertSidToStringSidW")
            try:
                return text.value, ""
            finally:
                self.k.LocalFree(self.ct.cast(text, self.w.HLOCAL))
        finally:
            self.k.CloseHandle(tok)

    def account(self):
        """-> (this account's own identifier (its SID, as text), "") or (None, why), from this process's own token"""
        if self._me is None:
            self._me = self._sid(self.k.GetCurrentProcess())
        return self._me

    def task_owner(self, name):
        """G5.70 (T240): who owns a scheduled task, read from its file in Windows' own Tasks folder -> (the owner's SID
        as text, "") or (None, why). A task an elevated run made is owned by Administrators (seen 2026-12-20, tgk1220)."""
        folder = self.system_file("Tasks")
        if not folder:
            return None, self._err("GetSystemDirectoryW")
        owner, sd = self.ct.c_void_p(), self.ct.c_void_p()
        rc = self.a.GetNamedSecurityInfoW(os.path.join(folder, name), 1, 1, self.ct.byref(owner), None, None, None,
                                          self.ct.byref(sd))        # 1: a file; 1: its owner
        if rc:
            return None, self._err("GetNamedSecurityInfoW", rc)
        try:
            text = self.w.LPWSTR()
            if not self.a.ConvertSidToStringSidW(owner, self.ct.byref(text)):
                return None, self._err("ConvertSidToStringSidW")
            try:
                return text.value, ""
            finally:
                self.k.LocalFree(self.ct.cast(text, self.w.HLOCAL))
        finally:
            self.k.LocalFree(self.ct.cast(sd, self.w.HLOCAL))

    def system_file(self, name):
        """the whole path of a program in Windows' own system folder, or "" where that folder could not be read"""
        buf = self.ct.create_unicode_buffer(300)
        return os.path.join(buf.value, name) if self.k.GetSystemDirectoryW(buf, 300) else ""

    def error_text(self, e):
        """Windows' own words for an error, in the language it speaks here"""
        return self.ct.FormatError(e).strip()

    def schtasks(self, words):
        """G5.69 (T239): Windows' own schtasks.exe, by its whole path, from a list -> (its exit code, its output, its
        errors); (99, "", why) where it gave no answer. Into a pipe it writes the OEM code page, with a question mark
        for a letter that has none there (read on a Windows 10 laptop, 2026-12-20)."""
        exe = self.system_file("schtasks.exe")
        if not exe:
            return 99, "", self._err("GetSystemDirectoryW")
        try:
            r = subprocess.run([exe] + words, stdin=subprocess.DEVNULL, capture_output=True, timeout=60, **NO_WINDOW)
        except subprocess.TimeoutExpired:
            return 99, "", "schtasks.exe gave no answer within 60 s"
        except OSError as e:
            return 99, "", f"schtasks.exe could not be started ({e.strerror or e})"
        page = f"cp{self.k.GetOEMCP()}"

        def text(b):
            try:
                return b.decode(page, "replace").replace("\r\n", "\n")
            except LookupError:
                return b.decode("ascii", "replace").replace("\r\n", "\n")
        return r.returncode, text(r.stdout), text(r.stderr)

    def wsl(self):
        """-> "yes" (this account has a Linux under WSL), "no" or "unread": asked of the registry key WSL keeps"""
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Lxss") as k:
                return "yes" if winreg.QueryInfoKey(k)[0] else "no"
        except FileNotFoundError:
            return "no"
        except OSError:
            return "unread"

    def owner(self, pid):
        """-> ("mine", "") or ("other", "") or ("unread", why): whether the process runs as this account. Only its
        token's account is read. A process Windows will not let this account open for a query (error 5,
        ERROR_ACCESS_DENIED) is another account's: Windows gives an account that right on the processes it starts,
        and the integrity check does not take it away, so its own open even when elevated. Seen on a Windows 11 seat
        (2026-12-17): a standard account got error 5 on every other account's process, 235 of 235, and opened its
        own. The limit: a process of this account whose own code took that right from its access list would be read
        as another's. Any other refusal, and a token that cannot be read after the open, is cannot tell."""
        if not self.account()[0]:
            return "unread", "this process's own account: " + self._me[1]
        h = self.k.OpenProcess(self.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            e = self.ct.get_last_error()
            if e == self.ERROR_ACCESS_DENIED:
                return "other", ""
            return "unread", ("it ended while it was read" if e == self.ERROR_INVALID_PARAMETER else
                              self._err("OpenProcess", e))
        try:
            sid, why = self._sid(h)
        finally:
            self.k.CloseHandle(h)
        if not sid:
            return "unread", why
        return ("mine" if sid == self._me[0] else "other"), ""

    def argv(self, pid):
        """-> (the process's command line as its words, "") or (None, why). ProcessCommandLineInformation (60) needs
        only the limited query right; the words are split as Windows' own CommandLineToArgvW splits them. Asked only
        for a claude.exe of this account (win_argv)."""
        h, why = self._open(pid)
        if h is None:
            return None, (ARGV_ENDED if why == "gone" else why)
        try:
            need = self.w.ULONG(0)
            self.n.NtQueryInformationProcess(h, 60, None, 0, self.ct.byref(need))
            if not need.value:
                return None, "NtQueryInformationProcess gave no length for the command line"
            buf = self.ct.create_string_buffer(need.value)
            st = self.n.NtQueryInformationProcess(h, 60, buf, need, self.ct.byref(need))
            if st != 0:
                return None, f"NtQueryInformationProcess failed (status {st & 0xFFFFFFFF:#010x})"
            length = self.ct.cast(buf, self.ct.POINTER(self.ct.c_ushort))[0]        # UNICODE_STRING.Length, bytes
            ptr = self.ct.cast(buf, self.ct.POINTER(self.ct.c_void_p))[1]           # .Buffer (after padding)
            line = self.ct.wstring_at(ptr, length // 2) if ptr else ""
        finally:
            self.k.CloseHandle(h)
        words = self.split(line)
        return (None, self._err("CommandLineToArgvW")) if words is None else (words, "")

    def split(self, line):
        """a command line as its words, split as Windows' own CommandLineToArgvW splits them; None where it failed"""
        if not line:        # for an empty line the call answers with this program's own path
            return []
        n = self.ct.c_int(0)
        words = self.s.CommandLineToArgvW(line, self.ct.byref(n))
        if not words:
            return None
        try:
            return [words[i] for i in range(n.value)]
        finally:
            self.k.LocalFree(self.ct.cast(words, self.w.HLOCAL))

    def session_id(self):
        """G2.90 (T238) -> (the number of the Windows session this run is in, "") or (None, why). Session 0 has no
        desktop: services and a remote command line (OpenSSH) run there, and a window opened there is seen by nobody."""
        planted = os.environ.get("TARDIGRADE_FAKE_WIN_SESSION") if TESTING else None
        if planted:
            return int(planted), ""
        n = self.w.DWORD()
        if not self.k.ProcessIdToSessionId(os.getpid(), self.ct.byref(n)):
            return None, self._err("ProcessIdToSessionId")
        return int(n.value), ""

    def shell(self, line, env):
        """the person's own on_done line, through Windows' own cmd.exe by its whole path -> its exit code"""
        cmd = self.system_file("cmd.exe")
        if not cmd:
            return 127
        try:
            return subprocess.run(f'"{cmd}" /d /s /c "{line}"', env=env, stdin=subprocess.DEVNULL, timeout=60,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **NO_WINDOW).returncode
        except (OSError, subprocess.SubprocessError):
            return 127

    def title(self, text):
        """this window's title (a tab shows it); never an error"""
        self.k.SetConsoleTitleW(text)

    def start(self, words, env, how, cwd):
        """G2.90 (T238): starts a program from a list, never through a shell -> its Popen; a refusal raises OSError.
        how: "here" (in this window), "tab" (Windows Terminal, which answers for itself) or "console" (a window of
        its own)."""
        if how == "here":
            return subprocess.Popen(words, cwd=cwd, env=env)
        if how == "tab":
            return subprocess.Popen(words, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
        return subprocess.Popen(words, cwd=cwd, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)

    def ticks_s(self):
        """seconds since this machine started (GetTickCount64). It goes on through a Shut down with Fast Startup, which
        Windows makes a hibernation: so the boot's start does not tell a sign-in after one (logon_time does)."""
        return self.k.GetTickCount64() / 1000.0

    def logon_time(self):
        """-> (when this account's sign-in that runs this process began, in seconds since 1970, "") or (None, why).
        Read from this process's own token (its logon session) through LsaGetLogonSessionData: a standard account may
        read its own."""
        tok, why = self._token(self.k.GetCurrentProcess())
        if tok is None:
            return None, why
        try:
            st, n = self.TS(), self.w.DWORD()
            if not self.a.GetTokenInformation(tok, 10, self.ct.byref(st), self.ct.sizeof(st), self.ct.byref(n)):
                return None, self._err("GetTokenInformation (TokenStatistics)")
        finally:
            self.k.CloseHandle(tok)
        p = self.ct.POINTER(self.LD)()
        r = self.sec.LsaGetLogonSessionData(self.ct.byref(st.AuthenticationId), self.ct.byref(p))
        if r != 0 or not p:
            return None, f"LsaGetLogonSessionData failed (status {r & 0xFFFFFFFF:#010x})"
        try:
            t = p.contents.LogonTime
        finally:
            self.sec.LsaFreeReturnBuffer(p)
        if t <= 0:
            return None, "LsaGetLogonSessionData gave no logon time"
        return (t - self.EPOCH_AS_FILETIME) / 1e7, ""


_WINAPI = []        # G1.38 (T237): the one WinApi of this run, made at its first use; the tests put a stand-in here


def winapi():
    if not _WINAPI:
        _WINAPI.append(WinApi())
    return _WINAPI[0]


def my_uid():
    """this account, as the process list names an owner: the user id; on Windows "mine" (win_procs)"""
    return "mine" if WIN else os.getuid()


def win_procs():
    """G1.38 (T237): THE WINDOWS PROCESS LIST, from one Toolhelp snapshot: pid -> (parent pid, whose, program name).
    whose is asked of a claude.exe and a node.exe alone, by its token's account: "mine", "other" or "unread" (another
    account's is counted by name; nothing more of it is read); None for every other program. made: pid -> the creation
    time of each of this account's that is alive; one that ended between the snapshot and its read is left out. unread:
    pid -> why, for each whose account or state could not be read (cannot tell, never another's, never gone)."""
    res = Procs()
    res.made, res.unread = {}, {}
    snap, why = winapi().snapshot()
    if snap is None:
        res.ok, res.why = False, f"the process list could not be read ({why})"
        return res
    for pid, (ppid, name) in snap.items():
        whose = None
        if name.lower() in ("claude.exe", "node.exe"):
            whose, owhy = winapi().owner(pid)
            if whose == "mine":
                st, made = winapi().state(pid)
                if st == "gone":
                    continue
                if st == "alive":
                    res.made[pid] = made
                else:
                    whose, owhy = "unread", made        # made holds the why there
            if whose == "unread":
                res.unread[pid] = owhy
        res[pid] = (ppid, whose, name)
    return res


def win_procs_now():
    """The list, and every later read that goes by it (a command line, a helper's parent) taken from this one: a revive
    reads it again and again while it starts sessions (G2.90, T238)"""
    P = win_procs()
    PROCS_NOW[:] = [P]
    ARGV_READ.clear()
    ARGV_UNREAD.clear()
    return P


WIN_PAIR_S = 2      # G1.38 (T237): a session file's startedAt is at most this much before its process's creation time


def win_paired(pid, sj, P):
    """G1.38 (T237): is this session file the process's own, and not an earlier process's that Windows gave the same pid?
    -> "yes", "no" (the process was made after the file's session started: it is another), or why it cannot be told.
    Both times were taken at the process's start, so a clock set later moves neither against the other."""
    made, at = getattr(P, "made", {}).get(pid), sj.get("startedAt")
    if made is None:
        return "its process's creation time was not read"
    if not isinstance(at, (int, float)) or isinstance(at, bool):
        return "the session file gives no start time (startedAt) to pair with its process"
    return "yes" if made <= at / 1000.0 + WIN_PAIR_S else "no"


NODE_NOW = [0]      # G1.38 (T237), W2: this scan's Claude Code sessions of this account that run under node.exe


def win_argv(pid):
    """G1.38 (T237): a claude.exe's command line on Windows, read only for one whose account was read as this one's
    (never another's, never one whose account could not be read). [] where it is not read; ARGV_UNREAD says why."""
    P = PROCS_NOW[0] if PROCS_NOW else {}
    ppid, whose, name = P.get(pid, (0, None, ""))
    if whose != "mine" or not is_claude(name):
        ARGV_UNREAD[pid] = "not read: it is not a claude.exe of this account"
        return []
    if pid not in ARGV_READ:
        ARGV_READ[pid] = winapi().argv(pid)
    a, why = ARGV_READ[pid]
    if a is None:
        ARGV_UNREAD[pid] = why
        return []
    return list(a)


ARGV_READ = {}      # G1.38 (T237): pid -> what win_argv read, once a run
ARGV_ENDED = "it ended while it was read"
ARGV_UNREAD = {}    # G1.38 (T237): pid -> why its command line could not be read (Windows)


def win_boot_read():
    """G1.38 (T237): THIS BOOT'S ID ON WINDOWS: its start in whole seconds, as first read. The start is the clock less
    GetTickCount64, and moves by some seconds between reads (and with a clock set by hand), so the record keeps its first
    reading in BOOT_WIN_FILE: a reading within WIN_BOOT_SLACK_S of it is this boot's; one further off is a new boot (the
    record writes it there). A file that is there and cannot be read, or holds no number, is "cannot tell": None and why,
    and the record writes no new number over it (start_stop says so). The boot is words only: no session is judged gone
    on it; each recorded process is (W1, win_signed_out)."""
    now_boot = time.time() - winapi().ticks_s()
    try:
        with open(BOOT_WIN_FILE, encoding="ascii") as f:
            text = f.read().strip()
    except FileNotFoundError:
        return str(int(now_boot)), ""
    except (OSError, UnicodeDecodeError) as e:
        return None, f"this boot's start, kept in {BOOT_WIN_FILE}, could not be read ({type(e).__name__})"
    if not re.fullmatch(r"\d{1,12}", text):
        return None, f"{BOOT_WIN_FILE} holds no boot time ({'empty' if not text else 'not a number of seconds'})"
    return (text, "") if abs(now_boot - int(text)) <= WIN_BOOT_SLACK_S else (str(int(now_boot)), "")


WIN_BOOT_SLACK_S = 120


def win_boot_keep(who="record"):
    """G1.38 (T237): the record, under its lock, and a revive before it writes anything by it (after a restart the
    sign-in run is at work before the first record) keep this boot's first reading in BOOT_WIN_FILE where it is not there
    yet (a new boot, or none kept). A failed write is said; the next record reads and writes again."""
    b = boot_id()
    if b is None:
        return
    try:
        with open(BOOT_WIN_FILE, encoding="ascii") as f:
            if f.read().strip() == b:
                return
    except FileNotFoundError:
        pass
    except (OSError, UnicodeDecodeError):
        return          # unread: boot_id() is None above, and start_stop has stopped the run
    try:
        planted_refusal("write boot-windows", BOOT_WIN_FILE)      # tests only
        write_private(BOOT_WIN_FILE, b + "\n")
    except OSError as e:
        log(f"{who}: this boot's start could not be kept in {BOOT_WIN_FILE} ({e.strerror or e}); the next record reads "
            "it and tries again")


def procs():
    """pid -> (parent pid, user id, program name). A process that has ended and only waits to be collected
    (a zombie) is left out: it holds no session. G1.38 (T237): on Windows win_procs()."""
    if WIN:
        # no `at` there: it is for the start file's look (`held`), a step of tmux starts alone. A tab on Windows reads a
        # fresh list of its own right before it starts Claude Code (launch_tab)
        return win_procs_now()
    at = moment()
    rc, out = run(["ps", "-axo", "pid=,ppid=,uid=,stat=,comm="])
    res = Procs()
    res.at = at
    if rc != 0 or not out.strip():       # ps always lists itself: an empty answer is a failed read too
        res.ok = False
        res.why = "the process list could not be read (ps " + (
            "gave no answer within 30 s, or could not be started)" if rc == 99 else f"ended with code {rc})")
        return res
    for line in cut_lines(out):
        p = line.split(None, 4)
        if len(p) == 5 and p[0].isdigit() and not p[3].startswith("Z"):
            res[int(p[0])] = (int(p[1]), int(p[2]), os.path.basename(p[4].strip()))
    return res


def moment():
    """T261 (G2.95): now, on the clock the look compares begins with. Linux: seconds since the boot (CLOCK_BOOTTIME,
    the clock a process's start in /proc counts on), which a clock set after the boot does not move. Mac: the wall
    clock."""
    if not MAC:
        try:
            return time.clock_gettime(time.CLOCK_BOOTTIME)
        except (AttributeError, OSError):
            pass
    return time.time()


def began_at(pid):
    """T261 (G2.95): when a process began, on moment()'s clock, or None where that could not be read. Linux: its start
    in /proc/PID/stat, counted from the boot, with nothing added. Mac: the wall clock less its age from ps, to the
    second, so a clock set between the read and the look moves it."""
    if TESTING and str(pid) in os.environ.get("TARDIGRADE_FAKE_BEGAN_UNREAD", "").split(","):
        return None
    if MAC:
        rc, out = run(["ps", "-o", "etime=", "-p", str(pid)], timeout=6)
        m = re.fullmatch(r"\s*(?:(?:(\d+)-)?(\d+):)?(\d+):(\d+)\s*", out) if rc == 0 else None
        if not m:
            return None
        d, h, mi, sec = (int(x or 0) for x in m.groups())
        return time.time() - (((d * 24 + h) * 60 + mi) * 60 + sec)
    if not hasattr(time, "CLOCK_BOOTTIME"):
        return None                     # no clock from the boot to compare with: cannot be read
    try:
        with open(f"/proc/{int(pid)}/stat", "rb") as f:
            st = f.read().decode(errors="replace")
        ticks = int(st[st.rindex(")") + 2:].split()[19])      # field 22, starttime, in clock ticks since the boot
        return ticks / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError):
        return None


def is_claude(comm):
    # the native install runs a binary named after its version, such as 2.1.330
    return (comm == "claude" or re.fullmatch(r"\d+\.\d+\.\d+", comm or "") is not None
            or (WIN and (comm or "").lower() == "claude.exe"))      # G1.38 (T237): the native install's program


def argv_of(pid):
    if WIN:
        return win_argv(pid)        # G1.38 (T237)
    if not MAC:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                return [x.decode(errors="replace") for x in f.read().split(b"\0") if x]
        except OSError:
            return []
    a = mac_argv(pid)
    return a if a is not None else run(["ps", "-o", "args=", "-p", str(pid)])[1].split()


def mac_argv(pid):
    """macOS: a process's own argument list, from the kernel (sysctl KERN_PROCARGS2), so that an argument
    with spaces in it stays one argument. None when it cannot be read; `ps` is then the fallback."""
    try:
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        mib = (ctypes.c_int * 3)(1, 49, int(pid))          # CTL_KERN, KERN_PROCARGS2, pid
        size = ctypes.c_size_t(1 << 18)
        buf = ctypes.create_string_buffer(size.value)
        if libc.sysctl(mib, 3, buf, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0:
            return None
        raw = buf.raw[:size.value]
        argc = int.from_bytes(raw[:4], sys.byteorder)
        rest = raw[4:]
        rest = rest[rest.index(b"\0"):].lstrip(b"\0")      # skip the program's path and its padding
        parts = rest.split(b"\0")[:argc]
        return [x.decode(errors="replace") for x in parts] if len(parts) == argc else None
    except Exception:
        return None


def env_facts(pid):
    """Facts from a process's environment. The values kept are one folder path, an account label, and the
    settings variables named in carry_env; a name that looks like a secret's is never among them. A login
    token is reduced, in memory, to 8 hex digits of its SHA-256: enough to tell "same login or not",
    useless for getting the token back. "read" says whether the environment could be read at all. G1.39 (T244):
    "other_home" says whether the process keeps its Claude Code files under a HOME that is not this one: its HOME
    elsewhere and, G1.42 (T286), no CLAUDE_CONFIG_DIR that lies under this HOME; its HOME is compared and not kept."""
    facts = {"child": False, "token_keys": [], "config_dir": "", "token_print": "", "account": "", "carry": {},
             "read": False, "other_home": False}
    tok = []
    carry = plain_names(CFG.get("carry_env"))
    acct = (plain_names([CFG.get("account_env")]) or [""])[0]
    if WIN:
        # G1.38 (T237): no other process's environment is read on Windows ("read" stays False). A claude started by a
        # claude (its tool, its subagent) is told by its parent in the process list; CLAUDE_CONFIG_DIR is not read, so
        # a Claude under a config folder of its own finds no session file here and reads as loading, never as none
        P = PROCS_NOW[0] if PROCS_NOW else {}
        facts["child"] = is_claude(P.get(P.get(pid, (0, None, ""))[0], (0, None, ""))[2])
        return facts
    if MAC:
        rc, out = run(["ps", "eww", "-o", "command=", "-p", str(pid)])
        # G1.39 (T244), G2.91 (T245): that line is the arguments, then the environment. The arguments are read alone
        # too and taken off its front, so no word of an argument (a prompt holding CLAUDE_CODE_CHILD_SESSION=, a
        # token's name, CLAUDE_CONFIG_DIR= or HOME=) is ever read as the environment's; where the two reads do not
        # agree (the process changed between them), the environment is not read: the third answer.
        rc2, argv_line = run(["ps", "ww", "-o", "command=", "-p", str(pid)])
        argv_line = argv_line.rstrip()
        pairs = (out[len(argv_line):].split() if rc == 0 and rc2 == 0 and argv_line
                 and out.startswith(argv_line) else [])
    else:
        try:
            with open(f"/proc/{pid}/environ", "rb") as f:
                pairs = [x.decode(errors="replace") for x in f.read().split(b"\0") if x]
        except OSError:
            return facts
    if TESTING and os.environ.get("TARDIGRADE_FAKE_ENV_UNREAD"):
        return facts
    # G2.51 (T57): a read that failed, or brought no KEY=value pair, is "not read": never "this session has no
    # account, no token and no folder of its own". What a row knows of a login is not emptied on it.
    facts["read"] = any("=" in kv for kv in pairs)
    for kv in pairs:
        k, eq, v = kv.partition("=")
        if not eq:
            continue
        if k == "CLAUDE_CODE_CHILD_SESSION":
            facts["child"] = True
        elif k in TOKEN_KEYS and v:
            facts["token_keys"].append(k)
            tok.append(kv)
        elif k == "CLAUDE_CONFIG_DIR" and v:
            facts["config_dir"] = v
        elif k == "HOME":
            pass            # read below: exactly one is needed
        elif k == acct and SAFE_VALUE.fullmatch(v):
            facts["account"] = v
        elif k in carry and SAFE_VALUE.fullmatch(v):
            facts["carry"][k] = v
    facts["token_keys"].sort()
    # on a Mac the environment is split on blanks: a HOME of ours that holds a blank cannot be read whole there, and
    # a value holding " HOME=..." reads as a second HOME. So "another HOME" is said only from exactly one HOME read,
    # and never where ours holds a blank; anything else holds as ours, the safe side.
    homes = [kv[5:] for kv in pairs if kv.startswith("HOME=")]
    its_home = homes[0] if len(homes) == 1 else ""
    if its_home and not (MAC and re.search(r"\s", HOME)):
        ours = os.path.realpath(HOME)
        cd = facts["config_dir"]
        # G1.42 (T286): a config dir of its own does not make it ours; one under this HOME does (this HOME's files). A
        # dir that is not a full path counts as elsewhere, by choice: it is read against that process's own folder,
        # which is not read here, and a session of this HOME runs with this HOME
        facts["other_home"] = (os.path.realpath(its_home) != ours
                               and not (cd and os.path.isabs(cd) and under(os.path.realpath(cd), ours)))
    if tok:
        facts["token_print"] = hashlib.sha256(
            ("tardigrade:" + "\n".join(sorted(tok))).encode("utf-8", "surrogateescape")).hexdigest()[:8]
    return facts


def session_file(pid, config_dir=""):
    """(what a Claude's own session file says, state, why). state: "ok"; "absent", when no such file is there (a
    Claude that is still loading has none yet); "unread", when it is there and could not be read, or what was read
    is not what Claude Code writes (G1.17, T54). A read that failed is never the answer "no session"."""
    base = config_dir or os.path.join(HOME, ".claude")
    try:
        with open(os.path.join(base, "sessions", f"{pid}.json"), encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return {}, "absent", ""
    except OSError as e:
        return {}, "unread", f"{e.__class__.__name__}: {e.strerror or 'no cause given'}"
    except ValueError:
        return {}, "unread", "it is not whole JSON"
    if not isinstance(d, dict):
        return {}, "unread", "it is not what Claude Code writes"
    sid = d.get("sessionId")
    if not isinstance(sid, str) or not sid:
        # G1.37 (T226): the id is what says which conversation this process holds. One that cannot be used is the
        # third answer, could not be read: never "it holds none" (seen: a second copy started beside its holder)
        return {}, "unread", "it gives no session id" if sid in (None, "") else "it gives a session id that is not text"
    return d, "ok", ""


ID_FLAGS = ("--resume", "-r", "--session-id")


def argv_sid(pid):
    """G1.37 (T226): the conversation id a Claude was started on, from its own arguments (--resume, -r or --session-id,
    the value apart or after =), or None"""
    a = argv_of(pid)
    for i, x in enumerate(a):
        v = a[i + 1] if x in ID_FLAGS and i + 1 < len(a) else x.split("=", 1)[1] if x.split("=", 1)[0] in ID_FLAGS \
            and "=" in x else None
        if v and re.fullmatch(r"[0-9a-f-]{36}", v):
            return v
    return None


CHOOSE_FLAGS = ("--continue", "-c", "--resume", "-r")


def chooser_flag(pid):
    """G1.37 (T226): the flag a Claude was started with that has Claude Code choose its conversation itself (--continue,
    -c, or --resume/-r with no id), or "". Until its own file is written, which conversation it takes cannot be read."""
    if argv_sid(pid):
        return ""
    return next((x.split("=", 1)[0] for x in argv_of(pid)[1:] if x.split("=", 1)[0] in CHOOSE_FLAGS), "")


def chooser_fact(pid, flag, P, PN):
    """G1.37: an unread_fact() for a Claude that chooses its conversation itself and has no file yet: no row is it"""
    kind, _ = where(pid, P, PN)
    return {"pid": pid, "why": f"started with {flag} and no session file yet: Claude Code picks the conversation itself",
            "row": None, "in_tmux": kind == "tmux", "new": False, "chooser": True}


def no_file_fact(pid, P, PN):
    """G1.37, G2.106 (T304): an unread_fact() for a running Claude with no session file yet that may hold any recorded
    session: it chooses its conversation itself, or (Windows) its command line, the one thing that could say which it
    holds, could not be read. None for any other, and for one that ended while it was read. PN: a call giving panes()"""
    flag = chooser_flag(pid)
    if flag:
        return chooser_fact(pid, flag, P, PN())
    why = ARGV_UNREAD.get(pid, "") if WIN else ""
    if not why or why == ARGV_ENDED:
        return None
    return {"pid": pid, "why": f"no session file yet, and its command line could not be read ({why})", "row": None,
            "in_tmux": False, "new": False, "chooser": True, "no_line": True}


def no_line_step(unread):
    """G2.106 (T304): the way out where a Claude's command line could not be read, or "": it would hold every session at every run"""
    pids = [str(u["pid"]) for u in unread if u.get("no_line")]
    return "" if not pids else (f" Next step: close that Claude Code (process {', '.join(pids)}), or finish its first screen "
                                "so that its session file comes; then run revive again.")


def held_by_text(u):
    """G1.37: one running Claude whose conversation could not be read, and why"""
    return f"process {u['pid']}, " + (u["why"] if u.get("chooser") else f"its own session file could not be read: {u['why']}")


def session_json(pid, config_dir=""):
    return session_file(pid, config_dir)[0]


def session_path(pid, config_dir=""):
    return os.path.join(config_dir or os.path.join(HOME, ".claude"), "sessions", f"{pid}.json")


LEFT_OFF = []       # T140: this scan's running Claudes whose own file gives no folder or name as text


def untold_line(unread):
    """G1.37: what a revive says of a row it does not start beside a running Claude the record cannot match"""
    held = "; ".join(held_by_text(u) for u in unmatched(unread)) or "process ?"
    return (f"A running Claude Code holds a conversation that could not be read ({held}), and the record cannot tell "
            "which session it is: it may be this one, so this one is not started beside it. Once that process ends, or "
            "its file gives its id, a revive starts this one." + no_line_step(unmatched(unread)))


def said_hourly(name, lines):
    """log each line at most once an hour while it stands; a line that is gone is forgotten (kept in STATE/name).
    Gives back the lines it logged this time."""
    p = os.path.join(STATE, name)
    said = read_json(p, {})
    said = said if isinstance(said, dict) else {}
    now, keep, logged = int(time.time()), {}, set()
    for x in lines:
        at = said.get(x)
        if not isinstance(at, int) or now - at >= 3600:
            log(x)
            logged.add(x)
            at = now
        keep[x] = at
    if keep != said and not DRY:
        try:
            if keep:
                os.makedirs(STATE, exist_ok=True)
                write_json(p, keep)
            elif os.path.exists(p):
                os.remove(p)
        except OSError:
            pass
    return logged


def left_off_line(u):
    return (f"a running Claude Code (process {u['pid']}) is not written down on the record: its own file {u['file']} "
            f"gives {u['what']}, and Tardigrade does not guess one. A restart does not bring it back until Claude "
            "Code's file gives it.")


UNREAD_NOW = []     # this scan's running Claudes whose own session file could not be read (G1.17), or that choose
                    # their conversation themselves and have no file yet (G1.37)


def unread_fact(pid, why, P, PN, lanes):
    """G1.17 (T54): a running Claude of this user whose own session file could not be read, and the row the record
    has for it: by the id it was resumed with, else by the tmux session it runs in. "row" is None when the record
    cannot say which session it is; "new" says it is known not to be on the record (resumed under an id the
    record does not carry as running)."""
    m = argv_sid(pid)
    kind, detail = where(pid, P, PN)
    row = None
    if m:
        row = next((r for r in lanes if r.get("session_id") == m), None)
    elif kind == "tmux":
        row = next((r for r in lanes if (r.get("tmux_socket"), r.get("tmux_session")) == tuple(detail[:2])), None)
    return {"pid": pid, "why": why, "row": row, "in_tmux": kind == "tmux", "new": bool(m and not row)}


def unread_claudes(P, PN=None):
    """G1.17: unread_fact() for every running Claude of this user whose own session file could not be read"""
    out, lanes = [], None
    for pid, (_, uid, comm) in sorted(P.items()):
        if not is_claude(comm) or uid != my_uid() or left_alone(pid):
            continue
        ef = env_facts(pid)
        if ef["other_home"]:
            continue        # G1.39 (T244): its files, and the conversations it can take, are under another HOME
        _, state, why = session_file(pid, ef["config_dir"])
        if state == "unread":
            PN = panes() if PN is None else PN
            if lanes is None:
                t = read_json(TABLE, {})
                lanes = [r for r in (t.get("lanes") or []) if isinstance(r, dict)] if isinstance(t, dict) else []
            out.append(unread_fact(pid, why, P, PN, lanes))
        elif state == "absent":
            u = no_file_fact(pid, P, lambda: panes() if PN is None else PN)
            out += [u] if u else []         # it may hold, or be about to take, any recorded conversation
    return out


def cannot_tell_rows(unread, rows):
    """G1.17: of `rows` (recorded sessions not seen running), the ones that may be one of the running Claudes
    whose session file could not be read and that the record cannot match. G1.37 (T226): such a Claude may have been
    moved out of its recorded place, into another tmux server or out of tmux altogether, so any row may be it (seen: a
    second copy started beside a moved one whose file gave its id as a number)."""
    if not unmatched(unread):
        return []
    return list(rows)


def unmatched(unread):
    """G1.37: of unread_fact()s, the running Claudes the record cannot match to a row and that are not known new"""
    return [u for u in unread if u["row"] is None and not u["new"]]


def alive(pid):
    if WIN:     # G1.38 (T237): never os.kill on Windows (it ends the process); a read that failed is not gone
        return winapi().state(pid)[0] != "gone"
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def run_made():
    """G2.120 (T326): on Windows, when this process was made, as run_alive reads it back for a run that wrote its number
    down; None where it could not be read, and elsewhere"""
    st, made = winapi().state(os.getpid()) if WIN else ("", None)
    return made if st == "alive" else None


def run_alive(pid, made):
    """G2.120 (T326): DOES THE RUN THAT WROTE THIS NUMBER DOWN STILL RUN -> True, False, or why that could not be told.
    Windows soon gives a process number out again, so there the number counts only with the time its process was made,
    which the run wrote beside it. Of a process this account may not open, the number is another account's: the run has
    ended."""
    if not WIN:
        return alive(pid)
    st, got = winapi().state(pid)
    if st == "gone" or (st == "unread" and winapi().owner(pid)[0] == "other"):
        return False
    if st == "unread":
        return got
    return got == made if isinstance(made, (int, float)) else "when that run's process was made was not written down"


def kids_of(P):
    kids = {}
    for p, (pp, _, _) in P.items():
        kids.setdefault(pp, []).append(p)
    return kids


def claude_under(pid, P):
    """the first Claude at or below this process, or None"""
    kids = kids_of(P)
    stack = [pid]
    while stack:
        p = stack.pop()
        if p in P and is_claude(P[p][2]):
            return p
        stack += kids.get(p, [])
    return None


# ---------- boot ----------
# G5.61 (T202): WHEN THIS MACHINE STARTED is read with three answers on each system: read, or could not be read with
# why, never a made-up value. Seen on a Mac with a PATH without /usr/sbin: sysctl named bare could not be run, the
# uptime was taken as 1e9 s ("machine up 11574 days") and the boot id as "", and the next revive called its own lock
# the person's. On Linux a failed read raised. sysctl is named by its full path, as the system's own tools are.
SYSCTL = "/usr/sbin/sysctl"
BOOT_ID_FILE = "/proc/sys/kernel/random/boot_id"
UPTIME_FILE = "/proc/uptime"


def proc_file(path):
    """the /proc file read; in the tests (both keys), TARDIGRADE_FAKE_PROC names a folder holding stand-ins for it"""
    d = os.environ.get("TARDIGRADE_FAKE_PROC", "") if TESTING else ""
    return os.path.join(d, os.path.basename(path)) if d else path


def mac_boottime():
    """a Mac's boot time from sysctl -> (seconds since the epoch, "") or (None, why)"""
    rc, out = run([SYSCTL, "-n", "kern.boottime"], timeout=6)
    m = re.search(r"sec = (\d+)", out) if rc == 0 else None
    if m:
        return int(m.group(1)), ""
    why = "it could not be run" if rc == 99 else f"it ended with code {rc}" if rc else "it gave no boot time"
    return None, f"when this machine started could not be read from {SYSCTL} -n kern.boottime: {why}"


def boot_id_read():
    """this boot's id -> (id, "") or (None, why). On a Mac the boot time's seconds, as every version wrote it."""
    if TESTING and os.environ.get("TARDIGRADE_FAKE_BOOT_ID"):
        return os.environ["TARDIGRADE_FAKE_BOOT_ID"], ""
    if WIN:
        return win_boot_read()      # G1.38 (T237)
    if MAC:
        sec, why = mac_boottime()
        return (str(sec), "") if sec is not None else (None, why)
    try:
        with open(proc_file(BOOT_ID_FILE), encoding="ascii") as f:
            text = f.read().strip()
    except (OSError, UnicodeDecodeError) as e:
        return None, f"this machine's boot id could not be read from {BOOT_ID_FILE}: {type(e).__name__}"
    if not re.fullmatch(r"\S+", text):
        return None, f"this machine's boot id could not be read from {BOOT_ID_FILE}: " + ("empty" if not text else
                                                                                           "not one boot id")
    return text, ""


def uptime_read():
    """how long this machine has been up -> (seconds, "") or (None, why)"""
    if TESTING and os.environ.get("TARDIGRADE_FAKE_UPTIME_S"):
        return float(os.environ["TARDIGRADE_FAKE_UPTIME_S"]), ""
    if WIN:
        return winapi().ticks_s(), ""      # G1.38 (T237)
    if MAC:
        sec, why = mac_boottime()
        return (time.time() - sec, "") if sec is not None else (None, why)
    try:
        with open(proc_file(UPTIME_FILE), encoding="ascii") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        return None, f"how long this machine has been up could not be read from {UPTIME_FILE}: {type(e).__name__}"
    try:
        return float(text.split()[0]), ""
    except (IndexError, ValueError):
        return None, f"how long this machine has been up could not be read from {UPTIME_FILE}: not a number of seconds"


MOUNTINFO_FILE = "/proc/self/mountinfo"


def others_hidden():
    """G3.51 (T216): why other accounts' processes cannot be counted from here, or "" where they can. With /proc mounted
    hidepid=1, 2 (or by name noaccess, invisible, ptraceable) another account's processes are absent from this account's
    ps, with no error, so a count of 0 there says nothing. An account in the mount's gid= group, and root, see every
    process. The last /proc mount (the one on top, which a path lookup sees) decides. Mount options that cannot be read
    count as hidden. A Mac has no such mount option: its ps lists every process."""
    if MAC or WIN or os.geteuid() == 0:       # G1.38 (T237): Windows' snapshot lists every account's processes
        return ""
    try:
        with open(proc_file(MOUNTINFO_FILE), encoding="utf-8", errors="replace", newline="") as f:
            text = f.read()
    except OSError as e:
        return f"the mount options of /proc could not be read ({MOUNTINFO_FILE}: {type(e).__name__})"
    opts = None
    # G2.61 (T118): the kernel escapes only space, tab, line feed and backslash in a path here, so a path may hold a
    # carriage return or \x1f: the file is read as written (newline=""), cut at the line feed alone, and each line
    # parted at one space, as the kernel writes it, never where str.split() or splitlines() would cut
    for line in cut_lines(text):
        head, sep, tail = line.partition(" - ")
        a, b = head.split(" "), tail.split(" ")
        if sep and len(a) >= 6 and len(b) >= 3 and a[4] == "/proc" and b[0] == "proc":
            opts = a[5].split(",") + b[2].split(",")        # the mount's own options, then the file system's
    if opts is None:
        return f"the mount options of /proc could not be read (no /proc mount in {MOUNTINFO_FILE})"
    kv = dict(o.split("=", 1) for o in opts if "=" in o)
    hp, gid = kv.get("hidepid"), kv.get("gid", "")
    if hp is None or hp in ("0", "off"):
        return ""
    if gid.isdigit() and (int(gid) == os.getegid() or int(gid) in os.getgroups()):
        return ""
    return f"/proc is mounted with hidepid={hp}" + (f" and this account is not in its group, gid={gid}" if gid else "")


def boot_id():
    """this boot's id, or None where it could not be read (boot_id_read says why)"""
    return boot_id_read()[0]


def uptime_s():
    """seconds since this machine started, or None where that could not be read (uptime_read says why)"""
    return uptime_read()[0]


def start_unread():
    """G5.61 (T202): ("", "") where this machine's start is read whole (its boot id and its uptime); else why, and the
    command whose answer says when it can be read"""
    (b, b_why), (u, u_why) = boot_id_read(), uptime_read()
    if b is not None and u is not None:
        return "", ""
    why = "; ".join(dict.fromkeys(w for w in (b_why, u_why) if w))
    if MAC:
        return why, f"{SYSCTL} -n kern.boottime"
    if WIN:         # G1.38 (T237): a line for PowerShell (family rule 57), the path in single quotes, each ' doubled
        return why, "Get-Content -LiteralPath '" + BOOT_WIN_FILE.replace("'", "''") + "'"
    return why, "cat " + " ".join(f for f, v in ((BOOT_ID_FILE, b), (UPTIME_FILE, u)) if v is None)


def start_stop(who):
    """G5.61 (T202): record, revive and let-go do nothing where this machine's start could not be read: whether a revive
    already ran since it started (its marker) and whose a lock is are read by it. -> 3, the reason said, or None."""
    why, step = start_unread()
    if not why:
        return None
    log(f"{who}: this machine's start could not be read ({why}), so whether a revive already ran since it started, "
        f"and whose its lock is, could not be told; {who} did nothing. Next step: once `{step}` answers, run {who} "
        "again.")
    return 3


def life():
    """G2.69 (T149), A and B: "<boot id>-<start ticks>" of this account's service manager where its start was read;
    the boot id alone where it was not there or could not be read, as before 0.1.11"""
    st, at, _ = manager_start()
    boot = boot_id()
    if boot is None:        # G5.61 (T202): no life where the boot could not be read
        return None
    if st == "read" and WIN:        # G2.90 (T238): by the sign-in itself, never by a difference of two clocks
        return f"{boot}-{int(winapi().logon_time()[0])}"
    return f"{boot}-{int(round(at * os.sysconf('SC_CLK_TCK')))}" if st == "read" else boot


def marker():
    """this start's marker: revived-<life> (G2.69, T149); None where this boot could not be read (G5.61)"""
    here = life()
    return None if here is None else os.path.join(STATE, f"revived-{here}")


def old_marker_life():
    """G2.69 (T149): the marker by the boot id alone (0.1.10.x, or written where the life was not read), where this
    life is read: "this" where it was written at or after this manager's start, or where its time or the start could
    not be read (as before); "earlier" where it was written before this manager started; "" where there is none."""
    boot, up = boot_id(), uptime_s()
    if boot is None:
        return ""
    old = os.path.join(STATE, f"revived-{boot}")
    if old == marker() or not os.path.exists(old):
        return ""
    try:
        written = os.stat(old).st_mtime
    except OSError:
        return "this"
    if up is None:          # G5.61: as where its time could not be read
        return "this"
    started = time.time() - up + manager_start()[1]
    return "this" if written >= started else "earlier"


def marker_here():
    """G2.69 (T149): this start's revive has run: its marker is there, or an old-form marker of this boot written
    in this life"""
    here = marker()
    return (here is not None and os.path.exists(here)) or old_marker_life() == "this"


def marker_key(path):
    """G2.89 (T234): the key a marker keeps, from its "key" line; for a marker written before 0.1.13, from its name"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f.read(4096).split("\n"):
                if line.startswith("key "):
                    return line[4:].strip()
    except OSError:
        pass
    return os.path.basename(path)[len("revived-"):]


def marker_read():
    """G2.89 (T234): whether this start's revive has run, read so that a failed read of the service manager's start
    never changes the marker looked for. True where marker_here(); where that start could not be read and a marker of
    this boot is there (found by the key it keeps), it cannot be told whether it is this start's or an earlier one's:
    the why, a string; else False (no revive ran in this boot)."""
    if marker_here():
        return True
    st, _, why = manager_start()
    boot = boot_id()
    if st != "unread" or boot is None:
        return False
    try:
        keys = [marker_key(os.path.join(STATE, f)) for f in os.listdir(STATE) if f.startswith("revived-")]
    except OSError:
        keys = []
    if not any(k == boot or k.startswith(f"{boot}-") for k in keys):
        return False
    return f"when this account's service manager started could not be read: {why}; a marker of this boot is there"


def earlier_life_here():
    """G2.69 (T149): a revive ran in an earlier life of this account's service manager in this boot: the machine did
    not restart since (line 2)"""
    if life() == boot_id():
        return False
    if old_marker_life() == "earlier":
        return True
    mine = os.path.basename(marker())
    try:
        return any(f.startswith(f"revived-{boot_id()}-") and f != mine for f in os.listdir(STATE))
    except OSError:
        return False


# G3.28 (T79): the tool overwrites or removes only what it wrote. A file is known as ours by a mark it carries,
# or, for Python's cache, by the name Python gives the cache of our script. Anything else in our folders is the
# person's: it is never written over or removed.
MARKS = {
    "copy": '"""Windstorm Tardigrade: bring Claude Code sessions back',     # every version's second line
    "unit": "Description=Windstorm Tardigrade:",
    "plist": "<string>ai.thewindstorm.tardigrade-",
    "start": "# Windstorm Tardigrade start file.",
    "marker": "",          # a boot marker: known by its name alone (revived-<boot id>), see is_ours
    "made": '"written_by": "Windstorm Tardigrade setup"',      # the list of folders setup made (G3.26)
}
OUR_CACHE = re.compile(r"tardigrade\.[A-Za-z0-9_.-]+\.pyc")


def is_ours(path, kind):
    """True only when the file at path is one Tardigrade wrote: a plain file (never a link or a folder) that
    carries our mark. Unreadable is not ours."""
    try:
        if is_link(path) or not os.path.isfile(path):
            return False
        if kind == "cache":
            return bool(OUR_CACHE.fullmatch(os.path.basename(path)))
        if kind == "settings copy":      # G5.36: our copy of the settings as last read whole: just these keys
            st, c, _ = read_json_whole(path)
            return st == "read" and set(c) == {"date", "settings", "lines"}
        if kind == "marker":
            return bool(re.fullmatch(r"revived-[A-Za-z0-9-]{1,64}", os.path.basename(path)))
        if kind == "record lock":       # G1.27 (T168): nothing is ever written into it
            return os.path.basename(path) == "record.lock" and os.path.getsize(path) == 0
        with open(path, "rb") as f:
            head = f.read(4096).decode("utf-8", "replace")
    except OSError:
        return False
    if kind == "start":
        return head.startswith(MARKS["start"])
    if kind == "mark":          # G5.19: what a start file says about itself; nothing else is ever in it (T261: held, untold)
        return bool(re.fullmatch(r"(?:(?:(?:start|spawned|reached) \d{1,10}|refused [a-z]{1,12}|"
                                 r"ended (?:\d{1,10}|unchecked|not-pane|held|untold) \d{1,10})\n)*", head)
                    or re.fullmatch(r"(reached|ended \d{1,3})?\n?", head))
    return MARKS[kind] in head


MARKERS_KEPT = 5            # G2.42, T38: only the newest few boot markers; an old boot's is never read again


def write_marker(text):
    """this boot's marker, mode 0600 (this user and the administrators); the markers of all but the newest few
    boots are removed, and the ones kept are made 0600 too, whichever version wrote them (G2.52)"""
    if marker() is None:        # G5.61 (T202): no marker where this boot could not be read
        return
    write_private(marker(), text + f"key {life()}\n")       # G2.89 (T234): the key it was named by, kept in it
    try:
        old = sorted((p for p in glob.glob(os.path.join(STATE, "revived-*")) if p != marker() and is_ours(p, "marker")),
                     key=lambda p: os.path.getmtime(p), reverse=True)
    except OSError:
        return
    for p in old[:MARKERS_KEPT - 1]:
        try:
            if os.stat(p).st_mode & 0o7777 != 0o600:
                os.chmod(p, 0o600)
        except OSError:
            pass
    for p in old[MARKERS_KEPT - 1:]:
        try:
            os.remove(p)
        except OSError:
            pass


def manager_pid(P, uid):
    """G2.67 (T137), A: this account's service manager in a process list: the one process of this user whose
    program is systemd and whose parent is process 1. -> its number; None where there is none; ValueError where
    there are two or more (which one is this login's cannot be told)."""
    mine = sorted(p for p, (pp, u, c) in P.items() if u == uid and c == "systemd" and pp == 1)
    if len(mine) > 1:
        raise ValueError(f"{len(mine)} service managers of this account were running")
    return mine[0] if mine else None


def start_ticks(stat_text):
    """the start of a process in clock ticks after boot: field 22 of its /proc stat, read after the program's name
    (which may hold spaces and brackets). ValueError where it is not a number."""
    try:
        return int(stat_text.rsplit(")", 1)[1].split()[19])
    except IndexError:
        raise ValueError("its start time was not in /proc's line")


MANAGER_READ = {}


def manager_start():
    """G2.67 (T137), A: WHEN THIS ACCOUNT'S SERVICE MANAGER STARTED, in seconds after boot (Linux, systemd). Run by
    the manager (the boot service, the record timer): its parent. Typed: the one process of this user named systemd
    whose parent is process 1. -> ("read", seconds, ""); ("none", None, "") where there is no such process (no user
    manager: a container, an init without one, a Mac), as before 0.1.11; ("unread", None, why) where it could not be
    read, never taken as none. In the tests, TARDIGRADE_FAKE_USER_UP_S stands in for it: seconds, "none" or
    "unread:<why>"; with no value it is none. G2.90 (T238): on Windows this account's sign-in stands in its place: the
    machine's own start runs on through a Shut down with Fast Startup, and every session ended with the sign-in."""
    if WIN:
        at, why = winapi().logon_time()
        up = uptime_s()
        return ("unread", None, why or "the uptime was not read") if at is None or up is None else \
            ("read", max(0.0, up - (time.time() - at)), "")
    if TESTING:
        f = os.environ.get("TARDIGRADE_FAKE_USER_UP_S", "")
        if not f or f == "none":
            return ("none", None, "")
        if f.startswith("unread:"):
            return ("unread", None, f[len("unread:"):])
        return ("read", float(f), "")
    if MAC:
        return ("none", None, "")
    if "v" not in MANAGER_READ:
        MANAGER_READ["v"] = _manager_start()
    return MANAGER_READ["v"]


def _manager_start():
    try:
        pid = os.getppid()
        with open(f"/proc/{pid}/comm") as f:
            run_by_it = pid != 1 and f.read().strip() == "systemd"
        if not run_by_it:
            P = procs()
            if not P.ok:
                return ("unread", None, P.why)
            pid = manager_pid(P, os.getuid())
            if pid is None:
                return ("none", None, "")
        with open(f"/proc/{pid}/stat") as f:
            return ("read", start_ticks(f.read()) / os.sysconf("SC_CLK_TCK"), "")
    except OSError as e:
        return ("unread", None, f"/proc could not be read: {e.strerror or e}")
    except ValueError as e:
        return ("unread", None, str(e))


def user_services_up_s():
    """Seconds after boot at which this user's service manager started (Linux, systemd), or None. A boot
    run cannot begin before it, and on some machines the system's own start holds it back for minutes."""
    st, at, _ = manager_start()
    return at if st == "read" else None


def window_from_s():
    """G2.67 (T137): the boot window counts from this account's service manager's start where it was read (with
    lingering off, the first login after a restart starts it), else from the machine's start, as before"""
    st, at, _ = manager_start()
    return at if st == "read" else 0.0


def in_boot_window():
    """the machine is still in its boot window; not where its uptime could not be read (G5.61: record, revive and
    let-go then do nothing, and the census cannot tell)"""
    up = uptime_s()
    return up is not None and up - window_from_s() < float(CFG["boot_window_min"]) * 60


def manager_unread_line(why):
    """G2.67 (T137), line 3: said where the manager's start could not be read, by the boot run and the census"""
    return (f"when this account's {'sign-in began' if WIN else 'service manager started'} could not be read ({why}); "
            "the boot window is counted from the machine's start.")


RECORD_WAITS = ", and the record waits for this boot's revive: run tardigrade revive"
BOOT_SERVICE_READ = {}


def boot_service_now():
    """G1.26 (T152), part C: the boot service's state now, as this account's service manager holds it (so of this
    life by construction) -> (ActiveState, enabled) or None where it could not be read. Linux only; read once a run."""
    if MAC or WIN:
        return None
    if "v" not in BOOT_SERVICE_READ:
        rc, out, _ = run_err(["systemctl", "--user", "show", BOOT_UNITS[0], "-p", "ActiveState", "-p", "UnitFileState"],
                             timeout=10, env=user_env())
        f = {k: v.strip() for k, v in (x.split("=", 1) for x in cut_lines(out) if "=" in x)}
        BOOT_SERVICE_READ["v"] = None if rc != 0 or not f.get("ActiveState") or "UnitFileState" not in f else \
            (f["ActiveState"], f["UnitFileState"] in ("enabled", "enabled-runtime"))
    return BOOT_SERVICE_READ["v"]


def life_wait():
    """G1.26 (T152), part C (the addendum's rule): what this life's boot run is to the record job where no marker of
    this life is there. "come": it can still come (the boot service reads activating, or inactive and enabled inside
    this life's window); "failed": it failed (the service reads failed); "": neither, so the record job records. None
    where this account's service manager's start or the boot service's state was not read: the rule before 0.1.11."""
    if manager_start()[0] != "read":
        return None
    if WIN:
        return win_life_wait()
    st = boot_service_now()
    if st is None:
        return None
    active, enabled = st
    if active == "activating" or (active == "inactive" and enabled and in_boot_window()):
        return "come"
    return "failed" if active == "failed" else ""


def win_life_wait():
    """life_wait() on Windows (G5.69, T239). The task starts at a sign-in at the desktop, and every sign-in has a start
    and a marker of its own. So none will come for a remote command line (session 0), nor for a sign-in older than the
    tasks: setup may have been run over ssh while the person sat at the desktop, and the record there goes on. Where a
    sign-in's window passed with no run, the record goes on too: what ended before that sign-in stays on the record
    (win_signed_out). None where the desktop could not be read."""
    sess = winapi().session_id()[0]
    if sess is None:
        return None
    d = read_json(made_list(), None) if is_ours(made_list(), "made") else None
    at = d.get("at") if isinstance(d, dict) else None
    older = isinstance(at, int) and at >= time.time() - uptime_s() + window_from_s()
    return "" if sess == 0 or older or not in_boot_window() else "come"


def boot_run_can_come():
    """G1.26 (T152): this life's boot run can still come, by life_wait(); inside the boot window where that was not
    read (the rule before 0.1.11). The record job, the by-hand marker and let-go read this one answer."""
    w = life_wait()
    return in_boot_window() if w is None else w == "come"


BOOT_READ_NOW = {}      # G3.56 (T232): boot_read() once in a run, for the census line and the record's waits


def boot_read_now():
    """G3.56 (T232): boot_read() read once in this run and kept, so that the census line and the record's waits read
    one answer (and ask systemctl or launchctl once)"""
    if "v" not in BOOT_READ_NOW:
        BOOT_READ_NOW["v"] = boot_read()
    return BOOT_READ_NOW["v"]


def boot_run_installed():
    """G3.56 (T232): will a boot run come at all? One answer for the census line, the record's waits and let-go.
    True where setup's own marker auto_revive says so (where the pieces were then removed by hand, that stays the
    answer: an open world for a later row). Otherwise it is read from the things themselves (boot_read): True where
    the copy, the boot service and the record timer are there as setup wrote them (on a Mac, both launchd jobs), False
    where one is not, None where that could not be read (systemctl or launchctl gave no answer, or our line is held,
    only not once and first)."""
    if CFG["auto_revive"]:
        return True
    missing, unread, _ = boot_read_now()
    if missing and not all(m.startswith(HELD_BUT) for m in missing):
        return False
    return None if missing or unread else True


def record_waits():
    """T138: the record job is skipped until this boot's revive has run, and the boot run does nothing any more
    (a boot run installed, no marker of this boot, the machine up for longer than the boot window). A whole revive by
    hand ends it, and so does setup. G1.26 (T152): where life_wait() was read, the record stands still only where
    this life's boot run failed (where it can still come, it waits for that run). G3.56 (T232): whether a boot run is
    installed is boot_run_installed(); where that could not be read, the record waits (a skipped record loses
    nothing, and the next one reads again). G2.89 (T234): where it cannot be told whether this boot's revive ran, the
    record goes on (marker_read())."""
    if marker_read():
        return False
    inst = boot_run_installed()
    if not inst:
        return inst is None
    w = life_wait()
    return w == "failed" if w is not None else not in_boot_window()


def stands_still(d):
    """G3.41 (T150): where record_waits(), what the census header says: since when the record has stood still, why,
    and the step that ends it, as the last word on a line of its own. None where the record job runs."""
    if not record_waits():
        return None
    at = int(d.get("recorded_at") or 0)
    since = (f"The record has stood still since {time.strftime('%Y-%m-%d %H:%M', time.localtime(at))} "
             f"({ago(time.time() - at)} ago)" if at else "Nothing has been recorded yet")
    win = float(CFG["boot_window_min"])
    if boot_run_installed() is None:     # G3.56 (T232): the line above it says what gave no answer, and the step
        return {"since": at or None, "step": "",
                "line": f"{since}: the record job is skipped, because whether the boot run is installed could not be "
                        "read. A skipped record loses nothing; each record reads it again."}
    if life_wait() == "failed":          # G1.26 (T152)
        return {"since": at or None, "step": own_line("revive"),
                "line": f"{since}: the record job is skipped until a revive has been run, because this start's boot "
                        "run failed. A whole revive ends it:"}
    return {"since": at or None, "step": own_line("revive"),     # the real line (T110): a step pasted runs
            "line": f"{since}: the record job is skipped until this boot's revive has run, and the boot run does "
                    "nothing any more (" + (("this sign-in began" if WIN else "this account's service manager started")
                                            + " longer ago than the boot window"
                                            if window_from_s() else "this machine has been up longer than the boot "
                                            "window") + f", {win:g} min). A whole revive ends it:"}


def record_file_whole():
    """T138: is the record file one the record job can go on from: not there (nothing recorded yet), or an object
    whose list of sessions is a list. A revive by hand writes no marker over anything else (what the tool does
    with such a file is row T142's, not this one's)."""
    try:
        with open(TABLE, encoding="utf-8-sig") as f:      # G5.77 (T276)
            d = json.load(f)
    except FileNotFoundError:
        return True
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and isinstance(d.get("lanes"), list)


# ---------- tmux ----------
def tmux_dir():
    return os.path.join(CFG.get("tmux_tmpdir") or os.environ.get("TMUX_TMPDIR") or "/tmp", f"tmux-{os.getuid()}")


def own_socket():
    """where a session that was not in tmux comes back"""
    return os.path.join(tmux_dir(), os.path.basename(str(CFG.get("loose_socket") or "tardigrade")))


def sockets():
    res = []
    try:
        names = sorted(os.listdir(tmux_dir()))
    except OSError:
        return res
    for n in names:
        p = os.path.join(tmux_dir(), n)
        try:
            if stat.S_ISSOCK(os.stat(p).st_mode):
                res.append(p)
        except OSError:
            pass
    return res


def tmux_own(sock):
    """The start of every tmux call the tool makes for itself (G5.28, T109): with -u. To a client whose language
    setting is not UTF-8 (LC_ALL=C or POSIX in the shell the tool was typed in) tmux prints "_" for every non-ASCII
    letter of a name AND for the tab between two fields of a format, so the pane list came back with no line that
    could be split and every session read as having no terminal. -u asks for the answer as it is; it changes
    nothing in the server or in any session. A line printed or typed for the person (attach) is theirs: no -u."""
    return [CFG["tmux"], "-u", "-S", sock]


class TmuxSep(str):
    """the ; the tool itself puts between two tmux commands of one call: the one ; never kept as a value (T131)"""


SEP = TmuxSep(";")


def semi_kept(v):
    """T131 (G2.66): tmux reads an argument that ends in a ; as the end of a command, the ; taken off (so a session
    named "ab;" was asked for as "ab", another session, and a folder "x;" ended the call before its command). One
    that ends in \\; is taken as ending in ; (tmux's cmd_parse_from_arguments, and cmd_list_parse before it: the
    same on every tmux). So a value that ends in ; goes over with a backslash before that last ;, and tmux holds
    it as it stands, whatever is before it."""
    return v[:-1] + "\\;" if isinstance(v, str) and type(v) is not TmuxSep and v.endswith(";") else v


def tmux_args(a):
    """every argument after tmux's own options, each value whole (T131); the tool's own ; between commands stays"""
    return [semi_kept(x) for x in a]


def tmux(sock, *a, timeout=10, env=None):
    if not CFG["tmux"]:
        return 99, ""
    return run(tmux_own(sock) + tmux_args(a), timeout=timeout, env=env)


class Panes(dict):
    """The tmux panes. ok is False when a server that is there could not list them: then where any session
    lives is not known (T55). A socket left by a server that is gone (after a reboot) is not a failed read."""
    ok, why = True, ""


def record_sockets():
    """the tmux sockets whose pane list the record depends on: every socket a recorded row lives on, tmux's own
    default, this tool's own (loose_socket) and the table's (tsv_socket). A wedged server elsewhere (a test socket,
    another program's) does not stop the record (T55, from the review: it would freeze a machine's record for days)."""
    w = {os.path.join(tmux_dir(), "default"), own_socket()}
    if CFG.get("tsv_socket"):
        w.add(os.path.join(tmux_dir(), os.path.basename(str(CFG["tsv_socket"]))))
    t = read_json(TABLE, {})
    if isinstance(t, dict):
        w |= {r.get("tmux_socket") for r in t.get("lanes", []) + t.get("down", []) if isinstance(r, dict)}
    return w


def panes():
    """pane pid -> (socket, tmux session name, windows attached). Read only. G1.38 (T237): none on Windows (no tmux)."""
    res = Panes()
    if WIN:
        return res
    ours = None
    for s in sockets():
        rc, out, err = 99, "", ""
        if CFG["tmux"]:
            try:
                r = subprocess.run(tmux_own(s) + ["list-panes", "-a", "-F",
                                                  "#{pane_pid}\t#{session_attached}\t#{session_name}"],
                                   capture_output=True, timeout=6)
                rc, out, err = r.returncode, as_text(r.stdout), as_text(r.stderr)
            except (subprocess.TimeoutExpired, OSError):
                pass
        if rc != 0:
            ours = record_sockets() if ours is None else ours
            # tmux's own words for a socket nobody listens on (a server gone at a reboot): "no server running on",
            # or in older versions "error connecting to". Anything else, or no answer, is a failed read (T55).
            stale = rc != 99 and ("no server running" in err or "error connecting to" in err)
            if s in ours and not stale:
                res.ok = False
                res.why = f"the tmux server at {s} did not list its panes (" + (
                    "no answer within 6 s)" if rc == 99 else f"tmux ended with code {rc})")
            continue
        lines, took = [x for x in cut_lines(out) if x.strip()], 0
        for line in lines:
            p = line.split("\t", 2)
            if len(p) == 3 and p[0].isdigit():
                res[int(p[0])] = (s, p[2], int(p[1] or 0))
                took += 1
        if lines and not took:
            # G5.28 (T109), family rule 6: tmux answered and not one line could be split at its tabs. That is "could
            # not be read", on any socket: it is not "no pane holds this session", and no row's place is replaced on it.
            # Lines that do split, none of them holding a session, still mean that session has no pane there.
            res.ok = False
            res.why = (f"the tmux server at {s} listed {len(lines)} pane(s) in lines that could not be read "
                       "(no tab between the fields)")
    return res


def has_session(sock, name):
    return os.path.exists(sock) and tmux(sock, "has-session", "-t", tgt(sock, name))[0] == 0


# ---------- what is running ----------
def where(pid, P, PN):
    """Where a session lives: (kind, detail). kind: tmux, herdr, terminal, ide, ssh or none. G1.38 (T237): on Windows
    every session has a window of its own (there is no multiplexer): terminal."""
    if WIN:
        return "terminal", None
    p, steps = pid, 0
    while p in P and p > 1 and steps < 40:
        if p in PN:
            return "tmux", PN[p]
        if p != pid:
            comm = P[p][2]
            if comm == "herdr":
                return "herdr", None
            if comm.startswith(TERMINALS):
                return "terminal", comm
            if comm.startswith(IDES):
                return "ide", comm
            if comm.startswith("sshd"):
                return "ssh", None
        p = P[p][0]
        steps += 1
    return "none", None


def last_model(sid, since_ms, config_dir=""):
    """(model used since this run started, last model in the transcript's tail)"""
    import datetime
    base = config_dir or os.path.join(HOME, ".claude")
    for f in glob.glob(os.path.join(base, "projects", "*", f"{sid}.jsonl")):
        try:
            with open(f, "rb") as fh:
                fh.seek(0, 2)
                n = fh.tell()
                fh.seek(max(0, n - 600_000))
                tail = fh.read().decode(errors="replace")
        except OSError:
            continue
        since, last = None, None
        for line in cut_lines(tail):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            m, msg = None, d.get("message") or {}
            if not isinstance(msg, dict):
                continue
            if d.get("type") == "assistant" and str(msg.get("model", "")).startswith("claude-"):
                m = msg["model"]
            c = msg.get("content")
            if isinstance(c, str) and "<command-name>/model</command-name>" in c:
                a = re.search(r"<command-args>([^<]+)</command-args>", c)
                if a:
                    m = a.group(1).strip()
            if not m:
                continue
            last = m
            try:
                t = datetime.datetime.fromisoformat(str(d.get("timestamp", "")).replace("Z", "+00:00")).timestamp() * 1000
            except ValueError:
                t = 0
            if t >= since_ms:
                since = m
        return since, last
    return None, None


EXIT_CMD = re.compile(r"<command-name>/(exit|quit)</command-name>")


def print_run(r):
    """G2.47: the entrypoint this session's conversation last names, when it is a print-mode or SDK run's
    ("sdk-cli", "sdk-ts", ...), else "". A session a person sits in says "cli". The last one counts: a print-mode
    conversation that someone later resumed by hand in a terminal is a session again."""
    base = r.get("config_dir") or os.path.join(HOME, ".claude")
    for f in glob.glob(os.path.join(base, "projects", "*", f"{r['session_id']}.jsonl")):
        try:
            with open(f, "rb") as fh:
                fh.seek(0, 2)
                n = fh.tell()
                fh.seek(max(0, n - 65536))
                chunks = [fh.read()]
                if n > 65536:
                    fh.seek(0)
                    chunks.insert(0, fh.read(65536))
        except OSError:
            continue
        last = ""
        for chunk in chunks:
            for line in cut_lines(chunk.decode(errors="replace")):
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict) and isinstance(d.get("entrypoint"), str) and d["entrypoint"]:
                    last = d["entrypoint"]
        return last if last.startswith("sdk") else ""
    return ""


def last_turn(r, unread=None):
    """The last entry of this session's conversation that is a turn: a user or assistant line, not Claude
    Code's own bookkeeping and not what it printed for a command (its "Bye!" for /exit). None if there is
    no conversation file or no such line. G2.61 (T118): a list given as `unread` gets one number, how many
    lines written after that turn could not be read (a line torn by a power cut, say): what they were is not
    known, so nothing is decided from "this turn was the last"."""
    base = r.get("config_dir") or os.path.join(HOME, ".claude")
    for f in glob.glob(os.path.join(base, "projects", "*", f"{r['session_id']}.jsonl")):
        try:
            with open(f, "rb") as fh:
                fh.seek(0, 2)
                at = max(0, fh.tell() - 65536)
                fh.seek(at)
                tail = cut_lines(fh.read().decode(errors="replace"))
        except OSError:
            continue
        if at:
            tail = tail[1:]             # the read began inside a line: that piece is no line
        lost = 0
        for line in reversed(tail):
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError:
                d = None
            if not isinstance(d, dict):
                lost += 1
                continue
            if d.get("type") not in ("user", "assistant") or d.get("isMeta"):
                continue
            c = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
            if isinstance(c, str) and c.lstrip().startswith(("<local-command-stdout>", "<local-command-stderr>")):
                continue
            if unread is not None:
                unread.append(lost)
            return d
        return None
    return None


_HISTORY = {}
EXIT_SIDS = []                  # the session ids on the record, so the history is read once for all of them
HISTORY_SAY = []                # set by revive and record, which say in the log when the history cannot be used
UNREAD_SAID = set()             # G2.61: the sessions whose unread lines after an /exit this run has said
HISTORY_SID = re.compile(r'"sessionId"\s*:\s*"([0-9A-Za-z-]{8,64})"')
NOT_PUNCT = re.compile(r"[^\s{}\[\]:,]+")       # a run of what stands outside the strings and is no punctuation
BRACKETS = re.compile(r"[{}\[\]]")
BARE_WORDS = ("true", "false", "null")
_BARE_STEPS = {}                # (the places so far, the next character's kind) -> the places after it
_AFTER_A_DIGIT = {"M": "I", "I": "I", "P": "F", "F": "F", "E": "X", "G": "X", "X": "X"}


def _bare_step(places, k):
    """One character further in a run of numbers and true, false, null written one after another: every place the
    read may stand at after it. The places: S between two of them; M after a minus; I, F, X in a number's digits
    (its whole part, its part after the point, its exponent), where a number may end; P after its point; E after
    its e; G after the exponent's sign; (word, n) after n letters of a word."""
    out = set()
    for st in places:
        if st in ("S", "I", "F", "X"):          # a new number or word may begin here
            if k == "-":
                out.add("M")
            elif k == "0":
                out.add("I")
            out.update((w, 1) for w in BARE_WORDS if w[0] == k)
        if k == "0" and st in _AFTER_A_DIGIT:
            out.add(_AFTER_A_DIGIT[st])
        elif k == "." and st == "I":
            out.add("P")
        elif k in ("e", "E") and st in ("I", "F"):
            out.add("E")
        elif k in ("+", "-") and st == "E":
            out.add("G")
        if isinstance(st, tuple) and st[0][st[1]] == k:
            out.add("S" if st[1] + 1 == len(st[0]) else (st[0], st[1] + 1))
    return frozenset(out)


def bare_words(piece):
    """Is this run of characters, met outside the strings, numbers and the words true, false, null written one
    after another and nothing else. One pass, the same small work for each character: the places the read may
    stand at are kept together, never tried one way after another."""
    places = frozenset(("S",))
    for c in piece:
        k = "0" if c.isdecimal() else c
        nxt = _BARE_STEPS.get((places, k))
        if nxt is None:
            nxt = _BARE_STEPS[(places, k)] = _bare_step(places, k)
        if not nxt:
            return False
        places = nxt
    return bool(places & {"S", "I", "F", "X"})


def whole_line(line):
    """Is this piece of the prompt history one whole line, by its shape alone: an opening brace first and a
    closing one last, every string closed, nothing outside the strings but braces, brackets, colons, commas,
    numbers and true, false, null, and every brace and bracket closed by its own kind, the first brace by the
    last character alone. What stands inside a string, which is what was typed, is passed over (G2.61). A line
    torn anywhere before its end is not whole. Neither is such a piece with the next line written right after
    it: torn outside a string it leaves a brace open, torn inside one it puts the next line's first key outside
    the strings (a key that is a word, as every key Claude Code writes there is), and cut after its closing
    brace, with only the line feed missing, its first brace is closed before the end.
    The read takes time in proportion to the line's length, whatever the line holds: each string is passed over
    once, from its opening quote to its closing one, and what stands outside the strings is read in one pass.
    (Up to this form a pattern tried every way of cutting a run of digits into numbers: 26 digits and then a
    letter took seconds.)"""
    if not (line.startswith("{") and line.endswith("}")):
        return False
    out, i = [], 0
    while True:
        q = line.find('"', i)
        if q < 0:
            out.append(line[i:])
            break
        out.append(line[i:q])
        i, j = q + 1, -1
        while True:                     # to this string's closing quote; a backslash takes the next character with it
            if j < i:
                j = line.find('"', i)
                if j < 0:
                    return False        # a string left open
            k = line.find("\\", i, j)
            if k < 0:
                break
            if line[k + 1] == "\n":
                return False
            i = k + 2
        i = j + 1
    bare = "".join(out)
    for piece in NOT_PUNCT.findall(bare):
        if not (piece in BARE_WORDS or piece.isdecimal() or bare_words(piece)):
            return False
    open_ones, marks = [], BRACKETS.findall(bare)
    for i, c in enumerate(marks):
        if c in "{[":
            open_ones.append(c)
        else:
            if not open_ones or open_ones.pop() != ("{" if c == "}" else "["):
                return False
            if not open_ones and i != len(marks) - 1:
                return False
    return not open_ones


def history_exits(base, sids):
    """{session id: the time of its /exit or /quit, when that is the last prompt typed into it} from Claude Code's
    prompt history in the folder `base`, for the session ids `sids` only (G2.36). Claude Code writes every prompt
    typed into a session there, slash commands too, with the session id; it does so even when it writes no
    /exit into the conversation itself (seen on real machines with 2.1.330). The file holds what people typed:
    a line of another session is skipped before it is read (only its shape is looked at: is it one whole line),
    of a line of these only the time and whether it is exactly /exit or /quit are kept, and nothing of it is
    logged, recorded or shown. When the file is not there, could not be read or does not look as expected, no
    session is taken as ended by it, and the log says which of the three it was (G2.54): a file that is not there
    is never said as one that could not be read.
    G2.61 (T118): a piece that is no whole line. Claude Code writes the session id as the last key of a line, so
    the piece a power cut leaves at the end of the file names no session, and the next prompt is appended right
    after it: one line that names the next prompt's session and cannot be read. What was typed in such a piece,
    and into which session, is not known: an /exit that stands before it is not taken from the history as any
    session's last prompt (one after it still is), and the conversation decides."""
    have = _HISTORY.get(base)
    if have is not None and set(sids) <= have[0]:
        return have[1]
    want = set(sids) | (have[0] if have else set())
    last, shaped, problem, lost, aside = {}, 0, "", 0, set()
    try:
        with open(os.path.join(base, "history.jsonl"), "rb") as fh:
            fh.seek(0, 2)
            at = max(0, fh.tell() - 4_000_000)
            fh.seek(at)
            tail = cut_lines(fh.read().decode(errors="replace"))
            if at:
                tail = tail[1:]         # the read began inside a line: that piece is no line
    except FileNotFoundError:
        tail, problem = [], "is not there (no history.jsonl in that folder)"
    except OSError as e:
        tail, problem = [], f"could not be read ({e.__class__.__name__}: {e.strerror or 'no cause given'})"
    for line in tail:
        if not line.strip():
            continue
        m = HISTORY_SID.search(line)
        shaped += 1 if m else 0
        d = None
        if m and m.group(1) in want:
            try:
                d = json.loads(line)
            except ValueError:
                d = None
            torn = not isinstance(d, dict)
        else:
            torn = not whole_line(line)         # another session's, or one that names none: only its shape
        if torn:
            # G2.61 (T118): a piece that is no whole line. What was typed there, and into which session, is not
            # known (a line torn before its end names no session, and the session it does name may be the next
            # line's), so an /exit before it is no session's last prompt by the history (one after it still is)
            lost += 1
            for k, (t0, ex) in list(last.items()):
                if ex:
                    last[k] = (t0, False)
                    aside.add(k)
            continue
        if d is None:
            continue                    # a whole line of another session, or of none: not read
        try:
            sid, t, words = d["sessionId"], float(d["timestamp"]) / 1000, d.get("display")
        except (ValueError, KeyError, TypeError):
            continue
        if sid in want and isinstance(words, str) and t >= last.get(sid, (0, False))[0]:
            last[sid] = (t, words.strip() in ("/exit", "/quit"))
            aside.discard(sid)          # a later line of its own that could be read says what its last prompt is
    if not problem and tail and not shaped:
        problem = "could not be used: it does not look as expected (no session ids in it)"
    if problem and have is None and HISTORY_SAY:
        log(f"the prompt history in {base} {problem}. A session ended with /exit is known only "
            "from its conversation or its pane; one may be brought back that its owner ended.")
    if aside and have is None and HISTORY_SAY:
        log(f"the prompt history in {base}: {lost} piece(s) could not be read as a line; what was typed there, and "
            f"into which session, is not known, so the /exit of {len(aside)} session(s) on the record before such "
            "a piece is not taken from the history as its last prompt (its conversation decides)")
    out = {sid: t for sid, (t, ex) in last.items() if ex}
    _HISTORY[base] = (want, out)
    return out


def exited_at(r):
    """When this session's owner ended it with /exit (or /quit), as a Unix time, or 0, if that was after a record
    last saw the session running (an /exit older than that was followed by a resume: a session moved to another
    account does exactly that). Two places say it: Claude Code's prompt history, which has every /exit typed,
    and the conversation, whose last turn is then that command (Claude Code's "Bye!" after it does not count)."""
    import datetime
    base = r.get("config_dir") or os.path.join(HOME, ".claude")
    seen = float(r.get("last_seen") or 0)
    t = history_exits(base, [r["session_id"]] + EXIT_SIDS).get(r["session_id"], 0)
    if t > seen:
        return t
    after = []
    d = last_turn(r, after)
    c = (d.get("message") or {}).get("content") if d and isinstance(d.get("message"), dict) else None
    if not (isinstance(c, str) and EXIT_CMD.search(c)):
        return 0
    if after and after[0]:
        # G2.61 (T118): the conversation went on after the /exit, in lines that could not be read
        if HISTORY_SAY and r["session_id"] not in UNREAD_SAID:
            UNREAD_SAID.add(r["session_id"])
            log(f"{display(r)}: {after[0]} line(s) written after the /exit in its conversation could not be read; "
                "it is not taken as ended by its owner")
        return 0
    try:
        t = datetime.datetime.fromisoformat(str(d.get("timestamp", "")).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0
    return t if t and t > seen else 0


LIMIT_MARGIN_S = 300            # G2.48: a reset counts as passed this long after the moment it names
MONTHS = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}
RESETS = re.compile(r"resets (?:(%s) (\d{1,2}), )?(\d{1,2})(?::(\d{2}))?\s*(am|pm) \(([A-Za-z0-9_+\-]+(?:/[A-Za-z0-9_+\-]+)*)\)"
                    % "|".join(MONTHS), re.I)


def limit_reset(text, written):
    """G2.48: the moment a limit reply's "resets ..." words name, as a Unix time, or None when it cannot be read.
    It is worked out from the reply's own time and the zone it names, never from today's clock: "resets 12pm
    (Zone)" is the first 12pm in that zone after the reply was written; "resets Nov 24, 6pm (Zone)" is that day."""
    import datetime
    m = RESETS.search(text or "")
    if not m or not written:
        return None
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(m.group(6))
        at = datetime.datetime.fromtimestamp(float(written), tz)
        hour = int(m.group(3)) % 12 + (12 if m.group(5).lower() == "pm" else 0)
        minute = int(m.group(4) or 0)
        if hour > 23 or minute > 59:
            return None
        if m.group(1):
            mon = MONTHS[m.group(1).title()]
            t = datetime.datetime(at.year, mon, int(m.group(2)), hour, minute, tzinfo=tz)
            if t < at - datetime.timedelta(days=1):          # a day early in the next year: "resets Jan 2" in December
                t = datetime.datetime(at.year + 1, mon, int(m.group(2)), hour, minute, tzinfo=tz)
        else:
            t = at.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if t <= at:
                t += datetime.timedelta(days=1)
        return t.timestamp()
    except Exception:          # no zone database, an unknown zone, a day that does not exist: it cannot be read
        return None


def limit_reply(r):
    """G2.45, G2.48: (its words, when it was written) for the usage or limit reply this session's conversation
    last ended on, or ("", 0)"""
    import datetime
    words = ended_on_limit(r)
    if not words:
        return "", 0
    try:
        t = datetime.datetime.fromisoformat(str(last_turn(r).get("timestamp", "")).replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        t = 0
    return words, t


def ended_on_limit(r):
    """G2.45: the words of the usage or limit reply this session's conversation last ended on, or "". Claude
    Code writes that reply as an assistant line marked as an error ("You've hit your weekly limit · resets
    12pm"). A note typed into such a session is not lost: Claude Code holds it and runs it by itself when the
    limit resets, hours later, with nobody there and its words stale."""
    d = last_turn(r)
    if not d or d.get("type") != "assistant" or not d.get("isApiErrorMessage"):
        return ""
    c = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
    text = c if isinstance(c, str) else " ".join(str(x.get("text") or "") for x in (c or []) if isinstance(x, dict))
    if d.get("error") == "rate_limit" or OTHER_DIALOG.search(text):
        return " ".join(text.split())[:120] or "a usage limit"
    return ""


def launch_facts(pid, sj, config_dir):
    a = argv_of(pid)
    if WIN and pid in ARGV_UNREAD:
        # G1.38 (T237): its command line could not be read: its start flags are not known, which is never "none". The
        # model is the one its conversation last ran on; the permission mode is left empty and flags_unread says why
        since, last = last_model(sj.get("sessionId", ""), sj.get("startedAt") or 0, config_dir)
        return {"model": since or last or "", "effort": "", "mode": "", "add_dirs": [], "flags": [], "dropped": [],
                "flags_unread": ARGV_UNREAD[pid]}

    a = a[:a.index("--")] if "--" in a else a       # what stands after -- is a first message, never a flag

    def opt(name):
        """the value of a flag given as `--flag value` or `--flag=value`; the last one counts, as for Claude Code (T322)"""
        got = ""
        for i, x in enumerate(a):
            if x == name:
                got = a[i + 1] if i + 1 < len(a) else ""
            elif x.startswith(name + "="):
                got = x[len(name) + 1:]
        return got

    model = opt("--model")
    since, last = last_model(sj.get("sessionId", ""), sj.get("startedAt") or 0, config_dir)
    if since and since != re.sub(r"\[1m\]$", "", model):
        model = since      # the session changed model during this run
    elif not model and last:
        model = last       # started without --model: keep what its conversation last ran on
    mode = "bypass" if "--dangerously-skip-permissions" in a else (opt("--permission-mode") or "default")
    add_dirs, more = [], False
    for x in a:         # T322: every --add-dir counts, and --add-dir=X names one folder
        if x.startswith("--add-dir="):
            add_dirs.append(x[len("--add-dir="):])
        if x.startswith("-"):
            more = x == "--add-dir"
        elif more:
            add_dirs.append(x)
    extra, dropped = start_flags(a)
    return {"model": model, "effort": opt("--effort"), "mode": mode, "add_dirs": add_dirs,
            "flags": extra, "dropped": dropped}


# Claude Code's start flags (2.1.330), by what follows them. Read once from `claude --help`; a flag not in
# these lists is still carried when its form is plain, and named in the log when it is not (G2.39).
FLAG_ONE = {"--agent", "--agents", "--append-system-prompt", "--append-system-prompt-file", "--autocompact",
            "--debug-file", "--effort", "--environment", "--fallback-model", "--input-format", "--json-schema",
            "--max-budget-usd", "--model", "-n", "--name", "--output-format", "--permission-mode",
            "--permission-prompts", "--plugin-dir", "--plugin-url", "--remote-control-session-name-prefix",
            "--session-id", "--setting-sources", "--settings", "--system-prompt", "--system-prompt-file",
            "--system-prompt-snapshot"}
FLAG_MANY = {"--add-dir", "--allowedTools", "--allowed-tools", "--betas", "--disallowedTools",
             "--disallowed-tools", "--file", "--mcp-config", "--tools"}
FLAG_NONE = {"--allow-dangerously-skip-permissions", "--ax-screen-reader", "--bg", "--background", "--bare",
             "--brief", "--chrome", "-c", "--continue", "--dangerously-skip-permissions", "--desktop",
             "--disable-slash-commands", "--exclude-dynamic-system-prompt-sections", "--fork-session",
             "--forward-subagent-text", "-h", "--help", "--ide", "--include-hook-events",
             "--include-partial-messages", "--no-chrome", "--no-session-persistence", "-p", "--print",
             "--replay-user-messages", "--restricted", "--safe-mode", "--strict-mcp-config", "-v", "--version",
             "--verbose"}
FLAG_MAYBE = {"-d", "--debug", "--cloud", "--from-pr", "--prompt-suggestions", "--remote-control", "-r",
              "--resume", "--teleport", "-w", "--worktree", "--tmux"}
# carried another way (the permission mode, model, effort and added folders have fields of their own)
FLAG_OWN = {"--dangerously-skip-permissions", "--permission-mode", "--model", "--effort", "--add-dir"}
# they name a conversation or pass a first message: a revive gives its own --resume
FLAG_CONVERSATION = {"-r", "--resume", "-c", "--continue", "--session-id", "--fork-session", "--from-pr",
                     "--teleport", "-p", "--print"}
# they would start something other than this session in this place
FLAG_ELSEWHERE = {"--bg", "--background", "--desktop", "--cloud", "--environment", "-w", "--worktree", "--tmux",
                  "-v", "--version", "-h", "--help"}
# a value that names a secret, or has the shape of a common one (keys and tokens of the usual services, a JWT)
SECRET_VALUE = re.compile(r"TOKEN|SECRET|PASSW|CREDENTIAL|API_?KEY|PRIVATE_?KEY|AUTHORI[SZ]ATION|BEARER", re.I)
SECRET_SHAPE = re.compile(r"sk-[A-Za-z0-9]|sk-ant-|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
                          r"xox[abprs]-[A-Za-z0-9-]{8,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|"
                          r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}|hf_[A-Za-z0-9]{30,}")
# they take JSON or a file: only a file's path is carried, never the JSON itself (it can hold anything)
FLAG_PATH_ONLY = {"--settings", "--mcp-config", "--agents"}
# carried, and said so in the log, because the session then comes back visibly different from 0.1.7's way
FLAG_SAID = {"--remote-control": "it comes back with Remote Control on, as it was started"}


def start_flags(a):
    """(flags to carry, word for word; names of flags not carried, each with why). a: the whole argv."""
    extra, dropped = [], []
    i = 1
    while i < len(a):
        x = a[i]
        if not x.startswith("-") or x == "-":
            i += 1                  # a first message: a revive resumes the conversation instead (never logged)
            continue
        if x == "--":
            break
        name, eq, _ = x.partition("=")
        vals = []
        if not eq:
            if name in FLAG_ONE:
                vals = a[i + 1:i + 2]
            elif name in FLAG_MANY or name in FLAG_MAYBE:
                j = i + 1
                while j < len(a) and not a[j].startswith("-"):
                    j += 1
                    if name in FLAG_MAYBE:
                        break
                vals = a[i + 1:j]
            elif name not in FLAG_NONE and i + 1 < len(a) and not a[i + 1].startswith("-"):
                dropped.append(f"{name} (not known to this version: is the word after it its value?)")
                i += 2
                continue
        words = [x] + vals
        i += len(words)
        if name in FLAG_OWN:
            continue
        if name in FLAG_CONVERSATION:
            continue
        if name in FLAG_ELSEWHERE:
            dropped.append(f"{name} (it would start something other than this session here)")
            continue
        if any(SECRET_VALUE.search(w) or SECRET_SHAPE.search(w) for w in words):
            dropped.append(f"{name} (its value looks like it holds a secret)")
            continue
        if name in FLAG_PATH_ONLY and any(w.lstrip()[:1] in ("{", "[") for w in (vals or [x.partition("=")[2]])):
            dropped.append(f"{name} (inline JSON: only a file's path is carried)")
            continue
        extra += words
    return extra, dropped




PANES_NOW = []      # this scan's tmux panes, for one_shot()
PROCS_NOW = []      # this scan's process list: its ok says whether the read worked (T53)
LEFT_ALONE = [0]    # this scan's claude processes in a skip_cwd_prefix folder; only their folder read (G1.15)


def proc_cwd(pid):
    """The folder a process works in, from the system, without reading anything of the process itself."""
    if not MAC:
        try:
            return os.readlink(f"/proc/{pid}/cwd")
        except OSError:
            return ""
    out = run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"], timeout=5)[1]
    return next((l[1:] for l in cut_lines(out) if l.startswith("n")), "")


SKIP_UNREAD = {}    # G5.82 (T284): a session's folder -> why, where whether it lies in a skip_cwd_prefix folder could not be read
SKIP_PREFIX_UNREAD = {}     # G5.82 (T284): a skip_cwd_prefix folder that could not be read -> why


def in_skip_folder(path):
    """Is this folder inside one named in skip_cwd_prefix? G5.82 (T284): where that could not be read (realpath
    raised, as it did under a folder link on Windows 11), the answer is yes: the session is left alone, as one in such
    a folder. Each read keeps its own why for its own line: a skip_cwd_prefix folder that could not be read in
    SKIP_PREFIX_UNREAD (every session is left alone until it can be), a session's folder in SKIP_UNREAD."""
    names = [os.path.expanduser(str(x)) for x in (CFG.get("skip_cwd_prefix") or []) if x]
    if not names or not path:
        return False
    pre = []
    for x in names:
        try:
            pre.append(os.path.realpath(x))
        except OSError as e:
            SKIP_PREFIX_UNREAD.setdefault(x, unread_why(e))
    if len(pre) < len(names):
        return True
    try:
        path_real = os.path.realpath(path)
    except OSError as e:
        SKIP_UNREAD.setdefault(path, unread_why(e))
        return True
    return any(under(path_real, x) for x in pre)


def left_alone(pid):
    """G1.15: is this process working inside a folder named in skip_cwd_prefix? Then this code reads nothing more of it:
    not its environment, not its arguments, not its status file or conversation. (On Linux the system's ps, which
    procs() runs for the whole list, opens more of every process; reading /proc itself is T47, filed.) G1.38 (T237): on
    Windows a process's folder is not read; where skip_cwd_prefix is set, every claude.exe is left alone there, as for a
    folder that could not be read (G5.82), and record says so at each run (G1.43, T290)."""
    if WIN:
        return bool(CFG.get("skip_cwd_prefix"))
    return bool(CFG.get("skip_cwd_prefix")) and in_skip_folder(proc_cwd(pid))


def has_tty(pid):
    """Is this process's input a terminal? An interactive Claude Code session always reads one. G1.38 (T237): on
    Windows not read (every session there has its console): True, never a session left out on a guess."""
    if WIN:
        return True
    if not MAC:
        try:
            t = os.readlink(f"/proc/{pid}/fd/0")
        except OSError:
            return True            # cannot tell: do not leave a session out on a guess
        return t.startswith(("/dev/pts/", "/dev/tty", "/dev/console"))
    t = run(["ps", "-o", "tty=", "-p", str(pid)])[1].strip()
    return t not in ("", "?", "??")


def one_shot(pid, sj, P):
    """G1.14: a run that is not a session a person sits in is never a lane, wherever it runs: `claude -p` (print
    mode, which Claude Code still marks "interactive" in its status file), a run through an SDK, a process with
    no terminal on its input, and a process started inside another Claude session (its Bash tool, its pane)."""
    a = argv_of(pid)[1:]
    if any(x in ("-p", "--print") or x.startswith("--print=") for x in a):
        return True
    if str(sj.get("entrypoint") or "").startswith("sdk"):
        return True
    if not has_tty(pid):
        return True
    # Inside another session: a claude among its parents below the place it lives. The walk stops at the first
    # tmux pane, Herdr, terminal window, editor or ssh login: what lies above that (a Herdr server or a terminal
    # someone opened from a Claude session) does not make the sessions inside it anyone's helpers.
    PN = PANES_NOW[0] if PANES_NOW else {}
    c, p, steps = pid, P.get(pid, (0, 0, ""))[0], 0
    while p in P and p > 1 and steps < 40:
        if WIN and not win_link_holds(c, p, P):
            return False        # G1.44 (T292): a freed pid, or a time that could not be read: no host, never a guess
        comm = P[p][2]
        if is_claude(comm):           # a claude that holds a pane itself: this run is inside that session
            return True
        if p in PN or comm == "herdr" or comm.startswith(TERMINALS + IDES + ("sshd",)) or (
                WIN and comm.lower() in WIN_WALK_STOPS):
            return False
        c, p, steps = p, P[p][0], steps + 1
    return False


WIN_WALK_STOPS = ("windowsterminal.exe", "openconsole.exe", "explorer.exe")   # G1.44 (T292): the terminal, the desktop


def win_made(pid, P):
    """G1.44 (T292): a process's creation time for the parent walk, or None where it could not be read (or it ended).
    Read once a scan: this account's claude.exe from the list's own read, any other through state()."""
    made = getattr(P, "made", {})
    if pid in made:
        return made[pid]
    walk = getattr(P, "walk_made", None)
    if walk is None:
        walk = {}
        try:
            P.walk_made = walk
        except AttributeError:      # a plain dict: read each time
            pass
    if pid not in walk:
        st, at = winapi().state(pid)
        walk[pid] = at if st == "alive" else None
    return walk[pid]


def win_link_holds(child, parent, P):
    """G1.44 (T292): on Windows a parent is named by a pid that the snapshot keeps after the parent ended and that
    Windows gives out again. The link holds only where the process named as the parent was created before the child
    that names it; a later one is another process holding a freed pid. Where either time cannot be read it does not
    hold: the walk ends, and the session is not left out on a guess."""
    mc, mp = win_made(child, P), win_made(parent, P)
    return mc is not None and mp is not None and mp <= mc


def live(with_launch=True):
    """(my live sessions, number of other users' Claude processes, number of helper sessions)"""
    P, PN = procs(), panes()
    PANES_NOW[:], PROCS_NOW[:] = [PN], [P]
    me, mine, others, helpers = my_uid(), [], 0, 0
    LEFT_ALONE[0] = 0
    UNREAD_NOW[:] = []
    LEFT_OFF[:] = []
    NODE_NOW[0] = 0
    ARGV_READ.clear()
    ARGV_UNREAD.clear()
    table = read_table()        # T140: rows that cannot be used are set apart there
    known = {r["session_id"]: r for r in table["down"] + table["lanes"]}
    lanes = table["lanes"]
    for pid, (_, uid, comm) in sorted(P.items()):
        if WIN and (comm or "").lower() == "node.exe":
            # G1.38 (T237), W2: Claude Code installed by npm runs as node.exe. One of this account's whose own session
            # file is there, paired with it, is counted on a line of its own and never put on the record (revive on
            # Windows starts only the native claude.exe); its command line is never read
            if uid == "mine" and not left_alone(pid):
                sj, state, _ = session_file(pid)
                NODE_NOW[0] += state == "ok" and win_paired(pid, sj, P) == "yes"
            continue
        if not is_claude(comm):
            continue
        if WIN and uid == "unread":
            # G1.38 (T237): whose claude.exe this is could not be read: cannot tell, never another account's. Any
            # recorded session not seen running may be it (cannot_tell_rows), as for a session file that cannot be read
            UNREAD_NOW.append({"pid": pid, "why": f"whose process it is could not be read ({P.unread.get(pid)})",
                               "row": None, "in_tmux": False, "new": False})
            continue
        if uid != me:
            others += 1        # counted by program name; nothing else read here
            continue
        if left_alone(pid):
            LEFT_ALONE[0] += 1     # in a folder to leave alone: counted; only its folder was read
            continue
        ef = env_facts(pid)
        if ef["other_home"]:
            continue        # G1.39 (T244): a Claude under another HOME is no session of this one: it holds no row here
        sj, state, why = session_file(pid, ef["config_dir"])
        if WIN and state == "ok":
            # G1.38 (T237): Windows gives pids again. A file whose session began before this process was made is an
            # earlier process's: this one is loading (no file of its own yet). Where the two cannot be paired, the file
            # is the third answer, could not be read (G1.17): never taken as this process's, never as none
            pair = win_paired(pid, sj, P)
            if pair == "no":
                sj, state, why = {}, "absent", ""
            elif pair != "yes":
                sj, state, why = {}, "unread", pair
        sid = sj.get("sessionId")
        starting, unread = False, ""
        if state == "unread":
            # G1.17 (T54): the file is there and could not be read. That is "cannot tell", never "no session": the
            # row the record has for this process stands in, as it is, and nothing else is taken from the file.
            u = unread_fact(pid, why, P, PN, lanes)
            UNREAD_NOW.append(u)
            if not u["row"]:
                continue        # the record has no row for it (a new session), or cannot say which: see record()
            k = u["row"]
            sid, unread = k["session_id"], why
            sj = {"name": k.get("name") or "", "cwd": k.get("cwd") or HOME, "status": "unread", "sessionId": sid}
        elif not sid or not isinstance(sid, str):
            # No session file yet. A process started with --resume for a session on our record is one that
            # Claude Code is still loading (on a slow machine just after boot this takes minutes): it is
            # running, not down. Anything else without a session file is not a session of ours.
            m = argv_sid(pid)
            if not m:
                # G1.37 (T226): one started with --continue or with --resume and no id chooses its conversation
                # itself, and which it takes cannot be read until its file is written: it may be any recorded one
                u = no_file_fact(pid, P, lambda: PN)
                if u:
                    UNREAD_NOW.append(u)
                continue
            if m not in known:
                continue        # a file there that gives no id that can be used is read as unread above
            sid, starting = m, True
        if not unread and (starting or not sj.get("status")):
            k = known.get(sid, {})     # until it has loaded, its name and folder are the recorded ones
            sj = dict(sj, name=k.get("name") or sj.get("name") or "", cwd=sj.get("cwd") or k.get("cwd") or HOME,
                      status="starting", sessionId=sid)
        if not unread:
            # T140: a folder or a name that is not text is never guessed (seen at 5d2c728: no folder, or a number,
            # and the session came back in the home folder). A row the record holds keeps its last good values; a
            # session the record does not hold is said and not written down.
            bad = ([] if isinstance(sj.get("cwd"), str) and sj.get("cwd") else ["cwd"]) + \
                  ([] if sj.get("name") is None or isinstance(sj.get("name"), str) else ["name"])
            if bad and sid in known:
                sj = dict(sj, **{k: known[sid].get(k) or "" for k in bad})
            elif bad:
                LEFT_OFF.append({"pid": pid, "file": session_path(pid, ef["config_dir"]),
                                 "what": " and ".join({"cwd": "no folder as text", "name": "a name that is not text"}[k]
                                                      for k in bad)})
                continue
        kind, detail = where(pid, P, PN)
        interactive = sj.get("kind", "interactive") == "interactive"
        if ef["child"] or not interactive or one_shot(pid, sj, P):
            helpers += 1       # started by another session, not interactive, or a one-shot run: not a lane
            continue
        row = {
            "pid": pid, "session_id": sid, "name": (sj.get("name") or "").strip(),
            "cwd": sj.get("cwd") or HOME, "host": kind, "config_dir": ef["config_dir"],
            "token_keys": ef["token_keys"], "token_print": ef["token_print"], "entrypoint": sj.get("entrypoint", "cli"),
            "account": ef["account"], "carry_env": ef["carry"], "env_read": ef["read"],
            "status": sj.get("status", ""), "updated_at": int((sj.get("updatedAt") or 0) / 1000),
            "started_at": int((sj.get("startedAt") or 0) / 1000),
            "tmux_socket": "", "tmux_session": "", "attached": 0, "herdr_tab": "", "herdr_workspace": "",
        }
        if kind == "tmux":
            row["tmux_socket"], row["tmux_session"], row["attached"] = detail
            if row["status"] == "starting":
                # Has Claude Code stopped at its own "trust this folder?" question? Read the pane to find out.
                # Nothing from the pane is kept or printed.
                screen = tmux(detail[0], "capture-pane", "-p", "-t", tgt(detail[0], detail[1]) + ":", timeout=6)[1]
                if trust_dialog(screen):
                    row["status"] = "trust?"
        if unread:
            row["unread"] = unread
        row["window"] = (kind in ("terminal", "ide", "ssh", "herdr")) or (kind == "tmux" and row["attached"] > 0)
        # a session with no terminal of any kind that the CLI did not start is some program's own: not ours to revive
        row["restorable"] = kind != "none" or row["entrypoint"] == "cli"
        # G2.75 (T171): which volume its folder is on, while it is there. G5.82 (T284): where its folder could not be
        # read (isdir answered False with no error under a folder link on Windows 11), the row keeps the mount
        # recorded before and says why it could not be read, so a later start can still tell "not mounted".
        cwd_state, cwd_why = path_state(row["cwd"])
        if cwd_state != "unread" and os.path.isdir(row["cwd"]):
            try:
                row["mount"] = mount_of(row["cwd"])
            except OSError as e:        # a guard: no sighting of mount_of raising past the read above
                cwd_state, cwd_why = "unread", unread_why(e)
        if cwd_state == "unread":
            row["mount_unread"] = cwd_why
            was_mount = known.get(row["session_id"], {}).get("mount")
            if isinstance(was_mount, str) and was_mount:
                row["mount"] = was_mount
        if WIN:
            row["proc_created"] = P.made.get(pid)     # G1.38 (T237), W1: when its process was made, for a later record
        if with_launch:
            row.update(launch_facts(pid, sj, ef["config_dir"]))
        mine.append(row)
    return mine, others, helpers


def node_said():
    """G1.38 (T237), W2, as record and the census (G3.60) say it: a line, or none"""
    return [f"{NODE_NOW[0]} Claude Code session(s) run under node.exe (an npm install): not on the record; the Windows "
            "version records the native claude.exe"] if WIN and NODE_NOW[0] else []


# G1.43 (T290): what a skip folder means on Windows for the sessions, in one wording for record, the census and setup (the
# README has it too)
SKIP_MEANS = ("no session is written down, and one written down before the setting comes back only if its folder is not in a "
              "skip folder, and only while no Claude Code of yours runs")


def skip_said():
    """G1.43 (T290), as record and the census (G3.60) say it: a line, or none"""
    return ["on Windows a skip folder (skip_cwd_prefix in the settings) makes Tardigrade leave every Claude Code "
            f"session alone, in that folder or not: {LEFT_ALONE[0]} running now; {SKIP_MEANS}. "
            "Remove skip_cwd_prefix from the settings to have sessions recorded."] \
        if WIN and CFG.get("skip_cwd_prefix") else []


def wsl_said():
    """G3.60 (T241), as the census says it: a line where a Linux under WSL is there or could not be ruled out, or none"""
    return ["sessions inside a Linux under WSL are not counted here: Tardigrade's census inside that Linux counts them."] \
        if WIN and winapi().wsl() != "no" else []


def left_out_why(r):
    """Why record leaves this running session out, or "" when it is kept (G3.12 says it in the census)."""
    if not r["restorable"]:
        return "no terminal, and not started from the command line: some program's own session"
    if r["host"] == "tmux" and os.path.basename(r["tmux_socket"]) in set(CFG.get("skip_tmux_sockets") or []):
        return "its tmux socket is on skip_tmux_sockets: another tool brings it back"   # one restorer per session
    if r["host"] != "tmux" and r["session_id"] not in kept_loose():
        hit = next((p for p in (CFG.get("loose_skip") or []) if isinstance(p, str) and re.search(p, r["name"])), None)
        if hit is not None:
            if WIN:     # G3.60 (T241): adopt does not run there yet, so the step is the settings' own
                return (f"{LOOSE_SKIPPED} ({json.dumps(hit)}) leaves it out. If you want it to come back, take that "
                        f"pattern out of loose_skip in {CFG_FILE}")
            # G3.57 (T233): the pattern, why, and (in the census, on the next line) the step to have it come back
            return (f"{LOOSE_SKIPPED} ({json.dumps(hit)}) leaves it out: it runs outside tmux. If you want it to come "
                    "back after a reboot:")
    return ""


LOOSE_SKIPPED = "a loose_skip pattern in the settings"


def kept_loose():
    """G3.57 (T233): the session ids in loose_keep, read before loose_skip: each is recorded although a pattern matches"""
    return {x for x in (CFG.get("loose_keep") or []) if isinstance(x, str)}


def running_sids(P=None):
    """every session id held by a live Claude of this user, in any terminal"""
    held, unread = set(), False
    P = P or procs()
    for pid, (_, uid, comm) in P.items():
        if not is_claude(comm) or uid != my_uid() or left_alone(pid):
            continue
        sj, state, _ = session_file(pid, env_facts(pid)["config_dir"])
        sid = sj.get("sessionId")
        if sid:
            held.add(sid)
        m = argv_sid(pid)      # G1.37: --resume, -r or --session-id
        if m:
            held.add(m)
        unread = unread or state == "unread"
    if unread:      # G1.17: a Claude whose session file could not be read holds the id of the row at its place
        held |= {u["row"]["session_id"] for u in unread_claudes(P) if u["row"]}
    return held


def holder_text(sid, P):
    """where the live process that holds this session id runs: its tmux session, else its process id"""
    PN = panes()
    for pid, (_, uid, comm) in P.items():
        if not is_claude(comm) or uid != my_uid() or left_alone(pid):
            continue
        if session_json(pid, env_facts(pid)["config_dir"]).get("sessionId") == sid or argv_sid(pid) == sid:
            kind, detail = where(pid, P, PN)
            return f"tmux {os.path.basename(detail[0])}:{detail[1]}" if kind == "tmux" else f"process {pid}"
    return "another process"


def starts_finished():
    """G3.6, T37: the running revive has done every start (none is waiting to be started, retried or seen up).
    What it still waits for after that (loading, notes, tabs) does not hold the record back."""
    pr = read_json(os.path.join(STATE, "progress.json"), {})
    return (isinstance(pr, dict) and pr.get("boot") == boot_id() and bool(pr.get("starts_done") or pr.get("done"))
            and run_alive(int(pr.get("pid") or 0), pr.get("made")) is True)


def run_going():
    """a revive is running now: its lock is held by a live process of this boot -> True, False, or the why where that
    could not be told (lock_holder)"""
    state, got = lock_holder()
    return True if state == "held" else got if state == "unread" else False


RUN_UNTOLD = "whether process {pid} is still the revive that wrote its number down could not be told ({why})"


def lock_holder():
    """WHO HOLDS THE REVIVE'S LOCK, read as take_lock writes it, through owner_fields (the one reader of the one
    writer: in 0.1.11's build a reader of two fields took take_lock's three for no revive at all, and uninstall went
    on under a running one). Three answers: ("held", pid): a live process of this boot other than this one;
    ("free", 0): no lock, a folder that is not a lock of ours (a revive refuses to take it), no owner or an empty one
    (a revive cut off before writing it, or 0.1.6 and older), another boot's, or its process gone; ("unread", why):
    the owner file is there and could not be read, or not as Tardigrade writes it. Never an error taken as free."""
    lock = os.path.join(STATE, "lock")
    owner = os.path.join(lock, "owner")
    # G5.78 (T280): read by lstat (path_state), never by a False from lexists or isdir: on Windows a lock under a
    # folder link answers those False with no error, and was taken as free (uninstall went on under a running revive)
    kind, why = path_state(lock)
    if kind == "unread":
        return "unread", f"its lock could not be read: {why}"
    if kind != "dir":       # none there; or a link, a junction or a file: not a lock of ours (a revive refuses it)
        return "free", 0
    try:
        if set(os.listdir(lock)) - {"owner", "owner.new"}:     # owner.new: T147
            return "free", 0
        okind, why = path_state(owner)
        if okind == "unread":
            return "unread", f"its owner file could not be read: {why}"
        if okind == "none":
            return "free", 0
        if okind != "file" or os.path.getsize(owner) > 200:
            return "unread", "its owner file is not one Tardigrade writes"
        with open(owner, encoding="utf-8-sig") as f:      # G5.77 (T276)
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        return "unread", f"its owner file could not be read: {type(e).__name__}"
    if not text.strip():
        return "free", 0
    try:
        o_boot, o_pid, _, made = owner_fields(text)
    except ValueError:
        return "unread", "its owner file could not be read as Tardigrade writes it"
    pid, boot = int(o_pid), boot_id()
    runs = pid != os.getpid() and run_alive(pid, made)
    if not runs:
        return "free", 0
    if not o_boot or boot is None:      # G5.61 (T202): a boot not read on either side tells no boot apart
        return "unread", ("its owner's boot could not be read when it was written" if not o_boot else
                          "this machine's boot could not be read")
    if o_boot != boot:
        return "free", 0
    return ("held", pid) if runs is True else ("unread", RUN_UNTOLD.format(pid=pid, why=runs))      # G2.120 (T326)


def owner_fields(text):
    """G2.71 (T155): the lock's owner file, "<boot id> <pid> <life>" (0.1.11), or "<boot id> <pid>" (before it, where
    the life is ""); on Windows with when that process was made as a fourth field (G2.120, T326; None where there is
    none). G5.61 (T202): the boot id is "" where the run that wrote it could not read it (0.1.10.4 on a Mac
    whose sysctl could not be run wrote " <pid>"). Fields are cut at single spaces, as take_lock writes them. Anything
    else raises ValueError."""
    f = text[:-1].split(" ") if text.endswith("\n") else text.split(" ")
    if len(f) not in (2, 3, 4) or not f[1].isdigit() or any(c.isspace() for x in f for c in x):
        raise ValueError(text[:40])
    return f[0], f[1], (f[2] if len(f) > 2 else ""), (float(f[3]) if len(f) > 3 else None)


def display(r):
    return r.get("name") or f"{os.path.basename(r.get('cwd') or '') or 'session'} ({r['session_id'][:8]})"


# ---------- herdr (optional) ----------
HERDR_WAIT = {"s": 0}     # setup raises it: on a loaded machine Herdr can be slow to answer (G5.6)


def herdr(*a, timeout=40):
    if not CFG["herdr"] or not CFG["herdr_tabs"]:
        return None
    rc, out = run([CFG["herdr"], *a], timeout=max(timeout, HERDR_WAIT["s"]))
    if rc != 0:
        return None
    try:
        return json.loads(out).get("result")
    except (ValueError, AttributeError):
        return None


def herdr_up():
    # never let a command start a Herdr server by itself
    return os.path.exists(os.path.join(HOME, ".config", "herdr", "herdr.sock")) and herdr("pane", "list") is not None


def clean_label(s):
    return re.sub(r"^[^\w(]+", "", s or "").strip()


def attach_of(argv):
    """(socket, tmux session) when argv is a `tmux attach`, else None"""
    if not argv or ("attach" not in argv and "attach-session" not in argv) or "-t" not in argv:
        return None
    sock = os.path.join(tmux_dir(), "default")
    if "-L" in argv and argv.index("-L") + 1 < len(argv):
        sock = os.path.join(tmux_dir(), argv[argv.index("-L") + 1])
    if "-S" in argv and argv.index("-S") + 1 < len(argv):
        sock = argv[argv.index("-S") + 1]
    if argv.index("-t") + 1 >= len(argv):
        return None
    return sock, argv[argv.index("-t") + 1].lstrip("=").split(":")[0]


def herdr_labels():
    """(socket, tmux session) -> (tab label, workspace label), and pid -> the same, from Herdr. Read only."""
    by_attach, by_pid = {}, {}
    pl, tl, wl = herdr("pane", "list"), herdr("tab", "list"), herdr("workspace", "list")
    if not pl or tl is None:
        return by_attach, by_pid
    tabs = {t["tab_id"]: clean_label(t.get("label")) for t in tl.get("tabs", [])}
    wss = {w["workspace_id"]: clean_label(w.get("label")) for w in (wl or {}).get("workspaces", [])}
    for p in pl.get("panes", []):
        lab = (tabs.get(p.get("tab_id"), ""), wss.get(p.get("workspace_id"), ""))
        info = herdr("pane", "process-info", "--pane", p["pane_id"]) or {}
        for pr in (info.get("process_info") or {}).get("foreground_processes") or []:
            if pr.get("pid"):
                by_pid[int(pr["pid"])] = lab
            a = attach_of(pr.get("argv"))
            if a and a not in by_attach:
                by_attach[a] = lab
    return by_attach, by_pid


# ---------- record ----------
# T140 (G2.68), ruled 2026-12-06 for 0.1.11: ONE check of a record row's shape, at the one place the record is read,
# for both lists. Seen at 5d2c728: one row that was a string, null, had no session id or held a number where text
# belongs ended the census, the dry run, the boot run and record in a traceback, and the boot run brought back NO
# session, the good ones too; and record itself wrote such a row where Claude Code's own file gave a session id that
# was a number. A row that cannot be used is set apart (named by its place, counted, written back as it was); every
# other session is read, listed and brought back as if it were not there.
ROW_TEXT = ("session_id", "tmux_socket", "tmux_session", "cwd")     # each text, the id and the folder not empty
ROW_KINDS = ("name", "model", "effort", "mode", "config_dir", "host")  # each text where it is there and not null
ROW_LISTS = ("flags", "add_dirs")                                     # each a list of words where it is there
BAD_ROWS = {"lanes": [], "down": []}    # the last read's rows that cannot be used: (place, row, what is wrong)


def row_unusable(r):
    """what makes a row of the record one the tool cannot use, or "" """
    if not isinstance(r, dict):
        return "it is not a row of named values"
    for k in ROW_TEXT:
        if not isinstance(r.get(k), str) or (k in ("session_id", "cwd") and not r[k]):
            return f"its {k} is " + ("missing" if r.get(k) in (None, "") else "not text")
    for k in ROW_KINDS:
        if r.get(k) is not None and not isinstance(r[k], str):
            return f"its {k} is not text"
    for k in ROW_LISTS:
        if r.get(k) is not None and not (isinstance(r[k], list) and all(isinstance(x, str) for x in r[k])):
            return f"its {k} is not a list of words"
    return ""


def read_table():
    d = read_json(TABLE, {})
    if not isinstance(d, dict):
        d = {}
    for k in ("lanes", "down"):
        rows = d.get(k) if isinstance(d.get(k), list) else []
        BAD_ROWS[k] = [(i + 1, r, row_unusable(r)) for i, r in enumerate(rows) if row_unusable(r)]
        d[k] = [r for r in rows if not row_unusable(r)]
    return d


def bad_rows_line(who):
    """the one line for the record's rows that cannot be used, from the last read; "" where there are none"""
    said = []
    for k, where in (("lanes", "its list of sessions"), ("down", "its down list")):
        for i, r, why in BAD_ROWS[k]:
            name = r.get("name") if isinstance(r, dict) and isinstance(r.get("name"), str) and r.get("name") else ""
            cwd = r.get("cwd") if isinstance(r, dict) and isinstance(r.get("cwd"), str) and r.get("cwd") else ""
            said.append(f"{where}, row {i}" + (f" ({', '.join(x for x in (name, cwd) if x)})" if name or cwd else "")
                        + f": {why}")
    if not said:
        return ""
    return (f"{who}: {len(said)} row(s) of the record {TABLE} cannot be used, and are left as they are: "
            + "; ".join(said) + ". Every other session is read as usual, and a revive brings them back; no session is started "
            "from such a row.")


def record_unread():
    """G1.23 (T142), ruled 2026-12-06: the record's read has three answers. "" where it reads or is not there; else
    why it could not be read (it cannot be opened, 0 bytes, cut short, not JSON, not a table of keys, or its list of
    sessions or its down list is no list). Seen at 5d2c728: such a record was read as "no sessions" (the boot run
    looked at 0, the census said "Last record: never"), and the next record wrote an empty record over it and copied
    it over the good copy beside it. Now every command that would read it so stops and says so (record_unread_stop)."""
    st, d, why = read_json_whole(TABLE)
    if st == "unread":
        return why
    if st == "read":
        for k, said in (("lanes", "list of sessions"), ("down", "down list")):
            if k in d and not isinstance(d[k], list):
                return f"its {said} is not a list"
    return ""


def record_unread_lines(who, why, done):
    """the one line and its one step: (line, commands). The commands are printed by name, each on a line of its own,
    every path quoted so that a shell takes it whole as one word (a space, &, an apostrophe, a letter outside ASCII),
    and never run by the tool. Where the record's copy (.prev) reads: set the record aside, put the copy in its place,
    then revive; else set it aside, and the next record starts anew from what runs then."""
    prev = TABLE + ".prev"
    st, pd, pwhy = read_json_whole(prev)
    ok = st == "read" and all(isinstance(pd.get(k, []), list) for k in ("lanes", "down"))
    aside = TABLE + ".unread-" + time.strftime("%Y%m%d-%H%M%S")
    # G1.23: on Windows for PowerShell (family rule 57), as own_line() has it: the path in single quotes, each ' doubled
    q = (lambda x: "'" + x.replace("'", "''") + "'") if WIN else shlex.quote
    move = f"Move-Item -LiteralPath {q(TABLE)} -Destination {q(aside)}" if WIN else f"mv -- {q(TABLE)} {q(aside)}"
    line = f"{who}: the record {TABLE} could not be read ({why}), so {done}. "
    if ok:
        n, when = len(pd.get("lanes", [])), pd.get("recorded_at")
        at = time.strftime("%Y-%m-%d %H:%M", time.localtime(when)) if isinstance(when, (int, float)) else \
            "at a time it does not say"
        line += (f"The copy made before it, {prev}, reads: {n} session{'' if n == 1 else 's'}, recorded {at}. To go "
                 "back to it, set the record aside, put the copy in its place and run revive, with the three commands "
                 "on the next lines (Tardigrade runs none of them):")
        back = f"Copy-Item -LiteralPath {q(prev)} -Destination {q(TABLE)}" if WIN else f"cp -p -- {q(prev)} {q(TABLE)}"
        return line, [move, back, own_line("revive")]
    line += ("There is no copy of it (" + prev + ")" if st == "not there" else
             f"Its copy {prev} could not be read either ({pwhy or 'it is not as Tardigrade writes it'})")
    line += (". Set the record aside with the command on the next line (Tardigrade does not run it); the next record "
             "then starts a new one from the sessions running then.")
    return line, [move]


def record_unread_stop(who, done):
    """None where the record reads or is not there; else the stop line and its step, said, and 3 (could not tell)"""
    why = record_unread()
    if not why:
        return None
    line, cmds = record_unread_lines(who, why, done)
    log(line)
    for c in cmds:
        log(c, bare=True)
    return 3


def start_not_done(gone):
    """G1.20 (T103): of the rows that are not running, the ones a revive was starting and that were not seen loaded,
    read from that run's own progress file: {session id: (when the run began, its cause)}. Three answers for the
    file: not there (nothing); read (a row counts when the file names it, not as loaded and not as running
    elsewhere, and no record has seen the row running since that run began); there and could not be read (every row
    it might name counts, and the second answer says so)."""
    p = progress_path()
    if path_state(p)[0] == "none":      # G5.78 (T280): by lstat; on Windows lexists answers False on a file it cannot read
        return {}, ""
    try:
        with open(p, encoding="utf-8-sig") as f:      # G5.77 (T276)
            pr = json.load(f)
        began = int(pr["began"])
        ses = pr["sessions"]
        if not isinstance(ses, dict):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        return {r["session_id"]: (int(time.time()), "") for r in gone}, "could not be read"
    out = {}
    for r in gone:
        me = ses.get(r["session_id"])
        if isinstance(me, dict) and me.get("state") not in ("loaded", "elsewhere") \
                and float(r.get("last_seen") or 0) <= began:
            out[r["session_id"]] = (began, str(me.get("why") or ""))
    return out, ""


def keep_prev():
    """G1.23 (T142): the record's copy, .prev, is made from the record about to be written over, and only from one that
    reads: a record that could not be read (0 bytes, cut short, not JSON, not an object) is the third answer, so the
    copy that is there is kept as it was and never written over from it. The copy is written whole (write_whole: a
    new file, flushed, renamed over the old), 0600 as the record (it holds start flags too, G2.42)."""
    if not os.path.lexists(TABLE):
        return
    data = None
    try:
        with open(TABLE, "rb") as f:
            data = f.read()
        obj = json.loads(data.decode("utf-8"))
    except OSError as e:
        why = e.strerror or str(e)
    except ValueError:              # not UTF-8 or not JSON
        why = "it is empty" if not data else "it is not as Tardigrade writes it"
    else:
        if isinstance(obj, dict):
            write_whole(TABLE + ".prev", data, 0o600)
            return
        why = "it is not as Tardigrade writes it"
    log(f"record: the record {TABLE} could not be read ({why}), so its copy {TABLE}.prev was kept as it was")


def record():
    """G1.27 (T168): the record's pass under the record lock (a dry run writes nothing and takes none). Held by another
    for the whole wait: skipped, as the other skips. Not taken for an error: it records as before the lock, and says so:
    a skip there would lose the record on every run on such a machine."""
    stop = start_stop(who="record")
    if stop:
        return stop
    if DRY:
        return _record()
    fd, why = record_lock()
    if why == "held":
        log("record: skipped (another write of the record is going on; the record is kept as it was)")
        if "--accept" in ARGS:
            log("record --accept: nothing was changed, because this pass was skipped (the line above says why). "
                "Run it again after that.")
        if "--force" in ARGS:       # the force word asked for what was not done (as G1.21's exit 1 where none runs)
            log("record --force: nothing was let go, because this pass was skipped (the line above says why). "
                "Run it again after that.")
        return 1 if "--accept" in ARGS or "--force" in ARGS else 0
    if why:
        log(f"record: {why}; recording without it, as before the lock (a write of the record made at the same "
            "moment may cross this one)")
        WRITE_LET[0] = True
    try:
        if WIN:
            win_boot_keep()     # G1.38 (T237)
        return _record()
    finally:
        record_unlock(fd)


def _record():
    force = "--force" in ARGS
    # G2.51 (T57): `record --accept <session>` is a person's word for one session: its row takes the login it runs on
    accept = ""
    if "--accept" in ARGS:
        want = ARGS[ARGS.index("--accept") + 1] if ARGS.index("--accept") + 1 < len(ARGS) else ""
        hit = [r for r in read_table()["lanes"] if want and want in (r["name"], r["session_id"], r["tmux_session"])]
        if len(hit) != 1:
            log("record --accept: " + (
                "give the name or the id of one session on the record" if not want else
                f"no session on the record is named {want!r}" if not hit else
                f"{len(hit)} sessions on the record match {want!r}; give the session id of the one you mean ("
                + ", ".join(r["session_id"] for r in hit) + ")") + ". Nothing was changed.")
            return 1
        accept = hit[0]["session_id"]

    def skipped():
        if accept:
            log("record --accept: nothing was changed, because this pass was skipped (the line above says why). "
                "Run it again after that.")
        if force:
            log("record --force: nothing was let go, because this pass was skipped (the line above says why). "
                "Run it again after that.")
        return 1 if accept or force else 0
    if CFG_READ["held"]:
        log("record: skipped (what the settings file wants left alone could not be read; the record is kept as it was)")
        return skipped()
    if CFG_READ["state"] == "unread" and CFG_READ["copy"] != "read":
        # G5.36 (T143): nothing of the settings is known (which folders to leave alone), so nothing is written down
        log("record: skipped (the settings file could not be read, and no settings from before are kept; the record "
            "is kept as it was)")
        return skipped()
    # G1.23 (T142), ruled 2026-12-06: while the record cannot be read, record writes nothing (not the record, not its
    # copy), and says so: on the screen each time, in the log at most once an hour (the timer runs every 5 minutes)
    said_p = os.path.join(STATE, "record-unread.json")
    why = record_unread()
    if why:
        line, cmds = record_unread_lines("record", why, "nothing was written: not the record, not its copy")
        sk = read_json(said_p, {})
        sk = sk if isinstance(sk, dict) else {}
        last = sk.get("said")
        if DRY or not isinstance(last, (int, float)) or not 0 <= time.time() - last < 3600:
            log(line)
            for c in cmds:
                log(c, bare=True)
            if not DRY:
                write_json(said_p, {"since": sk.get("since") or int(time.time()), "said": int(time.time())})
        else:
            print(line, flush=True)
            for c in cmds:
                print(c, flush=True)
        skipped()
        return 3
    if os.path.lexists(said_p) and not DRY:
        try:
            os.remove(said_p)       # the record reads again
        except OSError:
            pass
    here = force or marker_read()
    if isinstance(here, str):       # G2.89 (T234): never "has not finished" for a run that may have; never a standstill
        log(f"record: whether this boot's revive ran could not be told ({here}), so the record goes on and keeps "
            "every recorded session that is not running on the list a revive reads, unless its owner ended it")
    elif not here:
        # G3.56 (T232): whether a boot run is installed is read from the things themselves where setup's marker does
        # not say so; where that could not be read, the record waits: a skipped record loses nothing
        inst = boot_run_installed()
        if inst is None:
            log("record: skipped (could not read whether the boot run is installed; the record is kept as it was)")
            return skipped()
        # G1.26 (T152), part C: by this life's boot run where it was read; else the rule before 0.1.11
        w = life_wait() if inst else None
        if w == "come":
            # G5.90 (T319): its marker comes once every start is done; until then its lock tells one at work from one to come
            log("record: skipped (the " + ("run at your sign-in" if WIN else "boot run for this start of your background "
                "services") + (" is at work and has not finished" if run_going() is True else " has not run yet")
                + "; the record is kept as it was)")
            return skipped()
        if w == "failed":
            log("record: skipped (this start's boot run failed; the record is kept as it was until tardigrade revive "
                "has been run)")
            return skipped()
        # G2.90 (T238): where no run at the sign-in is installed on Windows, none will come, and the record never waits
        if w is None and in_boot_window() and not (WIN and inst is False):
            log("record: skipped (the machine just started and this boot's revive has not finished)")
            return skipped()
        if w is None and inst:
            log("record: skipped (this boot's revive has not run; the record is kept as it was)")
            return skipped()
    going = False if force else run_going()
    if going is True and not starts_finished():
        log("record: skipped (a revive is starting sessions; waiting screens are not sessions gone)")
        return skipped()
    if isinstance(going, str):      # three answers: a lock whose owner could not be read is not "none running"
        log(f"record: skipped (whether a revive is starting sessions could not be told: the revive's lock: {going}; "
            "the record is kept as it was)")
        return skipped()
    mine, _, _ = live()
    # A failed read is "cannot tell", never "not running" or "no window": the process list and the pane list are
    # each one shared read, so when one failed nothing is known about any session, and nothing is written (T55).
    bad = [x.why for x in PROCS_NOW + PANES_NOW if not x.ok]
    if bad:
        log(f"record: skipped ({'; '.join(bad)}); the record is kept as it was")
        if not DRY:     # since when: census names a skip that has lasted an hour (from the review of T55)
            sk = read_json(SKIP_PATH, {})
            since = sk.get("since") if isinstance(sk, dict) and sk.get("since") else int(time.time())
            write_json(SKIP_PATH, {"since": since, "why": "; ".join(bad), "last": int(time.time())})
        return skipped()
    try:
        os.remove(SKIP_PATH)       # the reads work again
    except OSError:
        pass
    if WIN and not DRY:     # G3.60 (T241): where nothing runs the record itself is not written, so its date says nothing
        write_json(PASS_PATH, {"at": int(time.time())})
    if WIN:     # G1.38 (T237), W2
        said_hourly("record-node.json", ["record: " + x for x in node_said()])
        # G1.43 (T290): a process's folder is not read on Windows (it is in the process's own memory), so a skip folder
        # leaves every claude.exe alone (left_alone). Said on the screen at each run, in the log at most once an hour:
        # never no session recorded and no word why
        skip = ["record: " + x for x in skip_said()]
        for x in set(skip) - said_hourly("record-skip-windows.json", skip):
            print(x, flush=True)
    old = read_table()
    # T140: the record's rows that cannot be used, and running sessions not written down for their file's shape: said
    # by the record job at most once an hour each, while they stand (the census and every revive say them each time)
    said_hourly("record-shape.json", [x for x in [bad_rows_line("record")] if x]
                + ["record: " + left_off_line(u) for u in LEFT_OFF])
    planted_pause("record_read")
    old_by = {r["session_id"]: r for r in old["lanes"]}
    if accept:
        me = [r for r in mine if r["session_id"] == accept]
        if not me or me[0].get("unread") or not me[0].get("env_read"):
            log(f"record --accept: {display(old_by[accept])} "
                + ("is not running" if not me else "is running, and its environment could not be read")
                + ", so there is no login to take. Nothing was changed.")
            return 1
    accepted = False
    labels = ({}, {})
    if "--no-herdr" not in ARGS and CFG["herdr"] and CFG["herdr_tabs"] and herdr_up():
        labels = herdr_labels()
    table_labels = tsv_labels() if CFG.get("tsv_path") else {}
    rows, used = [], set()
    # G2.116 (T317): every row the record knows by its id, and the ids that run now
    known, running = {x["session_id"]: x for x in old["down"] + old["lanes"]}, {x["session_id"] for x in mine}
    for r in mine:
        if r.get("unread"):
            # G1.17 (T54): its own session file could not be read. Its row stays as it was, marked with the time
            # this was first so; nothing of it is taken as changed and nothing as gone. The rest is written.
            o = {k: v for k, v in old_by.get(r["session_id"], {}).items()
                 if k not in ("lost_since", "not_started_since", "not_started_why")}    # it runs
            if not o:
                continue
            if not o.get("unread_at"):
                log(f"record: {display(o)}: its session file could not be read ({r['unread']}); its row is kept "
                    "as it was, and it is not taken as gone")
            rows.append(dict(o, unread_at=o.get("unread_at") or int(time.time())))
            used.add((o["tmux_socket"], o["tmux_session"]))
            continue
        if left_out_why(r):
            continue
        o = old_by.get(r["session_id"], {})
        if not r["env_read"] and not o and not WIN:
            # G2.51: a new session whose environment could not be read. Which login it is on, and whether another
            # session started it as its helper, is not known: nothing is written down for it this pass.
            log(f"record: {display(r)}: its environment could not be read and it has no row yet; nothing is written "
                "down for it until it can be read")
            continue
        if WIN:
            # G1.38 (T237): no environment is read on Windows (by design, not a failed read): no login is carried, and
            # nothing of a login is said or emptied
            login, login_keys, said = ({k: (o.get(k) if o else None) or type(v)() for k, v in LOGIN_FACTS.items()},
                                       {}, [])
        else:
            login, login_keys, said = login_carried(r, o, PROCS_NOW[0], take=force or r["session_id"] == accept)
        for line in said:
            log(f"record: {display(r)}: {line}")
            accepted = accepted or r["session_id"] == accept
        # labels from, in order: Herdr now, the record before, the table at tsv_path (G5.6)
        tab, ws = (labels[0].get((r["tmux_socket"], r["tmux_session"])) or labels[1].get(r["pid"])
                   or ((o.get("herdr_tab", ""), o.get("herdr_workspace", "")) if o.get("herdr_tab") else None)
                   or table_labels.get(r["session_id"]) or ("", ""))
        if r["host"] == "herdr" and not tab:
            tab = r["name"]
        if tab and not ws:
            ws = CFG.get("herdr_default_workspace") or ""
        if r["host"] == "tmux":
            sock, name = r["tmux_socket"], r["tmux_session"]
        elif WIN:   # G1.38 (T237): no tmux on Windows: each session has a window of its own, and comes back in its own
            sock, name = "", ""     # tab (T238)
        else:   # not in tmux today: it comes back in tmux (loose_socket), so it outlives its window
            sock = own_socket()
            name = str(CFG.get("loose_prefix") or "") + (slug(r["name"]) or f"claude-{r['session_id'][:8]}")
            if (sock, name) in used:
                name = f"{name}-{r['session_id'][:4]}"
        used.add((sock, name))
        if r.get("flags_unread"):
            # G1.38 (T237): its command line could not be read this pass. A row that has them keeps the flags it was
            # recorded with, marked; a new row has none, marked; either way it is never "started with no flags"
            if o and not o.get("flags_unread"):
                r = dict(r, **{k: o.get(k, r[k]) for k in ("model", "effort", "mode", "add_dirs", "flags", "dropped")})
            if not o.get("flags_unread"):
                log(f"record: {display(r)}: its command line could not be read ({r['flags_unread']}); its start flags "
                    "are marked unread on the record, never taken as none")
        before, before_why = name_before(r, o, known, running)      # G2.116 (T317)
        if before and before != o.get("name_before"):
            log(f"record: {display(r)}: Claude Code copied its conversation and gave the copy this name; the name it had "
                f"before, {before}, is kept beside it")
        if before_why and before_why != o.get("name_before_unread"):
            log(f"record: {display(r)}: whether its conversation is a copy could not be read ({before_why}), so no name it "
                "had before is kept")
        rows.append({
            "name": r["name"], "session_id": r["session_id"], "cwd": r["cwd"], "model": r["model"],
            "effort": r["effort"], "mode": r["mode"], "add_dirs": r["add_dirs"], "flags": r["flags"],
            "dropped": r["dropped"], "host": r["host"],
            "tmux_socket": sock, "tmux_session": name, "herdr_tab": tab, "herdr_workspace": ws,
            "config_dir": login["config_dir"], "token_keys": login["token_keys"], "token_print": login["token_print"],
            "account": login["account"], "carry_env": login["carry_env"],
            "last_seen": int(time.time()), **login_keys,
            # G2.75 (T171): the volume its folder was on when last seen, so a start tells "not mounted" from "gone"
            **({"mount": r["mount"]} if r.get("mount") else {}),
            **({"mount_unread": r["mount_unread"]} if r.get("mount_unread") else {}),     # G5.82 (T284)
            **({"name_before": before} if before else {}),      # G2.116 (T317)
            **({"name_before_unread": before_why} if before_why else {}),
            **({"flags_unread": r["flags_unread"]} if r.get("flags_unread") else {}),     # G1.38 (T237)
            **({"proc_created": r["proc_created"]} if r.get("proc_created") else {}),     # G1.38 (T237), W1
        })
    if accept and not accepted:
        log(f"record --accept: {display(old_by[accept])}: its row already has the login it runs on "
            f"({login_text(old_by[accept])}); nothing to take")
    was = {r["session_id"]: r for r in old["lanes"]}
    for r in rows:              # a flag that cannot be carried is named once, when it is first seen (G2.39)
        o = was.get(r["session_id"], {})
        if o and (o.get("tmux_socket"), o.get("tmux_session")) != (r["tmux_socket"], r["tmux_session"]):
            # G5.28 (T109): a row whose place changed says so once, at the record that changed it. Seen: a record
            # typed where 0.1.10.1 could not read tmux's pane list moved rows to the tool's own socket; the next
            # record that reads the list puts each back, by its session id, with no second row.
            log(f"record: {display(r)}: its place on the record is now tmux {os.path.basename(r['tmux_socket'])}:"
                f"{r['tmux_session']} (the record had {os.path.basename(str(o.get('tmux_socket') or '?'))}:"
                f"{o.get('tmux_session') or '?'})")
        if r["dropped"] and r["dropped"] != o.get("dropped"):
            log(f"record: {display(r)}: start flag(s) not carried: {'; '.join(r['dropped'])}")
        for f, what in FLAG_SAID.items():
            if f in r["flags"] and f not in (o.get("flags") or []):
                log(f"record: {display(r)}: {f} is carried: {what}")
    if not rows and old["lanes"]:
        # A row for a print-mode run (one 0.1.8 wrote down) is not kept as a session even here (G2.47, T43).
        # A row in a folder left alone: its conversation is not read even for that (G1.15: seen with strace on a real machine).
        pr = [r for r in old["lanes"] if not in_skip_folder(r.get("cwd", "")) and print_run(r)]
        kept = len(old["lanes"]) - len(pr)
        log(f"record: 0 live sessions; kept the previous record ({kept} session{'' if kept == 1 else 's'})"
            + (f"; {len(pr)} print-mode run(s) moved to the down list: {', '.join(display(r) for r in pr)}" if pr else ""))
        if pr and not DRY:
            gone = {r["session_id"] for r in pr}
            now = int(time.time())
            write_table(dict(old, lanes=[r for r in old["lanes"] if r["session_id"] not in gone],
                                   down=old["down"] + [dict(r, down_since=now, ended="print-run") for r in pr]))
        if force:
            # G1.21 (T112): the guard stays (G1.4): a record that sees no running session never empties the record. The
            # force word asked for what was not done, so it says so, why, and the step that does it, and ends with 1
            log(f"record --force: no session is running, so none was let go: the record keeps its {kept} "
                f"session{'' if kept == 1 else 's'} (a record that sees no running session keeps the record whole, so "
                "that a revive after a restart still has them). Where none runs, every recorded session is let go with "
                "the command on the next line.")
            log(own_line("let-go"), bare=True)
            return 1
        return 0
    now, keep = int(time.time()), int(CFG["down_keep_days"]) * 86400
    live_ids = {r["session_id"] for r in rows}
    down = [d for d in old["down"] if d["session_id"] not in live_ids and now - d.get("down_since", now) < keep
            and not in_skip_folder(d.get("cwd", ""))]      # a folder left alone now: forgotten, not down (G1.15)
    known_down = {d["session_id"] for d in down}
    # Sessions that vanish together did not each end by a person's hand: that is a crash (a tmux server
    # that died, a terminal program that was closed with everything in it). They stay on the record as
    # sessions to bring back for lost_keep_h hours. `record --force` says: what runs now is the truth.
    # A recorded session whose own tmux session now holds another session was replaced there (a new
    # conversation in the same place, or a session that came back new): it is not down, it is over.
    taken = set() if WIN else {(r["tmux_socket"], r["tmux_session"]) for r in rows}     # G1.38: no places there
    gone = [r for r in old["lanes"] if r["session_id"] not in live_ids and r["session_id"] not in known_down
            and (r["tmux_socket"], r["tmux_session"]) not in taken and not in_skip_folder(r.get("cwd", ""))]
    # A session its owner ended with /exit (after a record last saw it running) is over, at once, and never
    # part of a crash count. "Its pane holds the shell it left" counts only for a session that went alone:
    # a memory kill of many sessions leaves shells behind too, and that is a crash.
    EXIT_SIDS[:], HISTORY_SAY[:] = [r["session_id"] for r in gone], [True]
    exits = {r["session_id"]: exited_at(r) for r in gone}
    # G2.118 (T323): a session that goes on in a copy of its conversation is moved: never down, lost or not started
    moved = copies_of(rows, known, running) if gone else {}
    moved = [dict(r, copied_to=moved[r["session_id"]]) for r in gone if r["session_id"] in moved
             and not exits[r["session_id"]] and not print_run(r)]
    if moved:
        gone = [r for r in gone if r["session_id"] not in {m["session_id"] for m in moved}]
        of = {r["session_id"]: display(r) for r in rows}
        n = len(moved)
        log(f"record: {n} session{'' if n == 1 else 's'} go{'es' if n == 1 else ''} on in a copy of "
            f"{'its' if n == 1 else 'their'} conversation that runs now, so {'it is' if n == 1 else 'they are'} not down "
            "and not vanished: " + ", ".join(sorted(f"{display(m)} (in {of[m['copied_to']]})" for m in moved))
            + f". A revive does not start {'it' if n == 1 else 'them'} beside it; an original comes back by its id: "
            "`tardigrade revive --only <its id>`.")
        down += [dict({k: v for k, v in m.items() if k not in ("lost_since", "not_started_since", "not_started_why",
                                                               "untold_since")}, down_since=now, ended="copied")
                 for m in moved]
    # G1.17, G1.37 (T226): a running Claude whose session file could not be read or gives no id that can be used, and
    # that the record cannot match to a row, may be any recorded session. Those rows stay, marked, unless their owner
    # ended them.
    maybe = [r for r in cannot_tell_rows(UNREAD_NOW, gone) if not exits[r["session_id"]] and not print_run(r)]
    if maybe:
        n = len(unmatched(UNREAD_NOW))
        if not all(r.get("unread_at") for r in maybe):
            log(f"record: {n} running Claude process(es) hold a conversation that could not be read "
                f"({'; '.join(held_by_text(u) for u in unmatched(UNREAD_NOW))}), and the record cannot tell which "
                "session each is; kept as they were, not taken as gone: " + ", ".join(display(r) for r in maybe))
        rows += [dict(r, unread_at=r.get("unread_at") or int(time.time())) for r in maybe]
        gone = [r for r in gone if r not in maybe]
    for u in UNREAD_NOW:
        if u["row"] is None and (u["in_tmux"] or u["new"]) and not u.get("chooser"):
            log(f"record: a running Claude (process {u['pid']}) has a session file that could not be read "
                f"({u['why']}) and no row on the record; nothing is written down for it until the file can be read")
    # G1.20 (T103): a row that a revive was starting and that was not seen loaded is not a session its owner ended.
    # It stays on the list a revive reads until it is seen running, its owner's /exit, another session in its
    # place, or `record --force`. No clock ends it. It is never part of a crash count.
    asked = [r for r in gone if not r.get("not_started_since") and not exits[r["session_id"]] and not print_run(r)]
    failed, unread_progress = ({}, "") if force else start_not_done(asked)
    if unread_progress and failed:
        log("record: the last revive's progress file could not be read, so which sessions it was starting is not "
            "known. These are not running and stay on the list a revive reads: "
            + ", ".join(display(r) for r in asked if r["session_id"] in failed))
    not_started, (held, look) = [], held_back_now()
    for r in list(gone):
        sid = r["session_id"]
        if force or exits[sid] or print_run(r) or not (r.get("not_started_since") or sid in failed):
            continue
        gone.remove(r)
        if sid in failed:
            if sid in held:         # G3.72 (T325)
                log(f"record: {display(r)}: the run at your sign-in holds it back, because it may be in use, and looks at it "
                    f"once more by itself, {look}. It stays on the list a revive reads")
            elif not unread_progress:
                log(f"record: {display(r)}: a revive was to start it and it has not been seen running since. It stays "
                    "on the list a revive reads: `tardigrade revive` tries it again; `tardigrade record --force` "
                    "moves every session that is not running to the down list while another session runs, as one does "
                    "now; where none runs, `tardigrade let-go` moves every recorded session there.")
            r = dict(r, not_started_since=failed[sid][0], not_started_why=failed[sid][1])
        not_started.append(r)
    # G5.72 (T247): a session whose own waiting screen stands never started; its screen tells the person to run a
    # revive. It stays on the list a revive reads, as it is, however long the screen stands; `record --force` and
    # let-go are the person's word and go on as before
    for r in list(gone):
        if not force and not exits[r["session_id"]] and not print_run(r) and r.get("tmux_session") and is_waiting(
                r["tmux_socket"], r["tmux_session"], r["session_id"]):
            gone.remove(r)
            not_started.append(r)
    signed_out = []
    if WIN and not force:       # G1.38 (T237), W1
        gone, signed_out = win_signed_out(gone, exits, now, old.get("boot"))
    fresh = [r for r in gone if not r.get("lost_since") and not exits[r["session_id"]]]
    untold = isinstance(here, str)      # G2.89 (T234): whether this boot's revive ran could not be told
    crash = not force and not untold and len(fresh) >= 3 and len(fresh) * 2 > len(old["lanes"])
    lost, untold_names = [], []
    for r in gone:
        u0 = r.get("untold_since")
        r = {k: v for k, v in r.items() if k not in ("not_started_since", "not_started_why", "untold_since")}
        if print_run(r):            # a print-mode run is never kept as lost, crash or not (G2.47)
            down.append(dict({k: v for k, v in r.items() if k != "lost_since"}, down_since=now, ended="print-run"))
            continue
        if untold and not exits[r["session_id"]]:     # G2.89 (T234): kept, marked, never moved on a guess
            lost.append(dict(r, untold_since=u0 or now))
            untold_names.append(display(r))
            continue
        since = 0 if exits[r["session_id"]] else (r.get("lost_since") or (now if crash else 0))
        if since and not force and now - since < float(CFG["lost_keep_h"]) * 3600:
            lost.append(dict(r, lost_since=since))
        else:
            d = dict({k: v for k, v in r.items() if k != "lost_since"}, down_since=now)
            if exits[r["session_id"]]:
                d.update(ended="exit", ended_at=int(exits[r["session_id"]]))
            elif not crash and not WIN and has_session(r["tmux_socket"], r["tmux_session"]) and tmux(
                    r["tmux_socket"], "display", "-p", "-t", tgt(r["tmux_socket"], r["tmux_session"]) + ":",
                    "#{pane_current_command}")[1].strip() in SHELLS:
                d.update(ended="shell")
            down.append(d)
    if crash:
        log(f"record: {len(fresh)} of {len(old['lanes'])} recorded sessions vanished together (a crash?). They stay "
            f"on the record for {CFG['lost_keep_h']} h: `revive` brings them back. If you ended them yourself and want "
            "none of them back: `record --force` lets them go while another session runs, as one does now; where none "
            "runs, `let-go` does.")
    if untold_names:
        log("record: could not tell whether these ended or wait for this boot's revive; they stay on the list a "
            "revive reads: " + ", ".join(untold_names))
    rows += lost + not_started + signed_out
    if DRY:
        for r in rows:
            log("record (dry): " + json.dumps(r, sort_keys=True))
        return 0
    keep_prev()
    write_table({"version": 1, "recorded_at": now, "boot": boot_id(), "lanes": rows, "down": down})
    log(f"record: {len(rows)} session(s), {len(down)} down -> {TABLE} (tardigrade {VERSION})")
    write_tsv(rows)
    return 0


def win_signed_out(gone, exits, now, old_boot):
    """G1.38 (T237), W1 (ruled 2026-12-17): ON WINDOWS A SIGN-IN, NOT THE BOOT, TELLS WHO ENDED A SESSION. A Shut down
    with Fast Startup (on by default) is a hibernation: GetTickCount64 runs on through it, so the boot's start does not
    move, while every session ended with the sign-in. So a recorded process that is gone and was made before this
    sign-in began left with a sign-out, a shut down or a restart, never by its owner's hand: it stays on the record as
    lost (its lost_since set; the rule below keeps it lost_keep_h hours, crash or not), whether it vanished alone or
    with others. One made inside this sign-in goes on as on Linux. Where this sign-in's start cannot be read, each such
    session is kept and marked (untold), never moved, and the words say so. Its /exit and a print-mode run go on as on
    Linux. -> (the gone list for the rules below, the rows kept here and untold)."""
    at, why = winapi().logon_time()
    untold, moved, new = [], [], []
    for r in gone:
        if exits[r["session_id"]] or print_run(r):
            continue
        made = r.get("proc_created")
        if at is not None and isinstance(made, (int, float)) and not isinstance(made, bool) and made >= at:
            continue
        if at is None:
            new += [] if r.get("untold_since") else [display(r)]
            untold.append(dict(r, untold_since=r.get("untold_since") or now))
        else:
            new += [] if r.get("lost_since") else [display(r)]
            moved.append(r["session_id"])
    gone = [dict(r, lost_since=r.get("lost_since") or now) if r["session_id"] in moved else r
            for r in gone if r not in untold and not any(u["session_id"] == r["session_id"] for u in untold)]
    if new:
        restarted = old_boot not in (None, boot_id())
        when = ("this computer restarted since the last record" if restarted else
                "you signed in again since the last record; a Shut down with Fast Startup reads this way too, as "
                "Windows keeps the computer's start through it")
        closed = ("A session you closed yourself before signing out may be listed; revive --dry-run shows each one "
                  "first: ")
        if at is None:
            log(f"record: could not tell whether this computer was shut down or restarted, or you signed out, since "
                f"these were last seen running (when this sign-in began could not be read: {why}); they stay on the "
                f"list a revive reads. {closed}" + ", ".join(new))
        else:
            log(f"record: these ended before this sign-in began ({when}): they stay on the record for "
                f"{CFG['lost_keep_h']} h, and `revive` brings them back. {closed}" + ", ".join(new))
    return gone, untold


def tsv_labels():
    """session id -> (tab label, workspace label) from the table at tsv_path, which may have been written by
    another tool before this one took over. Read only; a table that is not there gives nothing."""
    out = {}
    try:
        with open(os.path.expanduser(str(CFG.get("tsv_path") or "")), encoding="utf-8", errors="replace") as f:
            for line in f:
                c = line.rstrip("\n").split("\t")
                if line.startswith("#") or len(c) < 8:
                    continue
                if c[1] and (c[6] or c[7]):
                    out[c[1]] = (clean_label(c[6]), clean_label(c[7]))
    except OSError:
        pass
    return out


def write_tsv(rows):
    """Optional: the same record as a tab-separated table, for tools that read one. Eight columns."""
    path = os.path.expanduser(str(CFG.get("tsv_path") or ""))
    if not path:
        return
    only = str(CFG.get("tsv_socket") or "")

    def cell(v):
        return re.sub(r"[\t\r\n]+", " ", str(v or ""))

    lines = ["# written by Windstorm Tardigrade at each record; do not edit. " + "\t".join(COLS)]
    for r in rows:
        if only and os.path.basename(r["tmux_socket"]) != only:
            continue
        lines.append("\t".join(cell(x) for x in (
            r["tmux_session"], r["session_id"], r["cwd"], r.get("model"), r.get("effort"), r.get("mode"),
            r.get("herdr_tab"), r.get("herdr_workspace"))))
    try:
        write_private(path, "\n".join(lines) + "\n")
    except OSError as e:
        log(f"record: could not write the table {path}: {e.strerror}")


# ---------- revive ----------
def flags_of(r):
    """The session's own flags, exactly. A permission mode is never made looser: what was recorded is
    what is passed, word for word."""
    flags = []
    if r["mode"] == "bypass":
        flags.append("--dangerously-skip-permissions")
    elif r["mode"] not in ("", "default"):
        flags += ["--permission-mode", r["mode"]]
    if r.get("model"):
        flags += ["--model", r["model"]]
    if r.get("effort"):
        flags += ["--effort", r["effort"]]
    for d in r.get("add_dirs") or []:
        flags += ["--add-dir", d]
    extra = [str(x) for x in (r.get("flags") or [])]
    for k, x in enumerate(extra):      # the name it has now: a session renamed since it started keeps the new one
        if r.get("name") and x in ("-n", "--name") and k + 1 < len(extra):
            extra[k + 1] = r.get("name_before") or r["name"]        # G2.116 (T317): never the copy's "(Branch)" name
        elif r.get("name") and x.startswith("--name="):
            extra[k] = "--name=" + (r.get("name_before") or r["name"])
    return flags + extra


def has_name_flag(r):
    return any(x in ("-n", "--name") or str(x).startswith("--name=") for x in (r.get("flags") or []))


COPY_NAME = re.compile(r"\s\(Branch(?: [0-9]+)?\)$")    # what Claude Code puts behind the name of a copied conversation


def copied_from(r):
    """G2.116 (T317): the session id this conversation was copied from. Claude Code writes it ("forkedFrom") on the first
    lines of a copy (by the fourth line in 61 of 61 copies on one machine). -> (id or "", why it could not be read or "")"""
    base = os.path.join(r.get("config_dir") or os.path.join(HOME, ".claude"), "projects")
    why = ""
    try:
        for d in os.listdir(base):
            try:
                with open(os.path.join(base, d, r["session_id"] + ".jsonl"), "rb") as f:
                    lines = f.read(1 << 18).split(b"\n")[:-1]        # whole lines only
            except (FileNotFoundError, NotADirectoryError):
                continue
            except OSError as e:
                why = unread_why(e)
                continue
            for line in lines[:50]:
                if b'"forkedFrom"' not in line:
                    continue
                try:
                    x = json.loads(line)
                except (ValueError, RecursionError):
                    why = "a line of it is cut"
                    continue
                x = x.get("forkedFrom") if isinstance(x, dict) else None
                if isinstance(x, dict) and isinstance(x.get("sessionId"), str) and x["sessionId"]:
                    return x["sessionId"], ""
    except FileNotFoundError:
        pass
    except OSError as e:
        why = unread_why(e)
    return "", why


def copies_of(rows, known, running):
    """G2.118 (T323): the sessions that go on in a copy of their conversation: {the original's id: the copy's id}. Only for
    a copy no record had seen before: one that stood on the record beside its original is a branch a person made, and
    its original, gone later, is gone as any other. Nothing past an original that runs."""
    out = {}
    for r in rows:
        at, copy, steps = r, r["session_id"], 0
        while copy not in known and steps < 9:
            steps += 1
            sid = copied_from(at)[0]
            if not sid or sid in running:
                break
            out.setdefault(sid, copy)
            at = {"session_id": sid, "config_dir": (known.get(sid) or {}).get("config_dir") or at.get("config_dir")}
    return out


def copied_line(nm, copy, sid):
    return (f"skip  {nm}: it goes on in a copy of its conversation that runs now ({copy}); not started beside it. To "
            f"bring the original back all the same: revive --only {sid}")


def copies_now(P, held):
    """G2.118 (T323): copies_of for a revive that runs before the next record: {the original's id: the copy's name}"""
    t, new = read_table(), []
    known = {r["session_id"]: r for r in t["down"] + t["lanes"]}
    for pid, (_, uid, comm) in P.items():
        if not is_claude(comm) or uid != my_uid() or left_alone(pid):
            continue
        at = env_facts(pid)["config_dir"]
        sj = session_file(pid, at)[0]
        sid = sj.get("sessionId")
        if isinstance(sid, str) and sid and sid not in known:
            new.append({"session_id": sid, "config_dir": at, "name": sj.get("name") or ""})
    names = {r["session_id"]: display(r) for r in new}
    return {k: names[v] for k, v in copies_of(new, known, held).items()}


def name_before(r, o, table, running):
    """G2.116 (T317): Claude Code can copy a session's conversation and go on in the copy (its question about another
    account does), and the copy is then named "... (Branch)": a name nobody gave. -> (the name the session had before, why
    that could not be told). o: the session's own row on the record. Kept while it still has such a name; nothing where
    the original runs beside it (a branch a person made), or where the original is not on the record."""
    if not COPY_NAME.search(r.get("name") or ""):
        return "", ""
    if o.get("name_before"):
        return o["name_before"], ""
    at, steps = r, 0
    while steps < 9:        # a copy of a copy: back to the first one the record knows by a name of its own
        steps += 1
        sid, why = copied_from(at)
        if not sid or sid in running:
            return "", why
        row = table.get(sid) or {}
        name = row.get("name_before") or row.get("name") or ""
        if name and not COPY_NAME.search(name):
            return name, ""
        at = {"session_id": sid, "config_dir": row.get("config_dir") or at.get("config_dir")}
    return "", ""


def name_lost_line(r):
    """G2.116 (T317): the census's line for a session whose name Claude Code changed when it copied the conversation"""
    return (f"Name changed by a copy: {display(r)}: Claude Code copied this session's conversation and named the copy so. "
            f"Before that its name was {r['name_before']}. To give it back now, type /rename {r['name_before']} in that "
            "session; a revive gives it back by itself.")


TITLES = ("custom-title", "ai-title")       # Claude Code's own title records (2.1.353): one it or the person gave


def title_in(path):
    """G2.101 (T289): does this conversation hold a title? -> True, False, or why that could not be told. Read from its
    end, where Claude Code writes a title again and again (within 33 KB in 105 of 105 conversations of one machine); a
    conversation that holds none is read to its start. A last line or a title line that is cut is the third answer."""
    cut, last = False, True
    with open(path, "rb") as f:
        f.seek(0, 2)
        at, rest, step = f.tell(), b"", 1 << 20
        while at:
            n = min(at, step)
            at -= n
            f.seek(at)
            got = f.read(n)
            if len(got) != n:
                return "it changed while it was read"
            lines = (got + rest).split(b"\n")
            rest = lines.pop(0) if at else b""          # its beginning lies further up
            for line in reversed(lines):
                if not line.strip() or not (last or b'-title"' in line):
                    continue
                last = False
                try:
                    d = json.loads(line)
                except (ValueError, RecursionError):
                    cut = True
                    continue
                if isinstance(d, dict) and d.get("type") in TITLES:
                    return True
            step = min(step * 2, 1 << 24)
    return "a line of it is cut" if cut else False


def title_read(r):
    """G2.101 (T289): -> ("title", ""), ("none", ""), ("no conversation", "") or ("unread", why)"""
    base = os.path.join(r.get("config_dir") or os.path.join(HOME, ".claude"), "projects")
    seen, why = [], ""
    try:
        for d in os.listdir(base):
            try:
                seen.append(title_in(os.path.join(base, d, r["session_id"] + ".jsonl")))
            except (FileNotFoundError, NotADirectoryError):
                pass
            except OSError as e:
                why = unread_why(e)
    except FileNotFoundError:
        pass
    except OSError as e:
        why = unread_why(e)
    why = next((x for x in seen if isinstance(x, str)), why)
    return ("title", "") if True in seen else ("unread", why) if why else ("none" if seen else "no conversation", "")


def name_words(r):
    """G2.101 (T289): the words that give a session its name at the start. A conversation that holds a title keeps it
    by itself. One that holds none takes its first message as its name, and after a restart that message is the wake
    note: so it is started with the name it showed. Where that could not be told, nothing is passed (name_untold)."""
    if not r.get("name") or has_name_flag(r):
        return []
    if r.get("name_before"):        # G2.116 (T317): the title a copy holds is the "(Branch)" one: the name before it goes
        return ["--name", r["name_before"]]
    return ["--name", r["name"]] if r.get("fresh") or title_read(r)[0] == "none" else []


def name_untold(r):
    """the line for a session whose name is not passed because its conversation could not be read, or "" """
    if not r.get("name") or has_name_flag(r) or r.get("fresh") or r.get("name_before"):
        return ""
    st, why = title_read(r)
    return (f"{display(r)}: whether its conversation holds a title could not be read ({why}), so its name is not passed "
            "to it, and its first message may become its name. If that happens, type /rename and the name in that "
            "session." if st == "unread" else "")


def fill_values(r):
    """the facts a start line from the settings can name in {braces}"""
    return {"session_id": r["session_id"], "cwd": r.get("cwd", ""), "name": r.get("name", ""),
            "model": r.get("model", ""), "effort": r.get("effort", ""), "mode": r.get("mode", ""),
            "account": r.get("account", ""), "tmux_session": r.get("tmux_session", "")}


def fill(template, r):
    """Put a session's facts into a start line from the settings. Every value is quoted for the shell."""
    vals = fill_values(r)

    def sub(m):
        k = m.group(1)
        if k == "flags":
            return " ".join(shlex.quote(x) for x in flags_of(r))
        return shlex.quote(str(vals[k])) if k in vals else m.group(0)

    return re.sub(r"\{(\w+)\}", sub, str(template))


def claude_words(r):
    """the one command that starts this session again, in two parts: (the person's own command from the settings,
    the words the tool puts behind it)"""
    if CFG.get("start_command"):
        return fill(CFG["start_command"], r), []
    if r.get("account") and CFG.get("account_command"):
        head = fill(CFG["account_command"], r)       # a session pinned to an account starts through its wrapper
    else:
        head = str(CFG.get("claude_command") or "claude")
    # fresh: it never had a conversation, so there is none to resume: same name, folder and flags
    return head, [shlex.quote(x) for x in flags_of(r) + name_words(r) + ([] if r.get("fresh") else ["--resume", r["session_id"]])]


def claude_line(r):
    """the one command that starts this session again"""
    head, rest = claude_words(r)
    return " ".join([head] + rest)


def env_file_pairs():
    """(pairs to set, names left out) from the env_file setting. A name that looks like a secret's is left out."""
    path = os.path.expanduser(str(CFG.get("env_file") or ""))
    if not path:
        return [], []
    try:
        with open(path, "rb") as f:
            raw = f.read().decode(errors="replace")
    except OSError:
        return [], ["(the file could not be read)"]
    nul = "\0" in raw
    keep, left = [], []
    for item in (raw.split("\0") if nul else cut_lines(raw)):
        if not nul:
            item = item.strip()
            if item.startswith("export "):
                item = item[7:].lstrip()
        k, eq, v = item.partition("=")
        if not eq or item.startswith("#") or not NAME_OK.fullmatch(k):
            continue
        if not nul and len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        if k in NEVER_CARRY:
            continue
        if SECRET_NAME.search(k):
            left.append(k)
        else:
            keep.append((k, v))
    return live_desktop(keep), left


def live_desktop(pairs):
    """An env_file is written while a desktop is open. After a reboot that desktop is gone, and a session
    should not be pointed at a display or a session bus that is no longer there. A local display whose
    socket is missing is left out. A session bus whose socket is missing is replaced by the user's own
    bus when that one exists, and left out otherwise."""
    if WIN:         # G2.90 (T238): neither is a thing of Windows
        return list(pairs)
    d, out = dict(pairs), []
    xroot = os.environ.get("TARDIGRADE_FAKE_X11_DIR", "/tmp/.X11-unix") if TESTING else "/tmp/.X11-unix"
    for k, v in pairs:
        if k == "DISPLAY":
            m = re.fullmatch(r":(\d+)(\.\d+)?", v)
            if m and not os.path.exists(os.path.join(xroot, "X" + m.group(1))):
                continue
        if k == "DBUS_SESSION_BUS_ADDRESS" and v.startswith("unix:path="):
            if not os.path.exists(v[len("unix:path="):].split(",")[0]):
                own = os.path.join(d.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "bus")
                if not os.path.exists(own):
                    continue
                v = "unix:path=" + own
        out.append((k, v))
    return out


SAID = {}


def launch_dir():
    return os.path.join(STATE, "launch")


def mark_path(sid):
    """G5.19 (T88): where a session's start file says how far it came. In the tool's own state folder, beside the
    start file: never in the session's folder, never in the person's home."""
    return os.path.join(launch_dir(), sid + ".mark")


def launch_text(r):
    """what the start file for one session says"""
    sh = CFG["shell"]
    lines = ["# Windstorm Tardigrade start file. Written again at each revive; safe to delete.", f"# Version {VERSION}"]
    # G5.19 (T88): the shell's start files ran before this line, and they are the person's: they can ask, exit or
    # start another program. This mark says they let the start file be read. Each line carries the pid of the shell
    # that wrote it ($$: the pane's own process, which the pane's command execs), and is ADDED, never written over:
    # a shell of an earlier start that outlives its pane (a retry's respawn) can read this same file and write too,
    # before or after the new one; the reader takes only the pane's own lines (start_mark).
    mark = shlex.quote(mark_path(r["session_id"]))
    lines.append(f'{{ echo "reached $$" >> {mark}; }} 2>/dev/null')
    pairs, left = env_file_pairs()
    if left and not SAID.get("env_file"):
        SAID["env_file"] = True      # once per run, names only
        log(f"  env_file: left out {', '.join(sorted(set(left)))} (a name that looks like a secret's is never copied)")
    lines += [f"export {k}={shlex.quote(v)}" for k, v in pairs]
    # A tmux server first started from inside a Claude session carries that session's environment.
    # CLAUDE_CODE_CHILD_SESSION turns transcript saving off, so none of it may reach a revived session.
    lines.append("unset " + CHILD_VARS + " " + UNIT_VARS)
    if r.get("config_dir"):
        lines.append(f"export CLAUDE_CONFIG_DIR={shlex.quote(r['config_dir'])}")
    ok = plain_names(CFG.get("carry_env"))
    for k, v in sorted((r.get("carry_env") or {}).items()):
        if k in ok and SAFE_VALUE.fullmatch(str(v)):
            lines.append(f"export {k}={shlex.quote(str(v))}")
    # The account label is set here, by us (G2.41): a wrapper that fetches a login need not put it back, and
    # without it the next record would not know the session is pinned. A session with no label has it unset.
    acct = (plain_names([CFG.get("account_env")]) or [""])[0]
    if acct and r.get("account") and SAFE_VALUE.fullmatch(str(r["account"])):
        lines.append(f"export {acct}={shlex.quote(str(r['account']))}")
    elif acct:
        lines.append(f"unset {acct}")
    # G2.70 (T154), part E: a stop of the pane's scope (the service manager's, at a last logout with lingering off)
    # sends TERM to its shell too, which an interactive shell ignores, so the stop waited out its time and the manager
    # was listed as failed. With this trap the shell ends once Claude Code has returned, before the kept shell. Claude
    # Code ending by itself keeps the shell as before: the exec of the kept shell drops the trap.
    lines.append("trap 'exit 143' TERM")
    # the session's own folder, whatever the shell's start files or the env_file said
    # G2.75 (T171): never another folder. A folder that went between the revive's look and this start ends the start
    lines.append(f"cd -- {shlex.quote(r['cwd'])} || exit 1")
    # T198 (G5.58): Claude Code starts only from the shell that is its tmux pane's own process NOW. A retry replaces
    # a pane (respawn-pane -k) while its shell is still in the person's start files; a shell that ignores its hangup
    # goes on, reads this same file and would start a second copy of the session beside the new pane's, on a
    # terminal that is gone (a copy that loads the conversation and writes into it). After the respawn that shell is
    # never the pane's process. tmux is asked on Tardigrade's own socket for the pane's process; the pane's command
    # execs this shell, so it is $$ (read on Linux and macOS, bash, zsh and /bin/sh as tmux's shell); a shell one
    # level under it ($PPID) is the pane's too. No answer is "could not tell": no start, said in the window and in
    # the mark. A retry never replaces a pane whose own shell has read this file and whose command has not ended
    # (start_lane_now): the other order.
    # T199: the pane is asked for by its own id, which tmux gives every pane it spawns or respawns in TMUX_PANE
    # (spawn.c, 3.4 and 3.8); only where the start files took that away, by the session's name, and that only where
    # tmux keeps the name as it stands. With neither the target is empty: no answer, and nothing starts.
    tx = " ".join(shlex.quote(str(x)) for x in tmux_own(r["tmux_socket"]))     # the tool's own tmux call (G5.28)
    fb = shlex.quote("=" + r["tmux_session"] + ":") if plain_name(r["tmux_session"]) else "''"
    lines.append(f'_tg_t=${{TMUX_PANE:-}}; [ -n "$_tg_t" ] || _tg_t={fb}')
    lines.append(f"_tg_pane=$({tx} display -p -t \"$_tg_t\" '#{{pane_pid}}' 2>/dev/null)")
    lines.append('case $_tg_pane in "$$"|"$PPID") ;; '
                 f"''|*[!0-9]*) {{ echo \"ended unchecked $$\" >> {mark}; }} 2>/dev/null; "
                 "echo 'Windstorm Tardigrade: Claude Code was not started here: whether this shell is still its tmux "
                 "pane'\\''s own process could not be read (tmux gave no answer from inside the pane).'; "
                 f"exec {sh} -l ;; "
                 f"*) {{ echo \"ended not-pane $$\" >> {mark}; }} 2>/dev/null; exit 0 ;; esac")
    lines += held_lines(r, mark, sh)
    lines.append(f'{claude_line(r)}; {{ echo "ended $? $$" >> {mark}; }} 2>/dev/null; echo; '
                 f'echo "[session ended; shell kept]"; exec {sh} -l')
    return "\n".join(lines) + "\n"


def start_version(path):
    """G5.46 (T170): the version named in a start file, where that is newer than this copy, else "" """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            m = re.match(re.escape(MARKS["start"]) + r"[^\n]*\n# Version ([0-9.]+)\n", f.read(4096))
    except OSError:
        return ""
    return m.group(1) if m and is_newer(m.group(1)) else ""


def start_path(sid):
    """the start file this copy writes for a session: its own name beside the one a newer copy wrote"""
    p = os.path.join(launch_dir(), sid + ".sh")
    return os.path.join(launch_dir(), f"{sid}.v{VERSION}.sh") if start_version(p) else p


# T261 (G2.95): the start file's last look before Claude Code starts. A start can land long after it was asked for:
# a tmux server that gave no answer takes the call in when it answers again, after the run has given up and a person
# has started the session somewhere else (two copies of one session id were seen running at once that way). So the
# shell in the pane asks, right then, whether a Claude Code of this user holds the session's id. Exit 0 is the one
# answer that starts it. Held: nothing starts. Any other end (the look said it cannot tell, or it is missing, crashed,
# or is a copy that does not know the word) starts nothing either. Its step never calls tmux.
HELD_RC, UNTOLD_RC = 3, 4
HELD_SAYS = "Windstorm Tardigrade: Claude Code was not started here: "
# when the process read began on which revive decided to start each session (its id -> moment()). A
# running Claude Code that could not be read and that the record cannot place was judged by revive at that read; the
# look counts such a one only where it began after it (T261, reviewed 2026-12-13: one such Claude anywhere must not
# keep every session down, as 0.1.11 brings them back)
DECIDED_AT = {}
BEGIN_SLACK_S = 2.0         # a Claude that began up to this long before the read counts too: the Mac reads to the second


def held_lines(r, mark, sh):
    py, script = sys.executable or "python3", os.path.abspath(__file__)
    look = f"{shlex.quote(py)} -I {shlex.quote(script)} held {shlex.quote(str(r['session_id']))}"
    if isinstance(DECIDED_AT.get(r["session_id"]), float):
        look += f" --since {DECIDED_AT[r['session_id']]:.3f}"
    if os.environ.get("TMUX_TMPDIR") and not CFG.get("tmux_tmpdir"):
        # revive's own tmux folder came from the environment, which a tmux server does not hand its panes (G7.11):
        # the look gets it, for itself alone, so that it asks the servers revive asked. Claude Code does not
        look = f"TMUX_TMPDIR={shlex.quote(os.environ['TMUX_TMPDIR'])} {look}"
    return [f"_tg_h=$({look} 2>/dev/null); _tg_rc=$?",
            f'case $_tg_rc in 0) ;; {HELD_RC}) {{ echo "ended held $$" >> {mark}; }} 2>/dev/null; '
            f"echo '{HELD_SAYS}this session already runs ('\"$_tg_h\"'). Nothing was started beside it. This window "
            f"can be closed.'; exec {sh} -l ;; "
            f'*) {{ echo "ended untold $$" >> {mark}; }} 2>/dev/null; '
            f"echo '{HELD_SAYS}whether this session already runs somewhere else could not be read ('\"${{_tg_h:-the "
            f"look ended with code $_tg_rc}}\"'). Nothing was started, so no second copy runs. Next step: run "
            f"`tardigrade census` in a minute; it says whether the session runs.'; exec {sh} -l ;; esac"]


def held_cmd():
    """T261 (G2.95): `held SESSION`, run by a session's start file in its pane right before Claude Code starts. Does a
    Claude Code of this user hold that session id now? Read on a fresh process list with the reads revive uses
    (running_sids, unread_claudes). Exit 0: not held. HELD_RC: held, and where it runs is printed. UNTOLD_RC: cannot
    tell (the process list could not be read, or a running Claude Code of this user could not be read, the record
    cannot say which session it is, and it began after the moment --since gives, or that moment or its begin could not
    be read, or the session was last seen outside tmux), and why is printed. A "cannot tell" is read again a few times
    first."""
    i = ARGS.index("--since") if "--since" in ARGS else -2
    sid = next((w for k, w in enumerate(ARGS) if k not in (i, i + 1)), "")
    try:
        since = float(ARGS[i + 1]) if 0 <= i < len(ARGS) - 1 else None
    except ValueError:
        since = None
    if since is not None and not (abs(since) < float("inf") and since <= moment() + BEGIN_SLACK_S):
        since = None                # nan, inf, or a moment still to come: it cannot be read; every such Claude counts
    t = read_json(TABLE, {})
    row = next((x for x in (t.get("lanes") or []) if isinstance(x, dict) and x.get("session_id") == sid), None) \
        if isinstance(t, dict) else None
    outside = row is None or row.get("host") != "tmux"

    def counts(u):
        # judged by revive at its read: a Claude that was running then, in a world revive itself starts in (G1.17)
        if since is None or (outside and not u["in_tmux"]):
            return True
        b = began_at(u["pid"])
        return b is None or b > since - BEGIN_SLACK_S

    why = ""
    for k in range(HELD_READS):
        if k:
            time.sleep(HELD_GAP_S)
        P = procs()
        if not P.ok:
            why = P.why
            continue
        if sid in running_sids(P):
            print(holder_text(sid, P))
            return HELD_RC
        loose = [u for u in unread_claudes(P) if u["row"] is None and not u["new"] and counts(u)]
        if not loose:
            return 0
        why = (f"a running Claude Code of yours (process {loose[0]['pid']}) could not be read: {loose[0]['why']}")
    print(why)
    return UNTOLD_RC


HELD_READS, HELD_GAP_S = 4, (0.2 if TESTING else 1.0)


def write_launch_file(r):
    """The start file for one session, readable by this user and the administrators only. The pane's command line is just "read
    this file", so no setting, no flag and no note sits on a command line, where a broad kill command that
    matches by text could match it."""
    make_private(launch_dir())
    path = start_path(r["session_id"])
    if is_ours(mark_path(r["session_id"]), "mark"):
        try:
            os.remove(mark_path(r["session_id"]))       # a new start: what the last one said is not this one's
        except OSError:
            pass
    write_whole(path, launch_text(r), 0o600)       # G1.24: a new file, flushed, renamed over, its folder flushed
    return path


NOT_SHOWN = ("(set) stands for a value that is not shown here. It is in your config.json and in the session's "
             "start file; put it back in before you run such a line by hand.")
NOT_SHOWN_BUT_FILE = ("(set) stands for a value that the start line above does not show. The start file printed under "
                      "each line shows it: what is on this screen now holds the value.")
# a word NAME=value: at the line's start, after a blank or one of ; & | ( and at the start of a quoted command
_VALUE_WORD = re.compile(r"""(?<![^\s;&|('"])([A-Za-z_][A-Za-z0-9_]*)=(?:'[^']*'|"(?:[^"\\]|\\.)*"|\\.|[^\s'"\\;&|()<>])*""",
                         re.S)


def shown_line(r):
    """G2.56 (T106): a session's start line as it is printed. In the person's own command (claude_command,
    account_command, start_command) every word of the form VAR=value shows as VAR=(set), wherever it stands: before
    the program, after `env` and its options, after `export`, at the start of a quoted command. A value there can be
    a key or a token, and a printed line lands in whatever reads it. The words the tool puts behind the command are
    unchanged. -> (the line to show, how many values it hides)"""
    head, rest = claude_words(r)
    head, n = _VALUE_WORD.subn(lambda m: m.group(1) + "=(set)", head)
    return " ".join([head] + rest), n


def launch_cmd(r):
    """the pane's command. T199: first of all the pane's own process adds "spawned PID" to the mark, before the
    person's start files run; then it becomes the shell that reads them and the start file (exec: the same pid, the
    pane's). Without that line, a pane that ended says nothing of a shell (not_back_text)."""
    sh = CFG["shell"]
    path = write_launch_file(r)
    inner = (f'{{ echo "spawned $$" >> {shlex.quote(mark_path(r["session_id"]))}; }} 2>/dev/null; '
             f"exec {sh} -{'l' if sh == 'zsh' else ''}ic {shlex.quote('. ' + shlex.quote(path))}")
    return f"exec {sh} -c {shlex.quote(inner)}"


def pace():
    """Optional (load_max): on a loaded machine, wait a little before the next start."""
    mx = float(CFG.get("load_max") or 0)
    if mx <= 0 or load_now() <= mx:
        return
    end = time.time() + float(CFG["load_wait_s"])
    log(f"  load is {load_now():.0f}, above load_max {mx:.0f}: waiting up to {int(float(CFG['load_wait_s']))} s "
        "before the next start")
    while load_now() > mx and time.time() < end:
        time.sleep(1 if TESTING else 5)


def server_up(sock):
    return os.path.exists(sock) and tmux(sock, "list-sessions", timeout=6)[0] == 0


def server_env():
    """the environment a tmux server is started with: clean, plus the env_file (a desktop's display and bus)"""
    e = clean_env()
    if not PATH_SET[0]:
        # The default comes first, so claude is found where its installer put it (G2.49). After it, every folder
        # of this process's own PATH that the default lacks: a pane never has less than it would have had. Only
        # whole paths: an empty or relative entry would mean the pane's own folder, the session's project.
        have = e["PATH"].split(":")
        e["PATH"] = ":".join(have + [d for d in dict.fromkeys(os.environ.get("PATH", "").split(":"))
                                     if d.startswith("/") and d not in have])
    e.update({k: v for k, v in env_file_pairs()[0]})
    return e


def ensure_server(sock):
    """With server_command set: when no tmux server is up on this socket, run that command first, once.
    A machine can need its server started its own way (its own config file, its own cgroup, a keeper
    session). Without the setting, or if the command leaves no server, tmux starts one at the first session."""
    name = os.path.basename(sock)
    cmd, only = str(CFG.get("server_command") or ""), str(CFG.get("server_socket") or "")
    if not cmd or (only and only != name) or name in SAID.setdefault("server", set()) or server_up(sock):
        return
    SAID["server"].add(name)
    line = cmd.replace("{socket_name}", shlex.quote(name)).replace("{socket}", shlex.quote(sock))
    rc = run(["/bin/sh", "-c", line], timeout=90, env=server_env())[0]
    end = time.time() + 20
    while not server_up(sock) and time.time() < end:
        time.sleep(1)
    log(f"  tmux server '{name}': your server_command ran (exit {rc}); the server is "
        + ("up" if server_up(sock) else "NOT up, so tmux starts one itself at the first session"))


def clean_env():
    user = os.environ.get("USER") or os.path.basename(HOME)
    e = {"HOME": HOME, "USER": user, "LOGNAME": user, "SHELL": shutil.which(CFG["shell"]) or f"/bin/{CFG['shell']}",
         "LANG": os.environ.get("LANG") or "en_US.UTF-8", "TERM": "xterm-256color", "PATH": CFG["path"]}
    for k in ("TMPDIR", "XDG_RUNTIME_DIR") + (("TARDIGRADE_TESTING",) if TESTING else ()):
        if os.environ.get(k):
            e[k] = os.environ[k]
    return e


def login_print(r):
    """the recorded login fingerprint: "" for none, "unknown" for a record made before fingerprints"""
    return r.get("token_print") or ("unknown" if r.get("token_keys") else "")


def login_key(r):
    """which login a session uses, as far as a record knows: its account label, its login fingerprint and its
    Claude Code folder. Sessions with the same key share one usage limit (G2.45)."""
    return (str(r.get("account") or ""), login_print(r), str(r.get("config_dir") or ""))


def login_words(r):
    if r.get("account"):
        return f"the account {r['account']}"
    return "the login these sessions share" if login_print(r) else "this machine's own login"


def same_login(r, pid):
    """True, False, or None when the session's environment could not be read: that is "cannot tell" (G2.51)"""
    want = login_print(r)
    if want == "unknown":
        return True
    ef = env_facts(pid)
    return (ef["token_print"] == want) if ef["read"] else None


LOGIN_FACTS = {"account": "", "token_keys": [], "token_print": "", "config_dir": "", "carry_env": {}}


def login_text(f):
    """a login as a row or a read knows it, in words: never a token, never its fingerprint"""
    t = (f"account {f['account']}" if f.get("account")
         else "a login token in its environment" if login_print(f) else "this machine's own login")
    return t + (f", Claude Code folder {f['config_dir']}" if f.get("config_dir") else "")


def start_fault(r):
    """why a session that a revive started from this row can come up on another login (G2.51)"""
    return ("the account command gave another login, or none" if r.get("account") else
            "its row has a login token and no account label, and a revive cannot give such a login back"
            if login_print(r) else "its start gave it a login token, or another Claude Code folder, that its row "
            "does not have")


def login_now_text(was, got):
    """the login a session runs on now, in words that differ from its row's whenever the login does: the same
    account label with another token is not the same login"""
    a, b = login_text(was), login_text(got)
    pw, pg = login_print(was), login_print(got)
    if a != b or pw == pg:
        return b
    if not got.get("account"):          # both are "a login token in its environment"
        return "another " + b[2:]
    return b + (" with another login token" if pw and pg else
                " with no login token in its environment" if pw else " with a login token in its environment")


def started_by(pid, sid, P, argv=None):
    """G2.51 (T57): who started this running Claude. "tardigrade": a process above it is the shell a revive starts
    for this very session (`<shell> -ic '. <its start file>'`). When Claude ends, the start file replaces that shell
    with a plain login shell, so a session its owner starts again in the same place has no such process above it:
    "owner". "unknown": a command line above it could not be read. Read from the process list a pass already took;
    there is no marker of ours in any environment."""
    argv = argv or argv_of
    # its start file, or the one an older copy wrote beside a newer one's (start_path)
    want = re.compile(re.escape(os.path.join(launch_dir(), sid)) + r"([.]v[0-9.]+)?[.]sh")

    def starts(text):
        try:
            w = shlex.split(text)
        except ValueError:
            return False
        return len(w) == 2 and w[0] == "." and want.fullmatch(w[1]) is not None
    q, unknown = pid, False
    for _ in range(16):
        q = P.get(q, (0,))[0]
        if q <= 1 or q not in P:
            break
        a = argv(q)
        if not a:
            unknown = True
        elif len(a) == 3 and a[1] in ("-ic", "-lic") and starts(a[2]):
            return "tardigrade"
    return "unknown" if unknown else "owner"


def login_carried(r, o, P, take=False):
    """G2.51 (T57): (the login facts this session's row gets, the row's other login keys, the lines to log).
    r is the running session as this pass read it, o its row on the record ({} for a new one). The login facts are
    those of a session's start, not of each pass:
      * environment not read: the row keeps what it had, nothing is emptied;
      * read, the same login: as read;
      * read, another login, and its owner started it again: the row follows, and the pass says so;
      * read, another login, and a revive started it (or who did cannot be told): the row keeps what it had and is
        marked; only a person's word (record --accept, record --force) makes it follow;
      * a row an older version wrote (no env_read): as read, and the pass says so when it differs."""
    now = int(time.time())
    got = {k: r[k] for k in LOGIN_FACTS}
    if not o:
        return got, {"env_read": True}, []
    was = {k: o.get(k) or type(v)() for k, v in LOGIN_FACTS.items()}
    keep = {k: o[k] for k in ("env_read", "login_seen", "login_changed") if o.get(k)}
    if not r["env_read"]:
        said = [] if o.get("env_unread_since") else [
            f"its environment could not be read; its login is kept as recorded ({login_text(was)}), nothing is emptied"]
        return was, dict(keep, env_unread_since=o.get("env_unread_since") or now), said
    if login_key(was) == login_key(got):
        said = [f"it runs on its recorded login again ({login_text(was)})"] if keep.pop("login_seen", None) else []
        return got, dict(keep, env_read=True), said
    a, b = login_text(was), login_now_text(was, got)
    change = f"was {a}, now {b}"
    sid = r["session_id"]
    if not o.get("env_read"):
        keep.pop("login_seen", None)
        return got, dict(keep, env_read=True), [
            f"its login is taken as read now ({change}); its row was written by an older version, which did not "
            "write down whether a read had worked"]
    if take:
        keep.pop("login_seen", None)
        keep.pop("login_changed", None)
        return got, keep, [f"its row takes the login it runs on now, on a person's word ({change})"]
    who = started_by(r["pid"], sid, P)
    if who == "owner":
        keep.pop("login_seen", None)
        since = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["started_at"])) if r.get("started_at") else ""
        keep["login_changed"] = {"was": a, "now": b, "at": now, "since": since, "boot": boot_id()}
        return got, keep, [f"its owner started it again on another login{' at ' + since if since else ''}: {change}. "
                           "The record follows it, and a revive starts it that way"]
    seen = {k: got[k] for k in ("account", "token_print", "config_dir")}
    prev = o.get("login_seen") or {}
    first = {k: prev.get(k) for k in seen} != seen or prev.get("who") != who
    keep["login_seen"] = dict(seen, who=who, now=b, at=now if first else prev.get("at", now))
    if not first:
        return was, keep, []
    how = (f"a revive started it from its row and it runs on another login: {start_fault(was)}"
           if who == "tardigrade" else
           "it runs on another login than its row has, and who started it cannot be told (a command line above it "
           "could not be read)")
    return was, keep, [f"{how} ({change}). Its row keeps the recorded one. Next step: look at the login it shows; "
                       f"if that is the right one, `record --accept {sid}` makes its row follow it"]


OURS_MARK = "@tardigrade_session"      # G5.19: a tmux option on a session the tool made: the id it was made for


# ---------- a # in what tmux is handed (T119) ----------
# tmux reads some of its arguments as a format: there a # before certain letters is replaced, two become one, and
# one kind of # form is RUN as a command. Which arguments, by trial on 2.6, 3.0a, 3.2a, 3.4, 3.7c and 3.8: the
# folder after -c on every one of them; a session's name after -s and a pane's title after -T from 3.0a on, not on
# 2.6. Never: an exact target (=NAME), the command, the text the tool types, the socket's path. No versions known.
# The folder goes over with each # doubled, always: tmux gives it back as one, and a tmux that did not would open
# the pane elsewhere, where the start file's own cd still puts the session in its folder. For a name and a title
# the tool asks tmux itself, once in a run, and only when a value with a # is to be handed over: on a tmux server of
# its own (T200, ask_tmux), so that nothing of the person's tmux runs for the asking.
ASKS_AS = "tardigrade-asks-##"     # the made-up value: a tmux that reads the place as a format holds one # of the two
ASKED = {}                         # tmux socket -> {"name": bool, "title": bool or None}
ASK_WHY = {}                       # tmux socket -> why the last asking gave no answer
ASK_WHYS = {                       # every cause there is for no answer, in this one place (a test reads each)
    "none_made": {                 # one cause, said by what tmux did: its own words only when it said any
        "said": "tmux made no session to ask with, in its own words: {said}",
        "nothing": "tmux made no session to ask with and said nothing",
        "no_answer": "tmux made no session to ask with: it gave no answer in {s} seconds",
        "not_run": "tmux made no session to ask with: it could not be run ({err})",
        "no_folder": "no folder of Tardigrade's own could be made to ask tmux in ({err})",
    },
    "other_name": "tmux held the made-up name as neither of the two forms it can have",
    # T200: the asking is done on a server of Tardigrade's own, so its answer is the tmux program's. A server of
    # the person's that already runs is asked only for its version, and its answer is taken only if they match.
    "other_version": "the tmux server already running there is tmux {theirs} and the tmux program is tmux {mine}, "
                     "and what that server does is not read from another version",
    "version_unread": "the version of the tmux server already running there could not be read",
}

# tmux socket and session ids whose LAST try was not made because tmux could not be asked; and what their
# give-up line says after "its tmux session is gone": the next step is by hand, and the README has it
NOT_ASKED_NOW = set()
NOT_ASKED_NEXT = ('. It was not started for the # in the name of its tmux session (its NOT STARTED line above). '
                  'The next revive asks tmux again: the one after the next restart, or one you run now. '
                  'To bring it back by hand: the README, under "A # in a name or a folder (T119, cured in 0.1.10.3)"')
# how the reason of such a session begins wherever it is kept (the run's report and progress file, the record)
NOT_ASKED_HEAD = "the name of its tmux session holds a # and tmux could not be asked how it takes one ("
# T199 (G5.59): a name with a backslash or a $ (or a control character). tmux keeps a name given to -s in an escaped
# form and prints it escaped (tmux 3.4: session.c session_check_name and utf8.c utf8_strvis, with a $ before a letter,
# _ or { given a backslash on the way in AND on the way out, server-client.c server_client_print; tmux 3.8: tmux.c
# clean_name, the same without the $ rule, which there needs VIS_DQ). Which of these tmux does is asked of it, once,
# on a server of the tool's own (T200, ask_tmux), never guessed from a version.
ESC_ASKS_AS = "tardigrade-asks-$q\\"   # as handed: tardigrade-asks-$q and one backslash
ESC_PRINTS = {"tardigrade-asks-\\\\$q\\\\": "dq", "tardigrade-asks-$q\\\\": "vis", "tardigrade-asks-$q\\": "plain"}
ESCAPES = {}                       # tmux socket -> "dq" | "vis" | "plain"
ESC_WHY = {}                       # tmux socket -> why the last asking gave no answer
ESC_NOT_ASKED_HEAD = "the name of its tmux session holds a backslash or a $ and tmux could not be asked how it keeps one ("
TMUX_V = []                        # T200: the tmux program's own version, read once
IDS = {}                           # (tmux socket, the name as tmux prints it) -> the id tmux gave the session this run made


def hashes_doubled(v):
    return v.replace("#", "##")


def tmux_said(words):
    """tmux's own words for a line of the log: the first line, printable ASCII, no backtick, no dollar sign.
    Empty when tmux said nothing."""
    first = words.strip().split("\n")[0]
    return re.sub(r"[^\x20-\x7e]|[`$]", "?", first)[:160]


def tmux_first(sock):
    """the start of a tmux call that may be the one that starts the server"""
    os.makedirs(os.path.dirname(sock), mode=0o700, exist_ok=True)
    ensure_server(sock)
    argv = tmux_own(sock)
    conf = os.path.expanduser(str(CFG.get("tmux_conf") or ""))
    if conf and os.path.isfile(conf):
        argv += ["-f", conf]         # read only when this call is the one that starts the server
    return argv


def tmux_version(sock):
    """the tmux program's own version, as its -V prints it without the word tmux ("3.4"); "" when it gave none.
    -V is read before any server is reached: it asks no server, the socket is only the usual start of a call"""
    if not TMUX_V:
        rc, out = tmux(sock, "-V", timeout=6)
        TMUX_V.append(out.strip()[5:].strip() if rc == 0 and out.startswith("tmux ") else "")
    return TMUX_V[0]


def ask_tmux(sock):
    """T200 (G5.60): the one asking. How does tmux take a # in a session's name and a pane's title (T119), and how
    does it keep a backslash and a $ in a name (T199)? Asked on a tmux server of Tardigrade's own, never the
    person's: its own socket in a folder of its own (mode 700, made new), the tmux program the session will be
    started with, no settings file (-f /dev/null), TMUX not set. Two sessions under made-up names, each a sleep that
    ends by itself; what tmux holds is read back; then that server is ended by its own socket and its folder removed
    by its path. Nothing of the person's runs: no tmux.conf of theirs is read, no hook of theirs fires, no server of
    theirs is started. The answer is the program's; where the person's server already runs, it is that server's only
    if it is the same version, which is read from it (no session made there); else it is not taken (a cause in
    ASK_WHYS). Fills ASKED and ESCAPES, or ASK_WHY and ESC_WHY; the next try asks again."""
    if server_up(sock):
        rc, out = tmux(sock, "list-sessions", "-F", "#{version}", timeout=6)
        theirs, mine = (out.split("\n")[0].strip() if rc == 0 else ""), tmux_version(sock)
        if not theirs or not mine:
            ESC_WHY[sock] = ASK_WHY[sock] = ASK_WHYS["version_unread"]
            return
        if theirs != mine:
            ESC_WHY[sock] = ASK_WHY[sock] = ASK_WHYS["other_version"].format(theirs=theirs, mine=mine)
            return
    try:
        own_dir = tempfile.mkdtemp(prefix="tardigrade-ask.")
    except OSError as e:
        ESC_WHY[sock] = ASK_WHY[sock] = ASK_WHYS["none_made"]["no_folder"].format(err=type(e).__name__)
        return
    own = os.path.join(own_dir, "s")
    env = server_env()
    env.pop("TMUX", None)
    wait_s = 3 if TESTING else 30

    def make(as_name):
        """one session of its own on its own server -> (id, the name tmux holds) or (None, (way, said, err)): the
        way of none_made in ASK_WHYS, tmux's own words if it said any, and the error if it could not be run"""
        how = ""
        try:        # not run(): what tmux says when it makes none is on its error stream
            made = subprocess.run(tmux_own(own) + ["-f", "/dev/null", "new-session", "-d", "-P", "-F",
                                                   "#{session_id}\t#{session_name}", "-s", as_name, "-x", "200",
                                                   "-y", "50", "-c", "/", "sleep 30"],
                                  capture_output=True, timeout=wait_s, env=env)
            rc, out, err = made.returncode, as_text(made.stdout), as_text(made.stderr)
        except subprocess.TimeoutExpired:
            rc, out, err, how = 99, "", "", "no_answer"
        except OSError as e:
            rc, out, err, how = 99, "", type(e).__name__, "not_run"
        sid, _, got = out.rstrip("\n").partition("\t")
        if rc != 0 or not re.fullmatch(r"\$[0-9]+", sid):
            said = "" if how else tmux_said(err or out)
            return None, (how or ("said" if said else "nothing"), said, err)
        return sid, got

    try:
        one = ASKS_AS.replace("##", "#")
        sid, got = make(ASKS_AS)
        if sid is None:
            ESC_WHY[sock] = ASK_WHY[sock] = ASK_WHYS["none_made"][got[0]].format(said=got[1], s=wait_s, err=got[2])
            return
        if got in (ASKS_AS, one):
            tmux(own, "select-pane", "-t", f"{sid}:", "-T", ASKS_AS, env=env)
            title = tmux(own, "display", "-p", "-t", f"{sid}:", "#{pane_title}", env=env)[1].rstrip("\n")
            ASKED[sock] = {"name": got == one, "title": {one: True, ASKS_AS: False}.get(title)}
        else:
            ASK_WHY[sock] = ASK_WHYS["other_name"]
        sid, got = make(ESC_ASKS_AS)
        if sid is None:
            ESC_WHY[sock] = ASK_WHYS["none_made"][got[0]].format(said=got[1], s=wait_s, err=got[2])
        elif got in ESC_PRINTS:
            ESCAPES[sock] = ESC_PRINTS[got]
        else:
            ESC_WHY[sock] = ASK_WHYS["other_name"]
    finally:
        end_own_server(own, own_dir, env)
    name = os.path.basename(sock)
    if sock in ASKED:
        says = {True: "is read as a format, so it goes over with each # doubled", False: "is left as it stands",
                None: "gave no answer, so a title goes over without its #"}
        log(f"  tmux ({name}): asked once how it takes a #, on a tmux server of Tardigrade's own that it started and "
            f"ended: a session's name {says[ASKED[sock]['name']]}; a pane's title {says[ASKED[sock]['title']]}")
    if sock in ESCAPES:
        says = {"dq": "a backslash is doubled and a $ before a letter is given one, and it prints that $ escaped "
                      "once more", "vis": "a backslash is doubled", "plain": "it is kept as it stands"}
        log(f"  tmux ({name}): asked once how it keeps a backslash and a $ in a session's name, on a tmux server of "
            f"Tardigrade's own that it started and ended: {says[ESCAPES[sock]]}")


def end_own_server(own, own_dir, env):
    """T200: the tmux server the asking started on its own socket is ended by that socket, the only place this
    tool ends a tmux server, and its folder is removed by its path once the server is gone (3 s at most). A
    server that will not end holds only sleeps that end by themselves: the folder is left and the log names it."""
    pid = tmux(own, "display", "-p", "#{pid}", timeout=6, env=env)[1].strip()
    if os.path.exists(own):
        tmux(own, "kill-server", timeout=6, env=env)
    end = time.time() + 3
    while pid.isdigit() and alive(int(pid)) and time.time() < end:
        time.sleep(0.02)
    if pid.isdigit() and alive(int(pid)):
        log(f"  tmux: the server Tardigrade started to ask tmux one thing ({own_dir}) did not end; it holds only "
            "sleeps, which end within a minute, and its folder is left")
        return
    for p in (own, own_dir):
        try:
            (os.rmdir if p == own_dir else os.unlink)(p)
        except FileNotFoundError:
            pass
        except OSError as e:
            log(f"  tmux: the folder Tardigrade made to ask tmux one thing ({own_dir}) could not be removed: "
                f"{type(e).__name__}")
            return


def tmux_asked(sock):
    """How does tmux take a # in a session's name and in a pane's title? -> {"name": bool, "title": bool or None},
    or None: it could not be asked (ASK_WHY says why); the next try asks again (ask_tmux, T200)"""
    if sock not in ASKED:
        ask_tmux(sock)
    return ASKED.get(sock)


def name_for_tmux(sock, name):
    """what to hand tmux after -s so that it holds exactly this name (the name as tmux printed it, as the record
    keeps it). None: the name holds a # or (T199) a backslash or a $, and this server could not be asked how it
    takes one. The name as it stands goes only to a server that showed, in this run, that it leaves it alone."""
    name = typed_name(sock, name)
    if name is None:
        return None
    if "#" not in name:
        return name
    a = tmux_asked(sock)
    return None if a is None else hashes_doubled(name) if a["name"] else name


def plain_name(name):
    """T199: a name tmux keeps and prints exactly as handed (tmux's source: only a backslash, a $ and a character
    that is not printable are ever escaped): no answer of tmux is needed for it, and `=name` finds it"""
    return re.fullmatch(r"[^\\$\x00-\x1f\x7f]*", name) is not None


def tmux_escapes(sock):
    """T199: how does tmux keep a backslash and a $ before a letter in a session's name? "dq": a backslash doubled
    and a $ before a letter given a backslash, both on the way in, and the $ once more on the way out (tmux 3.4);
    "vis": a backslash doubled on the way in only (tmux 3.8); "plain": as handed. None: no answer (ESC_WHY says
    why); the next try asks again (ask_tmux, T200)"""
    if sock not in ESCAPES:
        ask_tmux(sock)
    return ESCAPES.get(sock)


def typed_name(sock, printed):
    """T199: what to hand tmux after -s (before a # is seen to) so that it keeps the name it prints as `printed`.
    tmux's own answer decides (tmux_escapes); the escapes undone are only those tmux writes for such a name (vis(3)
    C style: a backslash, a tab, a line feed, and the $ of tmux 3.4). None: tmux could not be asked, or the name
    holds an escape no answer accounts for: it is never handed over guessed."""
    if plain_name(printed):
        return printed
    mode = tmux_escapes(sock)
    if mode is None:
        return None
    if mode == "plain":
        return printed
    s = re.sub(r"\\(\$[A-Za-z_{])", r"\1", printed) if mode == "dq" else printed   # the escape added in print
    out, i = [], 0
    while i < len(s):
        if s[i] != "\\":
            out.append(s[i])
            i += 1
            continue
        nx = s[i + 1:i + 2]
        if nx == "$" and mode != "dq":
            return None
        k = {"\\": "\\", "$": "$", "t": "\t", "n": "\n"}.get(nx)
        if k is None:
            return None
        out.append(k)
        i += 2
    return "".join(out)


def tgt(sock, name):
    """T199: exactly the tmux session the record names (by the name as tmux prints it). A plain name: `=name`.
    Any other: the id tmux gave the session when this run made it, while that session is there, else the id tmux
    lists now beside that printed name. With neither, `=name`, which finds no session."""
    if plain_name(name):
        return f"={name}"
    i = IDS.get((sock, name))
    if i and tmux(sock, "has-session", "-t", i, timeout=6)[0] == 0:
        return i
    rc, out = tmux(sock, "list-sessions", "-F", "#{session_id}\t#{session_name}", timeout=6)
    for line in out.split("\n") if rc == 0 else []:
        k, _, n = line.partition("\t")
        if n == name and re.fullmatch(r"\$[0-9]+", k):
            return k
    return f"={name}"


def q_tgt(sock, name):
    """the target of a line for the person, quoted: `=name` for a plain name (q_target), else the session's id"""
    return q_target(name) if plain_name(name) else shlex.quote(tgt(sock, name))


def title_for_tmux(sock, text):
    """the same for a pane's title, which never stops a start: without an answer it goes over without its #"""
    if "#" not in text:
        return text
    a = tmux_asked(sock)
    if a is None or a["title"] is None:
        return text.replace("#", "")
    return hashes_doubled(text) if a["title"] else text


def not_asked_why(r):
    """the reason a session was not started for the # in its tmux name (or, T199, its backslash or $), with the
    cause of the last asking: the words of its NOT STARTED line, kept as its why so that it is never shown without
    one"""
    sock = r["tmux_socket"]
    if not plain_name(r["tmux_session"]) and sock not in ESCAPES:
        return (f"{ESC_NOT_ASKED_HEAD}{ESC_WHY.get(sock, ASK_WHYS['other_name'])}), so it is not started under a "
                "guessed name. Nothing of it is lost")
    return (f"{NOT_ASKED_HEAD}{ASK_WHY[sock]}), so it is not started under a guessed name. "
            "Nothing of it is lost")


def not_asked(r):
    """a session whose tmux name holds a # is not started under a guessed name: said once in a run, with the
    cause. The line names no step by hand: the session is down then, and this run asks again by itself."""
    NOT_ASKED_NOW.add(r["session_id"])
    if r["session_id"] in SAID.setdefault("not_asked", set()):
        return
    SAID["not_asked"].add(r["session_id"])
    why = not_asked_why(r)
    log(f"  {display(r)}: NOT STARTED. {why[0].upper()}{why[1:]}. This run asks again at each try")


def new_session(sock, name, cwd, cmd, then=(), sid=""):
    """a new tmux session running cmd. `then`: one more tmux command (a list) for the SAME call: tmux runs it
    right after it made the session, so a stop of ours between the two cannot leave the session without it (G2.53).
    98: the name of the tmux session holds a # and tmux could not be asked how it takes one (T119); nothing was
    made."""
    argv = tmux_first(sock)
    first = len(argv)      # tmux's own options end here: every argument after them goes over whole (T131)
    handed = name_for_tmux(sock, name)
    if handed is None:
        return 98
    # T199: tmux prints the id of the session it made; the rest of the run finds that session by it (tgt)
    argv += ["new-session", "-d", "-P", "-F", "#{session_id}", "-s", handed, "-x", "200", "-y", "50", "-c",
             hashes_doubled(cwd), cmd]
    # The commands after it in the same call reach the new session with no -t: new-session makes it the current
    # one (tmux's cmd-new-session.c, cmd_find_from_session(current, s, 0), 3.4 and 3.8), so no name is read back.
    # G5.19 (T88): a session comes back with no window attached. Where the person's tmux settings end such a session
    # (destroy-unattached), this one session is asked to stay, in the call that makes it: a moment later it would be
    # gone. The server's own setting, and every session the person makes, stay as they are.
    argv += [SEP, "set-option", "destroy-unattached", "off"]
    if sid:     # G5.19: a later revive knows this place as made for this session, for as long as it lives
        argv += [SEP, "set-option", OURS_MARK, str(sid)]
    if then:
        argv += [SEP] + list(then)
    argv = argv[:first] + tmux_args(argv[first:])
    rc, out = run(argv, env=server_env())      # nothing of the caller's environment, and no value on a command line
    made = out.strip().split("\n")[0] if rc == 0 else ""
    if re.fullmatch(r"\$[0-9]+", made):
        IDS[(sock, name)] = made
    return rc


def note_start_pid(r):
    """G5.19: the pid of the pane a start just made, read at once and added to the session's mark ("start PID"), so
    that a mark can be read as this pane's even after tmux has removed the pane. Not read: nothing is added, and
    the reader says it could not tell."""
    sock, name = r["tmux_socket"], r["tmux_session"]
    pid = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_pid}", timeout=6)[1].strip()
    if pid.isdigit():
        try:
            fd = os.open(mark_path(r["session_id"]), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", errors="strict") as f:
                f.write(f"start {pid}\n")
        except OSError:
            pass


MOUNT_ROOTS = ("/Volumes", "/media", "/run/media", "/mnt")


def mount_of(path):
    """G2.75 (T171): the mount point the folder `path` lies on, or "" for the root's own. Written on its row while the
    folder is there, so that a later start can tell a folder under a volume that is not mounted from one that is gone."""
    p = os.path.realpath(path)
    while p != os.path.dirname(p):
        if os.path.ismount(p):
            return p
        p = os.path.dirname(p)
    return ""


def fstab_points():
    """G2.75: the mount points /etc/fstab names (but the root), or none where it cannot be read"""
    try:
        with open("/etc/fstab", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return []
    return [w[1].replace("\\040", " ") for w in (x.split() for x in cut_lines(text))
            if len(w) >= 2 and not w[0].startswith("#") and w[1].startswith("/") and w[1] != "/"]


def under(path, top):
    if WIN:         # G5.69 (T239): its own separator, and one name in any case
        path, top = os.path.normcase(path), os.path.normcase(top)
        return path == top or path.startswith(top.rstrip(os.sep) + os.sep)
    return path == top or path.startswith(top.rstrip("/") + "/")


def unmounted_point(d, recorded=""):
    """G2.75: the mount point the missing folder `d` lies under where nothing is mounted now, or "". Read from the
    mount point the record wrote for its row, from /etc/fstab, and from the usual places volumes are mounted
    (/Volumes, /media, /run/media, /mnt), where such a point counts only when it is not there or is an empty folder."""
    if WIN:         # G2.90 (T238): its drive or its share
        top = os.path.splitdrive(d)[0]
        return top if top and not os.path.exists(top + "\\") else ""
    cands = [m for m in [recorded] + fstab_points() if m and m != "/" and under(d, m)]
    for root in MOUNT_ROOTS:
        if not d.startswith(root + "/"):
            continue
        rest = d[len(root) + 1:].split("/")
        two = root == "/run/media" or (root == "/media" and rest[0] == os.path.basename(HOME) and len(rest) > 1)
        m = "/".join([root] + rest[:2 if two else 1])
        try:
            if not os.path.lexists(m) or (os.path.isdir(m) and not os.listdir(m)):
                cands.append(m)
        except (OSError, ValueError):
            cands.append(m)
    for m in sorted(set(cands), key=len, reverse=True):     # the deepest first
        if not os.path.ismount(m):
            return m
    return ""


def folder_state(r):
    """G2.75 (T171): "" when the row's folder is there; otherwise why it is not started, as a line says it. Three
    answers: there; not there; could not be reached (it could not be read, or it lies under a mount point where nothing
    is mounted now). A folder that could not be reached is never said to be gone, and no session is ever started in
    another folder (seen: a folder on a volume not mounted after a restart, and the session started in the home
    folder, with no line)."""
    d = r.get("cwd") if isinstance(r.get("cwd"), str) else ""
    if not d:
        return "no folder is on its row, and it is never started in another one."
    asked = True
    try:
        st = os.stat(d)
    except (FileNotFoundError, NotADirectoryError):
        st = None
    except OSError as e:
        return (f"its folder {d} could not be reached ({e.strerror or e.__class__.__name__}). It is never started in "
                "another folder; once its folder can be read, a revive starts it there.")
    except ValueError:      # T117's world: the name cannot be put to the system in this language setting's encoding
        st, asked = None, False
    if st is not None and not stat.S_ISDIR(st.st_mode):
        return (f"its folder {d} is not there (something that is not a folder is at that path). Put the folder back, "
                "then run `tardigrade revive`.")
    if st is not None:
        if os.access(d, os.X_OK):
            return ""
        return (f"its folder {d} could not be reached (no permission to enter it). It is never started in another "
                "folder; once its folder can be entered, a revive starts it there.")
    if not asked or (not d.isascii() and sys.getfilesystemencoding().lower().replace("-", "") != "utf8"):
        # T117: under a language setting that is not UTF-8 such a name is other bytes, or cannot be asked for at all:
        # not found that way is "could not be reached", never "not there"
        return (f"its folder {d} could not be reached: its name holds characters outside ASCII, and this machine's "
                "language setting is not UTF-8, so it cannot be asked for as it is written. It is never started in "
                "another folder; under a UTF-8 setting (`locale charmap` prints UTF-8) a revive starts it there.")
    mp = unmounted_point(d, r.get("mount") if isinstance(r.get("mount"), str) else "")
    if mp and WIN:
        return (f"its folder {d} could not be reached: {mp} is not there now. Connect it; a revive then starts it there.")
    if mp:
        return (f"its folder {d} could not be reached: it lies under {mp}, where nothing is mounted now. Mount it; a "
                "revive then starts it there.")
    return f"its folder {d} is not there. Put the folder back (or make it again), then run `tardigrade revive`."


def start_lane(r, created):
    rc = start_lane_now(r, created)
    if rc:
        note_start_pid(r)
    return rc


def start_lane_now(r, created):
    sock, name = r["tmux_socket"], r["tmux_session"]
    far = folder_state(r)
    if far:
        # G2.100 (T285): started in its own folder or not at all. Its folder went after the revive's own check (it
        # once took the home folder here); the next pass of that check holds it back
        log(f"  {display(r)}: not started: {far}")
        return False
    cwd = r["cwd"]
    if (sock, name) in created and has_session(sock, name) and not is_waiting(sock, name, r["session_id"]):
        planted_hold("retry_respawn")        # G5.19 (T198's test), tests only: the pane is read after the hold
        # a retry, or (G5.19) a place an earlier run made: it is started in only where it holds a shell with nothing
        # under it (claude ended), or a pane whose program has ended and that tmux keeps (remain-on-exit). Read
        # before the start file is written again: writing it takes away the mark that a start still at work left.
        cur = pane_holds(r)
        if cur is not None and cur not in SHELLS:
            log(f"  {display(r)}: its tmux session is busy ({cur or 'could not be read'}); not touching it")
            return False
        if start_mark(r) == "reached":
            # T198 (G5.58): the pane's own shell has read the start file and its command has not ended (a command
            # that is a shell, or a shell still on its way to the claude line): it is passed the check above the
            # claude line, so a respawn would leave it running beside a new copy of the session
            log(f"  {display(r)}: its start file was read in its pane and its command has not ended; not starting "
                "it again there")
            return False
    cmd = launch_cmd(r)
    if (sock, name) in created and has_session(sock, name):
        if is_waiting(sock, name, r["session_id"]):
            # its turn: Claude replaces the waiting screen in the same pane, through the same start file.
            # The pane gets a new terminal, so nothing typed at the waiting screen reaches Claude.
            # tmux gives a respawned pane the PATH of the client that asks (tmux 3.4): ask with the clean
            # environment, as new_session does, or at boot the pane gets the boot service's PATH (G2.49).
            # Claude takes the pane and the screen's mark comes off in one tmux call (G2.53): a run stopped right
            # after it leaves no session that runs Claude and still carries the mark of a waiting screen
            rc = tmux(sock, "respawn-pane", "-k", "-t", tgt(sock, name) + ":", "-c", hashes_doubled(cwd), cmd, SEP,
                      "set-option", "-u", "-t", tgt(sock, name) + ":", WAIT_MARK, env=server_env())[0]
            planted_stop("respawned")
            tmux(sock, "clear-history", "-t", tgt(sock, name) + ":")
            return rc == 0
        rc = tmux(sock, "respawn-pane", "-k", "-t", tgt(sock, name) + ":", "-c", hashes_doubled(cwd), cmd, env=server_env())[0]
    else:
        rc = new_session(sock, name, cwd, cmd, sid=r["session_id"])
        if rc == 98:
            not_asked(r)
            return False
        NOT_ASKED_NOW.discard(r["session_id"])
        created.add((sock, name))
    return rc == 0


# ---------- the waiting screen ----------
WAIT_MARK = "@tardigrade_waiting"     # a tmux option on a session that holds a waiting screen, not a session


def progress_path():
    return os.path.join(STATE, "progress.json")


def progress_read():
    """G5.76 (T275): the restore's own progress file, read by lstat first, never by a read that takes any OSError for no
    file: ("read", its dict), ("none", {}), or ("unread", {}, why) where it is there and could not be read (on Windows,
    under a folder link). A file that reads and is not JSON is {} as before: it is written whole or not at all."""
    p = progress_path()
    state, why = path_state(p)
    if state == "none":
        return "none", {}, ""
    if state == "unread":
        return "unread", {}, why
    try:
        with open(p, encoding="utf-8-sig") as f:      # G5.77 (T276)
            pr = json.load(f)
    except FileNotFoundError:
        return "none", {}, ""
    except OSError as e:
        return "unread", {}, unread_why(e)
    except ValueError:
        return "read", {}, ""
    return "read", (pr if isinstance(pr, dict) else {}), ""


def is_waiting(sock, name, sid=None):
    """Does this tmux session hold one of our waiting screens? The mark is a tmux option on the session
    (never its name), and the pane must still run the waiting program, not Claude and not a shell.
    G5.72 (T247): a screen with no mark (an older version set it in a second tmux call, which did not always take) is
    ours where the pane's own process is this tool's waiting program for sid, the session whose row is read."""
    if tmux(sock, "show-options", "-qv", "-t", tgt(sock, name) + ":", WAIT_MARK, timeout=6)[1].strip() != "1":
        return sid is not None and screen_waits_for(sock, name) == str(sid)
    out = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_pid}", timeout=6)[1].strip()
    a = argv_of(int(out)) if out.isdigit() else []
    return len(a) >= 3 and a[-2] == "wait" and any(x.endswith("tardigrade.py") for x in a)


def screen_waits_for(sock, name):
    """G5.72 (T247): the session id the pane of this tmux session waits for, where the pane's own process is this
    tool's waiting program: this file or the installed copy, run with `wait` and one id. None for any other program
    (one of the same file name elsewhere too), for a pane whose program has ended, and where it cannot be read."""
    out = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_dead} #{pane_pid}", timeout=6)[1].split()
    if len(out) != 2 or out[0] != "0" or not out[1].isdigit():
        return None
    a = argv_of(int(out[1]))
    if len(a) < 4 or a[-2] != "wait" or not a[-1]:
        return None
    ours = {os.path.realpath(os.path.abspath(__file__)), os.path.realpath(os.path.join(INSTALL_DIR, "tardigrade.py"))}
    return a[-1] if os.path.isabs(a[-3]) and os.path.realpath(a[-3]) in ours else None


def ours_not_started(r):
    """G5.19 (T88): the tmux session of this row's name, where it is not a waiting screen: is it a place this tool
    made for this very session, in which the session is not running? True: its mark is this row's id and its pane
    has ended or holds only a shell: a revive starts the session there, as it does in a waiting screen. False: no
    mark of ours, a mark for another id, or a program runs in it: not touched. None: the mark or the pane could not
    be read: not touched, and said so."""
    sock, name = r["tmux_socket"], r["tmux_session"]
    rc, out = tmux(sock, "show-options", "-qv", "-t", tgt(sock, name) + ":", OURS_MARK, timeout=6)
    if rc != 0:
        return None
    cur = pane_holds(r)
    if cur == "":
        return None
    if out.strip() != str(r["session_id"]):
        return False
    return cur is None or cur in SHELLS


def free_name(sock, name):
    """a tmux session name on this socket that no session has now, read: NAME-kept, NAME-kept-2, ..."""
    for k in range(1, 50):
        new = f"{name}-kept" + (f"-{k}" if k > 1 else "")
        if not has_session(sock, new):
            return new
    return f"{name}-kept-{int(time.time())}"


def claude_in(sock, name):
    """does a Claude Code of this user run inside this tmux session now? True, False, or None when the process
    list or the pane list could not be read"""
    P, PN = procs(), panes()
    if not P.ok or not PN.ok:
        return None
    for pid, (_, uid, comm) in P.items():
        if is_claude(comm) and uid == my_uid() and not left_alone(pid):
            kind, detail = where(pid, P, PN)
            if kind == "tmux" and tuple(detail[:2]) == (sock, name):
                return True
    return False


def in_way_text(r, ours):
    """G5.19 (T88): why a session was not started where a tmux session of its name is in the way, with the one next
    step, printed whole. `ours`: what ours_not_started said (False or None)."""
    sock, name = r["tmux_socket"], r["tmux_session"]
    at = f"{CFG['tmux']} -S {shlex.quote(sock)}"
    runs = None if ours is None else claude_in(sock, name)
    if runs is None:
        return (f"a tmux session named {name} is there, and whether Tardigrade made it for this session could not be "
                "read (tmux or the process list gave no answer). Nothing in it was touched. Next step: run "
                "`tardigrade revive` again.")
    cur = pane_holds(r)
    mine = tmux(sock, "show-options", "-qv", "-t", tgt(sock, name) + ":", OURS_MARK, timeout=6)[1].strip() == str(r["session_id"])
    if runs:
        return (f"its tmux session {name} runs Claude Code under another session id (a conversation started new in "
                "the same place). Nothing was started beside it; the next record follows that one.")
    if mine:
        return (f"its tmux session {name} holds a running program (`{cur}`), and Tardigrade does not end it. Next "
                f"step: end that program in its window (`{at} attach -t {q_tgt(sock, name)}`), then run "
                "`tardigrade revive`.")
    holds = ("a pane whose program has ended" if cur is None else "a shell" if cur in SHELLS else f"`{cur}`")
    # "does not know it as one it made": it carries no mark of ours for this session. That is a tmux session the
    # person made, one this tool made for another session, or one a version before the mark made.
    return (f"a tmux session named {name} is in the way, and Tardigrade does not know it as one it made for this "
            "session (it "
            f"holds {holds}). Nothing in it was touched. Next step: give it another name with "
            f"`{at} rename-session -t {q_tgt(sock, name)} {shlex.quote(semi_kept(free_name(sock, name)))}`, then run "
            "`tardigrade revive`.")


def down_why(r, tried, kept=""):
    """G5.19, G1.20: what holds a row that is not running back, read now: ("start it" | "bring it back", the words
    with the one next step). tried: a revive started it and gave up. "" where there is nothing to say: its place
    holds a waiting screen, or is free and no start was tried. kept: the why the last revive or the record kept for
    the row. Where that is the reason of a session not started for the # in its tmux name (T119) and its place is
    free, the kept reason is the answer: no start was made, so the why of a start that failed is not its why, and
    what tmux would answer now is not read here (asking makes a tmux session, and a census only reads)."""
    sock, name = r["tmux_socket"], r["tmux_session"]
    if has_session(sock, name):
        if is_waiting(sock, name, r["session_id"]):
            return "", ""
        ours = ours_not_started(r)
        mark = tmux(sock, "show-options", "-qv", "-t", tgt(sock, name) + ":", OURS_MARK, timeout=6)[1].strip()
        if ours is None or mark != str(r["session_id"]):
            return "start it", in_way_text(r, ours)
        return "bring it back", not_back_text(r)
    if kept.startswith((NOT_ASKED_HEAD, ESC_NOT_ASKED_HEAD)):
        return "start it", kept + ". Next step: run revive again; it asks tmux again"
    return ("bring it back", not_back_text(r)) if tried else ("", "")


def show_waiting(todo, created):
    """At the start of a run: each session to be started gets its own tmux session at once, holding the
    waiting screen, so the place where it will appear says from the first minute that it is coming."""
    for sock in sorted({r["tmux_socket"] for r in todo}):
        ensure_server(sock)            # a machine's own server first, and up, before the first waiting screen
    py, script = sys.executable or "python3", os.path.abspath(__file__)
    for r in todo:
        sock, name = r["tmux_socket"], r["tmux_session"]
        if has_session(sock, name):
            if is_waiting(sock, name, r["session_id"]):     # left by a run that stopped half way: ours, to be used again
                created.add((sock, name))
            continue
        if folder_state(r):
            continue        # G2.100 (T285): no waiting screen in the home folder; the start holds it back and says why
        cwd = r["cwd"]
        cmd = f"exec {shlex.quote(py)} -I {shlex.quote(script)} wait {shlex.quote(str(r['session_id']))}"
        # the screen and its mark in one tmux call: a run stopped right here never leaves a waiting screen that
        # the next run cannot know as ours (it would take it for someone's session and start nothing in it)
        if new_session(sock, name, cwd, cmd, then=["set-option", WAIT_MARK, "1"],
                       sid=r["session_id"]) == 0:
            created.add((sock, name))
            planted_stop("screen_made")
            tmux(sock, "select-pane", "-t", tgt(sock, name) + ":", "-T", title_for_tmux(sock, f"{display(r)} (coming back)"))


def pane_program(sock, name):
    """the program a tmux session's pane runs now, as tmux names it: "" when it cannot be read, None when the pane's
    program has ended and tmux keeps the pane (the person's remain-on-exit)"""
    out = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_dead} #{pane_current_command}", timeout=6)[1].split()
    return None if out[:1] == ["1"] else " ".join(out[1:])


def pane_holds(r):
    """G5.19 (T88): what the pane of this row's tmux session runs, for the question "may a revive start the session
    there": as pane_program, and where tmux names a shell, a program that runs under that shell is named in the
    shell's place, read from the process list. tmux names the shell while a program runs under it where the shell
    is still in its start files (it reads them with job control off), where the program is a shell script, and
    where it runs in the background. Shells under the shell with nothing else below them are "a shell". "" also
    when the process list could not be read: then it cannot be told, and nothing is touched."""
    sock, name = r["tmux_socket"], r["tmux_session"]
    cur = pane_program(sock, name)
    if not cur or cur not in SHELLS:
        return cur
    pid = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_pid}", timeout=6)[1].strip()
    P = procs()
    if not pid.isdigit() or not P.ok:
        return ""
    kids, p = kids_of(P), int(pid)
    for _ in range(40):
        below = sorted(kids.get(p, ()))
        if not below:
            break
        p = below[0]
        if P[p][2] not in SHELLS:
            return P[p][2]
    return cur


def start_mark(r):
    """what the session's start file last said about itself, in its pane now: "" (not read by that pane's shell),
    "reached", "ended N", or "unknown" (lines are there, but which shell is the pane's could not be read).
    Only lines whose pid is the pane's own count: the pane's process now (tmux keeps it for an ended pane), else
    the pid Tardigrade read when it started the pane ("start PID"). A line of another shell (an earlier start's,
    that outlived its pane) says nothing about this pane, whichever wrote last (G5.19)."""
    p = mark_path(r["session_id"])
    if not is_ours(p, "mark"):
        return ""
    try:
        with open(p, encoding="utf-8-sig") as f:      # G5.77 (T276)
            lines = [x.split() for x in cut_lines(f.read(4096)) if x.strip()]
    except (OSError, ValueError):
        return ""
    if lines and len(lines[0]) == 1 or lines and lines[0][0] == "ended" and len(lines[0]) == 2:
        return ""          # a mark in the form before pids: it cannot say whose it is; never this pane's
    said = [x for x in lines if x[0] not in ("start", "spawned")]
    if not said:
        return ""
    sock, name = r["tmux_socket"], r["tmux_session"]
    live = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_pid}", timeout=6)[1].strip() \
        if has_session(sock, name) else ""
    pid = live if live.isdigit() else next((x[1] for x in reversed(lines) if x[0] == "start"), "")
    own = [x for x in said if pid.isdigit() and x[-1] == pid]
    if own:
        last = own[-1]
        return "reached" if last[0] == "reached" else "ended " + last[1]
    # Only another shell's lines. They say nothing of this pane only where this pane's process is known to be the
    # shell that reads the start file (its command line names it): then its own line would carry its pid. Anywhere
    # else (a pane that ended or went, a shell that stays above the command, one that handed the pane on) whose the
    # lines are cannot be told, and "not read" would be a guess.
    ours = live.isdigit() and any(launch_dir() in x for x in argv_of(int(live)))
    return "" if ours else "unknown"


def spawned_said(r):
    """T199: did the pane of the last start say it ran ("spawned PID" in the mark, written by the pane's own process
    before anything of the person's)? The mark is taken away at each start, so such a line is that start's."""
    p = mark_path(r["session_id"])
    if not is_ours(p, "mark"):
        return False
    try:
        with open(p, encoding="utf-8-sig") as f:      # G5.77 (T276)
            return any(x.startswith("spawned ") for x in cut_lines(f.read(4096)))
    except (OSError, ValueError):
        return False


def not_back_text(r):
    """G5.19 (T88): why a session that was started is not there, read from what really happened (what its tmux
    session holds, and the mark its start file leaves), with the one next step. Three cases: it ended at once and
    tmux removed it; the shell's start files handed the pane to another program, or wait; its command ended with a
    code. "" where the tmux session holds a waiting screen: holds_text says that one whole."""
    sock, name = r["tmux_socket"], r["tmux_session"]
    # the files that the shell the tool starts the session with reads before the session's start file (bash -ic;
    # zsh -lic, by zsh's documentation). For any other shell no file is named: a wrong file is a wrong next step.
    files = {"zsh": "~/.zshenv, ~/.zprofile, ~/.zshrc, ~/.zlogin", "bash": "~/.bashrc"}.get(CFG["shell"], "")
    sf = f"the shell's start files ({files})" if files else "the shell's own start files"
    key = ("start_command" if CFG.get("start_command") else
           "account_command" if r.get("account") and CFG.get("account_command") else "claude_command")
    try:
        words = shlex.split(claude_line(r))
    except ValueError:
        words = []
    # the program's name only: a start command may begin with VAR=value, and a value can be a key or a token
    word = next((w for w in words if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w, re.S)), "claude")
    mark = start_mark(r)
    code = mark[6:] if mark.startswith("ended ") else ""
    again = "then run `tardigrade revive`"
    gone = not has_session(sock, name)
    look = f"`{CFG['tmux']} -S {shlex.quote(sock)} attach -t {q_tgt(sock, name)}`"
    if mark == "unknown":
        # lines are in its mark, but which shell is its pane's could not be read: never a guess (G5.19)
        return ("whether its start file was read could not be told: its mark holds lines, and the pane they "
                "belong to could not be read" + (" (tmux has removed it)" if gone else "") + ". Next step: "
                + ("`tardigrade revive --dry-run` shows the line that starts it; run that line in a terminal to read "
                   f"what it says, cure what it names, {again}." if gone else
                   f"{look} and read it, {again}."))
    if code == "unchecked":
        # T198: the pane's own shell could not read from tmux whether it is still the pane's process: no start
        return (f"its start file did not start `{word}`: whether its shell was still its tmux pane's own process "
                "could not be read from inside the pane (tmux gave no answer there), and a start beside another copy "
                "of the session is never risked. Next step: " + ("run `tardigrade revive`." if gone else
                                                                    f"{look} and read it, {again}."))
    if code == "held":
        # T261: the start file found the session's id held by a running Claude Code and started nothing beside it
        return ("its start file found this session already running somewhere else and started nothing beside it (a "
                "second copy is never started); that window can be closed. Next step: `tardigrade census` says where "
                "it runs.")
    if code == "untold":
        # T261: the start file could not read whether the session runs elsewhere: no start
        return ("its start file could not read whether this session already runs somewhere else, and started "
                "nothing (a start beside another copy of the session is never risked). Next step: run `tardigrade "
                "census` in a minute; if it lists the session as down, run `tardigrade revive`.")
    if gone or pane_program(sock, name) is None:
        if not mark and not spawned_said(r):
            # T199: no line of the pane's own process: whether any shell ran in it cannot be told
            return ("it ended at once" + (" and tmux removed it" if gone else "") + ", before the pane's own process "
                    "wrote a word: what happened in it could not be told. Next step: start a tmux session there by "
                    f"hand ({look.split(' attach -t ')[0]} new-session`) and read what it says, cure what it "
                    f"names, {again}.")
        if not mark:
            return ("it ended at once" + (" and tmux removed it" if gone else "") + ": the shell ended before it read "
                    f"the session's start file. The usual cause is a line in {sf} that "
                    "ends the shell, or that runs a program in the shell's place which ends (an `exit`, an "
                    f"`exec tmux`). Next step: in that file, keep that line from running inside tmux, {again}.")
        return ((f"`{word}` ended with exit code {code}" if code else f"its start file was read and `{word}` was started")
                + (", and then its tmux session ended" if gone else ", and then the shell kept in its place ended too")
                + ". Next step: `tardigrade revive --dry-run` shows the line that starts it; run that line in a "
                f"terminal to read what it says, cure what it names, {again}.")
    if is_waiting(sock, name, r["session_id"]):
        return ""
    if not mark:
        cur = pane_holds(r)
        if cur and cur not in SHELLS:
            return (f"{sf} started another program in the pane (`{cur}`) and it "
                    "has not ended, so the session's start file was not read. Tardigrade does not end that program. "
                    f"Next step: in that file, keep the line that starts `{cur}` from running inside tmux, end that "
                    f"program in its window ({look}), {again}.")
        pid = tmux(sock, "display", "-p", "-t", tgt(sock, name) + ":", "#{pane_pid}", timeout=6)[1].strip()
        own = argv_of(int(pid)) if pid.isdigit() else []
        if cur and own and not any(launch_dir() in x for x in own):
            # the pane's own process is no longer the shell that was to read the start file: another shell took
            # its place (an `exec zsh`, an `exec fish` in the start files)
            return (f"{sf} handed the pane to another shell (`{cur}`), so the "
                    "session's start file was not read. Next step: in that file, keep the line that starts "
                    f"`{cur}` from running inside tmux, {again}.")
        return (f"{sf} had not finished when it was last looked at, so the session's "
                f"start file was not read: a line there waits for an answer. Next step: {look}, answer it there, and "
                "Claude Code starts in that window.")
    if code == "127":
        return (f"`{word}` ended with exit code 127, not found: the PATH that {sf} "
                f"leave has no such program. Next step: set {key} in config.json to that program's whole path, "
                f"{again}.")
    if code:
        return (f"`{word}` ended by itself with exit code {code}; what it said is in its window. "
                f"Next step: {look} and read it, cure what it names, {again}.")
    return (f"its start file was read and `{word}` has not started Claude Code yet. Next step: {look}: if it asks "
            "something, answer it there and Claude Code starts in that window; if it is still at work, Claude Code "
            "starts there when it is done.")


def holds_text(r):
    """what a session's tmux session holds now, said plainly for the log"""
    if not has_session(r["tmux_socket"], r["tmux_session"]):
        return "is gone"
    if is_waiting(r["tmux_socket"], r["tmux_session"], r["session_id"]):
        return "still holds its waiting screen, which now says the restore stopped and to run `tardigrade revive`"
    cur = pane_holds(r)
    if cur is None:
        return "holds a pane whose program has ended (kept by remain-on-exit in your tmux settings)"
    return "holds a shell" if not cur or cur in SHELLS else f"holds another program ({cur})"


def end_waiting_screen(sock, name, sid):
    """INV1's one exception for a tmux session: our own waiting screen, when its session turned out to be
    running somewhere else. Only a session that holds our waiting program for that session (G5.72)."""
    if is_waiting(sock, name, sid):
        tmux(sock, "kill-session", "-t", tgt(sock, name))


def write_progress(p):
    os.makedirs(STATE, exist_ok=True)
    write_json(progress_path(), p)


def wait_screen():
    """The waiting screen: a small program, not a shell. It draws, sleeps and reads nothing it acts on.
    Input is neither echoed nor run; Ctrl+C, hangup and terminate are ignored; no line ends in a prompt
    mark, so a tool that types into idle panes finds nothing here to type into."""
    import select
    import signal
    sid = (ARGS or [""])[0]
    for sg in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT, signal.SIGTSTP):
        signal.signal(sg, signal.SIG_IGN)
    fd = sys.stdin.fileno()
    try:
        import termios
        a = termios.tcgetattr(fd)
        a[3] &= ~(termios.ECHO | termios.ICANON | termios.ISIG | termios.IEXTEN)
        termios.tcsetattr(fd, termios.TCSANOW, a)
    except Exception:
        pass
    os.set_blocking(fd, False)

    def safe(line):
        return line + " ." if line.rstrip().endswith(("$", "%", "#", "❯", ">")) else line

    while True:
        try:
            while select.select([fd], [], [], 0)[0]:
                if not os.read(fd, 4096):
                    return 0                # the terminal is gone
        except OSError:
            return 0
        got, pr, why = progress_read()      # G5.76 (T275): one that could not be read is never "has stopped"
        me = (pr.get("sessions") or {}).get(sid) or {}
        # the run is alive: its process is, it has not finished, and it began after this machine started
        up = uptime_s()     # G5.61: where it could not be read, the run's own process alone says it
        alive_run = (not pr.get("done") and alive(int(pr.get("pid") or 0))
                     and (up is None or float(pr.get("began") or 0) >= time.time() - up - 5))
        lines = ["", "  Windstorm Tardigrade is bringing this session back.", "",
                 f"  Session:  \"{me.get('name') or sid[:8]}\""]
        if got == "unread":
            lines += [f"  The restore's progress could not be read ({why}):",
                      "  whether it is still running cannot be told.",
                      "  Please do not start it by hand: two copies of one session would both act."]
        elif me.get("state") == "elsewhere":
            lines += [f"  It is already running somewhere else: {me.get('where', '')}.",
                      "  This screen closes by itself."]
        elif alive_run:
            lines += [f"  Restore:  {pr.get('back', 0)} of {pr.get('total', 0)} sessions are back.",
                      "  It will appear here by itself. Please do not start it by hand:",
                      "  two copies of one session would both act."]
        else:
            # G5.72 (T247): the line a shell runs as printed (a bare `tardigrade revive` is "not found" there)
            lines += ["  The restore that was bringing it back has stopped.",
                      "  To go on, run:", "  " + own_line("revive")]
        lines += ["", "  (This screen takes no input.)"]
        try:
            os.write(sys.stdout.fileno(), ("\x1b[2J\x1b[H" + "\r\n".join(safe(x) for x in lines) + "\r\n").encode())
        except OSError:
            return 0
        time.sleep(1 if TESTING else 3)


def came_up(r, P=None):
    """The Claude process in this session's tmux pane, or None. P: a process list taken a moment ago; on a
    machine with thousands of processes one list per pass is taken and handed down, not one per session."""
    rc, out = tmux(r["tmux_socket"], "list-panes", "-t", tgt(r["tmux_socket"], r["tmux_session"]), "-F", "#{pane_pid}")
    if rc != 0 or not out.split():
        return None
    c = claude_under(int(out.split()[0]), P or procs())
    return c if c and alive(c) else None


YES_LINE = re.compile(r"❯\s*(\d\.\s*)?Yes, I trust")
# Claude Code's usage and limit notices, in the forms seen and the forms they may take: a key or a note must
# never land beside one (G2.40). Holding back by mistake costs a note; typing by mistake costs a message.
OTHER_DIALOG = re.compile(r"usage[ -]credits|extra[ -]usage|usage limit|limit reached|reached your|hit your|"
                          r"(weekly|daily|hourly|session|5-hour|opus|sonnet|plan'?s?) (usage )?limit|limit resets|"
                          r"resets at|/upgrade|Stop and wait|Wait here|Switch to", re.I)


def bottom(screen, n):
    return "\n".join([ln for ln in cut_lines(screen) if ln.strip()][-n:])


def under_box(screen):
    """T36: how many lines with text are under the lowest rule on the screen (the input box's lower edge):
    notices, the status line, which a person can make any height, and the mode line. A fixed count from
    the foot missed the box on a machine whose status line is 13 lines tall. At most 40."""
    lines = [SGR.sub("", ln) for ln in cut_lines(screen) if SGR.sub("", ln).strip()]
    for i in range(len(lines) - 1, -1, -1):
        if BOX_EDGE.match(lines[i]):
            return min(len(lines) - 1 - i, 40)
    return 0


def near_box(screen, n):
    """the n lines with text above the status line, and all that is under the box (see under_box)"""
    return bottom(screen, n + under_box(screen))


def trust_dialog(screen):
    """The foot of the screen if Claude Code's folder question is the dialog open there now, else "".
    A resumed session redraws its old conversation, and a conversation can quote this very dialog, cursor
    mark and all. So nothing higher up counts: both choices must be in the last 6 lines that have text,
    and the 15 lines above the foot must say nothing about usage or limits. If another dialog is open
    (the one that offers usage credits, say), a key meant for this one would land in that one."""
    foot, near = bottom(screen, 6), bottom(screen, 15)
    if "No, exit" not in foot or "Yes, I trust" not in foot or "trust this folder" not in near:
        return ""
    if OTHER_DIALOG.search(near):
        return ""
    return foot


def answer_trust(r):
    """Only when the person has switched it on (`trust on`), and only for a session this run started, in
    the folder it was recorded in: if Claude Code's "trust this folder?" question is the dialog open at
    the foot of its pane, choose Yes. The screen is read again right before the key that confirms, and
    Enter is sent only with the cursor on Yes."""
    sock, target = r["tmux_socket"], tgt(r["tmux_socket"], r["tmux_session"]) + ":"

    def look():
        return trust_dialog(tmux(sock, "capture-pane", "-p", "-t", target, timeout=6)[1])

    foot = look()
    if not foot:
        return False
    if not YES_LINE.search(foot):
        tmux(sock, "send-keys", "-t", target, "Down")
        time.sleep(1)
    foot = look()                       # looked at again, right before the key that confirms
    if not foot or not YES_LINE.search(foot):
        log(f"  {display(r)}: the trust question is open, but the cursor is not on Yes; left for you")
        return False
    tmux(sock, "send-keys", "-t", target, "Enter")
    log(f"  {display(r)}: answered Yes to \"trust this folder?\" for its own folder {r['cwd']} (you switched this on)")
    return True


QUESTION = re.compile(r"trust this folder|No, exit|❯\s*\d\.\s|usage credits|Stop and wait")
# why a note is held for the rest of the run (G2.45); a notice on the screen may yet go, these do not
HELD_CONV = "its conversation last ended on a usage or limit reply"
HELD_ACCOUNT = "its login is at its usage limit"
HELD_SCREEN = "a usage or limit notice is on its screen"
HELD_LIST = "a choice list is open on its screen"            # T182: looked at again in every pass
HELD_UNSURE = ("a line on its screen carries the cursor mark at the first column with no colour, so it cannot be told "
               "from a choice list")                         # T182: the same, fail-safe
HELD_LATE = ("a choice list or a question came up while its wake-up note was typed, so Enter was not sent; "
             "the note's words may sit in that dialog or in its input box")
# what Claude Code shows when a message met a limit and is held for the reset (G2.45)
QUEUED = re.compile(r"continue automatically|continuing automatically", re.I)
# live evidence, on a screen now, that a login is at its limit; "approaching" a limit is not (G2.45)
AT_LIMIT = re.compile(r"limit reached|hit your (weekly |daily |session )?limit|reached your (plan'?s? )?(usage )?limit|"
                      r"continue automatically|continuing automatically", re.I)


def tmp_emptied():
    """Was /tmp emptied by this restart? Only said when it was: nothing in it is older than this boot."""
    d = os.environ.get("TARDIGRADE_FAKE_TMP", "/tmp") if TESTING else "/tmp"
    up = uptime_s()
    if up is None:          # G5.61: said only when it was, and that cannot be told
        return False
    booted = time.time() - up
    try:
        for e in os.scandir(d):
            if e.stat(follow_symlinks=False).st_mtime < booted - 5:
                return False
    except OSError:
        return False
    return True


def note_problem(text):
    """G2.45: the words in a note that Tardigrade would take, on the screen after typing it, for Claude Code's
    usage or limit notice ("" if none). Such a note would hold every other note on its login."""
    for pat in (AT_LIMIT, QUEUED, OTHER_DIALOG):
        m = pat.search(text or "")
        if m:
            return m.group(0)
    return ""


def wake_note(boot):
    """the note's words: the person's own (wake_text), or the default, which says when /tmp was emptied. Words
    that read as a limit notice are refused, and the default is used (G2.45)."""
    if CFG["wake"] != "note" and not CFG.get("wake_names"):
        return ""
    text = str(CFG.get("wake_text") or "") or WAKE_NOTE
    bad = note_problem(text) if CFG.get("wake_text") else ""
    if bad:
        log(f"wake_text is not used: its words \"{bad}\" read as Claude Code's usage or limit notice; the default "
            "note is used instead. Change wake_text in config.json.")
        text = WAKE_NOTE
    if (not CFG.get("wake_text") or bad) and earlier_life_here():      # G2.69 (T149), line 2
        text = text.replace("this machine restarted and your session was brought back at {when}.",
                            "the machine did not restart: this account's background services stopped and started "
                            "again, and its sessions ended with them (a last logout does that where lingering is "
                            "off). Your session was brought back at {when}.")
    if (not CFG.get("wake_text") or bad) and boot and tmp_emptied():
        text += (" This restart emptied /tmp: scripts, tools or files you kept there are gone; make again only "
                 "what you still need, somewhere that lasts.")
    return text.replace("{when}", time.strftime("%Y-%m-%d %H:%M %Z"))


def wants_note(r):
    """G2.37: the note per session. wake_skip patterns never get it; wake_names patterns get it even when
    "wake" is "idle"; otherwise "wake" decides."""
    nm = r.get("name") or ""
    pats = lambda k: [x for x in (CFG.get(k) or []) if isinstance(x, str)]
    if any(re.search(x, nm) for x in pats("wake_skip")):
        return False
    if any(re.search(x, nm) for x in pats("wake_names")):
        return True
    return CFG["wake"] == "note"


BOX_EDGE = re.compile(r"^\s*[─━]{8,}")
SGR = re.compile(r"\x1b\[[0-9;]*m")
DIM = re.compile(r"\x1b\[2m.*?(?=\x1b\[(?:0|22)?m|$)")


def box_empty(screen):
    """Claude Code's input box at the foot of the screen, with nothing typed in it: a line that begins with
    ❯ right under a rule, with nothing after the ❯ but its dim placeholder (a session nobody wrote in shows
    one, such as 'Try "how does <filepath> work?"'). The screen is read with its styles (capture-pane -e),
    so typed text and the placeholder can be told apart. No box found means: not known to be empty."""
    lines = [ln for ln in cut_lines(screen) if SGR.sub("", ln).strip()][-(15 + under_box(screen)):]
    for i in range(len(lines) - 1, 0, -1):
        plain = SGR.sub("", lines[i]).lstrip()
        if plain.startswith("❯") and BOX_EDGE.match(SGR.sub("", lines[i - 1])):
            after = lines[i][lines[i].index("❯") + 1:]
            return not SGR.sub("", DIM.sub("", after)).strip()
    return False


def on_background(styles):
    """T182: whether the text after these styles is drawn on a background colour (a 4x, 10x or 48 code still on)"""
    bg = False
    for m in re.finditer(r"\x1b\[([0-9;]*)m", styles):
        ps, i = (m.group(1) or "0").split(";"), 0
        while i < len(ps):
            p = ps[i]
            if p in ("", "0", "49"):
                bg = False
            elif p in ("38", "48"):          # 38;5;n and 48;5;n, 38;2;r;g;b and 48;2;r;g;b
                bg = bg or p == "48"
                i += {"5": 2, "2": 4}.get(ps[i + 1] if i + 1 < len(ps) else "", 0)
            elif p.isdigit() and (40 <= int(p) <= 47 or 100 <= int(p) <= 107):
                bg = True
            i += 1
    return bg


def choice_open(styled):
    """T182: why the note must wait for a choice list near the foot of the screen, or "" when there is none. A list
    takes the input box's place or is drawn above an empty box; its mark is where the cursor sits. A cursor line that
    is indented is a list (Claude Code 2.1.335: its settings dialog by 2, its folder question by 1, both read), and so
    is a list's own foot, "Enter to confirm". A mark at the first column is the input box's own line (right under a
    rule) or a past prompt. A past prompt on a background was seen with Claude Code 2.1.335, in its six built-in
    themes, at 16 and 256 colours (read with -e, 2026-12-03); with NO_COLOR nothing is styled. A mark at the first column on no background cannot be placed, so it
    holds the note: colour only ever lets a note go. Holding by mistake costs a note; typing by mistake chooses."""
    raw = [ln for ln in cut_lines(styled) if SGR.sub("", ln).strip()][-(15 + under_box(styled)):]
    plain = [SGR.sub("", ln) for ln in raw]
    unsure = ""
    for i, ln in enumerate(plain):
        if "Enter to confirm" in ln or (ln[:1].isspace() and ln.lstrip().startswith("\u276f")):
            return HELD_LIST
        if not ln.startswith("\u276f") or (i > 0 and BOX_EDGE.match(plain[i - 1])):
            continue
        if not on_background(raw[i][:raw[i].index("\u276f")]):
            unsure = HELD_UNSURE
    return unsure


def type_note(r, note):
    """The wake-up note is typed, never put on a command line. Called only for a session this run started,
    whose login was checked, once Claude Code reports it idle and its screen shows no question. Right before
    the Enter the screen is read again (T182): a list or a question that came up while the note was typed gets no
    Enter. A numbered list that opens in that half second can still take a digit of the note; that is its limit."""
    sock, target = r["tmux_socket"], tgt(r["tmux_socket"], r["tmux_session"]) + ":"
    tmux(sock, "send-keys", "-t", target, "-l", note)
    time.sleep(0.5)
    styled = tmux(sock, "capture-pane", "-e", "-p", "-t", target, timeout=6)[1]
    if choice_open(styled) or QUESTION.search(near_box(SGR.sub("", styled), 15)):
        return False
    tmux(sock, "send-keys", "-t", target, "Enter")
    return True


class Watch:
    """Looks at the sessions this run started until each has loaded (and has its note, where one is due).
    A slow machine can take minutes to load a session or to draw a question, so one look right after the
    start is not enough. It works in passes, so that sessions which are up are looked after while another
    start is still being retried. At the end it counts: LOADED means Claude Code has written the session's
    own file, not merely that a process is up."""

    def __init__(self, note_for, tab_rows):
        self.note_for, self.tab_rows = note_for, tab_rows
        self.answered, self.noted, self.noted_ids, self.settled, self.gone = [], [], set(), set(), set()
        self.tabs_done = set()
        self.last_look = time.time()
        self.note_times = []
        self.held = {}                  # session id: why its note is held back, when that is known
        self.gone_new = []              # sessions seen going down in a pass, for the run to look at (G2.43)
        self.queued = []                # sessions whose note met a limit and waits for the reset (G2.45)
        self.at_limit = set()           # logins known to be at their usage limit in this run (G2.45)
        self.conv_read = set()          # sessions whose conversation was looked at for a limit reply
        self.stale_limit = set()        # sessions whose last limit reply has reset since (G2.48)
        self.gone_at = {}               # sid: when the watch saw it go down (G3.17)
        self.after_due = {}             # sid: (when its note was typed, its screen just before, its row) (G2.45)
        self.loaded = set()             # sessions seen loaded: their tmux session no longer carries our mark (G5.19)
        self.on_loaded = None           # the run's own note of it, in its progress file (G1.20)

    def take_gone(self):
        out, self.gone_new = self.gone_new, []
        return out

    def may_note(self):
        """at most notes_per_min notes in any one minute: on a machine with many sessions they are spaced"""
        win = 6 if TESTING else 60
        self.note_times = [t for t in self.note_times if time.time() - t < win]
        return len(self.note_times) < max(1, int(float(CFG.get("notes_per_min") or 6)))

    def login_at_limit(self, r):
        """A usage limit belongs to the login, not to one conversation: once one session shows it LIVE in this
        run (limit words that appeared on its screen after our note; never what was there before, which after a
        resume is its history, and never an old reply in its conversation), no note is
        typed into any other session on the same login for the rest of this run, or every one of them would
        wait in Claude Code's queue and all run at once at the reset (G2.45)."""
        k = login_key(r)
        if k in self.at_limit:
            return
        self.at_limit.add(k)            # each other session on it is held at its own turn, its own reasons first
        log(f"{login_words(r)} is at its usage limit: no more notes are typed into sessions on it in this run, so "
            "they do not all wait in Claude Code's queue and run at once at the reset")

    def tabs(self, last=False):
        """Herdr only: attach each tab not yet done, in every pass, from the start of the run (G4.3). The
        last call waits for Herdr's server if it is not up yet."""
        if not (CFG["herdr"] and CFG["herdr_tabs"]):
            return
        due = [r for r in self.tab_rows if r.get("herdr_tab") and r["session_id"] not in self.tabs_done]
        if not due:
            return
        up = herdr_up()
        if not up:
            herdr_missing(len(due))       # G4.10: said at the first pass, not only after the last wait
        if last or up:
            self.tabs_done |= attach_tabs(due, wait=last)

    def reattach(self, sid):
        self.tabs_done.discard(sid)

    def look(self, started):
        """one pass over the started sessions and the tabs; returns how many sessions are still waited for"""
        self.last_look = time.time()
        self.tabs()
        self.after_looks()
        waiting, P = 0, procs()               # one process list per pass, for every session in it
        if not P.ok:       # T53: cannot tell is not "went down": this pass concludes nothing about any session
            log(f"  {P.why}: this look at the started sessions concludes nothing; the next one reads again")
            return len([r for r in started if r["session_id"] not in self.settled and r["session_id"] not in self.gone])
        for r in started:
            sid = r["session_id"]
            if sid in self.settled or sid in self.gone:
                continue
            pid = came_up(r, P)
            if not pid:
                log(f"  {display(r)}: went down again while being watched")
                self.gone.add(sid)
                self.gone_at[sid] = int(time.time())     # G3.17
                self.gone_new.append(r)
                continue
            sj = session_json(pid, r.get("config_dir", ""))
            if not sj.get("sessionId"):
                if CFG["answer_trust"] and answer_trust(r):
                    self.answered.append(display(r))
                waiting += 1
                continue
            if sid not in self.loaded:
                # G5.19: it has loaded. Its place keeps the mark that names it: if its Claude Code ends later and
                # leaves the shell, a revive that brings the session back starts it there, in the place made for it.
                self.loaded.add(sid)
                if self.on_loaded:
                    self.on_loaded(sid)
            final = (HELD_CONV, HELD_ACCOUNT, HELD_LATE)
            if sid in self.note_for and sid not in self.noted_ids and self.held.get(sid) not in final:
                # its own reasons first: an old limit reply in its conversation (looked at once), its screen now
                limit, written = ("", 0) if sid in self.conv_read else limit_reply(r)
                self.conv_read.add(sid)
                reset = limit_reset(limit, written) if limit else None
                if limit and reset is not None and time.time() >= reset + LIMIT_MARGIN_S:
                    # G2.48: that limit has reset since; Claude Code holds nothing, and the note just runs
                    self.stale_limit.add(sid)
                    log(f"  {display(r)}: its last limit reply (\"{limit}\") reset at "
                        f"{time.strftime('%Y-%m-%d %H:%M %Z', time.localtime(reset))}; the wake-up note is typed")
                    limit = ""
                if limit:
                    self.held[sid] = HELD_CONV
                    log(f"  {display(r)}: its conversation last ended on a usage or limit reply (\"{limit}\"); the "
                        "wake-up note is not typed: Claude Code would hold it and run it by itself at the reset")
                    # that reply may be days old and the limit long reset: it holds this session's note only
                elif login_key(r) in self.at_limit and self.held.get(sid) != HELD_SCREEN:
                    self.held[sid] = HELD_ACCOUNT
            if sid in self.note_for and sid not in self.noted_ids and self.held.get(sid) not in final \
                    and not (self.held.get(sid) == HELD_SCREEN and login_key(r) in self.at_limit):
                styled = tmux(r["tmux_socket"], "capture-pane", "-e", "-p", "-t", tgt(r["tmux_socket"], r["tmux_session"]) + ":", timeout=6)[1]
                screen = SGR.sub("", styled)
                # G2.48: a session whose last limit reply has reset shows that reply in its history on the screen
                old = sid in self.stale_limit
                if OTHER_DIALOG.search(near_box(screen, 15)) and not old:
                    self.held[sid] = HELD_SCREEN   # this session only: after a resume, its screen is history
                listed = choice_open(styled)           # T182: a choice list open: no key of the note, no Enter
                if listed:
                    self.held[sid] = listed
                elif self.held.get(sid) in (HELD_LIST, HELD_UNSURE):
                    del self.held[sid]
                if sj.get("status") == "idle" and not QUESTION.search(near_box(screen, 15)) and box_empty(styled) \
                        and not listed and (old or not OTHER_DIALOG.search(near_box(screen, 15))) and self.may_note() \
                        and login_key(r) not in {login_key(x[2]) for x in self.after_due.values()}:
                    self.note_times.append(time.time())
                    if not type_note(r, self.note_for[sid]):
                        self.held[sid] = HELD_LATE
                        log(f"  {display(r)}: {HELD_LATE}")
                        waiting += 1
                        continue
                    self.noted.append(display(r))
                    self.noted_ids.add(sid)
                    log(f"  {display(r)}: loaded and idle; wake-up note typed")
                    self.after_due[sid] = (time.time(), screen, r)    # looked at once more, in a later pass
                else:
                    waiting += 1
                    continue
            self.settled.add(sid)
        return waiting + len(self.after_due)

    def after_looks(self, all_now=False):
        """A note's second look, a few seconds after it was typed, without holding up the pass: did it meet a
        limit? Only limit words that were not on the screen before the note count (G2.45). Until it is done,
        no other note on the same login is typed."""
        for sid, (t, before, r) in list(self.after_due.items()):
            wait = (1.5 if TESTING else 4) - (time.time() - t)
            if wait > 0 and not all_now:
                continue
            if wait > 0:
                time.sleep(wait)
            del self.after_due[sid]
            after = SGR.sub("", tmux(r["tmux_socket"], "capture-pane", "-p", "-t", tgt(r["tmux_socket"], r["tmux_session"]) + ":", timeout=6)[1])
            new = lambda pat: bool(pat.search(near_box(after, 15))) and len(pat.findall(after)) > len(pat.findall(before))
            if new(QUEUED):
                self.queued.append(display(r))
                log(f"  {display(r)}: the note met a usage limit; Claude Code holds it and will run it by itself at "
                    "the reset (press Esc in that session to drop it)")
            if new(QUEUED) or new(AT_LIMIT):
                self.login_at_limit(r)

    def count(self, started):
        self.after_looks(all_now=True)
        res = {"trust_answered": self.answered, "noted": self.noted, "loaded": [], "not_loaded": [],
               "down_again": [], "note_not_typed": [], "note_queued": self.queued, "note_held_login_at_limit": []}
        why = {}
        for k in range(4):     # T53: the count says nothing on a failed read; it reads again before it gives up
            P = procs()
            if P.ok or k == 3:
                break
            log(f"  {P.why}: the count reads again in {float(CFG['retry_gap_s']):g} s")
            time.sleep(float(CFG["retry_gap_s"]))
        if not P.ok:
            res["cannot_tell"] = P.why
            log(f"  count: cannot tell which of the {len(started)} started sessions are up ({P.why}); none is "
                "counted as loaded or down")
        for r in (started if P.ok else []):
            pid = came_up(r, P)
            if not pid:
                res["down_again"].append(display(r))
            elif not session_json(pid, r.get("config_dir", "")).get("sessionId"):
                res["not_loaded"].append(display(r))
            else:
                res["loaded"].append(display(r))
                if r["session_id"] in self.note_for and r["session_id"] not in self.noted_ids:
                    res["note_not_typed"].append(display(r))
                    why[display(r)] = self.held.get(r["session_id"], "not idle (a question on its screen?)")
                    if self.held.get(r["session_id"]) == HELD_ACCOUNT:
                        res["note_held_login_at_limit"].append(display(r))
        planted_pause("before_count")        # G2.71 (T155), tests only
        log(f"count: started={len(started)} LOADED={len(res['loaded'])} UP-NOT-LOADED={len(res['not_loaded'])} "
            f"DOWN={len(res['down_again'])}")
        for nm in res["not_loaded"]:
            log(f"  UP-NOT-LOADED {nm}: Claude Code runs but has not loaded the session (a question on its screen?)")
        for nm in res["down_again"]:
            log(f"  DOWN {nm}: it started and ended again; its tmux session holds a shell")
        for nm in res["note_not_typed"]:
            log(f"  {nm}: loaded, but {why[nm]}; the wake-up note was not typed")
        if self.queued:
            log(f"note queued until the reset: {len(self.queued)} session(s): {', '.join(self.queued)}")
        if res["note_held_login_at_limit"]:
            log(f"note not typed, its login at its usage limit: {len(res['note_held_login_at_limit'])} session(s)")
        if self.answered:
            log(f"trust: answered for {len(self.answered)} session(s)")
        return res


def revive():
    bring_back = win_revive if WIN else _revive     # G2.90 (T238)
    stop = start_stop(who="revive")
    if stop:
        return stop
    if WIN and not DRY:
        win_boot_keep("revive")
    boot = "--boot" in ARGS
    if boot and not DRY:
        if manager_start()[0] == "unread":
            log("revive --boot: " + manager_unread_line(manager_start()[2]))        # G2.67 (T137), line 3
        if not in_boot_window():
            if window_from_s():
                log(f"revive --boot: this account's {'sign-in began' if WIN else 'service manager started'} "
                    f"{ago(uptime_s() - window_from_s())} ago, "
                    f"longer than the boot window ({float(CFG['boot_window_min']):g} min); nothing done")
            else:
                log("revive --boot: the machine has been up too long to be a boot; nothing done")
            return 0
        if marker_here():
            log("revive --boot: this boot's revive already ran; nothing done")
            return 0
    # G1.23 (T142): a record that could not be read is never taken for "no sessions": nothing is started or written
    stop = record_unread_stop("revive" + (" --boot" if boot else ""),
                              "this dry run cannot say which sessions a revive would start" if DRY else
                              "no session was started and nothing was written" if boot or marker_here() else
                              # G1.25 (T138): a revive by hand over such a file still says what it says of the standstill
                              "no session was started and nothing was written, and this run is not counted as this "
                              "boot's revive: the record job stays skipped and that file is left as it is")
    if stop:
        return stop
    read_table()
    if bad_rows_line("x"):      # T140: said by every revive, the dry run too
        log(bad_rows_line("revive" + (" --boot" if boot else "")))
    lock = os.path.join(STATE, "lock")
    owner = os.path.join(lock, "owner")
    if DRY and not os.path.lexists(lock):
        return bring_back(boot)        # G3.30 (T81): a dry run with no lock in its way takes none: it only reads
    try:
        took = take_lock(lock, owner)
    except OSError as e:
        return lock_refused(e, lock)
    if took is not True:
        return took
    began = time.time()
    if boot and not DRY:
        signal.signal(signal.SIGTERM, boot_run_told_to_stop)        # G2.71 (T155)
    try:
        try:
            rc = bring_back(boot)
        finally:
            free_lock(lock)
        return second_look(lock, owner, rc) if WIN and boot and not DRY and LOOK_AGAIN else rc
    except BootRunStopped:
        boot_run_stopped(began)
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.raise_signal(signal.SIGTERM)     # this process only: it ends as the stop would have ended it
        return 143


class BootRunStopped(BaseException):
    """G2.71 (T155): the service manager told the boot run to stop (TERM), as a last logout does where lingering is
    off. A BaseException, so that no handler of the run's own takes it for a failure of one step."""


def boot_run_told_to_stop(signum, frame):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)       # one stop is told once; the lock is freed on the way out
    raise BootRunStopped()


def boot_run_stopped(began):
    """G2.71 (T155): a boot run that the service manager stopped leaves that in the log and in its own last report,
    so that neither reads as if that run were whole. Its lock is freed already; its marker goes with its report, as
    before, so it is there only where the run had written that report."""
    lr = read_report()
    this_run = (isinstance(lr, dict) and lr.get("boot_run") and lr.get("boot") == boot_id()
                and int(lr.get("at") or 0) >= int(began))
    counted = bool(this_run and lr.get("counted_at"))
    log("revive --boot: ended by the service manager " + ("after its count" if counted else "before its count"))
    if this_run and not counted:
        lr["stopped"] = "ended by the service manager before its count"
        try:
            write_report(lr)
        except OSError:
            pass


def lock_refused(e, lock):
    """G2.73 (T160): a lock the system refused ends in one line of the tool's own: where, why, the one step. Nothing
    was started; what was made of the lock is taken back."""
    if os.path.isdir(lock) and not lock_not_ours(lock):
        free_lock(lock)
    if e.errno in (errno.ENOSPC, errno.EDQUOT):
        why = "no space left there" if e.errno == errno.ENOSPC else "your disk quota there is used up"
        step = "Free space there"
    else:
        why, step = f"the system refused it ({e.strerror or e})", f"Make {STATE} a folder you can write"
    log(f"revive: could not make its lock in {STATE}: {why}, so no session was started. {step}, then run revive.")
    return 1


def lock_untold(lock, why, who="revive"):
    """G5.61 (T202): the words where whose the revive's lock is could not be told, with the one step"""
    done = "nothing was let go" if who == "let-go" else "no session is started"
    return (f"{who}: its lock {lock} could not be read ({why}), so whose it is could not be told; {done}. If no revive "
            f"is running (the census names one that is), move {lock} out of {STATE}, then run {who} again.")


def take_lock(lock, owner, who="revive"):
    """True where the lock is ours now; else the exit code, the reason said. A refused write raises OSError. For let-go
    (G1.21): held by a live revive is 1, and a lock that is not ours is 3 (it could not be taken)."""
    planted_refusal("lock", STATE)
    os.makedirs(STATE, exist_ok=True)
    try:
        planted_refusal("lock", lock)
        os.mkdir(lock)
    except FileExistsError:
        theirs = lock_not_ours(lock)
        if theirs in LOCK_UNTOLD:       # G5.61 (T202): whose it is could not be told, never "the person's"
            log(lock_untold(lock, theirs, who=who))
            return 3
        if theirs:     # G3.28: a folder by this name that holds anything but our owner file is not a lock of ours
            if who == "let-go":
                log(f"let-go: the revive's lock {lock} is there and holds what {NOT_OWN} ({theirs}): "
                    f"{NOT_OWN_KIND}, so it is not taken or removed, and nothing was let go. Move it out of this "
                    "folder, then run let-go again.")
                return 3
            log(f"revive: {lock} is there and holds what {NOT_OWN} ({theirs}): {NOT_OWN_KIND}, so it is not "
                "taken or removed, and no session is started. Move it out of this folder, then revive again.")
            return 1
        # A revive that was cut off leaves its lock behind. The lock says which boot, which process and (0.1.11)
        # which life of this account's service manager took it: a lock from another boot, or from a process that is
        # gone, is stale. G2.71 (T155): the takeover names only the cause it can tell (line 8).
        cause = ""
        try:
            with open(owner) as f:
                o_boot, o_pid, o_life, made = owner_fields(f.read())
            runs = run_alive(int(o_pid), made)
            if not o_boot and runs:
                # G5.61 (T202): written by a revive that could not read this machine's start, its process running:
                # whether it is this boot's cannot be told, so whose the lock is cannot be either. Never "the person's".
                done = "no session is started" if who == "revive" else "nothing was let go"
                still = f"its process {o_pid} still runs" if runs is True else RUN_UNTOLD.format(pid=o_pid, why=runs)
                log(f"{who}: its lock {lock} was written by a revive that could not read this machine's start, and "
                    f"{still}, so whose the lock is could not be told; {done}. If no revive is "
                    f"running (the census names one that is), move {lock} out of {STATE}, then run {who} again.")
                return 3
            stale = o_boot != boot_id() or not runs
            if not stale and runs is not True:      # G2.120 (T326): three answers, never "another revive is running"
                log(f"{who}: its lock {lock} is there, and {RUN_UNTOLD.format(pid=o_pid, why=runs)}; "
                    + ("no session is started" if who == "revive" else "nothing was let go") + ". If no revive is running, "
                    f"move {lock} out of {STATE}, then run {who} again.")
                return 3
            if not o_boot:          # its process is gone; which boot it ran in is not known, so no cause is said
                pass
            elif o_boot != boot_id():
                cause = "the machine restarted during it"
            elif o_life and o_life != o_boot and life() != boot_id():      # both lives read
                cause = ("it was ended before it finished" if o_life == life() else
                         "this account's background services stopped and started again during it")
        except (OSError, ValueError):
            # no owner written (a lock from version 0.1.6 or older): stale if it is older than this boot
            made = os.path.getmtime(lock)
            stale = made < time.time() - uptime_s() or time.time() - made >= 7200
        if not stale:
            if who == "let-go":
                log("let-go: a revive is starting sessions, so nothing was let go; run let-go again when it has ended "
                    "(the census says when).")
                return 1
            log("revive: another revive is running (lock); nothing done")
            return 0
        log(f"{who}: a lock was left by a revive that did not finish" + (f" ({cause})" if cause else "")
            + "; taking over")
        free_lock(lock)
        planted_refusal("lock", lock)
        os.mkdir(lock)
    planted_refusal("lock_owner", owner)
    # G2.71 (T155): the life too. G3.40 (T147): written whole (a new file, flushed, renamed over), never in place, so
    # an owner file is ours whole or not there; a stray "owner.new" from a write cut off is ours too (lock_not_ours)
    made = run_made()       # G2.120 (T326)
    write_whole(owner, f"{boot_id()} {os.getpid()} {life()}" + ("" if made is None else f" {made!r}") + "\n", 0o600)
    return True


# G3.40 (T147): of a file under a name Tardigrade gives that does not begin as its own files do, what was read is said:
# not one Tardigrade knows as its own. It never says the person wrote it: it may be Tardigrade's own, damaged.
NOT_OWN = "Tardigrade does not know as its own"
NOT_OWN_KIND = "a file of yours, or one of Tardigrade's that was damaged"
LOCK_UNTOLD = ("it cannot be read", "owner cannot be read", "owner is not as Tardigrade writes it")


def lock_not_ours(lock):
    """'' when the lock folder is ours (a real folder holding nothing, or only our owner file); else what in it
    is not ours, named. G5.61 (T202): the answers in LOCK_UNTOLD say only that whose it is could not be told: a lock
    or owner file that could not be read, or an owner line that is not as take_lock writes it (a write cut off is
    one). They are never said to be the person's."""
    kind, _ = path_state(lock)      # G5.78 (T280): by lstat; a junction is a link, not a folder of ours
    if kind == "unread":
        return "it cannot be read"
    if kind != "dir":
        return "it is not a folder"
    try:
        other = sorted(set(os.listdir(lock)) - {"owner", "owner.new"})     # owner.new: a whole write cut off (T147)
    except OSError:
        return "it cannot be read"
    if other:
        return ", ".join(other[:5]) + (f" and {len(other) - 5} more" if len(other) > 5 else "")
    o = os.path.join(lock, "owner")
    okind, _ = path_state(o)
    if okind == "none":
        return ""
    if okind == "unread":
        return "owner cannot be read"
    try:
        if okind != "file" or os.path.getsize(o) > 200:
            return "owner is not our owner file"
        with open(o) as f:
            text = f.read()
    except UnicodeDecodeError:          # take_lock writes ASCII alone
        return "owner is not our owner file"
    except OSError:
        return "owner cannot be read"
    # ours says "<boot id> <pid> <life>" (before 0.1.11 "<boot id> <pid>"), read by owner_fields, the one reader of
    # take_lock's line; an empty one is ours too (a revive cut off between making it and writing it)
    if not text:
        return ""
    try:
        owner_fields(text)
        return ""
    except ValueError:
        return "owner is not as Tardigrade writes it"


def free_lock(lock):
    """remove our owner file, then the folder only when it is empty; never anything else in it"""
    if lock_not_ours(lock):
        return
    for name in ("owner", "owner.new"):     # owner.new: our whole write of the owner, cut off (G3.40, T147)
        try:
            os.remove(os.path.join(lock, name))
        except OSError:
            pass
    try:
        os.rmdir(lock)
    except OSError:
        pass


def record_not_running():
    """G5.40 (T153): the sessions on the record that are not running now and that a revive would start (not one that
    cannot be told from a running Claude, not in a folder left alone, not a print-mode run, not one its owner ended
    with /exit), or None where the process list could not be read"""
    P = procs()
    if not P.ok:
        return None
    held = running_sids(P)
    rows = [r for r in read_table()["lanes"] if r["session_id"] not in held]
    maybe = {r["session_id"] for r in cannot_tell_rows(unread_claudes(P), rows)}
    return [r for r in rows if r["session_id"] not in maybe and not in_skip_folder(r.get("cwd", ""))
            and not print_run(r) and not exited_at(r)]


def say_setup_left(rows):
    """G5.40 (T153), line 5: "the boot run brings them back" only where the boot service reads activating (the ruling)"""
    BOOT_SERVICE_READ.pop("v", None)         # setup has just enabled it: read now
    st = boot_service_now()
    print(f"{len(rows)} session(s) on the record are not running. Setup leaves them as they are: "
          + ("the boot run brings them back, or run tardigrade revive." if st and st[0] == "activating" else
             "run tardigrade revive."))


def down_not_looked_at(held):
    """G1.26 (T152), line 6: the sessions of the down list that a whole revive does not look at, not running now: not
    those their owner ended (/exit), a print-mode run, or those the person let go (let-go), and none in a folder left
    alone"""
    return [r for r in read_table()["down"] if r["session_id"] not in held and not in_skip_folder(r.get("cwd", ""))
            and r.get("ended") not in ("exit", "print-run", "copied") and r.get("ended") != "let-go"
            and not print_run(r)]


def put_back(r, said):
    """A row of the down list that is wanted again goes back on the list a revive reads, marked as one a revive is to
    start, so that a start that fails keeps it there (G1.20). -> that row, or None where it was not moved (said)"""
    nm = display(r)
    row = {k: v for k, v in r.items() if k not in ("down_since", "ended", "ended_at", "copied_to")}
    row["not_started_since"] = int(time.time())
    if not DRY:
        # G1.27 (T168): the revive's lock is held already; the record lock second, from read to write
        fd, why = record_lock()
        if why == "held":
            log(f"{said}: {nm} was not moved back from the down list, because another write of "
                f"the record held its lock for {RECORD_LOCK_WAIT_S} s; nothing was started. Run it again.")
            return None
        if why:
            log(f"{said}: {why}; moving {nm} back without it, as before the lock (a write of the "
                "record made at the same moment may cross this one)")
            WRITE_LET[0] = True
        try:
            t = read_table()
            planted_pause("only_read")
            t["down"] = [x for x in t["down"] if x["session_id"] != r["session_id"]]
            t["lanes"] = [x for x in t["lanes"] if x["session_id"] != r["session_id"]] + [row]
            write_table(t)
        finally:
            record_unlock(fd)
    return row


def standing_screens():
    """G5.72 (T247): the rows of the down list (an older record moved them there) whose own waiting screen stands:
    they never started, and their screen tells the person to run a revive. Never one its owner ended, a print-mode
    run, or one in a folder left alone."""
    return [r for r in read_table()["down"] if r.get("ended") not in ("exit", "print-run", "copied") and not print_run(r)
            and not in_skip_folder(r.get("cwd", "")) and r.get("tmux_session")
            and is_waiting(r["tmux_socket"], r["tmux_session"], r["session_id"])]


def say_unlooked(rows):
    if rows:
        log(f"revive: {len(rows)} session(s) on the down list were not looked at (ended before the last record). "
            "tardigrade revive --only NAME brings one back.")


def nothing_started(rows, boot, first=None):
    """G5.36: what starts_nothing() means for this run -> its exit code. first: as win_revive has it"""
    log("revive: started nothing. On the record: " + (", ".join(
        display(r) for r in rows if not in_skip_folder(r.get("cwd", ""))) or "no session") + ".")
    if first:
        return look_not_made(first, starts_nothing())
    if not DRY:
        report = {"started": [], "skipped": [], "failed": [], "needs_you": [], "ended": [], "left_out": [],
                  "nothing_started": starts_nothing(), "at": int(time.time()), "boot": boot_id(),
                  "on_record": len(rows), "began": int(time.time()), "uptime_at_start": int(uptime_s()),
                  "boot_run": boot, "user_up_s": None, "boot_wait_s": int(float(CFG["boot_wait_s"]))}
        write_report(report)
        on_done(report)
    return 1


def tmux_named(r):
    """where a list of sessions names each one's tmux session; nothing on Windows, which has none"""
    return "" if WIN else f"tmux {r.get('tmux_session', '')}  "


def only_rows(rows):
    """revive --only NAME -> (NAME, the one row it means), ("", every row) without it, or (NAME, None) where the run
    ends, the reason said"""
    want = ""
    if "--only" in ARGS and ARGS.index("--only") + 1 < len(ARGS):
        want = ARGS[ARGS.index("--only") + 1]
        rows = [r for r in rows if want in (r["name"], r["session_id"], r["tmux_session"])]
        if not rows:
            # G2.55 (T104): the census shows a row of the down list as on the record, so a person who names one is
            # never told that it is not there. It is found; it is started, or one line says why not.
            was = [r for r in read_table()["down"] if want in (r.get("name"), r["session_id"], r.get("tmux_session"))]
            if len(was) > 1:
                log(f"revive --only: {len(was)} sessions on the down list match {want!r}; started nothing. "
                    "Give the session id of the one you mean:")
                for r in was:
                    log(f"  {r['session_id']}  {display(r)}  {tmux_named(r)}{r.get('cwd', '')}")
                return want, None
            for r in was:
                nm = display(r)
                if r.get("ended") == "print-run" or print_run(r):
                    log(f"revive --only: {nm} is on the down list as a print-mode run (claude -p), not a session a "
                        "person sits in; such a run is never brought back.")
                    return want, None
                if r.get("ended") == "exit" and want != r["session_id"]:
                    log(f"revive --only: {nm} is on the down list: its owner ended it with /exit"
                        + (f" at {time.strftime('%Y-%m-%d %H:%M', time.localtime(r['ended_at']))}" if r.get("ended_at") else "")
                        + f". To bring it back anyway: revive --only {r['session_id']}")
                    return want, None
                if r.get("ended") == "copied" and want != r["session_id"]:      # G2.118 (T323)
                    log(f"revive --only: {nm} is on the down list: it goes on in a copy of its conversation (session "
                        f"{r.get('copied_to')}). To bring the original back beside it: revive --only {r['session_id']}")
                    return want, None
                # the person named it: it is wanted again
                row = put_back(r, "revive --only")
                if row is None:
                    return want, None
                rows = [row]
                log(f"revive --only: {nm} was on the down list" + (" (ended by its owner)" if r.get("ended") == "exit" else "")
                    + ("; a dry run leaves it there" if DRY else "; it is on the list a revive reads again"))
        if not rows:
            log(f"revive --only: no session on the record is named {want!r}")
            return want, None
        if len(rows) > 1:
            # A name is not an identity: a copy started by hand carries the real session's name. Guessing
            # which one was meant is how a session its owner had just closed got started again.
            P = procs()
            held = running_sids(P)
            log(f"revive --only: {len(rows)} sessions on the record match {want!r}; started nothing. "
                "Give the session id of the one you mean:")
            for r in rows:
                log(f"  {r['session_id']}  {display(r)}  {tmux_named(r)}"
                    f"{('running' if r['session_id'] in held else 'not running') if P.ok else 'cannot tell'}  {r['cwd']}")
            return want, None
    return want, rows


def not_twice(rows):
    """the rows without those whose session id stands on the record twice, which are said"""
    ids = [r["session_id"] for r in rows]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    for i in twice:
        log(f"skip  {i}: the record holds {ids.count(i)} rows with this session id; started none of them. "
            "Two starts of one id would be two copies. Run `record --force` while the session runs, then revive.")
    return [r for r in rows if r["session_id"] not in twice]


def procs_or_end(rows, boot, up_s, began, up_began, first=None):
    """T52: the process list a revive decides by, read until it can be -> the list, or None where the run ends having
    started nothing, the reason said. first: as win_revive has it"""
    P, gap = procs(), float(CFG["retry_gap_s"])
    give_up = time.time() + float(CFG["retry_min"]) * 60
    while not P.ok:
        log(f"revive: {P.why}. It cannot tell which sessions are already running, so it starts nothing now"
            + ("." if DRY else f"; it reads again in {gap:g} s"))
        if DRY or time.time() >= give_up:
            log(f"revive: started nothing: {P.why}" + ("" if DRY else f" for {CFG['retry_min']} min")
                + ". The record is kept as it was. Check what runs "
                + ("" if WIN else "with your terminal multiplexer (tmux ls) ")
                + "before starting anything by hand, then run revive again.")
            if first:
                look_not_made(first, P.why)
            elif not DRY:    # this boot's report says so, and on_done is told (from the review): never last time's
                report = {"started": [], "skipped": [], "failed": [], "needs_you": [], "ended": [], "left_out": [],
                          "cannot_tell": P.why, "at": int(time.time()), "boot": boot_id(), "on_record": len(rows),
                          "began": int(began), "uptime_at_start": int(up_began), "boot_run": boot, "user_up_s": up_s,
                          "boot_wait_s": int(float(CFG["boot_wait_s"]))}
                write_report(report)
                on_done(report)
            return None
        time.sleep(gap)
        P = procs()
    return P


def _revive(boot):
    if boot:      # G3.29: the boot run says it too, in its log, until the person closes the folder
        for line in open_folder_lines():
            log("revive --boot: " + line)
    if not CFG["tmux"]:
        log("revive: tmux is not installed; nothing can be started. Install tmux, then run setup again.")
        return 1
    rows = read_table()["lanes"]
    if starts_nothing():        # G5.36: said already, before anything else; here what it means for this run
        return nothing_started(rows, boot)
    if "--only" not in ARGS:
        for r in standing_screens():
            row = put_back(r, "revive")
            if row is None:
                return 1
            rows = [x for x in rows if x["session_id"] != r["session_id"]] + [row]
            log(f"revive: {display(r)} was on the down list while its waiting screen stood (it never started)"
                + ("; a dry run leaves it there" if DRY else "; it is on the list a revive reads again"))
    want, rows = only_rows(rows)
    if rows is None:
        return 1
    log(f"=== revive v{VERSION} (boot={boot}, dry-run={DRY}) uptime={int(uptime_s())} s, {len(rows)} to look at")
    up_s = user_services_up_s() if boot else None
    if boot:
        log((f"boot run began {int(uptime_s() - up_s)} s after this account's service manager started (it started "
             f"{int(up_s)} s after boot): " if up_s is not None else f"boot run began {int(uptime_s())} s after boot: ")
            + f"this service's own wait of {int(float(CFG['boot_wait_s']))} s (boot_wait_s)")     # G2.67, line 1
        plug = plugin_facts()               # G3.19 (T60), G5.10 (T51): said in the log at each boot; the starts go ahead
        if plug["line"]:
            log(plug["line"])
    rows = not_twice(rows)
    # T52: what runs already is read before anything is started. A read that failed is "cannot tell", never
    # "nothing runs": started on it, a session already running elsewhere would run twice. Nothing is started
    # until a read works; after retry_min of failed reads the run ends having started nothing.
    began, up_began = time.time(), uptime_s()
    P = procs_or_end(rows, boot, up_s, began, up_began)
    if P is None:
        return 1
    held = running_sids(P)
    unlooked = [] if boot or want else down_not_looked_at(held)       # G1.26 (T152), line 6
    # G1.17 (T54), G1.37 (T226): a running Claude whose session file could not be read or gives no id that can be used,
    # and that the record cannot match to a row, may be any recorded session: none of those is started beside it.
    maybe = {r["session_id"] for r in cannot_tell_rows(unread_claudes(P), [r for r in rows if r["session_id"] not in held])}
    EXIT_SIDS[:], HISTORY_SAY[:] = [r["session_id"] for r in rows if r["session_id"] not in held
                                    and not in_skip_folder(r.get("cwd", ""))], [True]
    note = wake_note(boot)
    copied = copies_now(P, held)        # G2.118 (T323)
    todo, report = [], {"started": [], "skipped": [], "failed": [], "needs_you": [], "ended": [], "left_out": []}
    mine_again = set()         # G5.19: tmux sessions an earlier run made for a row, where the session is not running
    hidden = 0                 # G2.56: values a dry run's start lines did not show
    held_back = []             # rows not started because a tmux session of their name is in the way, or unread
    lr = read_report()
    last_failed = lr.get("failed_why") if isinstance(lr, dict) and isinstance(lr.get("failed_why"), dict) else {}
    # Nothing is typed into a session before its login is checked: a session that comes back on another
    # login than it had (possible where sessions on one machine are pinned to accounts) is listed as
    # "needs you" and gets no note, so nothing runs on the wrong account.
    as_if_down = DRY and "--all" in ARGS      # show every start line, as if nothing ran: for checking before a reboot
    for r in rows:
        nm = display(r)
        if in_skip_folder(r.get("cwd", "")):
            # its folder is left alone now: its live process, if any, is not read, so starting it could make a copy.
            # First of all: nothing more of it is read, not even its conversation for an /exit (G1.15; seen with strace).
            log(f"skip  {nm}: " + (f"whether its folder {r['cwd']} is in skip_cwd_prefix could not be read "
                                   f"({SKIP_UNREAD[r['cwd']]})" if r.get("cwd") in SKIP_UNREAD
                                   else "a skip_cwd_prefix folder could not be read (" + "; ".join(
                                       f"{p}: {w}" for p, w in sorted(SKIP_PREFIX_UNREAD.items())) + ")"
                                   if SKIP_PREFIX_UNREAD else "its folder is in skip_cwd_prefix")
                + "; left alone, never started")
            report["left_out"].append(nm)        # not "already running": it is never started at all
            if want:
                return 1
            continue
        if r["session_id"] in held and not as_if_down:
            log(f"skip  {nm}: already running on this machine")
            report["skipped"].append(nm)
            continue
        if r["session_id"] in copied and not as_if_down and want != r["session_id"]:
            log(copied_line(nm, copied[r["session_id"]], r["session_id"]))
            report["skipped"].append(nm)
            if want:
                return 1
            continue
        if r["session_id"] in maybe and not as_if_down:
            # G1.37 (T226): --only too. Two copies of one conversation both act; a session started here by mistake
            # cannot be taken back
            log(f"skip  {nm}: cannot tell whether it is running. " + untold_line(unread_claudes(P)))
            report.setdefault("cannot_tell_rows", []).append(nm)      # T287 (G5.19): not started, never running
            continue
        ex = 0 if as_if_down or want == r["session_id"] else exited_at(r)
        if ex:
            # its owner ended it after the last record saw it running: that is not something to bring back
            log(f"skip  {nm}: its owner ended it with /exit at {time.strftime('%Y-%m-%d %H:%M', time.localtime(ex))}"
                + (f". To bring it back anyway: revive --only {r['session_id']}" if want else ""))
            report["ended"].append(nm)
            if want:
                return 1
            continue
        far = folder_state(r)
        if far:
            # G2.75 (T171): never started in another folder. Held back, it stays on the list a revive reads, and a
            # later revive starts it once its folder is there
            log(f"skip  {nm}: not started: {far}")
            report.setdefault("not_started", {})[nm] = far
            report.setdefault("folder", []).append(nm)
            held_back.append(r)
            continue
        ep = print_run(r)
        if ep:
            log(f"skip  {nm}: its conversation is a print-mode or SDK run (entrypoint {ep}), not a session a person "
                "sits in; it is never started (G2.47). The next record moves it to the down list.")
            report["left_out"].append(nm)
            if want:
                return 1
            continue
        if has_session(r["tmux_socket"], r["tmux_session"]) and not as_if_down and not is_waiting(
                r["tmux_socket"], r["tmux_session"], r["session_id"]):
            # G5.19 (T88): a tmux session of that name is there. One read, three answers. It is never counted as
            # "already running": the session is not running.
            ours = ours_not_started(r)
            if ours:
                mine_again.add((r["tmux_socket"], r["tmux_session"]))     # started there, as in a waiting screen
            else:
                why = in_way_text(r, ours)
                log(f"skip  {nm}: not started: {why}")
                report.setdefault("not_started", {})[nm] = why
                report.setdefault("unread" if ours is None else "in_way", []).append(nm)
                held_back.append(r)
                continue
        again = r.get("not_started_why") or last_failed.get(nm) or ""
        if again and not DRY:      # the person at the terminal knows what this run waits on (T103)
            log(f"trying again {nm}: last time " + again.split(" Next step:")[0])
        log(f"start {nm} ({r['session_id'][:8]}, {r['mode']}, {r.get('model') or 'default model'}) in {r['cwd']}"
            + (f"  [account {r['account']}]" if r.get("account") else "")
            + ("  [pinned login: checked before anything is typed]" if login_print(r) else ""))
        untold_name = "" if CFG.get("start_command") else name_untold(r)
        if untold_name:
            log("  " + untold_name)
        if DRY:
            shown, n_hidden = shown_line(r)
            hidden += n_hidden
            log(f"      tmux {os.path.basename(r['tmux_socket'])}:{r['tmux_session']}   {shown}")
            if "--start-file" in ARGS:      # to the screen only, never to the log: it holds the env_file's values
                print(launch_text(r), end="")
        todo.append(r)
    if DRY:
        if hidden:
            log(NOT_SHOWN_BUT_FILE if "--start-file" in ARGS else NOT_SHOWN)
        say_unlooked(unlooked)
        return 0
    try:        # start files of sessions that are no longer on the record
        on_record = {r["session_id"] + end for r in read_table()["lanes"] for end in (".sh", ".mark")}
        for f in os.listdir(launch_dir()):
            p = os.path.join(launch_dir(), f)
            # G3.28: only start files we wrote, and (G5.19) the marks they left
            if f not in on_record and not start_version(p) and is_ours(p, "mark" if f.endswith(".mark") else "start"):
                os.remove(p)
    except OSError:
        pass
    created, came, note_for = set(mine_again), [], {}
    pending = {r["session_id"]: [r, 0] for r in todo}
    try:
        os.remove(herdr_wait_path())       # G4.10: what an earlier run found about Herdr is not this run's
    except OSError:
        pass
    prog = {"pid": os.getpid(), "boot": boot_id(), "began": int(time.time()), "uptime_at_start": int(uptime_s()),
            "total": len(todo), "back": 0, "done": False, "boot_run": boot, "user_up_s": up_s,
            "boot_wait_s": int(float(CFG["boot_wait_s"])),
            "sessions": {r["session_id"]: {"name": display(r), "state": "waiting",
                                           "place": f"{r['tmux_socket']}:{r['tmux_session']}"} for r in todo}}
    for r in held_back:       # G1.20: the record reads here that this run was to start them, and did not
        prog["sessions"][r["session_id"]] = {"name": display(r), "state": "not_started",
                                             "place": f"{r['tmux_socket']}:{r['tmux_session']}"}
    write_progress(prog)
    show_waiting(todo, created)
    if todo:
        notify(f"Bringing back {len(todo)} session(s). Each one's place says when it is back.")
    ending = []            # waiting screens whose session runs elsewhere: (socket, name, when to end it)

    def end_due(all_now=False):
        for e in list(ending):
            if all_now or time.time() >= e[2]:
                end_waiting_screen(e[0], e[1], e[3])
                ending.remove(e)
    deadline = time.time() + float(CFG["retry_min"]) * 60
    watch_s = (float(CFG["watch_min"]) if boot else min(float(CFG["watch_min"]), 3)) * 60
    if note:                   # spaced notes take longer: the watch lasts until each could have its turn
        watch_s = max(watch_s, len(todo) / max(1, int(float(CFG.get("notes_per_min") or 6))) * (6 if TESTING else 60) + 30)
    w = Watch(note_for, rows)

    def loaded(sid):
        if sid in prog["sessions"]:
            prog["sessions"][sid]["state"] = "loaded"
            write_progress(prog)
    w.on_loaded = loaded
    w.tabs()                   # each tab at once, to its session's waiting screen
    next_try, tries_done, said = 0.0, False, False
    # G2.86 (T218), G2.92 (T257): the watch's clock starts when the last start ends. The line once named the watch
    # alone ("for up to 15 min") while failed starts were still tried for retry_min, and a boot run that said 15
    # minutes looked for 25. Then the line was said only at the end of a pass of the loop below, and the starts are
    # one pass: a long one ended the run with no watching line, or said it after a give-up made in it, and the watch
    # after the last start was cut short (seen 2026-12-18 in the suite under load). Now the line comes when a session
    # first waits, the end of the starts prints the clock time the watch ends, and the run keeps that time.
    watch_until = 0.0
    cannot_tell = ""      # T52: why the last pass started nothing, when its read failed

    inflight = {}          # session id -> (row, when it was started): started, not yet seen up
    at_once = max(1, int(float(CFG.get("starts_at_once") or 1)))

    def say_watching():
        """G2.92 (T257): the watching line, once, as soon as a session waits: in the pass of the starts too, never
        held back to that pass's end. It names no count: the count at the end does that (G2.86, T218)."""
        nonlocal said
        if said:
            return
        left = max(0.0, deadline - time.time()) if pending and not tries_done else 0.0
        log(f"watching the sessions that came up until loaded, for up to {up_to_min(watch_s)} min after the last start "
            "ends" + (f" (failed starts are tried again for up to {up_to_min(left)} min first)" if left else ""))
        said = True

    def up(r, pid):
        sid, nm = r["session_id"], display(r)
        came.append(r)
        child = ("CLAUDE_CODE_CHILD_SESSION PRESENT (BAD: this session does not save its transcript)"
                 if env_facts(pid)["child"] else "child marker absent")
        same = same_login(r, pid)
        if same:
            log(f"  {nm}: up ({child}" + ("; same login as before)" if login_print(r) else ")"))
            report["started"].append(nm)
            if note and not r.get("fresh") and wants_note(r):
                note_for[sid] = note
        elif same is None:
            log(f"needs you  {nm}: it is up, and its environment could not be read, so which login it came back on "
                "is not known. It is idle and nothing was typed. Next step: look at the login it shows.")
            report["needs_you"].append(nm)
        else:
            log(f"needs you  {nm}: it came back on a different login than it had before ({start_fault(r)})"
                ". It is idle and nothing was typed. Next step: look at the login it shows; if that is the right "
                f"one, `record --accept {sid}` makes its row follow it; if not, close it and start it your usual way.")
            report["needs_you"].append(nm)
        pending.pop(sid, None)
        prog["back"] += 1
        prog["sessions"][sid]["state"] = "up"
        write_progress(prog)

    def came_late(sid, r, pid):
        nm = display(r)
        if nm in report["failed"]:          # given up, then back after all: it counts as back, once
            report["failed"].remove(nm)
            report["failed_ids"] = [x for x in report.get("failed_ids", []) if x.get("session_id") != sid]
            log(f"  {nm}: up (came up after it was given up)")
        else:
            log(f"  {nm}: up (came up late)")
        report["started"].append(nm)
        came.append(r)
        if note and same_login(r, pid) and not r.get("fresh") and wants_note(r):
            note_for[sid] = note
        del pending[sid]
        prog["back"] += 1
        prog["sessions"][sid]["state"] = "up"
        write_progress(prog)

    def late_ones():
        """G2.44: a start that was not up at its settle look is looked at in every pass, not only at the next
        retry round, so a session that came up a little late is counted and looked after at once."""
        if not pending:
            return
        P = procs()
        for sid, (r, n) in list(pending.items()):
            if n and sid not in inflight:
                pid = came_up(r, P)
                if pid:
                    came_late(sid, r, pid)

    def no_conversation_late():
        """G2.43: a session with no conversation can take longer than settle_s to say so and end (a Mac whose
        start fetches a login first). It was counted up; it went down. If its own pane, in a tmux session this
        run made, says "No conversation found", it is started new once, as G2.30 does, and counted again."""
        for r in w.take_gone():
            sid, nm = r["session_id"], display(r)
            if r.get("fresh") or CFG.get("start_command") or (r["tmux_socket"], r["tmux_session"]) not in created:
                continue
            if "No conversation found" not in tmux(r["tmux_socket"], "capture-pane", "-p", "-t",
                                                   tgt(r["tmux_socket"], r["tmux_session"]) + ":", timeout=6)[1]:
                continue
            log(f"  {nm}: Claude Code has no conversation for it (it said so only after it was counted up). "
                "Starting it new, with the same name, folder and flags.")
            for k in ("started", "needs_you"):
                if nm in report[k]:
                    report[k].remove(nm)
            if r in came:
                came.remove(r)
            note_for.pop(sid, None)
            w.gone.discard(sid)
            w.gone_at.pop(sid, None)       # started new: not down
            prog["back"] -= 1
            prog["sessions"][sid]["state"] = "starting"
            write_progress(prog)
            r["fresh"] = True
            report.setdefault("fresh", []).append(nm)
            pace()                     # the load gate holds for this start as for every other
            if start_lane(r, created):
                inflight[sid] = (r, time.time())
                planted_pause("new_start_in_flight")      # G2.93 (T258), tests only: the watch ends meanwhile
            else:
                log(f"  {nm}: its new start failed; its tmux session {holds_text(r)}")
                report["failed"].append(nm)

    def start_failed(sid, r):
        """G2.93 (T258): a start not up at its look. A session started new after the run had counted it up (G2.43) had
        left the starts still to try when it came up; it goes back on them, so it is tried again like any failed start,
        and once the tries are over it is given up here, with its next step, as at their end. It once fell into no
        list at all: a KeyError here ended the whole run, and every other session's watch and note with it."""
        pending.setdefault(sid, [r, 0])[1] += 1
        if tries_done:
            give_up(sid, r, pending[sid][1])
            write_progress(prog)
        else:
            log(f"  {display(r)}: not running yet (attempt {pending[sid][1]}); will retry")

    def give_up(sid, r, n):
        # a session not started for the # in its tmux name (T119) was never started: the why of a start
        # that failed (G5.19) is not its why. Its why is the reason its NOT STARTED line gave: kept, so
        # that the census never shows it with none. Its give-up line does not say it twice (the NOT
        # STARTED line stands above) and ends with its own next step
        why = not_asked_why(r) if sid in NOT_ASKED_NOW else not_back_text(r)
        # its own name: the watching line's flag `said` is not this, and a GAVE UP line once cleared that flag
        gave_why = "" if sid in NOT_ASKED_NOW else why
        prog["sessions"].setdefault(sid, {}).update(state="failed", why=why)
        log(f"  {display(r)}: GAVE UP after {n} attempt(s); its tmux session {holds_text(r)}"
            + (f": {gave_why}" if gave_why else "")
            + (f"{' ' if gave_why else '. '}Not started at the last pass: {cannot_tell}" if cannot_tell else "")
            + (NOT_ASKED_NEXT if sid in NOT_ASKED_NOW else ""))
        report["failed"].append(display(r))
        # G2.84 (T209): its id, so that `report` can read later whether it came up after this run ended
        report.setdefault("failed_ids", []).append({"name": display(r), "session_id": sid})
        if why:
            report.setdefault("failed_why", {})[display(r)] = why

    def settle(wait_all=False):
        """Look at the starts in flight whose settle time is over. The waits overlap; the decisions do not."""
        while inflight:
            for sid, (r, t0) in list(inflight.items()):
                if time.time() < t0 + float(CFG["settle_s"]):
                    continue
                del inflight[sid]
                pid = came_up(r)
                if not pid and not r.get("fresh") and not CFG.get("start_command") and "No conversation found" in tmux(
                        r["tmux_socket"], "capture-pane", "-p", "-t", tgt(r["tmux_socket"], r["tmux_session"]) + ":", timeout=6)[1]:
                    # Claude Code keeps no conversation for a session nobody ever wrote in. There is nothing to
                    # resume and nothing to lose: it comes back as a new session with the same name, folder and flags.
                    log(f"  {display(r)}: Claude Code has no conversation for it (nobody ever wrote in it). "
                        "Starting it new, with the same name, folder and flags.")
                    r["fresh"] = True
                    report.setdefault("fresh", []).append(display(r))
                    if start_lane(r, created):
                        inflight[sid] = (r, time.time())
                        continue
                if pid:
                    up(r, pid)
                else:
                    start_failed(sid, r)
            # with many sessions the starts take minutes: the ones already up are looked after meanwhile, and until
            # the watching line is said, a session that came up is looked at within moments (G2.92, T257)
            if time.time() - w.last_look >= (0 if TESTING else 15) or (came and not said and time.time() - w.last_look >= 2):
                late_ones()
                if w.look(came):
                    say_watching()
                no_conversation_late()
            end_due()
            if not wait_all and len(inflight) < at_once:
                return
            if inflight:
                time.sleep(0.2 if TESTING else 1)

    while True:
        if pending and not tries_done and time.time() >= next_try:
            for sid, (r, n) in list(pending.items()):
                if sid in inflight or sid not in pending:
                    continue
                settle()               # at most starts_at_once started and not yet seen up
                nm = display(r)
                # load_max is read again before each start. Its wait comes BEFORE the read: a session started by
                # hand during that wait (up to load_wait_s) is then seen, not started a second time (T52).
                pace()
                if sid in inflight or sid not in pending:
                    continue           # G2.128 (T336): it came up during that wait: counted there, or in flight again
                P = procs()            # taken fresh for each session, right before the decision to start it
                if not P.ok:
                    # T52: a failed read is "cannot tell": nothing is started in this pass, not this one, not the next
                    cannot_tell = P.why
                    log(f"  {P.why}: cannot tell whether {nm} or any other session is already running, so nothing "
                        f"is started in this pass; it tries again in {float(CFG['retry_gap_s']):g} s")
                    break
                cannot_tell = ""
                late = came_up(r, P) if n else None
                if late:
                    came_late(sid, r, late)
                    continue
                if sid in running_sids(P):
                    there = holder_text(sid, P)
                    log(f"  {nm}: something else started it meanwhile ({there}); left alone")
                    report["skipped"].append(nm)
                    report.setdefault("elsewhere", []).append(f"{nm}: {there}")
                    del pending[sid]
                    prog["sessions"][sid].update(state="elsewhere", where=there)
                    write_progress(prog)
                    if is_waiting(r["tmux_socket"], r["tmux_session"], sid):
                        ending.append((r["tmux_socket"], r["tmux_session"], time.time() + (1 if TESTING else 10), sid))
                    continue
                far = folder_state(r)
                if far:
                    # G2.75 (T171): read again right before each start; its folder went while this run waited
                    log(f"  {nm}: not started: {far}")
                    report.setdefault("not_started", {})[nm] = far        # T287 (G5.19): not among the running
                    report.setdefault("folder", []).append(nm)
                    del pending[sid]
                    prog["sessions"][sid].update(state="not_started")
                    write_progress(prog)
                    if is_waiting(r["tmux_socket"], r["tmux_session"], sid):
                        ending.append((r["tmux_socket"], r["tmux_session"], time.time() + (1 if TESTING else 10), sid))
                    continue
                planted_pause("folder_read")        # G2.100 (T285), tests only: the folder goes in this window
                gone_dark = unmatched(unread_claudes(P))
                if gone_dark:
                    # G1.37 (T226): read as freshly as the ids above. A Claude the record cannot match, there now,
                    # may hold this one: it is not started in this run
                    log(f"  {nm}: cannot tell whether it is running. " + untold_line(gone_dark))
                    report.setdefault("cannot_tell_rows", []).append(nm)      # T287 (G5.19): not among the running
                    del pending[sid]
                    prog["sessions"][sid].update(state="cannot_tell")
                    write_progress(prog)
                    if is_waiting(r["tmux_socket"], r["tmux_session"], sid):
                        ending.append((r["tmux_socket"], r["tmux_session"], time.time() + (1 if TESTING else 10), sid))
                    continue
                if (r["tmux_socket"], r["tmux_session"]) in created and not has_session(
                        r["tmux_socket"], r["tmux_session"]):
                    w.reattach(sid)    # its waiting screen was closed: a new session, and its tab attached again
                DECIDED_AT[sid] = P.at      # T261: its start file's look counts what began after this read
                planted_pause("decided")    # tests only: a window between the decision and the start
                if start_lane(r, created):
                    planted_stop("claude_started")
                    inflight[sid] = (r, time.time())
                    report.setdefault("first_start", int(time.time()))
                    report["last_start"] = int(time.time())
                    log(f"  {nm}: started ({len(inflight)} of at most {at_once} not yet seen up)")
                else:
                    pending[sid][1] += 1
                    log(f"  {nm}: not running yet (attempt {pending[sid][1]}); will retry")
                time.sleep(float(CFG["stagger_s"]))
                planted_stop("between")
            settle(wait_all=True)
            next_try = time.time() + float(CFG["retry_gap_s"])
        if not tries_done and (not pending or time.time() >= deadline):
            tries_done = True
            for sid, (r, n) in pending.items():
                give_up(sid, r, n)
            if pending:
                write_progress(prog)
            planted_pause("gave_up")        # G2.92 (T257), tests only: a session comes up in the pass of its give-up
            report.update(at=int(time.time()), boot=boot_id(), on_record=len(rows), began=prog["began"],
                          uptime_at_start=prog["uptime_at_start"], boot_run=boot, user_up_s=up_s,
                          boot_wait_s=prog["boot_wait_s"])
            write_report(report)
            if boot:
                write_marker(time.strftime("%Y-%m-%dT%H:%M:%S") + "\n")
            # T138: outside the window the boot run does nothing any more (its own gate reads the same function), so
            # the person's own whole revive is this boot's revive: with its report written, the record job goes on.
            # Not inside the window (the boot run is still to come, and a session that failed here keeps it); not with
            # --only (the sessions not asked for would leave the list a later revive reads); never over a record
            # file that is not whole (the next record would write over its older copy).
            whole_by_hand = not boot and not DRY and "--only" not in ARGS and not boot_run_can_come()     # G1.26
            if whole_by_hand and record_file_whole():
                write_marker("by hand " + time.strftime("%Y-%m-%dT%H:%M:%S") + "\n")
                whole_by_hand = False
            log(f"revive: {len(report['started'])} started, {len(report['skipped'])} already running, "
                f"{len(report['failed'])} failed, {len(report['needs_you'])} need you" + not_started_count(report)
                + (f", {len(report['left_out'])} never started (print-mode runs, folders left alone)" if report["left_out"] else ""))
            if whole_by_hand:
                log(f"revive: the record file ({TABLE}) could not be read as a record, so this run is not counted as "
                    "this boot's revive: the record job stays skipped and that file is left as it is.")
            say_unlooked(unlooked)
        # the sessions that are up are looked after in every pass, also while another start is being retried
        if inflight:
            settle()
        late_ones()
        waiting = w.look(came)
        no_conversation_late()
        waiting += len(inflight)
        if waiting > len(inflight):
            say_watching()          # G2.92 (T257): a session that came up waits; said before the end of the starts is read
        if prog.get("starts_done") != (tries_done and not inflight):
            prog["starts_done"] = tries_done and not inflight     # G3.6: from here the record runs again
            write_progress(prog)
        if tries_done and not inflight and not watch_until:
            # G2.86 (T218): the watch's clock starts here, at the end of the last start. Its end is written first,
            # so a census read from here names it, then printed
            watch_until = time.time() + watch_s
            prog["watch_until"] = int(watch_until)
            write_progress(prog)
            if waiting:
                log("every start is done; the sessions that came up are watched until loaded, until "
                    f"{time.strftime('%H:%M:%S', time.localtime(watch_until))} at the latest")
        end_due()
        if tries_done and (not waiting or (watch_until and time.time() >= watch_until)):
            break
        # the last sleep ends at the watch's end, so the run keeps the time it printed
        time.sleep(max(0.2, min(1 if TESTING else 10, watch_until - time.time())) if watch_until else (1 if TESTING else 10))
    if inflight:
        # G2.93 (T258): a start still in flight when the watch ends (a session started new late in it) is looked at
        # once more before the count: up, it is counted; not up, it is given up with its next step, never in no list
        settle(wait_all=True)
    end_due(all_now=True)
    down_during = {}

    def went_down(at_count=False):
        """G3.17: each session this run started and that is not running now: down during the restore, with when"""
        P, new = procs(), False
        if not P.ok:       # T53: a failed read says nothing went down
            return False
        for r in came:
            sid = r["session_id"]
            if sid in down_during or came_up(r, P):
                continue
            down_during[sid] = {"name": display(r), "session_id": sid, "at": int(w.gone_at.get(sid) or time.time())}
            new = True
            if not at_count:
                log(f"  {display(r)}: went down while the restore still waits (after the count)")
        if new:
            report["down_during"] = sorted(down_during.values(), key=lambda x: x["at"])
            write_report(report)
    if came:
        report.update(w.count(came))
        report["counted_at"] = int(time.time())
        write_report(report)
        planted_pause("after_count")        # G2.71 (T155), tests only
        went_down(at_count=True)
        AFTER_COUNT[0] = went_down          # looked at again while the run waits for Herdr
    prog.update(done=True, ended=int(time.time()))
    write_progress(prog)
    notify(f"Restore done: {len(report['started'])} session(s) brought back, "
           f"{len(report['failed']) + len(report['needs_you'])} need you")
    w.tabs(last=True)
    if came:
        went_down()
    AFTER_COUNT[0] = None
    report["tabs"] = TAB_LOG
    not_back = not_back_now(report)
    report["exit_code"] = NOT_ALL_BACK if not_back else 0
    report["mono_us"] = int(time.monotonic() * 1e6)     # G3.43 (T159): ordered against the manager's own stamps
    report["whole_run"] = not want      # G3.43 (T159): only a whole revive takes a failed boot run out of the way
    write_report(report)
    if want:
        say_tab(rows[0])
    say_not_back(report, not_back)
    on_done(report)
    return report["exit_code"]


# ---------- revive on Windows (G2.90, T238) ----------
# There is no terminal multiplexer on Windows: each session comes back in a tab of its own, in one Windows Terminal
# window named "tardigrade" (a console window of its own where its wt.exe is not there). Windows Terminal splits its
# own arguments at every ";", so nothing the tool did not write is ever among them: the tab runs `<python> -I
# <this script> launch <session id>`, and `launch` reads the row itself and starts Claude Code with a list.
WIN_KEY = re.compile(r"[0-9A-Za-z][0-9A-Za-z-]{0,63}")
WIN_TAB = "tardigrade"
WIN_QUIET_S = 30        # a tab that has not run `launch` this long after its start: once more, in a console window
WIN_START_S = 300       # a window that runs `launch` and has not started its session this long after it was opened
WIN_GUARD_S = 600       # G1.38's guard: a conversation written this lately may be running out of this account's sight
WIN_BEFORE_BOOT_S = 60  # ... unless it was written before this machine started, by more than this (the clock can be set)
WIN_REFUSED = {"running": "it is already running", "untold": "could not tell whether it is running",
               "folder": "its folder is not there or could not be reached", "skip": "its folder is left alone",
               "program": "the program that starts it was not found", "start": "Windows refused to start its program",
               "row": "its row is not on the record any more", "settings": "the settings file could not be read"}


def win_full(p):
    """a whole path, its drive or share too (Windows takes "\\\\x" for one under the folder's own drive)"""
    return os.path.isabs(p) and (bool(os.path.splitdrive(p)[0]) or os.sep == "/")


def win_env(r=None):
    """The environment of a tab, and, with a row, of its session. A tab takes its environment from Windows Terminal's
    own process, not from the run that asked for it, so `launch` makes it clean itself. Names are upper case: Windows
    holds them without case, so one name never stands there twice."""
    e = {k.upper(): v for k, v in os.environ.items()}
    for k in (CHILD_VARS + " " + UNIT_VARS).split():
        e.pop(k, None)
    if r is None:
        return e
    for k, v in env_file_pairs()[0]:
        e[k.upper()] = v
    if r.get("config_dir"):
        e["CLAUDE_CONFIG_DIR"] = r["config_dir"]
    ok = plain_names(CFG.get("carry_env"))
    for k, v in sorted((r.get("carry_env") or {}).items()):
        if k in ok and SAFE_VALUE.fullmatch(str(v)):
            e[k.upper()] = str(v)
    acct = (plain_names([CFG.get("account_env")]) or [""])[0]
    if acct:
        e.pop(acct.upper(), None)
        if r.get("account") and SAFE_VALUE.fullmatch(str(r["account"])):
            e[acct.upper()] = str(r["account"])
    return e


def npm_claude(cmd):
    """The claude.exe that npm's claude.cmd starts, or "". npm puts the package beside its script; its install script
    copies the native program to this place (read in Claude Code 2.1.353's package). Where that did not run, a text
    file lies there: a program begins with MZ."""
    if os.path.basename(cmd).lower() != "claude.cmd":
        return ""
    p = os.path.join(os.path.dirname(cmd), "node_modules", "@anthropic-ai", "claude-code", "bin", "claude.exe")
    try:
        with open(p, "rb") as f:
            return p if f.read(2) == b"MZ" else ""
    except OSError:
        return ""


def win_program(word, env, key):
    """The program a start line names, as the whole path of an .exe -> (path, "") or (None, why). A bare name is looked
    for in the whole folders of PATH alone, by our own hand: Windows itself looks first in the folder it stands in,
    which would be the session's, and a claude.exe or claude.cmd lying in a project must never run. A .cmd or .bat is
    not started: it runs through cmd.exe, which reads the arguments a second time by rules of its own. Where it is the
    claude.cmd of an npm install, the claude.exe that script starts is started itself (npm_claude)."""
    shown = "a word of the form NAME=value" if "=" in word else f"`{word}`"
    step = (f"Next step: set {key} in {CFG_FILE} to the whole path of claude.exe (Claude Code's own installer puts it at "
            f"{os.path.join(HOME, '.local', 'bin', 'claude.exe')}), then run revive again.")
    if "/" in word or "\\" in word or os.path.splitdrive(word)[0]:
        p = os.path.expanduser(os.path.expandvars(word))
        if not win_full(p):
            return None, f"{key} names {shown}, which is not a whole path. {step}"
        found = [p] if p.lower().endswith((".exe", ".cmd", ".bat")) else [p + ".exe"]
    else:
        folders = [d.strip('"') for d in str(env.get("PATH") or "").split(os.pathsep)]
        ends = ("",) if word.lower().endswith((".exe", ".cmd", ".bat")) else (".exe",)
        found = [os.path.join(d, word + x) for d in folders if d and win_full(d) for x in ends]
        if word.lower() in ("claude", "claude.exe"):
            found.append(os.path.join(HOME, ".local", "bin", "claude.exe"))
        if ends == (".exe",):
            found += [os.path.join(d, word + x) for d in folders if d and win_full(d) for x in (".cmd", ".bat")]
    for p in found:
        if os.path.isfile(p):
            if not p.lower().endswith(".exe"):
                own = npm_claude(p)
                if own:
                    return own, ""
                return None, (f"{shown} is {p}, a script that runs through cmd.exe, which reads a session's words a second "
                              "time: revive does not start this kind of install yet. Next step: if Claude Code's own "
                              f"claude.exe is on this computer too, set {key} in {CFG_FILE} to its whole path, then run "
                              "revive again; if not, start the session yourself, with claude --resume in its folder.")
            return p, ""
    return None, f"{shown} was not found" + (f" in the folders of PATH. {step}" if len(found) != 1 else f". {step}")


def win_line(r, env):
    """The one command that starts this session again, as a list -> (words, "") or (None, why). The order is Linux's
    (claude_words). A line of the person's is split as Windows splits a command line, then filled: a value never
    makes a word more, and {flags} as a word of its own becomes the flags, one word each."""
    vals, tail = fill_values(r), []
    if CFG.get("start_command"):
        key, text = "start_command", CFG["start_command"]
    elif r.get("account") and CFG.get("account_command"):
        key, text = "account_command", CFG["account_command"]
    else:
        key, text = "claude_command", CFG.get("claude_command") or "claude"
    text = str(text).strip()
    if key != "start_command":
        tail = flags_of(r) + name_words(r) + ([] if r.get("fresh") else ["--resume", r["session_id"]])

    def put(m):
        k = m.group(1)
        return subprocess.list2cmdline(flags_of(r)) if k == "flags" else str(vals[k]) if k in vals else m.group(0)
    words = []
    for w in ([text] if os.path.isfile(text) else winapi().split(text) if text else ["claude"]):
        words += flags_of(r) if w == "{flags}" else [re.sub(r"\{(\w+)\}", put, w)]
    prog, why = win_program(words[0], env, key) if words else (None, f"{key} holds no word")
    return (None, why) if prog is None else ([prog] + words[1:] + tail, "")


def win_shown(r):
    """a dry run's start line: the value of each word NAME=value is not shown (G2.56) -> (line, how many hidden)"""
    words, why = win_line(r, win_env(r))
    if words is None:
        return f"cannot be started: {why}", 0
    shown = [re.sub(r"=.*", "=(set)", w, flags=re.S) if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.+", w, re.S) else w
             for w in words]
    return subprocess.list2cmdline(shown), sum(a != b for a, b in zip(words, shown))


def win_conversation(r):
    """This session's conversation file -> ("there", when it was last written), ("none", None), or ("unread", why)"""
    base = os.path.join(r.get("config_dir") or os.path.join(HOME, ".claude"), "projects")
    newest, unread = None, ""
    try:
        folders = os.listdir(base)
    except FileNotFoundError:
        return "none", None
    except OSError as e:
        return "unread", unread_why(e)
    for d in folders:
        try:
            t = os.stat(os.path.join(base, d, r["session_id"] + ".jsonl")).st_mtime
            newest = t if newest is None else max(newest, t)
        except (FileNotFoundError, NotADirectoryError):
            pass
        except OSError as e:
            unread = unread_why(e)
    return ("there", newest) if newest is not None else ("unread", unread) if unread else ("none", None)


def win_unopened(r, P):
    """What this home's own files say of each claude.exe that Windows does not let this run open: an elevated ssh sign-in
    of this account can have started it, and then Claude Code keeps files of its process number in this home. ->
    (the process whose session file names this session, or None; the processes that have a file here and name no
    session: one at its first screens has only a .key file, seen with Claude Code 2.1.353). One with no file here is
    another account's."""
    base = r.get("config_dir") or os.path.join(HOME, ".claude")
    holder, unknown, names = None, [], []
    try:
        names = os.listdir(os.path.join(base, "sessions"))
    except FileNotFoundError:
        pass
    except OSError:
        names = [f"{pid}." for pid in P]    # not read: each of them may have one
    for pid, (_, whose, name) in sorted(P.items()):
        if not is_claude(name) or whose == "mine":
            continue
        sj, state, _ = session_file(pid, base)
        if state == "ok" and sj["sessionId"] == r["session_id"]:
            holder = pid
        elif state == "unread" or state == "absent" and any(n.startswith(f"{pid}.") for n in names):
            unknown.append(pid)
    return holder, unknown


def win_guard(r, P, again=False):
    """-> ("" or why this session is not started now, when that is over or None). G1.38's guard: a claude.exe of this
    account that Windows does not let this account open reads as another's, so a conversation written a moment ago may
    be in use out of sight. One written before this sign-in began is let through only where every claude.exe that
    runs, in any sign-in, was read as this account's own (and so holds no session that starts here): an ssh sign-in
    of this account can have begun before this one and still hold its session, and its claude.exe can be one that
    Windows refuses to open. After a restart (T239): one written before this machine started, by a clear margin, is let
    through too, but only where this home holds no file of a claude.exe that could not be opened. One such file that
    names this session holds it at any age."""
    holder, unknown = win_unopened(r, P)
    if holder is not None:
        return (f"process {holder} is a Claude Code of this home that Windows does not let this run read, and its "
                "session file names this session: it may be in use there. Close it, or go on where it runs; once it "
                "has ended, run revive again", None)
    st, at = win_conversation(r)
    if st == "unread":
        return (f"when its conversation was last written could not be read ({at}), so whether it is in use is not known",
                None)
    if st == "none":
        return "", None
    began, boot, up = winapi().logon_time()[0], boot_id(), uptime_s()
    now = time.time()
    age = now - at
    # the earlier of this boot's start as first read and as read now, the margin off; None where it was not read, and
    # where this sign-in reads as older than the boot: the clock was set since, and then no time tells
    booted = None if boot is None or up is None else min(int(boot), now - up) - WIN_BEFORE_BOOT_S
    if booted is not None and began is not None and began < booted:
        booted = None
    seen_all = not any(is_claude(name) and whose != "mine" for _, whose, name in P.values())
    if (age >= WIN_GUARD_S or (began is not None and at < began and seen_all)
            or (booted is not None and at < booted and not unknown)):
        return "", None
    n, left = max(0, int(age // 60)), max(1, int(-(-(WIN_GUARD_S - max(0.0, age)) // 60)))
    which = ", ".join(map(str, unknown))
    return (f"its conversation was written {n} minute{'' if n == 1 else 's'} ago; it may be running where this account "
            "cannot look"
            + (f" (process {which} is a Claude Code of this home that Windows does not let this run read, and which "
               "session it holds is not known: close it, or sign in where it runs)" if unknown else
               "" if seen_all else " (another Claude Code on this computer could not be read)")
            + (f". This run looks at it once more by itself, not before {left} minute{'' if left == 1 else 's'} from now" if again else
               f". If nobody uses it, run revive again in {left} minute{'' if left == 1 else 's'}; it then starts"),
            min(at, now) + WIN_GUARD_S)


def win_unseen(P):
    """G1.43 (T290): where skip_cwd_prefix is set, no claude.exe is read on Windows, so any that runs may hold any session
    of the record: -> the line that says so, or "". Not those this tool's own starts brought up, known by their marks."""
    if not CFG.get("skip_cwd_prefix"):
        return ""
    try:
        marks = [win_mark(f[:-5]) for f in os.listdir(launch_dir()) if f.endswith(".mark")]
    except OSError:
        marks = []
    ours = {claude_under(m["spawned"], P) for m in marks if m.get("spawned")}
    there = [p for p, (pp, whose, name) in sorted(P.items()) if is_claude(name) and whose != "other" and p not in ours
             and not is_claude(P.get(pp, (0, None, ""))[2])]
    return "" if not there else (
        f"Claude Code runs (process {', '.join(map(str, there))}), and while skip_cwd_prefix is set Tardigrade reads no "
        "Claude Code on Windows, so it may be this session; it is not started beside it. Close that one, or empty "
        "skip_cwd_prefix, then run revive again.")


def win_claim(sid):
    """This start's own claim on a session, held from before the reads that say it does not run until its program ends:
    the mark file's lock, far past its end, so the file reads as before -> its descriptor, or None where another holds
    it. The system frees it with its holder."""
    fd = os.open(mark_path(sid), os.O_RDWR)
    try:
        if msvcrt is not None:
            os.lseek(fd, 1 << 30, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fd
    except OSError as e:
        os.close(fd)
        if e.errno in LOCK_HELD:
            return None
        raise


def win_mark(sid):
    """How far the last start of this session came, by its mark -> {word: number or text}; {} where there is none"""
    out = {}
    try:
        with open(mark_path(sid), encoding="utf-8", errors="replace") as f:
            for line in f:
                w = line.split()
                if len(w) > 1:
                    out[w[0]] = w[1] if w[0] == "refused" else int(w[1]) if w[1].isdigit() else 0
    except OSError:
        pass
    return out


def win_mark_add(sid, text):
    try:
        with open(mark_path(sid), "a", encoding="utf-8", errors="strict", newline="\n") as f:
            f.write(text + "\n")
    except OSError:
        pass


def win_mark_new(sid):
    """A mark of this revive's own, before its first start -> "" or why none could be made"""
    p = mark_path(sid)
    try:
        make_private(launch_dir())
        if os.path.lexists(p):
            if not is_ours(p, "mark"):
                return f"{p} is there and is not Tardigrade's, so it is left as it is"
            fd = win_claim(sid)
            if fd is None:
                return "the window an earlier revive opened for it is still at work"
            os.close(fd)
        write_whole(p, f"start {os.getpid()}\n", 0o600)
        return ""
    except OSError as e:
        return f"its mark could not be written ({e.strerror or e})"


def launch_tab():
    """G2.90 (T238): THE ONE STEP A TAB RUNS ON WINDOWS: `launch <session id>`. It reads the session from the record,
    looks again that it does not run, and starts its Claude Code in this window. Only a revive's own start counts: a
    tab that Windows Terminal opens again by itself later (it can keep its tabs) starts nothing."""
    key = ARGS[0] if ARGS else ""
    if not WIN or not WIN_KEY.fullmatch(key):
        print("launch is the step that revive runs in each tab on Windows; nothing was done. To bring a session back: "
              "revive --only and its name.")
        return 2
    mark = win_mark(key)
    if "start" not in mark or "spawned" in mark or "refused" in mark or not is_ours(mark_path(key), "mark"):
        print("No revive is waiting for this tab, so nothing was started. To bring the session back: revive --only and "
              "its name.")
        return 0
    row = next((r for r in read_table()["lanes"] if r["session_id"] == key), None)

    def no(word, why, fd=None):
        win_mark_add(key, f"refused {word}")
        if fd is not None:
            os.close(fd)
        print(f"Windstorm Tardigrade did not start {display(row) if row else 'this session'}: {why}")
        return win_enter()
    if row is None:
        return no("row", "it is not on the record any more.")
    if starts_nothing():
        return no("settings", starts_nothing())
    winapi().title("".join(c for c in display(row) if c.isprintable()))
    fd = win_claim(key)
    if fd is None:
        return 0        # another window starts it now
    win_mark_add(key, f"reached {os.getpid()}")
    planted_stop("tab_reached")
    planted_pause("tab_reached")
    P = procs()
    if not P.ok:
        return no("untold", f"{P.why}, so it cannot tell whether it runs already. Run revive again in a minute.", fd)
    if in_skip_folder(row.get("cwd", "")):
        return no("skip", "its folder is in skip_cwd_prefix.", fd)
    if key in running_sids(P):
        return no("running", "it is already running.", fd)
    dark = unread_claudes(P)
    if unmatched(dark) or win_unseen(P):
        return no("untold", win_unseen(P) or untold_line(dark), fd)
    holder = win_unopened(row, P)[0]
    if holder is not None:
        return no("untold", f"process {holder} is a Claude Code that Windows does not let this run read, and it may hold "
                  "this session. Close it, then run revive again.", fd)
    far = folder_state(row)
    if far:
        return no("folder", far, fd)
    st, at = win_conversation(row)
    row = dict(row, fresh=st == "none")
    env = win_env(row)
    words, why = win_line(row, env)
    if words is None:
        return no("program", why, fd)
    if row["fresh"]:
        print(f"Claude Code has no conversation for {display(row)} (nobody ever wrote in it): it starts new, with the "
              "same name, folder and flags.", flush=True)
    # Ctrl+C is the session's: it reaches both programs in this window, and this one only waits
    signal.signal(signal.SIGINT, lambda *a: None)
    try:
        p = winapi().start(words, env, "here", row["cwd"])
    except (OSError, ValueError) as e:
        return no("start", f"Windows did not start {words[0]}: {getattr(e, 'strerror', None) or e}.", fd)
    win_mark_add(key, f"spawned {p.pid}")
    rc = p.wait()
    win_mark_add(key, f"ended {rc & 0xFFFFFFFF} {p.pid}")
    os.close(fd)
    if not rc:
        return 0
    print(f"\nClaude Code ended with exit code {rc}; what it said is above.")
    return win_enter()


def win_enter():
    """keeps the window open until the person has read it -> 0; 1 where nobody sits at it"""
    if sys.stdin is None or not sys.stdin.isatty():
        return 1
    print("Press Enter to close this window.", flush=True)
    sys.stdin.readline()
    return 0


def win_open(r, how):
    """Opens this session's window -> "tab" or "console" (what was opened), or raises OSError. Every word is the
    tool's own: its Python, its script, `launch` and the session's id."""
    py = sys.executable
    if os.path.basename(py).lower() == "pythonw.exe":       # it has no window to put a session in
        py = os.path.join(os.path.dirname(py), "python.exe")
    words = [py, "-I", os.path.abspath(__file__), "launch", r["session_id"]]
    local = os.environ.get("LOCALAPPDATA") or ""
    wt = os.path.join(local, "Microsoft", "WindowsApps", "wt.exe")
    if how == "tab" and win_full(local) and os.path.lexists(wt) and not any(";" in w for w in words):
        try:
            winapi().start([wt, "-w", WIN_TAB, "new-tab"] + words, win_env(), "tab", HOME)
            return "tab"
        except OSError as e:
            log(f"  {display(r)}: Windows Terminal could not be started ({e.strerror or e}); it gets a console window")
    winapi().start(words, win_env(), "console", HOME)
    return "console"


def win_state(r, P):
    """How this session's start stands -> "quiet" (its window has not answered), "refused", "starting", "gone" (its
    window's process ended before it started the session), "up" (it runs and has not loaded), "loaded", "down". Read
    from its mark, the process list and its own session file, never from a screen. Where the list could not be read,
    the mark alone says how far the window came."""
    m = win_mark(r["session_id"])
    if "refused" in m:
        return "refused"
    if not m.get("spawned"):
        return "quiet" if not m.get("reached") else "gone" if P.ok and m["reached"] not in P else "starting"
    if not P.ok:
        return "down" if "ended" in m else "up"
    c = claude_under(m["spawned"], P)
    if c:
        sj = session_json(c)
        if sj.get("sessionId") and win_paired(c, sj, P) != "no":
            r["now_id"] = sj["sessionId"]
            return "loaded"
        return "up"
    return "down" if "ended" in m or m["spawned"] not in P else "up"


def win_still_up(r, P):
    """A session that came back new (it had no conversation) has another id, and none before its first question is
    answered: is the program an earlier revive started for this row still running?"""
    m = win_mark(r["session_id"])
    c = claude_under(m["spawned"], P) if m.get("spawned") and "ended" not in m else None
    try:
        return bool(c) and abs(P.made.get(c, 0) - os.stat(mark_path(r["session_id"])).st_mtime) < 30
    except OSError:
        return False


def win_new_id(r, new):
    """a session that started new has an id of its own now: its row follows it, or the next revive would start it again"""
    fd, why = record_lock()
    if why:
        return log(f"  {display(r)}: its row keeps its old session id (the record's lock was not taken: {why}); the next "
                   "record writes it under its new one")
    try:
        t = read_table()
        known = any(x["session_id"] == new for x in t["lanes"])
        t["lanes"] = [dict(x, session_id=new) if x["session_id"] == r["session_id"] else x for x in t["lanes"]
                      if not (known and x["session_id"] == r["session_id"])]
        write_table(t)
    finally:
        record_unlock(fd)


LOOK_AGAIN = []         # a sign-in run's report and the ids of the sessions its ten-minute guard held back: second_look's


def second_look(lock, owner, rc):
    """G5.69 (T239): THE SIGN-IN RUN LOOKS ONCE MORE, when the longest of its ten-minute waits is over: at the sessions
    that guard held back and no other. Never a third time for one sign-in. The wait holds no lock, so a revive by hand
    and the record go on beside it. Each session ends in one of three ways, and the log says which: it is back, it is
    still held back, or it could not be told. -> the exit code of both looks."""
    first, ids = LOOK_AGAIN
    LOOK_AGAIN.clear()
    n = len(ids)
    wait = min(WIN_GUARD_S, max(0.0, first["guarded_until"] - time.time())) + 1
    log(f"revive --boot: {n} session{'' if n == 1 else 's'} held back because {guarded_words({}, n).split(';')[0]}: one "
        f"more look at {time.strftime('%H:%M:%S', time.localtime(time.time() + wait))}, the last for this sign-in")
    time.sleep(wait)
    if path_state(os.path.abspath(__file__))[0] == "none":      # G5.70 (T240): uninstall took it away meanwhile
        return rc
    read_table()
    try:
        took = take_lock(lock, owner)
    except OSError as e:
        return lock_refused(e, lock)
    if took is not True:
        log("revive --boot: the second look was not made (the line above says why); run revive to bring back what was "
            "held back")
        return rc
    try:
        return win_revive(True, first, ids)
    finally:
        free_lock(lock)
        LOOK_AGAIN.clear()


def look_not_made(first, why):
    """G5.69 (T239): the second look ended before it looked at a session. What the first look found stands in the report,
    the sessions it held back among it, with why beside it. on_done is not run again: what it was told still holds.
    -> the run's exit code"""
    n = len(first["guarded"])
    log(f"revive --boot: the second look could not be made ({why}). What the first look found stands, with {n} still held "
        "back. Run revive to look again")
    out = dict(first, second_look=why, exit_code=1)
    out.pop("guarded_until", None)
    out.pop("look_again", None)
    write_report(out)
    return 1


def both_looks(first, report):
    """the first look's report with the second's in the place of what the second looked at again"""
    was = set(first["guarded"])
    out = dict(first)
    out.pop("guarded_until", None)
    out.pop("look_again", None)
    for k, v in report.items():
        if isinstance(v, list) and k != "guarded":
            out[k] = list(first.get(k, [])) + v
        elif k == "not_started":
            continue
        elif isinstance(v, dict):
            out[k] = dict(first.get(k, {}), **v)
        elif k not in ("first_start", "began", "uptime_at_start", "on_record") or k not in first:
            out[k] = v
    out["guarded"] = report.get("guarded", [])
    out["not_started"] = dict({k: v for k, v in first.get("not_started", {}).items() if k not in was},
                              **report.get("not_started", {}))
    return out


def win_revive(boot, first=None, ids=()):
    """G2.90 (T238): a revive on Windows. first: the report of the look before this one, and ids: the sessions it looks
    at again, and no other (second_look)"""
    rows = read_table()["lanes"]
    if starts_nothing():
        return nothing_started(rows, boot, first)
    sess, why = winapi().session_id()
    if not DRY and (sess is None or sess == 0):
        why = ("this run has no desktop (a remote command line or a service), so nobody could see or answer the sessions it "
               "started" if sess == 0 else f"whether this run has a desktop could not be read ({why})")
        log(f"revive: started nothing: {why}. Run revive in a window at the computer itself, or over Remote Desktop.")
        return look_not_made(first, why) if first else 1
    want, rows = only_rows(rows)
    if rows is None:
        return look_not_made(first, "the session named is no longer on the record") if first else 1
    if first:
        rows = [r for r in rows if r["session_id"] in ids]
    log(f"=== revive v{VERSION} (boot={boot}, dry-run={DRY}) uptime={int(uptime_s())} s, {len(rows)} to look at"
        + (" again" if first else ""))
    rows = not_twice(rows)
    began, up_began = time.time(), uptime_s()
    P = procs_or_end(rows, boot, None, began, up_began, first)
    if P is None:
        return 1
    held = running_sids(P)
    unlooked = [] if boot or want else down_not_looked_at(held)
    if boot and not first:
        log(f"this run is the task at your sign-in; that began {int(uptime_s() - window_from_s())} s ago, the task's own wait "
            f"of {int(float(CFG['boot_wait_s']))} s (boot_wait_s) in it" if manager_start()[0] == "read" else
            "this run is the task at your sign-in")
    dark = unread_claudes(P)
    maybe = {r["session_id"] for r in cannot_tell_rows(dark, [r for r in rows if r["session_id"] not in held])}
    EXIT_SIDS[:], HISTORY_SAY[:] = [r["session_id"] for r in rows if r["session_id"] not in held
                                    and not in_skip_folder(r.get("cwd", ""))], [True]
    report = {"started": [], "skipped": [], "failed": [], "needs_you": [], "ended": [], "left_out": []}
    as_if_down = DRY and "--all" in ARGS
    copied = copies_now(P, held)        # G2.118 (T323)
    todo, kept, waits, hidden = [], [], [], 0

    def keep(r, why, key):
        log(f"skip  {display(r)}: not started: {why}")
        report.setdefault("not_started", {})[display(r)] = why
        report.setdefault(key, []).append(display(r))
        kept.append(r)
    for r in rows:
        nm, sid = display(r), r["session_id"]
        if in_skip_folder(r.get("cwd", "")):
            log(f"skip  {nm}: its folder is in skip_cwd_prefix, or whether it is could not be read; left alone, never started")
            report["left_out"].append(nm)
            continue
        if not as_if_down:
            if sid in held or win_still_up(r, P):
                log(f"skip  {nm}: already running on this machine")
                report["skipped"].append(nm)
                continue
            if sid in copied and want != sid:
                log(copied_line(nm, copied[sid], sid))
                report["skipped"].append(nm)
                continue
            if sid in maybe or win_unseen(P):
                log(f"skip  {nm}: cannot tell whether it is running. " + (win_unseen(P) or untold_line(dark)))
                report.setdefault("cannot_tell_rows", []).append(nm)
                continue
            ex = 0 if want == sid else exited_at(r)
            if ex:
                log(f"skip  {nm}: its owner ended it with /exit at {time.strftime('%Y-%m-%d %H:%M', time.localtime(ex))}"
                    + (f". To bring it back anyway: revive --only {sid}" if want else ""))
                report["ended"].append(nm)
                continue
        ep = print_run(r)
        if ep:
            log(f"skip  {nm}: its conversation is a print-mode or SDK run (entrypoint {ep}), not a session a person sits "
                "in; it is never started (G2.47)")
            report["left_out"].append(nm)
            continue
        if not WIN_KEY.fullmatch(sid):
            keep(r, "its session id holds characters Claude Code never writes in one", "odd_id")
            continue
        far = folder_state(r)
        if far:
            keep(r, far, "folder")
            continue
        near, over = ("", None) if as_if_down else win_guard(r, P, boot and not first)
        if near:
            keep(r, near, "guarded")
            report["guarded_until"] = max(report.get("guarded_until") or 0, int(over or 0))
            waits.append(sid)
            continue
        log(f"start {nm} ({sid[:8]}, {r['mode']}, {r.get('model') or 'default model'}) in {r['cwd']}"
            + (f"  [account {r['account']}]" if r.get("account") else ""))
        untold_name = "" if CFG.get("start_command") else name_untold(r)
        if untold_name:
            log("  " + untold_name)
        if DRY:
            shown, n = win_shown(dict(r, fresh=win_conversation(r)[0] == "none"))
            hidden += n
            log(f"      its own tab   {shown}")
            if "--start-file" in ARGS:
                print("      (Windows has no start file: the tab runs " + subprocess.list2cmdline(
                    [sys.executable, "-I", os.path.abspath(__file__), "launch", sid]) + ")")
        todo.append(r)
    if DRY:
        if hidden:
            log(NOT_SHOWN)
        say_unlooked(unlooked)
        return 0
    prog = {"pid": os.getpid(), "made": run_made(), "boot": boot_id(), "began": int(began), "uptime_at_start": int(up_began),
            "total": len(todo), "back": 0, "done": False, "boot_run": boot, "user_up_s": None,
            "boot_wait_s": int(float(CFG["boot_wait_s"])),
            "sessions": {r["session_id"]: {"name": display(r), "state": "waiting", "place": ""} for r in todo}}
    for r in kept:
        prog["sessions"][r["session_id"]] = {"name": display(r), "state": "not_started", "place": ""}
    if boot and not first and waits:        # G3.72 (T325): this run looks at them once more: the census says so meanwhile
        prog.update(held=list(waits), held_until=int(report["guarded_until"]))
    write_progress(prog)
    quiet = float(CFG["settle_s"]) if TESTING else max(WIN_QUIET_S, float(CFG["settle_s"]))
    late = 10 * quiet if TESTING else WIN_START_S
    nap = 0.2 if TESTING else 2
    gave = {}           # session id -> why its start was given up
    flight = {}         # session id -> [row, how its window was opened, when, how it stands]

    def look():
        """One look at every window opened -> how many are still waited for. Each wait has its own end, also where the
        process list cannot be read: a revive that waited for a window without one held its lock for ever."""
        Q = procs()
        for sid, f in flight.items():
            r, how, at, was = f
            if was in ("refused", "failed") or not Q.ok and was not in ("quiet", "starting"):
                continue            # ended, or seen further than the mark alone can say
            now = win_state(r, Q)
            if now != was and now in ("gone", "down"):
                Q = procs()         # the list can be older than the mark: gone only by one read after it
                now = win_state(r, Q)
            if now == "gone":
                now, gave[sid] = "failed", ("its window was closed, or its start step ended, before the session was "
                                            "started")
            elif now == "starting" and time.time() - at >= late:
                now = "late"        # looked at further, waited for no more
            elif now == "quiet" and time.time() - at >= quiet:
                if how == "tab":
                    log(f"  {display(r)}: its tab did not answer in {quiet:g} s; it gets a console window of its own")
                    try:
                        f[1], f[2] = win_open(r, "console"), time.time()
                        continue
                    except OSError as e:
                        log(f"  {display(r)}: no window could be opened ({e.strerror or e})")
                now, gave[sid] = "failed", "its window was opened and never answered"
            if now != was:
                f[3] = now
                prog["sessions"][sid]["state"] = {"quiet": "waiting", "refused": "not_started", "down": "up",
                                                  "late": "failed"}.get(now, now)
                if now == "loaded":
                    log(f"  {display(r)}: loaded")
                    if r["now_id"] != sid:
                        win_new_id(r, r["now_id"])
                elif now == "up":
                    log(f"  {display(r)}: up")
                elif now == "late":
                    log(f"  {display(r)}: its window has not started the session after {late:g} s; not waited for any more")
                write_progress(prog)
        return sum(f[3] in ("quiet", "starting") for f in flight.values())
    cut = ""
    for n, r in enumerate(todo):
        nm, sid = display(r), r["session_id"]
        while look() >= (1 if n == 1 else max(1, int(float(CFG.get("starts_at_once") or 1)))):
            time.sleep(nap)         # the first tab makes the window the others go into
        pace()
        P = procs()
        end = time.time() + float(CFG["retry_min"]) * 60
        while not P.ok and time.time() < end:
            log(f"  {P.why}: cannot tell whether {nm} already runs; it reads again in {float(CFG['retry_gap_s']):g} s")
            time.sleep(float(CFG["retry_gap_s"]))
            P = procs()
        if not P.ok:
            cut = P.why
            for x in todo[n:]:
                keep(x, f"could not tell whether it runs ({P.why})", "cannot_tell_rows")
                prog["sessions"][x["session_id"]]["state"] = "not_started"
            break
        if sid in running_sids(P):
            log(f"  {nm}: something else started it meanwhile; left alone")
            report["skipped"].append(nm)
            prog["sessions"][sid]["state"] = "elsewhere"
            continue
        bad = win_mark_new(sid)
        try:
            how = "" if bad else win_open(r, "tab")
        except OSError as e:
            bad = f"no window could be opened ({e.strerror or e})"
        if bad:
            log(f"  {nm}: not started: {bad}")
            report["failed"].append(nm)
            report.setdefault("failed_why", {})[nm] = bad
            prog["sessions"][sid].update(state="failed", why=bad)
            continue
        report.setdefault("first_start", int(time.time()))
        report["last_start"] = int(time.time())
        flight[sid] = [r, how, time.time(), "quiet"]
        prog["sessions"][sid]["state"] = "starting"
        log(f"  {nm}: " + ("its tab is opened" if how == "tab" else "its console window is opened"))
        time.sleep(float(CFG["stagger_s"]))
    while look():
        time.sleep(nap)
    prog["starts_done"] = True
    watch_s = (float(CFG["watch_min"]) if boot else min(float(CFG["watch_min"]), 3)) * 60
    until = time.time() + watch_s
    prog["watch_until"] = int(until)
    write_progress(prog)
    # G3.6 (T37): from here the record runs again, as on Linux: a session opened by hand during the watch is written down
    if boot or (not want and not boot_run_can_come() and record_file_whole()):
        write_marker(("" if boot else "by hand ") + time.strftime("%Y-%m-%dT%H:%M:%S") + "\n")
    if any(f[3] == "up" for f in flight.values()):
        log((f"all starts but {len(waits)} (held back) are done" if prog.get("held") else "every start is done")
            + "; the sessions that came up are watched until loaded, until "
            f"{time.strftime('%H:%M:%S', time.localtime(until))} at the latest")
    while any(f[3] == "up" for f in flight.values()) and time.time() < until:
        time.sleep(nap)
        look()
    for k in range(4):
        P = procs()
        if P.ok or k == 3:
            break
        time.sleep(float(CFG["retry_gap_s"]))
    came, res = [], {"loaded": [], "not_loaded": [], "down_again": []}
    for sid, (r, how, at, was) in flight.items():
        nm = display(r)
        if was == "late":       # it may have gone on since
            was = win_state(r, P)
            if was == "gone":
                was, gave[sid] = "failed", "its window ended before it started the session"
            elif was == "starting":
                was, gave[sid] = "failed", ("its window " + ("is still at work and " if P.ok else "")
                    + f"has not started the session after {late:g} s"
                    + ("" if P.ok else ", and whether it is still at work could not be read"))
        if was == "refused":
            w = win_mark(sid).get("refused")
            why = WIN_REFUSED.get(w, "its window did not start it")
            log(f"  {nm}: not started: {why}; its window says more")
            if w == "running":
                report["skipped"].append(nm)
            elif w in ("program", "start", "row", "settings"):
                report["failed"].append(nm)
                report.setdefault("failed_why", {})[nm] = why
            else:
                report.setdefault("not_started", {})[nm] = why
                report.setdefault({"folder": "folder", "skip": "left_out"}.get(w, "cannot_tell_rows"), []).append(nm)
        elif was == "failed":
            why = gave[sid]
            log(f"  {nm}: GAVE UP: {why}. Next step: run revive again, with --only and its name.")
            report["failed"].append(nm)
            report.setdefault("failed_ids", []).append({"name": nm, "session_id": sid})
            report.setdefault("failed_why", {})[nm] = why
        else:
            came.append(r)
            report["started"].append(nm)
            if P.ok:
                st = win_state(r, P)
                res["loaded" if st == "loaded" else "down_again" if st == "down" else "not_loaded"].append(nm)
    prog.update(back=len(came), done=True, ended=int(time.time()))
    write_progress(prog)
    report.update(at=int(time.time()), boot=boot_id(), on_record=len(rows), began=int(began),
                  uptime_at_start=int(up_began), boot_run=boot, user_up_s=None, boot_wait_s=prog["boot_wait_s"],
                  whole_run=not want)
    if prog.get("held"):
        report["look_again"] = int(max(prog["held_until"], time.time()) + 1)
    log(f"revive: {len(came)} started, {len(report['skipped'])} already running, {len(report['failed'])} failed"
        + not_started_count(report)
        + (f", {len(report['left_out'])} never started (print-mode runs, folders left alone)" if report["left_out"] else ""))
    if came:
        report.update(res, counted_at=int(time.time()))
        # G3.17 (T46): the census names each until it runs again, as on Linux
        report["down_during"] = [{"name": display(r), "session_id": r["session_id"], "at": int(time.time())} for r in came
                                 if display(r) in res["down_again"]]
        if not P.ok:
            report["cannot_tell"] = P.why
            log(f"  count: cannot tell which of the {len(came)} started sessions are up ({P.why}); none is counted")
        else:
            log(f"count: started={len(came)} LOADED={len(res['loaded'])} UP-NOT-LOADED={len(res['not_loaded'])} "
                f"DOWN={len(res['down_again'])}")
        home = os.path.normcase(os.path.realpath(HOME))
        for r in came:
            nm = display(r)
            if nm in res["not_loaded"]:
                log(f"  UP-NOT-LOADED {nm}: " + (
                    "Claude Code asks whether you trust this folder (it asks at every start in the home folder): open "
                    "its tab and answer" if os.path.normcase(os.path.realpath(r["cwd"])) == home else
                    "its window is open and it has not loaded (a question on its screen?): look at it"))
            elif nm in res["down_again"]:
                rc = win_mark(r["session_id"]).get("ended")
                log(f"  DOWN {nm}: it started and ended again"
                    + (f" with exit code {rc}; its window says why" if rc else ""))
    say_unlooked(unlooked)
    if first:
        back, held_back = len(report["started"]) + len(report["skipped"]), len(report.get("guarded", []))
        ended = len(ids) - len(rows) + len(report["ended"])
        rest = len(ids) - back - held_back - ended
        log(f"revive --boot: the second look is done: {back} back, {held_back} still held back (the line of each says why)"
            + (f", {ended} ended by its owner or off the record since" if ended else "")
            + (f", {rest} not started for another reason or could not be told (the line of each says why)" if rest else "")
            + (". Run revive to look again" if held_back or rest else ""))
        report = both_looks(first, report)
    elif boot and report.get("guarded_until"):
        LOOK_AGAIN[:] = [report, waits]
    not_back = not_back_now(report)
    report["exit_code"] = NOT_ALL_BACK if not_back or cut else 0
    write_report(report)
    for nm, why in not_back:
        if nm:
            log(f"revive: exit code {NOT_ALL_BACK}: {nm} is not running: {report.get('failed_why', {}).get(nm, why)}")
    on_done(report)
    return report["exit_code"]


NOT_ALL_BACK = 10      # G2.63 (T121): no other outcome of a revive ends with it; systemd 255 names no code from 8 to 63


def not_back_now(report):
    """G2.63 (T121): each session this run set out to bring back that is not running at its end, with a short why.
    Empty where every one runs: a session with a question open on its screen runs, and so does one that needs you."""
    gone = list(report.get("down_again", []))
    out = [(nm, "gave up (its GAVE UP line above says why)") for nm in report.get("failed", [])]
    out += [(nm, "it started and ended again (its DOWN line above says why)") for nm in gone]
    out += [(d["name"], "it came up and went down while the restore still waited") for d in report.get("down_during", [])
            if d["name"] not in gone]
    if report.get("cannot_tell"):
        out.append(("", report["cannot_tell"]))
    return out


def say_not_back(report, not_back):
    """G2.63 (T121): the run's last lines, where it ends with NOT_ALL_BACK: each session not back, and the way to
    let one go that will never start (its folder or its conversation gone)"""
    if not not_back:
        return
    named = [(nm, why) for nm, why in not_back if nm]
    if named:
        log(f"revive: exit code {NOT_ALL_BACK}: {len(named)} of the sessions it set out to bring back "
            f"{'is' if len(named) == 1 else 'are'} not running now:")
        for nm, why in named:
            log(f"  {nm}: {why}")
    if report.get("cannot_tell"):
        log(f"revive: exit code {NOT_ALL_BACK}: the count could not tell which of the started sessions run "
            f"({report['cannot_tell']}); none is counted as back. Run tardigrade census in a minute.")
    if named:
        # rule of T110: no backtick, and each command alone on a line of its own. This line is printed right after a
        # run in which sessions were not seen back and is the one most often handed on: inside a shell's double
        # quotes a backtick would run the force step, which lets go every session that is not running
        # the force step is the real line (own_line), as setup's steps are; the only-NAME step carries a value the
        # person gives, so it is plain words in the sentence, never a line with a placeholder to paste
        # G1.21 (T112): the step is the one that works at the revive's end: the force word while a session runs,
        # let-go where none runs, and neither as a line where whether one runs could not be read
        mine, _, _ = live()
        if any(not x.ok for x in PROCS_NOW + PANES_NOW):
            log("revive: a session that will not come back (its folder or its conversation is gone) is let go with the "
                "record command's force word while another session runs, or with the let-go command where none runs; "
                "whether one runs now could not be read, so run tardigrade census first. revive --only with the "
                "session's name then brings one back from there.")
            return
        runs = bool(sessions_running(mine))
        log("revive: a session that will not come back (its folder or its conversation is gone) is let go with the "
            + ("record command's force word, which moves every session that is not running to the down list while "
               "another session runs, as one does now" if runs else
               "let-go command, which moves every recorded session to the down list where no session runs, as none "
               "does now")
            + " (the command is on the next line); revive --only with the session's name then brings one back from there.")
        log(own_line("record --force" if runs else "let-go"), bare=True)


def say_tab(r):
    """G4.8: `revive --only` says what it did about the session's tab"""
    if not r.get("herdr_tab"):
        log(f"revive --only {display(r)}: tab: none on the record for this session")
        return
    if not (CFG["herdr"] and CFG["herdr_tabs"]):
        log(f"revive --only {display(r)}: tab: Herdr tabs are not set up here; nothing done")
        return
    said = [x.split(": ", 1)[1] for x in TAB_LOG["attached"] if x.startswith(display(r) + ": ")]
    left = [x.split(": ", 1)[1] for x in TAB_LOG["not"] if x.startswith(display(r) + ": ")]
    if said:
        log(f"revive --only {display(r)}: tab: " + ("already there" if said[0] == "already there" else f"attached, {said[0]}"))
    elif left:
        log(f"revive --only {display(r)}: tab: not attached: {left[0]}")
    else:
        log(f"revive --only {display(r)}: tab: not attached (Herdr did not answer, or its tmux session is not there)")


# why a session was held back, by the list of a revive's report that names it -> its words in the count (G5.19). Every
# such list stands here: one that does not is a session no last line and no on_done speaks of, and a test fails on it.
NOT_STARTED = {"in_way": "a tmux session of that name is in the way", "unread": "its tmux session could not be read",
               "cannot_tell_rows": "could not tell whether it is running",
               "folder": "its folder is not there or could not be reached",
               "odd_id": "its session id is not one Claude Code writes",
               "guarded": ""}       # its words hold the wait: guarded_words


def guarded_words(rep, n):
    """the ten-minute guard's words in the count: what to do, and from when on (T238); while the sign-in run is to look
    at them once more by itself, that and when (G3.72, T325)"""
    at = float(rep.get("look_again") or 0)
    if at + HELD_LATE_S > time.time():
        return (("it" if n == 1 else "they") + f" may be in use; this run looks at {'it' if n == 1 else 'them'} once more at "
                f"{time.strftime('%H:%M', time.localtime(at))}, nothing to do until then")
    left = -(-((rep.get("guarded_until") or 0) - time.time()) // 60)
    return (("it" if n == 1 else "they") + " may be in use; run revive again"
            + (f" in {int(left)} minute{'' if left == 1 else 's'}" if left > 0 else ""))


def not_started_count(rep):
    """G5.19 (T88): a session that was not started is counted as that, never among the ones already running.
    T287: the revive's own hold-backs too (it could not tell whether the session is running; its folder is not there or
    could not be reached), each with its reason. T238: every reason there is, from one table"""
    return "".join(f", {len(rep[k])} not started: {words or guarded_words(rep, len(rep[k]))}"
                   for k, words in NOT_STARTED.items() if rep.get(k))


def on_done(report):
    """G2.38: with on_done set, that command is run once a restore ends, with the counts, so a person or a
    program is told instead of having to look. The counts are in its {placeholders} and in TARDIGRADE_* variables."""
    cmd = str(CFG.get("on_done") or "")
    if not cmd:
        return
    counts = {"started": len(report.get("started", [])), "loaded": len(report.get("loaded", [])),
              "not_loaded": len(report.get("not_loaded", [])), "down": len(report.get("down_again", [])),
              "failed": len(report.get("failed", [])), "needs_you": len(report.get("needs_you", [])),
              "not_started": "unknown" if report.get("nothing_started") else sum(len(report.get(k) or [])
                                                                                 for k in NOT_STARTED)}
    if report.get("cannot_tell") or report.get("nothing_started"):      # T53: no count was taken: no number stands for it
        counts.update(loaded="unknown", not_loaded="unknown", down="unknown")
    no_herdr = int((report.get("tabs") or {}).get("herdr_not_running") or 0)      # G4.10
    line = cmd.replace("{herdr_tabs_not_attached}", str(no_herdr))
    for k, v in counts.items():
        line = line.replace("{" + k + "}", str(v))
    env = win_env() if WIN else server_env()
    env.update({"TARDIGRADE_" + k.upper(): str(v) for k, v in counts.items()})
    env["TARDIGRADE_HERDR_TABS_NOT_ATTACHED"] = str(no_herdr)
    if report.get("cannot_tell"):
        env["TARDIGRADE_CANNOT_TELL"] = str(report["cannot_tell"])
    rc = winapi().shell(line, env) if WIN else run(["/bin/sh", "-c", line], timeout=60, env=env)[0]
    log(f"on_done ran (exit {rc}): " + ", ".join(f"{v} {k.replace('_', ' ').replace('needs', 'need')}"
                                                 for k, v in counts.items())
        + (f"; Herdr is not running: {no_herdr} tab(s) not attached" if no_herdr else ""))


def notify(text):
    """A desktop note, when there is a desktop, and a Herdr notification where Herdr is up; never an error.
    A boot service has no desktop of its own: the env_file's display and bus are used (G2.17, G2.33)."""
    if WIN:
        return
    try:
        e = dict(os.environ)
        e.update(dict(env_file_pairs()[0]))
        if MAC:
            run(["osascript", "-e", f'display notification "{text}" with title "Windstorm Tardigrade"'], timeout=5)
        elif shutil.which("notify-send", path=e.get("PATH")) and (e.get("DISPLAY") or e.get("WAYLAND_DISPLAY")):
            run(["notify-send", "Windstorm Tardigrade", text], timeout=5, env=e)
    except Exception:
        pass
    try:
        if CFG["herdr"] and CFG["herdr_tabs"] and herdr_up():
            herdr("notification", "show", "Windstorm Tardigrade", "--body", text, "--sound", "none", timeout=10)
    except Exception:
        pass


def q_target(name):
    """`=name` (tmux: exactly this session), always inside single quotes. Unquoted, zsh takes a word that
    begins with = for the path of a command and refuses the line."""
    return "'=" + semi_kept(name).replace("'", "'\\''") + "'"     # T131: a last ; with its backslash


TAB_LOG = {"attached": [], "not": []}     # what this run did about each tab, for `report` (G3.8)
HERDR_DOWN = {}                            # G4.10: when this run found Herdr not running, and how many tabs wait
AFTER_COUNT = [None]                       # G3.17: a look for sessions gone, while the run waits after its count


def herdr_wait_path():
    return os.path.join(STATE, "herdr-wait.json")


def herdr_missing(n):
    """G4.10: a restore whose record has tabs says so as soon as it finds Herdr not running, and census can
    read it. Tardigrade never starts Herdr itself: the tabs are attached when Herdr appears."""
    first = not HERDR_DOWN.get("since")
    HERDR_DOWN.update(tabs=n, since=HERDR_DOWN.get("since") or int(time.time()))
    if first:
        log(f"Herdr is not running: {n} tab(s) wait for it (up to {float(CFG['attach_wait_min']):g} minutes after "
            "the sessions have loaded); Tardigrade does not start Herdr")
    try:
        write_json(herdr_wait_path(), {"tabs": n, "since": HERDR_DOWN["since"], "pid": os.getpid(), "boot": boot_id()})
    except OSError:
        pass


def herdr_back():
    """G4.10: Herdr came up during the run: say so, and census stops saying it is not running"""
    if HERDR_DOWN.get("since"):
        log(f"herdr: its server is up now ({ago(time.time() - HERDR_DOWN['since'])} after it was found not running); "
            "attaching the tabs")
        HERDR_DOWN.clear()
    try:
        os.remove(herdr_wait_path())
    except OSError:
        pass


def herdr_wait_now():
    """census (G4.10): {"tabs": N, "running": the restore still waits for it, "asked": Herdr was asked just now}
    while this boot's restore found Herdr not running and it is still not, else {}. G4.11 (T94): "is not running"
    is said only from Herdr's own answer at this moment. With the Herdr settings off here nothing is asked, and
    "asked" is False: the words then say what the restore read and when, not what is so now."""
    w = read_json(herdr_wait_path(), {})
    if not isinstance(w, dict) or w.get("boot") != boot_id() or not int(w.get("tabs") or 0):
        return {}
    asked = bool(CFG["herdr"] and CFG["herdr_tabs"])
    if asked and herdr_up():
        return {}
    return {"tabs": int(w["tabs"]), "since": int(w.get("since") or 0), "running": alive(int(w.get("pid") or 0)),
            "asked": asked}


MADE = {}      # workspace label -> what this run made again: {"ws", "tab", "pane", "used"}


def idle_shell(pane):
    """(the pane holds an idle shell with nothing typed after its prompt, why not)"""
    pi = (herdr("pane", "process-info", "--pane", pane) or {}).get("process_info") or {}
    fg = pi.get("foreground_processes") or []
    if not (len(fg) == 1 and fg[0].get("pid") == pi.get("shell_pid")):
        return False, "it is running something else"
    rc, out = run([CFG["herdr"], "pane", "read", pane, "--source", "visible"], timeout=40)
    last = [ln for ln in cut_lines(out) if ln.strip()][-1:] or [""]
    if not re.search(r"[$%#❯]\s*$", last[0]):
        return False, "it has text typed after the prompt"
    return True, ""


def place_in_lost_workspace(r):
    """G4.5, G4.7: a session whose workspace is gone. Its workspace is made again under its old label, once
    per run, not focused. The tab a new workspace comes with is used for the first session placed there,
    if it holds an idle shell within 10 s (its shell may still be starting), so no blank tab is left;
    otherwise a new tab is made and that one is left as it is. Only if the workspace cannot be made: herdr_default_workspace. Returns (pane, what)."""
    lab = r.get("herdr_workspace") or ""
    far = folder_state(r) if lab and lab not in MADE else ""
    if far:
        # G2.100 (T285): its workspace is never made again in the home folder; a later session of it may make it
        log(f"herdr: workspace '{lab}' was gone; not made again for {display(r)}: {far}")
    elif lab and lab not in MADE:
        res = herdr("workspace", "create", "--label", lab, "--cwd", r["cwd"], "--no-focus") or {}
        wid = (res.get("workspace") or {}).get("workspace_id")
        MADE[lab] = {"ws": wid, "tab": (res.get("tab") or {}).get("tab_id"),
                     "pane": (res.get("root_pane") or {}).get("pane_id"), "used": False} if wid else None
        log(f"herdr: workspace '{lab}' was gone; " + ("made again under its old name" if wid else "could NOT be made again"))
    m = MADE.get(lab)
    if m and not m["used"] and m["tab"] and m["pane"]:
        m["used"] = True
        ok, why = idle_shell(m["pane"])
        # T34: the pane was made a moment ago and its shell may still be starting; give it up to 10 s to show
        # an idle prompt before it is called "not blank" (a real Mac left a blank tab when it was looked at at once)
        end = time.time() + 10
        while not ok and time.time() < end:
            time.sleep(0.5)
            ok, why = idle_shell(m["pane"])
        if ok:
            herdr("tab", "rename", m["tab"], r["herdr_tab"])
            return m["pane"], f"tab '{r['herdr_tab']}' in workspace '{lab}', made again"
        log(f"herdr {display(r)}: the first tab of the workspace made again is not blank ({why}); left as it is")
    wid = m["ws"] if m else None
    where_ = f"workspace '{lab}', made again"
    if not wid and CFG.get("herdr_default_workspace"):
        dl = [w for w in (herdr("workspace", "list") or {}).get("workspaces", [])
              if clean_label(w.get("label")) == CFG["herdr_default_workspace"]]
        wid = dl[0]["workspace_id"] if dl else None
        where_ = f"the default workspace '{CFG['herdr_default_workspace']}'"
    if not wid:
        return None, ""
    res = herdr("tab", "create", "--workspace", wid, "--label", r["herdr_tab"], "--no-focus") or {}
    return (res.get("root_pane") or {}).get("pane_id"), f"new tab '{r['herdr_tab']}' in {where_}"


def attach_tabs(rows, wait=True):
    """Herdr only: put each revived session back in the tab that carries its label. The one thing typed
    into a Herdr pane is the `tmux attach` for that session, and only when the pane holds an idle shell
    with nothing typed after its prompt."""
    want = [r for r in rows if r.get("herdr_tab")]
    done = set()           # the sessions whose tab needs nothing more in this run
    if not want or not CFG["herdr"] or not CFG["herdr_tabs"]:
        return done
    end = time.time() + (float(CFG["attach_wait_min"]) * 60 if wait else 0)
    while not herdr_up():
        herdr_missing(len([r for r in want if has_session(r["tmux_socket"], r["tmux_session"])]) or len(want))
        if time.time() > end:
            log("herdr: its server never came up; tabs left as they are")
            TAB_LOG["herdr_not_running"] = HERDR_DOWN.get("tabs", len(want))
            return done
        if AFTER_COUNT[0]:
            AFTER_COUNT[0]()
        time.sleep(1 if TESTING else 30)
    herdr_back()
    pl, tl, wl = herdr("pane", "list"), herdr("tab", "list") or {}, herdr("workspace", "list") or {}
    tabs, pns, typed = tl.get("tabs", []), (pl or {}).get("panes", []), []
    for r in want:
        sock, s = r["tmux_socket"], r["tmux_session"]
        if not has_session(sock, s):
            continue
        att = f"env -u TMUX {shlex.quote(CFG['tmux'])} -S {shlex.quote(sock)} attach -t {q_target(s)}"
        cand = [t for t in tabs if clean_label(t.get("label")) == r["herdr_tab"]]
        ws = [w for w in wl.get("workspaces", []) if clean_label(w.get("label")) == r.get("herdr_workspace")]
        if ws:
            cand = [t for t in cand if t.get("workspace_id") == ws[0]["workspace_id"]] or cand
        if not cand:
            if ws:
                res = herdr("tab", "create", "--workspace", ws[0]["workspace_id"], "--label", r["herdr_tab"], "--no-focus")
                pane, what = ((res or {}).get("root_pane") or {}).get("pane_id"), f"new tab '{r['herdr_tab']}'"
            else:
                pane, what = place_in_lost_workspace(r)
            done.add(r["session_id"])
            if not pane:
                log(f"herdr {display(r)}: no tab '{r['herdr_tab']}', and its workspace '{r.get('herdr_workspace')}' "
                    "is gone and could not be made again; it runs in tmux with no tab")
                TAB_LOG["not"].append(f"{display(r)}: its workspace is gone and could not be made again")
                continue
            time.sleep(0 if TESTING else 2)
            herdr("pane", "run", pane, att)
            typed.append((r, what))
            continue
        tp = [p for p in pns if p.get("tab_id") == cand[0]["tab_id"]]
        if not tp:
            continue
        pid = tp[0]["pane_id"]
        pi = (herdr("pane", "process-info", "--pane", pid) or {}).get("process_info") or {}
        fg = pi.get("foreground_processes") or []
        done.add(r["session_id"])           # from here on, whatever happens, the tab is done for this run
        if any(attach_of(p.get("argv")) == (sock, s) for p in fg):
            TAB_LOG["attached"].append(f"{display(r)}: already there")
            continue
        ok, why = idle_shell(pid)
        if not ok:
            why = why.replace('it is ', 'is ').replace('it has ', 'has ')
            log(f"herdr {display(r)}: its tab {why}; left alone")
            TAB_LOG["not"].append(f"{display(r)}: its tab {why}; left alone")
            continue
        herdr("pane", "run", pid, att)
        typed.append((r, f"tab '{r['herdr_tab']}'"))
    if typed:
        time.sleep(0 if TESTING else 4)      # then look: did a window really attach to the session?
    for r, what in typed:
        n = tmux(r["tmux_socket"], "display", "-p", "-t", tgt(r["tmux_socket"], r["tmux_session"]) + ":", "#{session_attached}")[1].strip()
        if n.isdigit() and int(n) > 0:
            log(f"herdr {display(r)}: {what} re-attached")
            TAB_LOG["attached"].append(f"{display(r)}: {what}")
        else:
            log(f"herdr {display(r)}: the attach was typed into its {what}, but nothing is attached to the "
                "session yet; look at that tab")
            TAB_LOG["not"].append(f"{display(r)}: typed into its {what}, nothing attached yet")
    return done


# ---------- census ----------
def census_data():
    mine, others, helpers = live(with_launch=False)
    bad = [x.why for x in PROCS_NOW + PANES_NOW if not x.ok]
    # G5.61 (T202): where this machine's start could not be read, whether a restore runs now and what this boot's
    # revive did cannot be told, so neither can which sessions are down: the cannot-tell form, with no uptime
    bad += [start_unread()[0]] if start_unread()[0] else []
    if bad:     # T53: a failed read gives no count at all: "down" read off a failed read gets sessions started twice
        return {"cannot_tell": "; ".join(bad), "uptime_s": uptime_s(), "record_not_written": record_not_written()}
    table = read_table()
    live_ids = {r["session_id"] for r in mine}
    for r in mine if WIN else ():       # G3.60 (T241): no pane to read there. In the home folder Claude Code asks whether
        if r["status"] == "starting" and os.path.normcase(r["cwd"]) == os.path.normcase(HOME):     # to trust it at every start
            r["status"] = "trust?"
    held_now = running_sids(PROCS_NOW[0])  # a print-mode run still running is a helper now, not down (T43)
    down = [dict(r, ended="exit") if exited_at(r) else dict(r, ended="print-run") if print_run(r) else r
            for r in table["lanes"] if r["session_id"] not in live_ids and not in_skip_folder(r.get("cwd", ""))
            and r["session_id"] not in held_now]
    coming = [r for r in down if r.get("tmux_session") and is_waiting(r["tmux_socket"], r["tmux_session"], r["session_id"])]
    down = [r for r in down if r not in coming]
    # G1.17 (T54): a row that may be a running Claude whose session file could not be read is not said to be down
    cannot_tell = cannot_tell_rows(UNREAD_NOW, [r for r in down if not r.get("ended")])
    down = [r for r in down if r not in cannot_tell]
    # G2.89 (T234): a row the record kept because it could not tell whether this boot's revive ran is not said to be
    # down: it has a section of its own
    untold = [r for r in down if r.get("untold_since") and not r.get("ended")]
    down = [r for r in down if r not in untold]
    listed = [r for r in table["down"] if r["session_id"] not in live_ids and not in_skip_folder(r.get("cwd", ""))]
    # G5.72 (T247): a session on the down list (an older record moved it there) whose own waiting screen stands never
    # started: it is named by its screen, with the step that starts it, never as down
    standing = [r for r in listed if r.get("tmux_session") and r.get("ended") not in ("exit", "print-run")
                and is_waiting(r["tmux_socket"], r["tmux_session"], r["session_id"])]
    coming += standing
    going = restore_now()
    # G5.76 (T275): None where the progress file could not be read: its screens are neither stopped nor coming back
    told = going is not None
    stopped = [] if going or not told else coming        # a waiting screen left by a restore that is no longer running
    coming = coming if going or not told else []
    progress_unread = "" if told else progress_read()[2] or RUN_UNSURE[0]
    down += [r for r in listed if r not in standing]
    # G3.16: a session started new under a new id (Claude Code had no conversation for it) runs in its old tmux
    # session, under its old name. Its old id is not down: the lane is up, and the next record takes the new id.
    taken = {(r.get("tmux_socket"), r.get("tmux_session")): r for r in mine if r.get("tmux_session")}
    replaced = []
    for r in down:
        now_r = taken.get((r.get("tmux_socket"), r.get("tmux_session")))
        if now_r and not r.get("ended") and now_r.get("name") == r.get("name"):
            replaced.append({"name": display(r), "was": r["session_id"], "now": now_r["session_id"]})
    gone_ids = {x["was"] for x in replaced}
    down = [r for r in down if r["session_id"] not in gone_ids]
    # G1.46 (T318): a session nobody ever wrote in is started new, with no id on its command line, and at Claude Code's
    # first question it has written no session file: nothing names it but this tool's own start mark. Up, never down
    not_loaded = [r for r in down if WIN and not r.get("ended") and win_still_up(r, PROCS_NOW[0])]
    down = [r for r in down if r not in not_loaded]
    held_ids, held_look = held_back_now()       # G3.72 (T325): not running, and not for the person to start or let go now
    held_back = [r for r in down if r["session_id"] in held_ids and not r.get("ended")]
    down = [r for r in down if r not in held_back]
    # G2.75 (T171): read now. A down session whose folder is not there, or could not be reached, says so
    down = [dict(r, folder_why=folder_state(r)) if not r.get("ended") else r for r in down]
    # A name is not an identity (G3.7): a name that more than one session carries, running or on the record,
    # and a session started by hand, under the name of one the last restore was bringing back, after it began.
    ids_by_name = {}
    for r in mine + table["lanes"] + table["down"]:
        if r.get("name") and r["session_id"] not in gone_ids:
            ids_by_name.setdefault(r["name"], set()).add(r["session_id"])
    same_name = {n: sorted(i) for n, i in ids_by_name.items() if len(i) > 1}
    pr = progress_read()[1]     # G5.76 (T275): {} where it could not be read; the census says that once (restore_unread)
    # By hand means: the name of one coming back, but none of their ids, and not in a tmux session the restore
    # itself made (it starts a session new there, under a new id, when Claude Code has no conversation for it).
    # Two sessions can share a name, so a name maps to all the ids coming back under it.
    back = (pr.get("sessions") or {}) if isinstance(pr, dict) else {}
    coming_names, places = {}, {v.get("place") for v in back.values() if isinstance(v, dict)}
    for k, v in back.items():
        if isinstance(v, dict):
            coming_names.setdefault(v.get("name"), []).append(k)
    for r in mine:
        sids = coming_names.get(r["name"]) or []
        if sids and r["session_id"] not in sids and f"{r.get('tmux_socket')}:{r.get('tmux_session')}" not in places \
                and r.get("started_at", 0) >= int(pr.get("began") or 0) > 0:
            # G3.79 (T375): Windows has no tmux place. The start marks name the programs the restore started for this name:
            # one of them is never by hand, and where a mark names none that runs, nothing is said
            ours = [claude_under(win_mark(k).get("spawned") or -1, PROCS_NOW[0]) for k in sids] if WIN else []
            if r["pid"] not in ours and None not in ours:
                r["by_hand"] = sids[0]
    on_record = {r["session_id"] for r in table["lanes"]}
    rec_at = int(table.get("recorded_at") or 0)
    not_kept = []
    waits = record_waits()      # T138: then the next record takes nothing, and a record run by hand is skipped too
    for r in mine:
        why = left_out_why(r)
        if not why and r["session_id"] not in on_record and r.get("status") != "starting" \
                and r["session_id"] not in {x["now"] for x in replaced}:     # its old row brings it back (G3.16)
            late = r.get("started_at", 0) >= rec_at
            why = (("started after the last record" if late else "not on the record") + RECORD_WAITS if waits
                   else "started after the last record: the next record takes it" if late
                   else "not on the record: run `tardigrade record`")
        if why:
            not_kept.append({"name": display(r), "session_id": r["session_id"], "why": why})
            if why.startswith(LOOSE_SKIPPED) and not WIN:       # G3.57 (T233): the one step, on a line of its own
                not_kept[-1]["step"] = own_line("adopt " + shlex.quote(adopt_word(r, mine)))
    hidden = [r for r in mine if not r["window"]]
    shown = [r for r in mine if r["window"]]
    hid = others_hidden()
    return {
        "at": int(time.time()), "uptime_s": int(uptime_s()), "running": len(mine), "with_window": len(shown),
        "running_recorded": len(sessions_running(mine)),
        "hidden": len(hidden), "down": len(down), "up_not_loaded": len(not_loaded), "helpers": helpers,
        "held_back": len(held_back), "held_back_look": held_look if held_back else "",
        # G3.51 (T216): where other accounts' processes are hidden from this one, their count is not read (null), never 0
        "other_users": None if hid else others, "other_users_why": hid,
        "left_alone": LEFT_ALONE[0],
        "windows_lines": skip_said() + node_said() + wsl_said(),       # G3.60 (T241)
        "left_alone_unread": [{"folder": k, "why": v} for k, v in sorted(SKIP_UNREAD.items())],    # G5.82 (T284)
        "skip_prefix_unread": [{"folder": k, "why": v} for k, v in sorted(SKIP_PREFIX_UNREAD.items())],
        "waiting": len([r for r in mine if r["status"] in ("waiting", "trust?")]),
        "trust": len([r for r in mine if r["status"] == "trust?"]),
        # T103 (G1.20): one that a revive tried since and that did not come up is counted there, not here
        "lost": len([r for r in down if r.get("lost_since") and not r.get("not_started_since") and not r.get("ended")]),
        "not_started": len([r for r in down if r.get("not_started_since") and not r.get("ended")]),
        "record_not_written": record_not_written(),
        "ended": len([r for r in down if r.get("ended")]),
        # G3.58 (T235): the count is every row under DOWN that says it was moved to the down list (its down_since),
        # one its owner ended and a print-mode run included; the step under it names what each kind takes
        "down_list": len([r for r in down if r.get("down_since")]),
        "down_list_exit": len([r for r in down if r.get("down_since") and r.get("ended") == "exit"]),
        "down_list_print": len([r for r in down if r.get("down_since") and r.get("ended") == "print-run"]),
        "auto_revive": bool(CFG["auto_revive"]), "recorded_at": table.get("recorded_at", 0),
        "on_record": len(table["lanes"]), "last_revive": read_report(),
        "not_kept": not_kept, "replaced": replaced, "coming_back": len(coming), "waiting_stopped": len(stopped), "restore": going, "restore_unread": progress_unread, "restore_untold": "" if told else RUN_UNSURE[0], "same_name": same_name,
        "herdr_not_running": herdr_wait_now(),
        "unread": [{"name": display(r), "session_id": r["session_id"], "why": r["unread"],
                    "since": int(next((x.get("unread_at") or 0 for x in table["lanes"]
                                       if x["session_id"] == r["session_id"]), 0))} for r in mine if r.get("unread")],
        "unread_no_row": len([u for u in UNREAD_NOW if u["row"] is None and not u.get("chooser")]),
        # G2.51 (T57): a session that runs on another login than its row keeps, and one whose owner moved it
        "login_differs": [{"name": display(r), "session_id": r["session_id"], "recorded": login_text(r),
                           "fault": start_fault(r),
                           "now": r["login_seen"].get("now", ""), "who": r["login_seen"].get("who", ""),
                           "since": int(r["login_seen"].get("at") or 0)}
                          for r in table["lanes"] if r.get("login_seen") and r["session_id"] in live_ids],
        "login_changed": [{"name": display(r), "session_id": r["session_id"], "was": r["login_changed"].get("was", ""),
                           "now": r["login_changed"].get("now", ""), "at": int(r["login_changed"].get("at") or 0)}
                          for r in table["lanes"] if (r.get("login_changed") or {}).get("boot") == boot_id()],
        "cannot_tell_running": cannot_tell,
        # G1.37 (T226): the running Claudes that hold those rows back, each with why its conversation could not be read
        "cannot_tell_held_by": [{"pid": u["pid"], "program": PROCS_NOW[0].get(u["pid"], ("", 0, "claude"))[2],
                                 "why": held_by_text(u), **({"no_line": True} if u.get("no_line") else {})}
                                for u in unmatched(UNREAD_NOW)] if cannot_tell else [],
        "down_during_restore": down_during_restore(live_ids | {r["session_id"] for r in not_loaded}),
        "by_hand": [{"name": r["name"], "session_id": r["session_id"], "in_place_of": r["by_hand"]}
                    for r in mine if r.get("by_hand")],
        "could_not_tell": len(untold),
        "sessions": {"hidden": hidden, "with_window": shown, "down": down, "coming_back": coming,
                     "waiting_stopped": stopped, "could_not_tell": untold, "up_not_loaded": not_loaded,
                     "held_back": held_back},
    }


def down_during_restore(live_ids):
    """G3.17: the sessions this boot's restore started that went down during it and are not running now"""
    lr = read_report()
    if not isinstance(lr, dict) or lr.get("boot") != boot_id():
        return []
    return [x for x in lr.get("down_during") or [] if isinstance(x, dict) and x.get("session_id") not in live_ids]


def clock(t):
    return time.strftime("%H:%M", time.localtime(t))


HELD_LATE_S = 60        # so long after its time a second look that has not begun is still taken to come


def held_back_now():
    """G3.72 (T325): the sessions the sign-in run on Windows holds back and looks at once more by itself, from its own
    progress file, while that run is at work: (their ids, when it looks at them, in words), or (empty, "")"""
    pr = progress_read()[1] if WIN else {}
    ids, until = pr.get("held"), float(pr.get("held_until") or 0)
    if not isinstance(ids, list) or not until or run_of(pr) is not True:
        return set(), ""
    hm, gone_by = (lambda t: time.strftime("%H:%M", time.localtime(t))), (lambda t: time.time() >= t + HELD_LATE_S)
    if not pr.get("done") and not pr.get("starts_done"):
        return set(ids), "once its other starts are done" + ("" if gone_by(until) else f", not before {hm(until)}")
    last = float(pr.get("watch_until") or 0)
    at = max(until, float(pr.get("ended") or 0)) + 1 if pr.get("done") else max(until + 1, last)
    if gone_by(at):         # never a time that has gone by as one to come, however that run stands
        return set(), ""
    return set(ids), f"at {hm(at)}" + ("" if pr.get("done") or last <= until + 1 else " at the latest")


RUN_UNSURE = [""]       # G2.120 (T326): why restore_now could not tell whether that run still runs, or ""


def run_of(pr):
    """does the run that wrote this progress still run, in this boot -> True, False, or why it could not be told"""
    return pr.get("boot") == boot_id() and run_alive(int(pr.get("pid") or 0), pr.get("made"))


def restore_now():
    """the restore running now, from its own progress file, or {} when none is. G5.76 (T275): None where that file
    could not be read: whether one runs cannot be told. G2.120 (T326): None too where it was read and whether its run
    still runs could not be told, one that waits for its second look included (RUN_UNSURE says why)"""
    RUN_UNSURE[0] = ""
    got, pr, _ = progress_read()
    if got == "unread":
        return None
    waits = pr.get("held") and time.time() < max(float(pr.get(k) or 0) for k in ("held_until", "ended")) + HELD_LATE_S
    runs = (not pr.get("done") or bool(waits)) and run_of(pr)
    if isinstance(runs, str):
        RUN_UNSURE[0] = RUN_UNTOLD.format(pid=pr.get("pid"), why=runs)
        return None
    if pr.get("done") or not runs:
        return {}
    return {k: pr.get(k) for k in ("began", "total", "back", "uptime_at_start", "boot_run", "user_up_s", "boot_wait_s",
                                   "starts_done", "watch_until")}


def began_text(d):
    """how long after boot a boot run began, and what it waited for (G5.8)"""
    if not d.get("boot_run"):
        return ""
    up = d.get("user_up_s")
    return (f"began {ago(d.get('uptime_at_start') or 0)} after boot: "
            + (f"this user's services came up {ago(up)} after boot, then " if up is not None else "")
            + f"its own wait of {d.get('boot_wait_s')} s")


def where_text(r):
    if r["host"] == "tmux":
        return f"tmux {os.path.basename(r['tmux_socket'])}:{r['tmux_session']}"
    return {"herdr": "Herdr", "terminal": "a terminal window", "ide": "an editor", "ssh": "an ssh login",
            "none": "no terminal at all"}.get(r["host"], r["host"])


def record_not_written():
    """the record skipped on failed reads for an hour or more: {since, why}, else None"""
    sk = read_json(SKIP_PATH, {})
    if isinstance(sk, dict) and sk.get("since") and time.time() - sk["since"] >= 3600:
        return {"since": sk["since"], "why": sk.get("why", "")}
    return None


def record_not_written_text(x):
    return (f"RECORD NOT WRITTEN since {time.strftime('%Y-%m-%d %H:%M', time.localtime(x['since']))} "
            f"({ago(time.time() - x['since'])}): {x['why']}. A restart now brings back the sessions recorded before then.")


def cannot_tell_text(why):
    return (f"Cannot tell which sessions run or which are down ({why}). Nothing here says a session is down: "
            "do not start any by hand on the strength of this. "
            + ("Look at your open Claude Code windows, " if WIN else "Check with your terminal multiplexer (tmux ls), ")
            + "then run census again.")


class OnceMended:
    """the screen, where each whole line that names a step or a promise gets the condition at its end"""
    def __init__(self, out):
        self.out, self.part = out, ""

    def write(self, text):
        *lines, self.part = (self.part + text).split("\n")
        for line in lines:
            hint = HINTS.search(line) and not line.startswith("Comes back after a reboot: ") \
                and not line.startswith(own_line(""))       # a step's own line stays a command; the clause is above it
            self.out.write(line + (ONCE_MENDED if hint else "") + "\n")
        return len(text)

    def flush(self):
        self.out.flush()


def census():
    """the census; while nothing is started (G5.36), every line of it that names a step or a promise says that it holds
    only once the settings file is mended: an agent that reads a hint acts on it"""
    if not starts_nothing() or "--json" in ARGS:
        return census_lines()
    was, sys.stdout = sys.stdout, OnceMended(sys.stdout)
    try:
        return census_lines()
    finally:
        sys.stdout = was


def census_lines():
    why = record_unread()
    if why:     # G1.23 (T142): which sessions are on the record, so which are down, cannot be told: no count at all
        line, cmds = record_unread_lines("census", why, "which sessions are on it, and which of them are down, cannot "
                                                        "be told")
        if "--json" in ARGS:
            print(json.dumps({"record": TABLE, "record_unread": why, "said": line, "step": cmds}, indent=1,
                             sort_keys=True))
        else:
            print(f"Windstorm Tardigrade census, {time.strftime('%Y-%m-%d %H:%M %Z')}")
            print(line)
            for c in cmds:
                print(c)
        return 1
    d = census_data()
    LAST_RUNS[0] = {}
    d["comes_back"] = comes_back()      # read here, not in census_data: the report does not say it, so asks nothing
    d["service_manager_unread"] = manager_start()[2]      # G2.67 (T137), line 3
    d["last_runs"] = LAST_RUNS[0] or None   # G3.43 (T159): None where the census did not come as far as asking
    d["stored_programs"] = stored_programs()
    d["yours_on_the_services"] = list(YOURS)
    d["next_step_line"] = STEP_LINE[0]
    d["record_stands_still"] = stands_still(d)
    d["settings_said"] = settings_lines()
    d["record_rows_unusable"] = bad_rows_line("census")         # T140
    d["left_off_record"] = [left_off_line(u) for u in LEFT_OFF]
    d["names_changed_by_a_copy"] = [name_lost_line(r) for r in read_table()["lanes"] if r.get("name_before")]    # G2.116
    folders = open_folder_lines()
    d["open_folders"] = folders[1:]
    places = setup_places()
    d["setup_places"] = {"links": places[0], "folders_made": places[1], "unread": unread_places(places[0] + places[1])}
    plug = plugin_facts()
    d["plugin"] = {k: plug[k] for k in ("answer", "installed", "plugin", "rows")}
    d["plugin"]["updates"] = plugin_updates(plug["rows"], plug.get("base") or "")      # G5.91 (T320)
    if d.get("cannot_tell"):
        if "--json" in ARGS:
            print(json.dumps(d, indent=1, sort_keys=True))
        else:
            print(f"Windstorm Tardigrade census, {time.strftime('%Y-%m-%d %H:%M %Z')}")
            print(cannot_tell_text(d["cannot_tell"]))
            if d.get("record_not_written"):
                print(record_not_written_text(d["record_not_written"]))
            for line in folders:
                print(line)
        return 1
    if "--json" in ARGS:
        print(json.dumps(d, indent=1, sort_keys=True))
        return 0
    if "--save" in ARGS:
        p = os.path.join(STATE, f"census-{time.strftime('%Y%m%dT%H%M%S')}.json")
        write_json(p, d)
        print(f"saved {p}")
    now = time.time()
    print(f"Windstorm Tardigrade census, {time.strftime('%Y-%m-%d %H:%M %Z')} (machine up {ago(d['uptime_s'])})")
    print(f"Running: {d['running']}   " + ("" if WIN else f"with a window: {d['with_window']}   "       # G3.60 (T241)
          f"hidden (no window open): {d['hidden']}   ") + (f"up, not loaded: {d['up_not_loaded']}   "
                                                           if d["up_not_loaded"] else "")
          + (f"held back: {d['held_back']}   " if d["held_back"] else "") + f"down: {d['down']}")
    if d["waiting"]:
        print(f"Waiting for you: {d['waiting']} (a question or a dialog is open in the session)")
    rec = f"{ago(now - d['recorded_at'])} ago, {d['on_record']} session(s)" if d["recorded_at"] else "never"
    print(f"Comes back after a reboot: {d['comes_back']}   Last record: {rec}")
    if d["record_rows_unusable"]:
        print(d["record_rows_unusable"])
    for line in d["left_off_record"]:
        print("Not on the record: " + line)
    for line in d["names_changed_by_a_copy"]:       # G2.116 (T317)
        print(line)
    if d.get("service_manager_unread"):
        print("  W" + manager_unread_line(d["service_manager_unread"])[1:])
    if d["next_step_line"]:         # a step's command stands last on a line of its own
        print(d["next_step_line"])
    if d["record_stands_still"]:    # G3.41 (T150): said whether or not a session runs that is not on the record
        print(d["record_stands_still"]["line"])
        if d["record_stands_still"]["step"]:     # G3.56 (T232): the unread case's step is the line above's
            print(d["record_stands_still"]["step"])
    for line in d["yours_on_the_services"]:
        print(line)
    for line in folders:
        print(line)
    if places[0] or places[1]:      # G3.26 (T73): what setup put here besides its copy and units
        print("Setup also put here: "
              + ("; ".join(x for x in (
                  ("systemd's two links for it, " + " and ".join(unread_said(places[0], d))) if places[0] else "",
                  ("these folders, which were not there before, " + ", ".join(unread_said(places[1], d)))
                  if places[1] else "") if x))
              + (". Uninstall takes each away when it is empty." if WIN else
                 ". Uninstall takes the links away, and each folder when it is empty."))
    for line in after_uninstall_lines():    # G3.32 (T92)
        print(line)
    if plug["line"] or d["plugin"]["updates"]["line"]:      # G3.19 (T60), G5.10 (T51); G5.91 (T320): one line says both
        print(" ".join(x for x in (plug["line"], d["plugin"]["updates"]["line"]) if x))
    if os.environ.get("TMUX_TMPDIR") and not WIN and not CFG.get("tmux_tmpdir"):     # G5.15: a person's setting that chose
        print(f"tmux sockets are looked for in {tmux_dir()} (from TMUX_TMPDIR; the boot service does not have it: "
              "set tmux_tmpdir in config.json to the same folder).")
    if d.get("record_not_written"):
        print(record_not_written_text(d["record_not_written"]))
    pr = d["restore"]
    if pr:
        until = f" until {clock(pr['watch_until'])}" if pr.get("watch_until") else ""     # G2.86 (T218): the end it keeps
        starts = f"All starts but {d['held_back']} are done (HELD BACK below)" if d["held_back"] else "Every start is done"
        print(f"A RESTORE IS RUNNING: {pr['back']} of {pr['total']} sessions back, since "
              f"{time.strftime('%H:%M', time.localtime(pr['began']))} ({ago(now - pr['began'])}). "
              + ("The others are on their way: do not start them by hand." if pr["back"] < pr["total"] and not pr.get("starts_done") else
                 f"All {'it started ' if d['held_back'] else ''}are back; it is still watching them load (questions, notes, "
                 f"tabs){until}. {starts}."
                 if pr["back"] >= pr["total"] else
                 (f"{starts}; {d['up_not_loaded']} of the others run{'s and has' if d['up_not_loaded'] == 1 else ' and have'}"
                  " not loaded (UP, NOT LOADED below)"
                  if d["up_not_loaded"] else f"{starts}; the others did not come back")
                 + ("" if WIN else " (see `tardigrade report`)")
                 + ". It is still watching "
                 f"the ones that did load (questions, notes, tabs){until}."))
        if began_text(pr):
            print(f"  This boot's restore {began_text(pr)}.")
    elif d.get("restore_unread"):       # G5.76 (T275): never "no restore is running" over a file that was not read
        print(f"The restore's progress file {progress_path()} "
              + (f"was read, and {d['restore_untold']}" if d.get("restore_untold") else f"could not be read ({d['restore_unread']})")
              + ": whether a restore is running now, and which sessions it is bringing back, cannot be told.")
    for x in d["down_during_restore"]:
        print(f"Down during the restore: {x['name']} (at {clock(x['at'])}): it started, then went down; it may have "
              "failed to load." + ("" if WIN else " `tardigrade report` has the restore's account."))
    hw = d["herdr_not_running"]
    if hw and hw["asked"]:
        print(f"Herdr is not running: {hw['tabs']} tab(s) not attached"
              + ("; the restore attaches them when Herdr appears (Tardigrade does not start it)." if hw["running"] else
                 ". Tardigrade does not start Herdr; start it, then `tardigrade revive --only NAME` attaches one."))
    elif hw:                                # G4.11 (T94): not asked now, so what was read, and when
        print(f"This boot's restore found Herdr not running at {clock(hw['since'])}: {hw['tabs']} tab(s) were not "
              "attached then. This census did not ask Herdr (herdr_tabs is off in the settings, or it found no herdr program), "
              "so it does not say whether Herdr is running now."
              + (" The restore is still running." if hw["running"] else ""))
    for u in d["unread"]:                   # G1.17 (T54)
        print(f"Session file could not be read: {u['name']} is running, and its own session file could not be read "
              f"({u['why']}"
              + (f"; first at {clock(u['since'])}" if u["since"] else "")
              + "). Its row on the record is kept as it was; it is not taken as gone.")
    for u in d["login_differs"]:            # G2.51 (T57)
        print(f"Login differs: {u['name']} is recorded on {u['recorded']} and runs on {u['now']} (first seen "
              f"{clock(u['since'])}). "
              + (f"A revive started it from its row: {u['fault']}. "
                 if u["who"] == "tardigrade" else "Who started it cannot be told. ")
              + "Its row keeps the recorded one. Next step: look at the login it shows; if that is the right one, "
              f"`record --accept {u['session_id']}` makes its row follow it.")
    for u in d["login_changed"]:
        print(f"Login changed: {u['name']} was started again by its owner on another login (seen {clock(u['at'])}): "
              f"was {u['was']}, now {u['now']}. The record follows it, and a revive starts it that way.")
    lr = d["last_revive"]
    if lr:
        print(f"Last revive: {time.strftime('%Y-%m-%d %H:%M', time.localtime(lr.get('at', 0)))}: "
              f"{len(lr.get('started', []))} started, {len(lr.get('failed', []))} failed, "
              f"{len(lr.get('needs_you', []))} need you" + not_started_count(lr)
              + (f"; {lr['stopped']}" if lr.get("stopped") else ""))      # G2.71 (T155)

    not_back = lr.get("failed_why") if isinstance(lr.get("failed_why"), dict) else {}
    not_started = lr.get("not_started") if isinstance(lr.get("not_started"), dict) else {}

    def table(title, rows, down=False):
        if not rows:
            return
        print(f"\n{title}")
        copy_name = {x["session_id"]: display(x) for x in read_table()["down"] + read_table()["lanes"]} if down else {}
        for r in sorted(rows, key=lambda x: display(x).lower()):
            if down:
                how_not = ""
                if r.get("folder_why"):         # G2.75 (T171): what holds it back now, with its step
                    how_not = f"\n      Not started: {r['folder_why']}"
                elif (display(r) in not_started or display(r) in not_back or r.get("not_started_since")) \
                        and r.get("tmux_session") and not r.get("ended"):
                    # G5.19, G1.20: said under the row while it is down, and read NOW, so that the step it names
                    # is true for the state the row's place is in at this moment, not the one a revive found
                    kept = not_back.get(display(r)) or r.get("not_started_why") or ""
                    kind, why = down_why(r, bool(kept), kept if isinstance(kept, str) else "")
                    if why:
                        how_not = f"\n      A revive did not {kind}: {why}"
                elif WIN and not r.get("ended"):        # G3.60 (T241): there is no place to read now, so what was kept
                    why = not_back.get(display(r)) or not_started.get(display(r)) or r.get("not_started_why")
                    if isinstance(why, str) and why:
                        how_not = f"\n      The last revive did not bring it back: {why}"
                t = r.get("last_seen") or r.get("down_since") or 0
                when = (f"moved to the down list {ago(now - r['down_since'])} ago" if r.get("down_since") else
                        f"last seen {ago(now - t)} ago")       # G1.26 (T152), line 7: never "last seen" there
                how = {"exit": "   ended by its owner (/exit)",
                       "shell": "   ended (its pane holds the shell it left)",
                       "copied": "   goes on in a copy of its conversation: " + copy_name.get(r.get("copied_to"), "a session "
                                 f"not on the record now ({r.get('copied_to')})"),        # G2.118 (T323)
                       "print-run": "   a print-mode run (claude -p), never brought back"}.get(r.get("ended"), "")
                print(f"  {display(r):<34} {when}   {r.get('cwd', '')}{how}{how_not}")
            else:
                q = ago(now - r["updated_at"]) if r["updated_at"] else "?"
                mark = "   STARTED BY HAND while its session was coming back" if r.get("by_hand") else ""
                print(f"  {display(r):<34} {r['status'] or '?':<8} quiet {q:<8} {where_text(r):<30} {r['cwd']}{mark}")

    stopped = d["sessions"]["waiting_stopped"]
    if stopped:
        print(f"\nWAITING, STOPPED: a waiting screen holds its place, but no restore is running ({len(stopped)})."
              " To bring them back, run the command on the next line.")
        print(own_line("revive"))       # G5.72 (T247): the real line, one a shell runs as printed
        for r in sorted(stopped, key=lambda x: display(x).lower()):
            print(f"  {display(r):<34} tmux {os.path.basename(r['tmux_socket'])}:{r['tmux_session']}")
    coming = d["sessions"]["coming_back"]
    if coming:
        print(f"\nWAITING: a waiting screen holds its place; whether its restore is still running cannot be told "
              f"({len(coming)})" if d.get("restore_unread") else f"\nCOMING BACK: a waiting screen holds its place ({len(coming)})")
        for r in sorted(coming, key=lambda x: display(x).lower()):
            print(f"  {display(r):<34} tmux {os.path.basename(r['tmux_socket'])}:{r['tmux_session']}")
    table("HIDDEN: running, but no window shows them", d["sessions"]["hidden"])
    table("RUNNING" if WIN else "WITH A WINDOW", d["sessions"]["with_window"])
    if d["sessions"]["up_not_loaded"]:      # G1.46 (T318)
        print("\nUP, NOT LOADED: a revive started Claude Code for each of these and it runs. It has not loaded: it stands "
              "at a question of its own, or is still loading. Look at its window; do not start it a second time.")
        for r in sorted(d["sessions"]["up_not_loaded"], key=lambda x: display(x).lower()):
            print(f"  {display(r):<34} {r.get('cwd', '')}")
    if d["held_back"]:      # G3.72 (T325)
        it = "it" if d["held_back"] == 1 else "they"
        print(f"\nHELD BACK: on the record, not running now, and not started yet because {it} may be in use ({it} "
              f"{'was' if it == 'it' else 'were'} written in a short while ago). The run at your sign-in looks at "
              f"{'it' if it == 'it' else 'them'} once more by itself, {d['held_back_look']}. Nothing to do until then.")
        for r in sorted(d["sessions"]["held_back"], key=lambda x: display(x).lower()):
            print(f"  {display(r):<34} {r.get('cwd', '')}")
    table("DOWN: on the record, not running now", d["sessions"]["down"], down=True)
    told = d["sessions"].get("could_not_tell") or []
    if told:        # G2.89 (T234): never under DOWN, and never said to be down
        print(f"\nCOULD NOT TELL: on the record, not running now ({len(told)}). Whether this boot's revive ran could "
              "not be told when the record last ran (when this "
              + ("sign-in began" if WIN else "account's service manager started") + " could not be read), "
              "so whether these ended or wait for it could not be told. They stay on the list a revive reads, and some "
              "may be sessions you ended by closing them: `tardigrade revive --dry-run` shows what it would start; "
              "then `tardigrade revive`.")
        for r in sorted(told, key=lambda x: display(x).lower()):
            print(f"  {display(r):<34} last seen {ago(now - (r.get('last_seen') or 0))} ago   {r.get('cwd', '')}")
    if d["cannot_tell_running"]:
        by = d.get("cannot_tell_held_by") or []
        print(f"\nCANNOT TELL ({len(d['cannot_tell_running'])}): on the record, not seen running. A Claude Code is "
              "running whose conversation could not be read (" + ("; ".join(x["why"] for x in by) or "?") + "), and "
              "the record cannot tell which session it is: each of these may be that one. They are not counted as "
              "down, and no revive starts them beside it.")
        for r in sorted(d["cannot_tell_running"], key=lambda x: display(x).lower()):
            print(f"  {display(r):<34} last seen {ago(now - (r.get('last_seen') or 0))} ago   {r.get('cwd', '')}")
        # G1.37: their own step. A dry run would show nothing to start while that process runs
        who = ", ".join(f"{x['program']}, process {x['pid']}" for x in by) or "that process"
        print(f"  Held while {who} {'runs' if len(by) < 2 else 'run'}, whose conversation could not be read; once "
              f"{'it ends' if len(by) < 2 else 'they end'}, or its file gives its id, `tardigrade revive` starts these." + no_line_step(by))
    if d["replaced"]:
        # T138: while the record waits for this boot's revive the next record takes nothing, the new id neither
        takes = ("the record waits for this boot's revive and takes the new id after it: run tardigrade revive"
                 if record_waits() else "the next record takes the new id")
        print(f"\nSTARTED NEW under a new id, in their own place (up, not down; {takes}): {len(d['replaced'])}")
        for x in d["replaced"]:
            print(f"  {x['name']:<34} was {x['was'][:8]}, now {x['now'][:8]}")
    runs = bool(d.get("running_recorded"))     # G1.21 (T112): which step lets them go is the one true now
    if d["lost"]:
        print(f"\n{d['lost']} of the sessions under DOWN vanished together, which looks like a crash. They are still "
              "on the record: `tardigrade revive` brings them back. If you ended them yourself and want none of them "
              "back: " + ("a session runs now, so the record command's force word lets them go" if runs else
                          "no session runs now, so it is the let-go command that lets them go")
              + " (the command is on the next line):")
        print(own_line("record --force" if runs else "let-go"))
    if d.get("down_list"):      # G2.55 (T104), G3.58 (T235): the count equals the rows that say it
        pr, ex = d.get("down_list_print", 0), d.get("down_list_exit", 0)
        back = "" if d["down_list"] == pr else (
            " To bring one back: `tardigrade revive --only NAME` (its id where two carry one name"
            + (", and for one its owner ended: its id" if ex else "") + ").")
        print(f"\n{d['down_list']} of the sessions under DOWN are on the down list: a plain `tardigrade revive` does not "
              "start them." + back
              + (f" {pr} of them {'is a print-mode run' if pr == 1 else 'are print-mode runs'} (claude -p): "
                 f"{'it is' if pr == 1 else 'they are'} never brought back." if pr else ""))
    if d.get("not_started"):
        print(f"\n{d['not_started']} of the sessions under DOWN: a revive was to start them and they were not seen "
              "running since. They stay on the list a revive reads: `tardigrade revive` tries them again. To let "
              "them go: " + ("a session runs now, so the record command's force word, which moves every session that "
                             "is not running to the down list" if runs else
                             "no session runs now, so the let-go command, which moves every recorded session to the "
                             "down list") + " (the command is on the next line):")
        print(own_line("record --force" if runs else "let-go"))
    if d["same_name"]:
        print("\nSAME NAME: more than one session carries it. A name is not enough to tell them apart; use the id.")
        for nm, ids in sorted(d["same_name"].items()):
            print(f"  {nm:<34} {len(ids)} sessions: {', '.join(ids)}")
    for b in d["by_hand"]:
        print(f"\n{b['name']} ({b['session_id'][:8]}) was started by hand while the restore was bringing back "
              f"{b['in_place_of'][:8]} under that name. Two sessions may now do one job: end the one you do not want.")
    if d.get("other_users_why"):     # G3.51 (T216): not counted, and said so; a missing line would read as none
        print(f"\nOther accounts' processes are hidden on this computer ({d['other_users_why']}): their Claude processes "
              "are not counted.")
    elif d["other_users"]:
        print(f"\nOther users on this machine: {d['other_users']} Claude process(es). Not yours; counted by program name only."
              + (" Windows refused this account a look at them, which it does not refuse for this account's own."
                 if WIN else ""))
    if d["helpers"]:
        print(f"Claude runs not counted as sessions: {d['helpers']} (in print mode, by an SDK, with no terminal, inside "
              "another session, or marked not interactive; none is brought back after a reboot).")
    for line in d["windows_lines"]:     # G3.60 (T241)
        print(line[0].upper() + line[1:])
    if d.get("left_alone") and not WIN:
        print(f"Left alone in a skip_cwd_prefix folder: {d['left_alone']} Claude process(es). Only their folder read; not brought back.")
    for u in d.get("skip_prefix_unread") or []:
        print(f"The skip_cwd_prefix folder {u['folder']} could not be read ({u['why']}): every session is left alone "
              "until it can be.")
    for u in d.get("left_alone_unread") or []:
        print(f"Whether the folder {u['folder']} lies in a skip_cwd_prefix folder could not be read ({u['why']}): its "
              "session is left alone, as one in such a folder.")
    if d["not_kept"]:
        print(f"\nRUNNING, BUT WILL NOT COME BACK after a reboot ({len(d['not_kept'])}):")
        for x in sorted(d["not_kept"], key=lambda x: x["name"].lower()):
            print(f"  {x['name']:<34} {x['why']}")
            if x.get("step"):
                print(x["step"])
    if d["trust"]:
        print(f"\ntrust? = Claude Code asks whether to trust that session's folder, and the session has not loaded yet "
              f"({d['trust']}). A session in your home folder is asked on every start. Open its window and answer"
              + ("." if WIN else ", or have it answered after a restart: tardigrade trust on"))
    if d["hidden"]:
        print("\nTo open a window for each hidden one: tardigrade open")
    return 0


def report_cmd():
    """G3.8: the last restore's timeline, from the times the run itself wrote down, and what still needs a
    person. Reads only."""
    rep = read_report()
    if not rep or not rep.get("began"):
        print("No restore has run yet with this version (nothing in last-revive.json).")
        return 1

    def at(t):
        return time.strftime("%a %H:%M:%S", time.localtime(t)) if t else "-"

    began, ups = rep["began"], rep.get("uptime_at_start") or 0
    booted = began - ups
    plug = plugin_facts()["line"]           # G3.19 (T60), G5.10 (T51): read now, said first
    if plug:
        print(plug)
    print(f"Windstorm Tardigrade: the last restore ({'after a boot' if rep.get('boot_run') else 'by hand'}), "
          f"times are this machine's ({time.strftime('%Z')})")
    if rep.get("boot_run"):
        print(f"  machine started       {at(booted)}")
        if rep.get("user_up_s") is not None:
            print(f"  user services up      {at(booted + rep['user_up_s'])}   ({ago(rep['user_up_s'])} after boot)")
    print(f"  run began             {at(began)}" + (f"   ({began_text(rep)})" if rep.get("boot_run") else ""))
    print(f"  first start           {at(rep.get('first_start'))}")
    print(f"  last start            {at(rep.get('last_start'))}")
    if rep.get("nothing_started"):
        print(f"  counted               -   not counted: it started nothing. {rep['nothing_started']}")
    elif rep.get("stopped"):        # G2.71 (T155): zeros here would read like a count
        print(f"  counted               -   not counted: {rep['stopped']}; "
              f"{len(rep.get('started', []))} started before that")
    elif rep.get("cannot_tell") and not rep.get("counted_at"):
        # T53: a run that gave up was not counted; zeros here would read like a count
        print(f"  counted               -   not counted: it started nothing, as it could not tell which sessions "
              f"already run ({rep['cannot_tell']})")
    elif rep.get("cannot_tell"):
        print(f"  counted               {at(rep.get('counted_at'))}   {len(rep.get('started', []))} started; loaded, not "
              f"loaded and down again not counted: it could not tell ({rep['cannot_tell']})")
    else:
        print(f"  counted               {at(rep.get('counted_at'))}   {len(rep.get('started', []))} started, "
              f"{len(rep.get('loaded', []))} loaded, {len(rep.get('not_loaded', []))} not loaded, "
              f"{len(rep.get('down_again', []))} down again, {len(rep.get('skipped', []))} already running"
              + not_started_count(rep)
              + (f", {len(rep['left_out'])} never started (print-mode runs, folders left alone)" if rep.get("left_out") else "")
              + (f"   ({ago(rep['counted_at'] - booted)} after boot)" if rep.get("boot_run") and rep.get("counted_at") else ""))
    if rep.get("second_look"):      # G5.69 (T239), Windows
        print(f"  second look           not made: {rep['second_look']}")
    tabs = rep.get("tabs") or {}
    if tabs.get("attached") or tabs.get("not"):
        print(f"  tabs                  {len(tabs.get('attached', []))} attached, {len(tabs.get('not', []))} not")
    if tabs.get("herdr_not_running"):
        print(f"  tabs                  Herdr was not running: {tabs['herdr_not_running']} tab(s) not attached")
    d = census_data()
    unread = d.get("cannot_tell")
    if unread:
        print("\n" + cannot_tell_text(d["cannot_tell"]))
        d = {"same_name": {}, "by_hand": []}
    # G2.84 (T209, rule 37): a session this run gave up can come up after the run has ended. Read live, three answers:
    # it runs now (said so, not a need); it does not (failed to start, as before); the read failed (kept as a need,
    # with that). A report an older version wrote keeps no ids: its names are said as they were.
    live_now = {r["session_id"] for k in ("hidden", "with_window") for r in (d.get("sessions") or {}).get(k, [])}
    # G2.93 (T258): a session given up whose new start came up later runs under a new id in its own place
    live_now |= {x["was"] for x in d.get("replaced") or [] if x.get("was")}
    ids = {}
    for x in rep.get("failed_ids") or []:
        if isinstance(x, dict) and x.get("session_id"):
            ids.setdefault(x.get("name"), []).append(x["session_id"])
    failed, up_now = [], []
    for nm in rep.get("failed") or []:
        if not ids.get(nm):
            failed.append(nm)
        elif unread:
            failed.append(f"{nm} (whether it runs now could not be read)")
        elif all(s in live_now for s in ids[nm]):
            up_now.append(nm)
        else:
            failed.append(nm)
    if up_now:
        print("\nCame up after this restore had given it up, and runs now:")
        for nm in up_now:
            print(f"    {nm}")
    need = [(("count not taken: cannot tell which sessions are up" if rep.get("counted_at") else
              "nothing was started: it could not tell which sessions already run"),
             [rep["cannot_tell"]] if rep.get("cannot_tell") else []),
            ("failed to start", failed), ("came back on another login (needs you)", rep.get("needs_you")),
            ("not loaded (a question on its screen?)", rep.get("not_loaded")),
            ("loaded, note not typed", rep.get("note_not_typed")),
            ("note waiting in Claude Code's queue for the limit to reset", rep.get("note_queued")),
            ("note not typed (its login is at its usage limit)", rep.get("note_held_login_at_limit")),
            ("down during the restore", [f"{x['name']} (at {clock(x['at'])})" for x in rep.get("down_during") or []]
             if "down_during" in rep else rep.get("down_again")),
            ("ended by its owner, not brought back", rep.get("ended")),
            ("running elsewhere by its turn", rep.get("elsewhere")), ("tab not attached", tabs.get("not")),
            ("a name carried by more than one session", [f"{n}: {', '.join(i)}" for n, i in d["same_name"].items()]),
            ("started by hand while its session was coming back", [f"{b['name']} ({b['session_id'][:8]})" for b in d["by_hand"]])]
    need = [(k, v) for k, v in need if v]
    print("\nStill needs a person:" + ("" if need else " nothing."))
    for k, v in need:
        print(f"  {k}:")
        for x in v:
            print(f"    {x}")
    return 0


# ---------- open windows ----------
# T126 (G4.12): on a Mac the line for a window reaches osascript as an ARGUMENT that its script reads (on run argv),
# never inside the script's text: the script is the same words for every name, and a name with a double quote, a
# backslash or any other character arrives whole (inside the text, one with a double quote or a backslash was a
# syntax error, read on macOS 27.2.1, and the window did not open with nothing said).
MAC_OPEN = ["-e", "on run argv", "-e", 'tell application "Terminal" to do script (item 1 of argv)', "-e", "end run"]


def open_windows():
    mine, _, _ = live(with_launch=False)
    hidden = [r for r in mine if not r["window"] and r["host"] == "tmux"]
    if not hidden:
        print("No hidden session in tmux: nothing to open.")
        return 0
    desk = MAC or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    term = None
    if not MAC:
        for t in [os.environ.get("TERMINAL"), "x-terminal-emulator", "gnome-terminal", "konsole", "kitty", "alacritty", "xterm"]:
            if t and shutil.which(t):
                term = t
                break
        if term and desk and not DRY and term == os.environ.get("TERMINAL"):
            print(f"Opening the windows with {term} (from TERMINAL).")      # G5.15: a person's setting that chose
    failed = 0
    for r in hidden:
        att = [CFG["tmux"], "-S", r["tmux_socket"], "attach", "-t", semi_kept(tgt(r["tmux_socket"], r["tmux_session"]))]
        line = " ".join(shlex.quote(x) for x in att[:-1]) + " " + q_tgt(r["tmux_socket"], r["tmux_session"])   # safe to paste in zsh too
        if DRY or not desk or (not MAC and not term):
            print(f"{display(r)}: {line}")
            continue
        if MAC:
            # T126: osascript's answer is read: "opened" only on its exit code 0
            rc, _, err = run_err(["osascript"] + MAC_OPEN + [line], timeout=15)
            if rc != 0:
                failed += 1
                said = tmux_said(err)
                print(f"open: {display(r)}: " + (
                      "osascript could not be run, or gave no answer in 15 seconds, so whether a window opened is "
                      "not known" if rc == 99 else
                      f"NO window was opened: osascript, asked to open one in Terminal, failed with exit code {rc}"
                      + (f", in its own words: {said}" if said else ", and said nothing"))
                      + ". To see that session, type the line on the next line in a terminal:")
                print(line)
                continue
        else:
            base = os.path.basename(term)
            if base == "gnome-terminal":
                argv = [term, "--title", display(r), "--"] + att
            elif base in ("xterm", "x-terminal-emulator"):
                argv = [term, "-T", display(r), "-e"] + att
            else:
                argv = [term, "-e"] + att
            subprocess.Popen(argv, start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"opened a window for {display(r)}")
        time.sleep(0.5)
    if not desk:
        print("No desktop here, so no window was opened. Type a line above in a terminal to see that session.")
    return 1 if failed else 0


# ---------- setup ----------
# G5.31 (T132), family rule 31 (v.5): each path in a service file is written as that file's own grammar takes ONE
# word, or setup refuses before its first write; and setup and the census read back what the service manager holds
# and say "set up" only when it is, word for word, what was meant.
SERVICE_LINES = (("windstorm-tardigrade-revive.service", "boot service", ["revive", "--boot"]),
                 ("windstorm-tardigrade-record.service", "record service", ["record"]))
BOOT_LINE = 'sleep "$1"; shift; exec "$@"'      # a Mac's boot job: the wait, then the arguments as they are


def unit_word(v, program=False):
    """v as systemd's grammar for a start line takes ONE word (systemd.service(5) "Command lines", systemd.syntax(7)
    "Quoting"), or None where that grammar cannot carry it. Always in double quotes; a percent sign is doubled (it
    begins a specifier anywhere on the line). An argument: the backslash and the double quote go behind a backslash,
    the dollar sign is doubled (it begins a variable). The program, the line's first word: systemd refuses a
    program whose path holds a double quote, an apostrophe or a backslash however it is written (systemd 255's own
    checker, 2026-11-25), and the dollar sign has no doubled form there, so this writer takes no dollar sign in a
    program's path at all: one rule, no spelling to guess. Neither carries a control character, or a path that is
    not text."""
    try:
        v.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if not v or any(ord(c) < 32 or ord(c) == 127 for c in v):
        return None
    if program:
        if not v.startswith("/") or any(c in v for c in "\"'\\$"):
            return None
        return '"' + v.replace("%", "%%") + '"'
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'


def exec_line(py, script, verb):
    """the start line: the two paths each as one word, the tool's own words as they are"""
    return " ".join([unit_word(py, True) or "", "-I", unit_word(script) or ""] + verb)


def held_words(py, script, verb):
    """the start line's words as systemd holds them once it has read the unit: the program and each argument, with
    a dollar sign in an argument still doubled (systemd makes one of the two only when it starts the program)"""
    return [py, "-I", script.replace("$", "$$")] + verb


def shown(path):
    """a path as a line shows it to a person, between square brackets: as it stands where a line can carry every
    character of it; else CHANGED, and the line says so (family rule 31 (B)). A question mark stands for a backtick,
    for a dollar sign before a parenthesis, and for every character a line breaks on or a terminal acts on, decided
    by the character's class and not by a list: all that is not printable (the control characters, U+2028, U+2029,
    what is not text)."""
    out = "".join("?" if c == "`" or (c == "$" and path[i + 1:i + 2] == "(") or not c.isprintable() else c
                  for i, c in enumerate(path))
    n = sum(1 for a, b in zip(path, out) if a != b)
    return f"[{out}]" + (f" (shown changed: {n} character(s) stand as a question mark)" if n else "")


def cannot_carry(py, script):
    """the one line for a path that this machine's service file cannot carry as one value, or '' (before any write)"""
    tail = (" Nothing was installed and no file was written (only Tardigrade's own settings and state folders, "
            "which every command makes, empty if they were not there)." + of_the_copy())

    def text(v):
        try:
            v.encode("utf-8")
        except UnicodeEncodeError:
            return False
        return bool(v) and not any(ord(c) < 32 or ord(c) == 127 for c in v)
    if WIN:
        for what, v in (("Tardigrade's installed copy", script), ("the Python that ran setup", py)):
            found = [] if text(v) else ["a control character or is not text"]
            found += [name for c, name in ((";", "a semicolon (Windows Terminal ends a command there)"),
                                           ("%", "a percent sign (Task Scheduler reads a variable there)"),
                                           ("$(", "a dollar sign before a parenthesis (Task Scheduler reads a variable there)"))
                      if c in v]
            if found:
                return (f"NOT set up: a scheduled task cannot carry the path of {what}, {shown(v)}: it holds "
                        + " and ".join(found) + "." + tail + (
                            " Run setup with a Python whose path holds none of these." if v is py else " The copy lies "
                            "under your user folder, so Tardigrade can be set up only in an account whose folder's path "
                            "holds none."))
        return ""
    kind = "launchd" if MAC else "systemd service"
    if not text(script):
        return (f"NOT set up: a {kind} file cannot carry the path of Tardigrade's installed copy, {shown(script)}: it "
                "holds a control character (a line break or the like) or is not text. The copy lies under the home "
                "folder, so Tardigrade can be set up only in an account whose home folder's path holds none." + tail)
    if not text(py) or (not MAC and unit_word(py, True) is None):
        found = [] if text(py) else ["a control character (a line break or the like) or is not text"]
        if not MAC:
            found += [name for c, name in (('"', "a double quote"), ("'", "an apostrophe"), ("\\", "a backslash"),
                                           ("$", "a dollar sign")) if c in py]
        holds = ("it holds " + " and ".join(found)) if found else "it is not a whole path"
        here = os.path.abspath(__file__)
        # a command is printed only where it carries this script's own path exactly and no line can be made of it
        again = ("for example: /usr/bin/python3 -I " + shlex.quote(here) + " setup" if shown(here) == f"[{here}]" else
                 "for example /usr/bin/python3; this script's own path cannot stand in a command on one line: "
                 + shown(here))
        return (f"NOT set up: a {kind} file cannot carry the path of the Python that ran setup, {shown(py)}: "
                f"{holds}." + tail + " Run setup with a Python whose path holds none of these, " + again)
    return ""


def units(py, script):
    revive_unit = f"""[Unit]
Description=Windstorm Tardigrade: bring Claude Code sessions back after boot, never a second copy

[Service]
Type=oneshot
RemainAfterExit=yes
# the tmux server it starts must outlive this one-shot service
KillMode=process
TimeoutStartSec=0
Nice=5
ExecStartPre=/bin/sleep {int(float(CFG["boot_wait_s"]))}
ExecStart={exec_line(py, script, ["revive", "--boot"])}

[Install]
WantedBy=default.target
"""
    record_unit = f"""[Unit]
Description=Windstorm Tardigrade: write down the live Claude Code sessions (reads only)

[Service]
Type=oneshot
Nice=10
ExecStart={exec_line(py, script, ["record"])}
"""
    timer = """[Unit]
Description=Windstorm Tardigrade: record the live sessions every 5 minutes

[Timer]
OnBootSec=5min
OnUnitActiveSec=5min

[Install]
WantedBy=timers.target
"""
    return {"windstorm-tardigrade-revive.service": revive_unit, "windstorm-tardigrade-record.service": record_unit,
            "windstorm-tardigrade-record.timer": timer}


# G5.69 (T239): THE TWO SCHEDULED TASKS ON WINDOWS, this account's alone: its identifier is in their names
WIN_TASKS = (("revive", "the sign-in task"), ("record", "the record task"))
TASK_MARK = "Windstorm Tardigrade: "        # the first words of each one's description: a task without them is not ours
ADMINS_SID = "S-1-5-32-544"     # Administrators: the owner of a task an elevated run made (seen 2026-12-20, tgk1220)


def admin_made(names):
    """G5.70 (T240): the sentence for tasks whose owner READ as Administrators, or "" where any of them was another owner
    or could not be read: the cause is said only where it was read, and a failed read is never "not an administrator".
    The owner shows a run with an administrator's rights made it, not what kind of run. Each name's owner is read once
    here: a caller keeps the answer, so what it says comes from one read."""
    if not names or any(winapi().task_owner(n)[0] != ADMINS_SID for n in names):
        return ""
    return (("These tasks were made" if len(names) > 1 else "This task was made")
            + " by a run with administrator rights, such as a terminal run as administrator.")


def admin_step(names):
    """G5.70 (T240): who can take away tasks an ordinary run cannot. Another administrator's own uninstall reads only
    the tasks named with its own account, so that person is given the tasks' names, never this uninstall."""
    return ("If this account is not an administrator on this computer, the person who administers it deletes "
            + ("these tasks" if len(names) > 1 else "this task") + " in Task Scheduler: "
            + " and ".join(f'"{n}"' for n in names) + ".")


def task_name(kind, sid):
    """the task's name; the tests' own tasks carry the tag of their run"""
    tag = os.environ.get("TARDIGRADE_FAKE_TASK_TAG", "") if TESTING else ""
    return f"Windstorm Tardigrade {kind} {sid}" + (f" {tag}" if tag else "")


def task_words(script, kind):
    """a task's arguments as one line, quoted as Windows reads a program's words"""
    return subprocess.list2cmdline(["-I", script] + (["revive", "--boot"] if kind == "revive" else ["record"]))


def task_xml(kind, py, script, sid):
    """one task as Task Scheduler reads it: at this account's own sign-in (revive), or every 5 minutes (record); with the
    account's own rights, on its own desktop, on battery too, never twice at once. The sign-in task has no time limit and
    the priority a program you start has: the sessions it starts have it from it."""
    from xml.sax.saxutils import escape
    trigger = (f"<LogonTrigger><Enabled>true</Enabled><UserId>{sid}</UserId>"
               f"<Delay>PT{int(float(CFG['boot_wait_s']))}S</Delay></LogonTrigger>" if kind == "revive" else
               "<TimeTrigger><Repetition><Interval>PT5M</Interval></Repetition><StartBoundary>"
               + ("2099" if TESTING and os.environ.get("TARDIGRADE_FAKE_TASK_TAG") else "2026")
               + "-01-01T00:00:00</StartBoundary><Enabled>true</Enabled></TimeTrigger>")
    about = TASK_MARK + ("bring Claude Code sessions back after you sign in, never a second copy" if kind == "revive" else
                         "write down the live Claude Code sessions (reads only)")
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
<RegistrationInfo><Description>{about}</Description></RegistrationInfo>
<Triggers>{trigger}</Triggers>
<Principals><Principal id="Author"><UserId>{sid}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><Enabled>true</Enabled><ExecutionTimeLimit>{"PT0S" if kind == "revive" else "PT10M"}</ExecutionTimeLimit><Priority>{5 if kind == "revive" else 7}</Priority></Settings>
<Actions Context="Author"><Exec><Command>{escape(py)}</Command><Arguments>{escape(task_words(script, kind))}</Arguments></Exec></Actions>
</Task>
"""


def like_written(meant, got):
    """is got the text meant, as schtasks prints it? A letter outside ASCII comes back as another one or a question mark
    (its output is in a code page), so each such letter is read as any one or two; every other character is compared"""
    return re.fullmatch("".join(re.escape(c) if ord(c) < 128 else ".{1,2}" for c in meant), got or "", re.S) is not None


def task_read(name):
    """One read of a scheduled task -> ("there", what it holds) or ("gone", "") or ("unread", why). Gone only where
    Windows answers with its own words for "file not found", or where its whole list was read and has no such name."""
    rc, out, err = winapi().schtasks(["/Query", "/TN", name, "/XML"])
    if rc == 0:
        import xml.etree.ElementTree as ET
        at = out.find("<Task")
        try:
            root = ET.fromstring(re.sub(r'\sxmlns="[^"]*"', "", out[at:], count=1)) if at >= 0 else None
        except ET.ParseError:
            root = None
        return ("unread", "Task Scheduler's answer about it was not the task") if root is None else ("there", root)
    if rc == 99:
        return "unread", err
    said = " ".join((out + " " + err).split())
    missing = winapi().error_text(2)
    if missing and re.search("".join(re.escape(c) if ord(c) < 128 else ".{1,2}" for c in missing), said, re.S):
        return "gone", ""
    rc2, out2, err2 = winapi().schtasks(["/Query", "/FO", "CSV", "/NH"])
    if rc2 == 0 and out2.strip() and name not in out2:
        return "gone", ""
    return "unread", f"schtasks ended with exit code {rc}" + (f" (\"{said[:200]}\")" if said else "")


def task_text(root, path):
    return (root.findtext(path) or "").strip()


def task_ours(root):
    return task_text(root, "RegistrationInfo/Description").startswith(TASK_MARK)


def task_faults(kind, root, py, script):
    """what keeps this task from doing what setup made it for, in words; empty where it is as setup wrote it"""
    out = []
    if task_text(root, "Settings/Enabled").lower() == "false":
        out.append("is switched off in Task Scheduler")
    trig = [t for t in root.findall("Triggers/" + ("LogonTrigger" if kind == "revive" else "TimeTrigger"))
            if task_text(t, "Enabled").lower() != "false"
            and (kind == "revive" or task_text(t, "Repetition/Interval") == "PT5M")]
    if not trig:
        out.append("has no working start at your sign-in" if kind == "revive" else "does not run every 5 minutes")
    if task_text(root, "Principals/Principal/LogonType") != "InteractiveToken":
        out.append("does not run on your desktop")
    does = list(root.find("Actions")) if root.find("Actions") is not None else []
    if len(does) != 1 or does[0].tag != "Exec" or not like_written(py, task_text(does[0], "Command")) \
            or not like_written(task_words(script, kind), task_text(does[0], "Arguments")):
        out.append("does not start what setup wrote")
    return out


def win_will_refuse():
    """G5.69 (T239): what would stop the two tasks, read before the first write -> None, or (the line, its step)"""
    sid, why = winapi().account()
    if not sid:
        return f"NOT set up: which account this is could not be read ({why}).", "run setup again in a minute"
    for kind, what in WIN_TASKS:
        state, got = task_read(task_name(kind, sid))
        if state == "unread":
            return (f"NOT set up: whether {what} is there already could not be read: {got}.",
                    "run setup again once Task Scheduler answers")
        if state == "there" and not task_ours(got):
            return (f"NOT set up: Task Scheduler holds a task named \"{task_name(kind, sid)}\" that Tardigrade does not know "
                    "as its own, and setup does not write over it.",
                    "rename that task in Task Scheduler or remove it, then run setup again")
    return None


def tasks_off(sid, why):
    """G5.70 (T240): deletes this account's two tasks, by their names and only where they carry our mark, and reads each
    gone -> [(what, state, why, deleted by this run)], state "gone", "there" or "unread". A task of that name that is not
    ours is left, and counts as ours being gone. No run of them is ended: the sessions a sign-in run started are its
    children, and a run's end could be theirs. uninstall waits for it instead. sid, why: winapi().account()'s answer."""
    if not sid:
        return [(what, "unread", f"which account this is could not be read: {why}", False) for _, what in WIN_TASKS]
    out = []
    for kind, what in WIN_TASKS:
        name, told, said = task_name(kind, sid), False, ""
        state, got = task_read(name)
        if state == "there" and not task_ours(got):
            out.append((what, "gone", f"a task named \"{name}\" is there that Tardigrade does not know as its own: left "
                        "as it is", False))
            continue
        if state == "there":
            rc, o, e = winapi().schtasks(["/Delete", "/TN", name, "/F"])
            told, said = True, " ".join((e or o).split())[:200] if rc else ""
            state, got = task_read(name)
        out.append((what, state, "" if state == "gone" else got if state == "unread" else
                    "Task Scheduler still holds it" + (f": \"{said}\"" if said else ""), told and state == "gone"))
    return out


def tasks_not_off(offs, run=0, sid=""):
    """G5.70 (T240): uninstall's stop on Windows where a task was not read gone, or where a revive (run: its process, or
    why that could not be told) began while the tasks were taken away. No file has been removed -> 1 where a task is still
    there, or a revive runs; 3 where the only trouble is a read. A task still there is one an ordinary run could not
    delete: the step is uninstall in a terminal run as administrator, and the cause is said only where its owner read
    as Administrators (seen 2026-12-20, tgk1220: "ERROR: Access is denied." at Medium for a task made at High)."""
    on = any(state == "there" for _, state, _, _ in offs)
    still = [task_name(kind, sid) for kind, what in WIN_TASKS for w, state, _, _ in offs if w == what and state == "there"]
    said_else = on or any(state != "gone" for _, state, _, _ in offs)
    if run and not said_else:
        on = not isinstance(run, str)
        print("Tardigrade is NOT off this computer yet: " + (f"a revive began meanwhile (process {run})" if on else
              f"whether a revive runs could not be told ({run})") + ", and uninstall takes no file away under one. What it "
              "read of each task:")
    else:
        print(("Tardigrade is NOT off this computer: uninstall" if on else
               "Uninstall could not read whether Tardigrade's two scheduled tasks are gone: it")
              + " removes no file before it has read both gone. What it read of each:")
    for what, state, why, told in offs:
        print(f"  {what}: " + (("deleted by this run" if told else "not there") + (f" ({why})" if why else "")
                               if state == "gone" else f"STILL THERE ({why})" if state == "there" else
                               f"could not be read ({why})"))
    if run and said_else:
        print((f"A revive runs now (process {run})" if not isinstance(run, str) else
               f"Whether a revive runs could not be told ({run})") + ", and uninstall takes no file away under one.")
    if any(told for _, _, _, told in offs):
        print("What this run deleted, setup makes again.")
    cause = admin_made(still) if still and not run else ""
    if cause:
        print(cause)
    print("Running sessions were not touched.")
    if still and not run:
        print(f"Next step: open a terminal with Run as administrator and run uninstall there: {own_line('uninstall')}")
        print(admin_step(still))
        return 1
    print("Next step: run uninstall again " + ("in a minute" if isinstance(run, str) else "when that revive has ended" if run
                                               else "once Task Scheduler answers") + f": {own_line('uninstall')}")
    return 1 if on else 3


def make_tasks(py, script):
    """gives Task Scheduler the two tasks, from a file each that is taken away again -> None, or (what was not taken and
    why, what was taken before it)"""
    sid, took = winapi().account()[0], []
    for kind, what in WIN_TASKS:
        f = os.path.join(STATE, f"task-{kind}.xml")
        write_whole(f, task_xml(kind, py, script, sid).encode("utf-16", "strict"), 0o600)
        try:
            rc, out, err = winapi().schtasks(["/Create", "/TN", task_name(kind, sid), "/XML", f, "/F"])
        finally:
            try:
                os.remove(f)
            except OSError:
                pass            # held by another program for a moment: the next setup writes over it
        if rc != 0:
            said = " ".join((err or out).split())[:300]
            return f"Task Scheduler did not take {what} (exit {rc}" + (f": \"{said}\"" if said else "") + ")", took, kind
        took.append(what)
    return None


def job_words(label, py, script):
    """a launchd job's arguments, one string each. The record job is the program and its arguments. The boot job waits
    first: a shell is handed a FIXED line and, after it, the wait and the arguments; no path is part of the line."""
    if "revive" in label:
        return ["/bin/sh", "-c", BOOT_LINE, "tardigrade", str(int(float(CFG["boot_wait_s"]))),
                py, "-I", script, "revive", "--boot"]
    return [py, "-I", script, "record"]


def plist(label, py, script, extra):
    from xml.sax.saxutils import escape
    out = escape(os.path.join(STATE, label + ".out"))
    args = "".join(f"<string>{escape(a)}</string>" for a in job_words(label, py, script))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{label}</string>
<key>ProgramArguments</key><array>{args}</array>
{extra}
<key>AbandonProcessGroup</key><true/>
<key>StandardOutPath</key><string>{out}</string>
<key>StandardErrorPath</key><string>{out}</string>
</dict></plist>
"""


def user_env():
    rt = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return dict(os.environ, XDG_RUNTIME_DIR=rt,
                DBUS_SESSION_BUS_ADDRESS=os.environ.get("DBUS_SESSION_BUS_ADDRESS") or f"unix:path={rt}/bus")


NOTHING_MADE = "Nothing was installed, and no file or folder was made."
# systemctl --user with no bus to reach: "Failed to connect to bus: No medium found" (systemd 255), "Failed to connect
# to user scope bus via local transport: No such file or directory" (systemd 262)
NO_BUS = re.compile(r"Failed to connect to (?:\S+ ){0,3}bus\b")


def will_refuse():
    """G5.17 (T83 a) and G5.22 (T95), family rule 11: what will refuse is asked before the first write. On a Mac,
    launchd loads a job for an account only while that account is logged in at the screen: `launchctl print
    gui/<uid>` answers exit 125 when it is not. On Linux, systemctl --user that reaches no user manager answers
    nothing on stdout and "Failed to connect to bus" on stderr: there is none, or one runs that this shell cannot
    reach (G5.32, T133: seen), and the line says only that none was reached. Returns the stop line for those two
    answers and None for every other one: any other answer is not a "no", so setup goes on as it did before this
    read."""
    if MAC:
        uid = os.getuid()
        rc, _, err = run_err(["launchctl", "print", f"gui/{uid}"], timeout=10)
        if rc != 125:
            return None
        said = (cut_lines(err.strip()) or [""])[0].strip()[:200]
        return (f"NOT set up: this account is not logged in at this Mac's screen, and launchd loads a job for an "
                f"account only while it is. `launchctl print gui/{uid}` answered exit 125"
                + (f" (\"{said}\")" if said else "") + ".")
    rc, out, err = run_err(["systemctl", "--user", "is-enabled", BOOT_UNITS[0]], timeout=10, env=user_env())
    said = [x.strip() for x in cut_lines(err) if NO_BUS.search(x)]
    if out.strip() or not said:
        return None
    return ("NOT set up: this shell cannot reach a systemd user manager to hand the boot service to. "
            f"`systemctl --user` answered \"{said[0][:200]}\" (exit {rc}).")


SYSTEM_PY = "/usr/bin/python3"
APPLE_OWNED = ("Xcode's folder", "the folder of Apple's command line tools")


def updater_owned(path):
    """G5.26 (T101), family rule 29 (f): the updater whose folder a program's path lies in, or "". Such a folder goes
    when that thing is updated or removed, and a stored command that names it then stops without a word."""
    for mark, what in ((".app/Contents/Developer/", APPLE_OWNED[0]), ("/CommandLineTools/", APPLE_OWNED[1]),
                       ("/Cellar/", "Homebrew's Cellar")):
        if mark in path:
            return what
    for shape, what in ((r"/versions/[^/]+/bin/[^/]+$", "a pyenv version folder"),
                        (r"/installs/[^/]+/[^/]+/bin/[^/]+$", "a mise or asdf version folder"),
                        (r"/pkgs/[^/]+/bin/[^/]+$", "a conda package folder")):
        if re.search(shape, path):
            return what
    return ""


def meets_floor(py):
    """does this program answer as a Python at the floor or above? Asked by running it."""
    rc, out = run([py, "-I", "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"], timeout=20)
    try:
        return rc == 0 and tuple(int(x) for x in out.split()[:2]) >= FLOOR
    except ValueError:
        return False


def win_answers(py):
    """G5.69 (T239): how a program answers when asked which Python it is -> ("yes" or "old", its version), ("stand-in", "")
    for the program Windows puts under the name python.exe, which opens the Microsoft Store, or ("unread", why)"""
    try:
        r = subprocess.run([py, "-I", "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=60, **NO_WINDOW)
    except subprocess.TimeoutExpired:
        return "unread", "it gave no answer within 60 s"
    except (OSError, ValueError) as e:
        return "unread", f"it could not be started ({getattr(e, 'strerror', None) or e})"
    said = as_text(r.stdout).strip()
    if r.returncode == 0 and re.fullmatch(r"\d+\.\d+\.\d+", said):
        return ("yes" if vkey(said)[:2] >= FLOOR else "old"), said
    if r.returncode == 9009 or "Python was not found" in as_text(r.stdout) + as_text(r.stderr):
        return "stand-in", ""
    return "unread", f"it ended with exit code {r.returncode} and gave no version"


def win_python():
    """G5.69 (T239): stored_python() on Windows. What decides is how the program answers, never the folder it lies in.
    The tasks name pythonw.exe beside it, where that answers as the same Python: it opens no window."""
    ran = sys.executable or ""
    want = os.path.expanduser(str(CFG.get("python") or "")) or ran
    floor = "%d.%d" % FLOOR
    state, said = win_answers(want) if win_full(want) else ("unread", "it is not a whole path")
    if state != "yes":
        why = (f"it is Python {said}, older than {floor}" if state == "old" else
               "it is not a Python: it is the program Windows puts under that name, which opens the Microsoft Store"
               if state == "stand-in" else f"whether it is a Python could not be read: {said}")
        step = (f"correct `python` in {os.path.join(CFG_DIR, 'config.json')} or take it out, then run setup again"
                if want != ran else f"run setup with the python.exe of a Python {floor} or newer, by its whole path")
        return ran, "", "", (f"NOT set up: the tasks would run with {want}, and {why}. {NOTHING_MADE}{of_the_copy()} Next "
                             f"step: {step}.")
    quiet = os.path.join(os.path.dirname(want), "pythonw.exe")
    if os.path.basename(want).lower() == "pythonw.exe" or (os.path.lexists(quiet) and win_answers(quiet) == (state, said)):
        return ran, (want if os.path.basename(want).lower() == "pythonw.exe" else quiet), "", ""
    return ran, want, (f"No pythonw.exe beside {want} answered as the same Python, so the two tasks run {want}: a black "
                       "window shows for a moment every 5 minutes."), ""


def stored_python():
    """G5.26 (T101): the python that setup writes into the units and the launchd files. -> (the python that runs
    this setup, the one to write, a line to say when they differ, a stop). The path as the person ran it, not
    resolved further, unless it lies in a folder an updater owns: Apple's python is written as /usr/bin/python3
    (the name that stays when Xcode moves), a Homebrew python by its opt or bin folder, never by its Cellar; for a
    version folder (pyenv, mise, asdf, a conda package folder) the system's python3 where that meets the floor.
    Where there is no such python, setup stops before its first write; the `python` setting is the person's word."""
    if WIN:
        return win_python()
    ran = sys.executable or shutil.which("python3") or SYSTEM_PY
    floor = "%d.%d" % FLOOR
    cfgf = os.path.join(CFG_DIR, "config.json")
    want = os.path.expanduser(str(CFG.get("python") or ""))
    if want:
        if meets_floor(want):
            return ran, want, "", ""
        return ran, "", "", (f"NOT set up: the `python` setting names {want}, and that did not answer as a Python "
                             f"{floor} or newer. {NOTHING_MADE}{of_the_copy()} Next step: correct `python` in {cfgf} or take it out, "
                             "then run setup again.")
    own = updater_owned(ran) or (updater_owned(os.path.realpath(ran)) if MAC else "")
    if MAC and not own:
        rc, out = run(["xcode-select", "-p"], timeout=10)
        dev = out.strip()
        if rc == 0 and dev.startswith("/") and (os.path.realpath(ran) + "/").startswith(os.path.realpath(dev) + "/"):
            own = APPLE_OWNED[0]
    if not own:
        return ran, ran, "", ""
    pick = ""
    if MAC and own in APPLE_OWNED:
        pick = SYSTEM_PY        # Apple's own name for the python that runs this setup; it is not run again to ask
    else:
        m = re.match(r"(.*)/Cellar/([^/]+)/[^/]+/bin/([^/]+)$", ran)
        cands = [f"{m.group(1)}/opt/{m.group(2)}/bin/{m.group(3)}", f"{m.group(1)}/bin/{m.group(3)}"] if m else []
        cands = [c for c in cands if os.path.isfile(c) and os.path.realpath(c) == os.path.realpath(ran)]
        system = (TESTING and os.environ.get("TARDIGRADE_FAKE_SYSTEM_PYTHON")) or SYSTEM_PY
        # on a Mac without Apple's developer tools, /usr/bin/python3 opens their install window: it is not run there
        if not MAC or run(["xcode-select", "-p"], timeout=10)[0] == 0:
            cands.append(system)
        for c in cands:
            if not updater_owned(c) and meets_floor(c):
                pick = c
                break
    if pick:
        return ran, pick, (f"The python written into the boot service and the record timer is {pick}, not {ran} that "
                           f"runs this setup: that one is in {own}, which goes when it is updated or removed."), ""
    return ran, "", "", (f"NOT set up: the python that runs this setup, {ran}, is in {own}, which goes when it is "
                         "updated or removed; the boot service would then stop without a word. Tardigrade found no "
                         f"other Python {floor} or newer to name ({SYSTEM_PY} is not there or is older). {NOTHING_MADE}{of_the_copy()} "
                         f"Next step: put {{\"python\": \"/whole/path/to/python3\"}} into {cfgf} (make the file if it "
                         f"is not there), naming a Python {floor} or newer that stays where it is, then run setup "
                         "again.")


def program_state(path):
    """G5.26: is a stored program still there? -> ("there" | "gone" | "not a program" | "unread", why)"""
    try:
        st = os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return "gone", ""
    except OSError as e:
        return "unread", e.strerror or type(e).__name__
    if not stat.S_ISREG(st.st_mode) or not os.access(path, os.X_OK):
        return "not a program", ""
    return "there", ""


def program_named(text, kind):
    """the python a unit or a launchd file of ours names, read in each form a version of the tool has written; ""
    where none is found. From 0.1.10.4 on a unit's start line holds it as one quoted word with each percent sign
    doubled, and a launchd file holds each argument as a string of its own (T132); before that the path stood as it
    was, on a Mac inside one shell line."""
    if kind == "unit":
        m = re.search(r'^ExecStart="([^"]*)" -I ', text, re.M)
        if m:
            return m.group(1).replace("%%", "%")
        m = re.search(r"^ExecStart=(.+?) -I ", text, re.M)
        return m.group(1) if m else ""
    from xml.sax.saxutils import unescape
    m = re.search(r"<key>ProgramArguments</key><array>(.*?)</array>", text, re.S)
    words = [unescape(w) for w in re.findall(r"<string>(.*?)</string>", m.group(1), re.S)] if m else []
    if "-I" in words[1:]:
        return words[words.index("-I", 1) - 1]
    m = re.search(r"<string>(?:sleep \d+; )?exec (.+?) -I ", text)
    return m.group(1) if m else ""


def stored_programs():
    """G5.26 (T101), family rule 29 (f) (ii): the python each unit or launchd file of ours names, read from the file
    itself, and whether it is still there. No path lasts for ever, and a job whose program is gone cannot say so."""
    out = []
    for p, kind in our_places(os.path.join(INSTALL_DIR, "tardigrade.py")):
        if kind not in ("unit", "plist") or p.endswith(".timer") or not os.path.lexists(p) or not is_ours(p, kind):
            continue
        what = ("the boot service" if "revive" in os.path.basename(p) else "the record service") if kind == "unit" \
            else os.path.basename(p)[:-len(".plist")]
        row = {"file": p, "what": what, "program": "", "state": "unread", "why": ""}
        try:
            with open(p, encoding="utf-8", errors="surrogateescape") as f:
                text = f.read()
        except OSError as e:
            row["why"] = e.strerror or type(e).__name__
            out.append(row)
            continue
        named = program_named(text, kind)
        if not named:
            row["why"] = "its program line was not found"
        else:
            row["program"] = named
            row["state"], row["why"] = program_state(named)
        out.append(row)
    return out


def setup():
    ran, py, py_note, py_stop = stored_python()
    script = os.path.join(INSTALL_DIR, "tardigrade.py")
    # G5.26: where setup has no python to write (py_stop, said below at its place), there is no path of one to carry
    cannot = "" if py_stop else cannot_carry(py, script)
    if cannot:          # G5.31: a path the service file cannot carry stops setup before its first write
        print(cannot)
        return 1
    if "--print-units" in ARGS and WIN:
        sid, why = winapi().account()
        for kind, _ in WIN_TASKS if sid else ():
            print(f"### {task_name(kind, sid)}\n{task_xml(kind, py or ran, script, sid)}")
        if not sid:
            print(f"Which account this is could not be read ({why}), so the tasks are not shown.")
        return 0 if sid else 3
    if "--print-units" in ARGS:
        for name, text in units(py or ran, script).items():
            print(f"### {name}\n{text}")
        return 0
    if WIN:
        pass        # no tmux there: each session has a window of its own
    elif not CFG["tmux"]:
        print("tmux is not installed. Tardigrade starts sessions inside tmux, so they outlive their windows." + of_the_copy() + "\n"
              + tmux_install())
        return 1
    bad = note_problem(str(CFG.get("wake_text") or ""))
    if bad:
        print(f"wake_text is refused: its words \"{bad}\" read as Claude Code's usage or limit notice, and Tardigrade "
              "would take its own note for one. The default note is used until you change wake_text in config.json.")
    # G5.80 (T282): a place setup would write that cannot be read (on Windows, a path under a folder link) is never
    # taken for free, and no read here ends in a traceback: each is named before any write, and a dry run says so too
    unread = setup_unread(script)
    link = any(winerror_at(p) == 448 for p, _ in unread)     # a place under a folder link this logon cannot cross
    me, me_why = "", ""
    try:
        me = os.path.realpath(os.path.abspath(__file__))
    except OSError as e:
        me_why, link = unread_why(e), link or getattr(e, "winerror", None) == 448
    theirs = []
    for p, kind in our_places(script):
        if not os.path.lexists(p) or is_ours(p, kind) or any(under(p, u) for u, _ in unread):
            continue
        try:
            if me_why:
                unread.append((p, f"whether it is the script setup runs from could not be read ({me_why})"))
            elif os.path.realpath(p) != me:
                theirs.append(p)
        except OSError as e:
            unread.append((p, f"could not be read ({unread_why(e)})"))
            link = link or getattr(e, "winerror", None) == 448
    if unread:
        print("NOT set up: setup could not read these places it would write, so it writes nothing there:")
        for p, said in unread:
            print(f"  {p}: {said}")
        print(NOTHING_MADE + of_the_copy() + (CANNOT_YET if link else " Run setup again once they can be read."))
        return 1
    if theirs:      # G3.28: setup is where a person's file stops, before any write
        print(f"NOT set up: Tardigrade does not know these as its own, each {NOT_OWN_KIND}, and setup does not "
              "write over them:")
        for p in theirs:
            print(f"  {p}")
        print("Move them out of the way, then run setup again. " + NOTHING_MADE if not of_the_copy() else
              NOTHING_MADE + of_the_copy() + " Move the files named above out of the way, then run setup again.")
        return 1
    refused = win_will_refuse() if WIN else will_refuse()
    if refused:         # G5.17 (a), G5.22: the stop comes before the first write, and a dry run says it too
        refused, step = refused if WIN else (refused, unread_step())
        print(refused + " " + NOTHING_MADE + of_the_copy() + " " + step[0].upper() + step[1:] + ".")
        return 1
    if CFG_READ["state"] == "unread":       # G5.36 (T143): the person's file is not written over, and nothing else is either
        until = ("" if not starts_nothing() else
                 " Until it is mended this version brings nothing back. " + copy_line()
                 if copy_line() else " Until it is mended nothing is brought back, by a restart or by a revive.")
        print(settings_stop("Setup did nothing.", until))
        return 4
    if py_stop:         # G5.26: no python to name that stays; said before the first write, and by a dry run too
        print(py_stop)
        return 1
    # G5.10 (T51): a script older than the installed copy stops here, having changed nothing
    had = os.path.lexists(script)
    was = version_of(script) if had else ""
    if was and vkey(was) > vkey(VERSION) and "--downgrade" not in ARGS:
        print(f"NOT set up: the installed copy is version {was}, and this script is the older version {VERSION}. Setup "
              f"from it would move this computer back, so it stopped. {NOTHING_MADE}{of_the_copy()} To go on with {was}, run setup from "
              f"version {was} or newer. To move back to {VERSION} on purpose: setup --downgrade. That word is the "
              "person's choice: an agent does not give it for them unasked.")
        return 1
    # G5.46 (T170): a newer version wrote the record, and this is not the person's --downgrade: setup says so first,
    # with the step, and goes on; the record keeps the newer one as its newest, so the line goes on being said
    newer = newer_writer() if "--downgrade" not in ARGS else ""
    if newer:
        print(older_copy_line(newer) + f" To make version {VERSION} the newest here on purpose: setup --downgrade. That "
              "word is the person's choice: an agent does not give it for them unasked.", flush=True)
    before = (f"version {was}" + (" (the same)" if was == VERSION else "")) if was else (
        "a copy whose version could not be read" if had else "none")
    new, older = not_there_yet(), read_made()       # G3.26 (T73): read before the first write
    if DRY:
        print(f"would copy this script to {script}, " + (
            "make two scheduled tasks for this account alone (one brings sessions back after you sign in, one writes down "
            "every 5 minutes which run), both with no administrator rights," if WIN else
            "install the boot service and the 5-minute record timer,") + " and record once")
        print(f"this script is version {VERSION}; installed now: {before}")
        if py_note:
            print(py_note)
        if WIN:
            print("their names: " + " and ".join(task_name(k, winapi().account()[0]) for k, _ in WIN_TASKS))
        elif not MAC:
            print("would have `systemctl --user enable` make its two links: "
                  + " and ".join(link for link, _ in wants_links()))
        if new:
            print("would make these folders, which are not there now (uninstall takes them away again when they "
                  "are empty): " + ", ".join(new))
        return 0
    planted_pause("setup_read")     # G5.80 (T282), tests only: a place goes unread after setup's own read
    READS[0] = False        # from here setup writes: its two own folders first, closed to others (G3.30)
    try:
        return setup_writes(script, py, new, older, before, py_note)
    except OSError as e:
        # G3.25 (T72): a write the system refused ends in the tool's own words, never a traceback; every file setup
        # writes is written whole or not at all, so what stood under that name is as it was
        where = e.filename or "one of its files"
        state, why = path_state(e.filename) if e.filename else ("none", "")     # G5.80 (T282): by lstat, not lexists
        print(f"NOT set up: the system refused the write of {where} ({e.strerror or e}). Setup did not finish. "
              + ("Nothing stood there before, and nothing half-written is there now." if state == "none" else
                 f"Whether anything stood there before, and what is there now, could not be read ({why})."
                 if state == "unread" else "What stood there before is whole.")
              + " Run setup again once the system takes the write"
              + (" (no space left: free space there first)." if e.errno in (errno.ENOSPC, errno.EDQUOT) else "."))
        return 1


def setup_writes(script, py, new, older, before, py_note):
    """setup from its first write on (G3.25: a refused write raises OSError, to setup's own NOT line)"""
    keep_settings()
    private_dirs()
    os.makedirs(INSTALL_DIR, exist_ok=True)
    os.makedirs(STATE, exist_ok=True)
    if os.path.abspath(__file__) != script:
        with open(os.path.abspath(__file__), "rb") as f:
            write_whole(script, f.read(), 0o644)
    # G3.42 (T158): the copy is written whole first (G3.25), then its figures: a setup stopped between the two leaves
    # the figures of the copy before, so the census says NO with the step, never yes
    size, sha = copy_figures(script)
    save_cfg_key("service_copy_size", size)
    save_cfg_key("service_copy_sha256", sha)
    # the answer of the manager's reload after the unit files are written (Linux); said only where the read back
    # then finds a start line not held as written
    reload_rc = 0
    if MAC:
        os.makedirs(os.path.join(HOME, "Library", "LaunchAgents"), exist_ok=True)
    elif not WIN:
        os.makedirs(os.path.join(HOME, ".config", "systemd", "user"), exist_ok=True)
    source = from_kept(setup_from() if os.path.abspath(__file__) == script else os.path.abspath(__file__))
    unread_made = write_made(new, older, source)    # kept from the first folder on: a setup that stops later has left its list
    if MAC:
        la = os.path.join(HOME, "Library", "LaunchAgents")
        os.makedirs(la, exist_ok=True)
        uid = str(os.getuid())
        wrote = [script]
        for label, extra in (
                ("ai.thewindstorm.tardigrade-revive", "<key>RunAtLoad</key><true/>"),
                ("ai.thewindstorm.tardigrade-record", "<key>StartInterval</key><integer>300</integer>")):
            p = os.path.join(la, label + ".plist")
            write_whole(p, plist(label, py, script, extra), 0o644)
            wrote.append(p)
            # G5.27 (T107), family rule 30: the job from before is told off and READ gone before this one is loaded
            state, why, _ = job_off(label)
            if state == "gone":
                rc, _, err = run_err(["launchctl", "bootstrap", f"gui/{uid}", p])
                if rc == 0:
                    continue
                # G5.17 (b): the stop says what launchd answered, what it holds now, what is on disk and the step
                said = (cut_lines(err.strip()) or [""])[0].strip()[:200]
                print(f"NOT set up: launchd did not take {label} (exit {rc}" + (f": \"{said}\"" if said else "")
                      + "). Nothing comes back by itself yet.")
                now, now_why = job_read(label)
                print("Read after that: " + ("launchd does not have it." if now == "gone" else
                                             "launchd holds a job of that name." if now == "there" else now_why + "."))
                code = 1
            elif state == "there":
                print(f"NOT set up: {label} was not loaded again, because the one from before did not go: {why}. "
                      "That job from before is still loaded.")
                code = 1
            else:
                print(f"Setup could not read whether launchd let go of {label}: {why}. So it did not load that job "
                      "again, and it does not say it is set up.")
                code = 3
            took = [x for x in BOOT_JOBS if x != label and os.path.join(la, x + ".plist") in wrote]
            if took:
                print(f"launchd took {took[0]} before that, and it stays loaded.")
            print("Setup had written these before launchd answered, and they are on disk:")
            for w in wrote:
                print(f"  {w}")
            print("macOS loads the launch agents in that folder at your next login at this Mac's screen, so "
                  "they may be loaded then. Run setup again: it ends by reading what is loaded. To take them "
                  "off, run uninstall.")
            return code
    elif WIN:
        refused = make_tasks(py, script)
        if refused:
            # G5.70 (T240): a task of ours that is there and was not written over is one an ordinary run cannot change
            name = task_name(refused[2], winapi().account()[0] or "")
            held = task_read(name)[0] == "there"
            cause = admin_made([name]) if held else ""
            print(f"NOT set up: {refused[0]}. Nothing comes back by itself yet."
                  + (f" It took {refused[1][0]} before that, and that stays." if refused[1] else "")
                  + f" The copy {script} is written."
                  + (f" {cause}" if cause else "")
                  + (" Next step: run uninstall in a terminal run as administrator, then run setup again in an ordinary "
                     "terminal." if held else " Next step: run setup again once Task Scheduler takes it."))
            return 1
    else:
        ud = os.path.join(HOME, ".config", "systemd", "user")
        os.makedirs(ud, exist_ok=True)
        for name, text in units(py, script).items():
            write_whole(os.path.join(ud, name), text, 0o644)
        env = user_env()
        reload_rc = run(["systemctl", "--user", "daemon-reload"], env=env)[0]
        run(["systemctl", "--user", "enable", "windstorm-tardigrade-revive.service"], env=env)
        run(["systemctl", "--user", "enable", "--now", "windstorm-tardigrade-record.timer"], env=env)
        unread_made = write_made(new, older, source)    # again: the two .wants folders are there only now, when systemd made them
    for p, why in unread_made:          # G5.81 (T283): named, never dropped from the list
        print(f"The folder {p}, which setup made, could not be read ({why}): it stays on setup's list of the folders "
              f"it made ({made_list()}), so that uninstall names it.")
    # an earlier setup under a wide-open umask left these writable by others: close what is ours (G3.29)
    for p, kind in [] if WIN else [(INSTALL_DIR, "")] + our_places(script):
        try:
            if is_link(p) or not (os.path.isdir(p) if not kind else is_ours(p, kind)):
                continue
            m = os.stat(p).st_mode & 0o7777
            if m & 0o022:
                os.chmod(p, m & ~0o022)
        except OSError:
            pass
    if "--downgrade" in ARGS and newer_writer():    # G5.46 (T170): only the person's word makes this version the newest
        fd = record_lock()[0]
        if fd is not None:
            NEWEST_IS_MINE[0] = True
            write_table(read_table())
            record_unlock(fd)
    save_cfg_key("auto_revive", True)
    save_cfg_key("service_python", py)      # G5.31: what setup wrote, for the read back: the meant side is this
    save_cfg_key("service_script", script)  # record, never what a later terminal's environment says
    # G5.40 (T153), part C: this start counts as revived, and the sessions running now are the ones to remember, only
    # where no session on the record is down (or this start's marker is there already: then as before). Where some
    # are down, or the process list could not be read, setup writes no marker; where some are down it also leaves the
    # record as it was and says so (line 5): the boot run or a typed revive brings them back. On a Mac, as before.
    down = [] if MAC or marker_here() else record_not_running()
    # G5.62 (T203): where this machine's start could not be read, setup writes no marker, its record does nothing
    # and says why (G5.61), and setup never says it is set up (its last line, below)
    start_why, start_step = start_unread()
    if down:
        say_setup_left(down)
    else:
        if down is not None and not start_why:
            write_marker("setup " + time.strftime("%Y-%m-%dT%H:%M:%S") + "\n")
        # T35: a plain record, not a forced one: sessions that vanished are held as the timer's record holds them
        HERDR_WAIT["s"] = 120          # setup's first record: give a loaded machine's Herdr time to answer
        record()
    # G3.33 (T93), family rule 8 (b): setup's last act is the read the census makes, from the things themselves
    missing, unread, seen = boot_read()
    print(seen)
    for line in YOURS:
        print(line)
    if missing and WIN:
        print("NOT set up: " + "; ".join(missing) + ". Run setup again; if this line comes back, tell the maintainer what "
              "it says.")
        return 1
    if missing:
        other = [m for m in missing if m.startswith((NOT_AS_WRITTEN, HELD_BUT))]
        theirs_only = bool(other) and all(HAS_DROPIN in m for m in other)
        # a moment's failure is said as what it is: the reload setup asked for did not answer 0, the manager's list
        # holds other lines than the files setup just wrote, and no drop-in file of the person's own is on the unit
        moment = bool(other) and reload_rc != 0 and all(
            m.startswith(NOT_AS_WRITTEN) and HAS_DROPIN not in m for m in other)
        print("NOT set up: " + "; ".join(missing) + "." + (
            " A drop-in file of your own changes the start lines of the service, and Tardigrade changes no file of "
            "yours. It says set up only where the service manager's list holds the line setup wrote once, as "
            "written and first; with your drop-in as it is, it does not say that sessions come back by themselves."
            if theirs_only else
            " Setup wrote the service files and the service manager does not hold them as written; the reload "
            f"setup asked of it after writing them (daemon-reload) {reload_words(reload_rc)}. Run setup again; if "
            "this line comes back, run uninstall, and tell the maintainer what this said." if moment else
            " Setup wrote the service files and the service manager does not hold them as written: run uninstall, "
            "and tell the maintainer what this said." if other else "" if MAC else " The units are written in "
            "~/.config/systemd/user/. Log out and in, then run setup again.")
            # where the manager's list holds another line, the tool read that it differs, not what that line
            # starts: it says neither that sessions come back nor that nothing does
            + ("" if other else " Nothing comes back by itself yet."))
        if step_line(missing, []):      # the words first; the command last on a line of its own
            print(OWN_AFTER[0].upper() + OWN_AFTER[1:] + ".")
            print(step_line(missing, []))
        return 1
    if unread:
        step = unread_step(unread)
        print("Setup could not read whether it is set up: " + "; ".join(unread) + ". So it does not say it is. "
              + step[0].upper() + step[1:] + ".")
        if step_line([], unread):
            print(step_line([], unread))
        return 3
    print(f"Installed copy: version {VERSION} now; before this setup: {before}.")
    if py_note:
        print(py_note)
    if start_why:
        print(f"\nNOT set up: this machine's start could not be read ({start_why}), so no record was taken and nothing "
              f"would come back by itself after a restart. The {'two tasks' if WIN else 'boot service and the record timer'} "
              f"are in place. Next step: once `{start_step}` answers, run setup again.")
        return 1
    print("\nWindstorm Tardigrade is set up. " + ("But with a skip folder set it writes no session down (below)."
          if WIN and CFG.get("skip_cwd_prefix") and not starts_nothing() else
          "After a restart, your sessions come back by themselves." if not starts_nothing()
          else f"Until {CFG_FILE} is mended, so that {' and '.join(f'{k} holds {kind_said(k)}' for k in CFG_READ['lines'])}, nothing is "
               "brought back, by a restart or by a revive. Once it is, your sessions come back by themselves after a restart:"))
    for line in who_logs_in():
        print(line)
    for line in [] if WIN else open_folder_lines():
        print(line)
    return 0


def reload_words(rc):
    """how the manager's reload ended, for setup's line: its exit code, or that there was none (run() gives 99)"""
    return "gave no answer within 30 s, or could not be started" if rc == 99 else f"ended with exit code {rc}"


def late_login(machine):
    """T137, the limit as it is until 0.1.11: the boot window is counted from the machine's start, not from the login"""
    return (f"If that login comes more than {float(CFG['boot_window_min']):g} minutes after {machine} started, "
            "nothing comes back by itself: run tardigrade revive to bring the sessions back.")


def mac_story(filevault, auto_user, me):
    """(a short phrase for the census, the full lines for setup) from what the Mac says about itself"""
    agent = ("On a Mac the boot agent runs only when YOU are logged in at its screen. A login over ssh does "
             "not start it, and neither does another user's login. " + late_login("this Mac"))
    if "FileVault is On" in filevault:
        # T169's words in 0.1.11 (ruled 2026-12-03): the person's steps in the order they act, never a clock they must
        # work out; the window is the why, as seen once (a Mac back from three days at its disk password)
        return ("only after a person unlocks this Mac (FileVault) and you are logged in at its screen",
                ["FileVault is on. After a restart, in this order: unlock the disk; log in at this Mac's screen as "
                 "yourself (an unlock over ssh logs nobody in); run tardigrade census, and if it lists sessions down, "
                 "run tardigrade revive (safe to run twice).",
                 "Why: until you log in at the screen nothing comes back by itself, because the boot agent and the "
                 "five-minute record run only in that login; a revive typed over ssh does start the sessions, but the "
                 "five-minute record does not run until that login. And the boot agent acts only within "
                 f"{float(CFG['boot_window_min']):g} minutes of this Mac's start, which with FileVault on was seen, "
                 "once, on one Apple silicon Mac, to be the moment its disk-password screen came up, so after a long "
                 "wait there it does nothing."])
    if auto_user and auto_user == me:
        return ("yes, by itself (this Mac logs you in)",
                ["This Mac logs you in by itself after a restart, so sessions come back with nobody there.", agent])
    if auto_user:
        return ("only after YOU log in at its screen (this Mac logs in as another user by itself)",
                ["This Mac logs in by itself after a restart, but as another user, not as you. Your sessions "
                 "come back only when you log in at its screen.", agent])
    return ("after you log in at its screen",
            ["After a restart, sessions come back when you log in at this Mac's screen.", agent])


def account():
    """this account as loginctl takes it: its name, read by its number (never from this terminal's USER, which a
    changed login can leave behind); the number itself where the machine has no name for it"""
    if TESTING and os.environ.get("TARDIGRADE_FAKE_ACCOUNT"):
        return os.environ["TARDIGRADE_FAKE_ACCOUNT"]
    try:
        import pwd
        return pwd.getpwuid(os.getuid()).pw_name
    except (ImportError, KeyError):
        return str(os.getuid())


def linger_on():
    if TESTING and os.environ.get("TARDIGRADE_FAKE_LINGER"):
        return os.environ["TARDIGRADE_FAKE_LINGER"] == "yes"
    return run(["loginctl", "show-user", account(), "-p", "Linger", "--value"], timeout=10)[1].strip() == "yes"


def mac_facts():
    fv = run(["fdesetup", "status"], timeout=10)[1]
    auto = run(["defaults", "read", "/Library/Preferences/com.apple.loginwindow", "autoLoginUser"], timeout=10)
    return fv, (auto[1].strip() if auto[0] == 0 else ""), os.environ.get("USER") or os.path.basename(HOME)


BOOT_UNITS = ("windstorm-tardigrade-revive.service", "windstorm-tardigrade-record.timer")
BOOT_JOBS = ("ai.thewindstorm.tardigrade-revive", "ai.thewindstorm.tardigrade-record")


OUR_UNITS = (("windstorm-tardigrade-record.timer", "the record timer"),
             ("windstorm-tardigrade-record.service", "the record service"),
             ("windstorm-tardigrade-revive.service", "the boot service"))
OFF_WAIT_S = 3.0 if TESTING else 30.0   # how long a job or unit that was told off is read for
NO_SCREEN = "this account is not logged in at this Mac's screen, so launchd holds no job for it"
NO_MANAGER = ("no systemd user manager runs for this account (the process list has no `systemd` of yours), so no "
              "unit of Tardigrade's runs")
NO_BUS_HERE = "a systemd user manager runs for this account, and this shell cannot reach it"
BOOT_DONE = ("its work for this boot is done (systemd says: active, exited); uninstall never stops it, because the "
             "tmux server it started lives in its group")


def own_line(verb, script=""):
    """this tool's own command line for one verb, whole: a step a person can take while this file is there. It names
    the python that is running this file, never the bare word python3: where a person ran another python because
    their python3 is older than the floor, a step with python3 in it would stop at the floor check. script: another
    of this tool's own copies than the one that runs."""
    if WIN:         # for PowerShell (family rule 57): each path in single quotes, a quote in it doubled
        py = sys.executable
        if os.path.basename(py).lower() == "pythonw.exe":       # the tasks run it: typed, it would show nothing at all
            py = os.path.join(os.path.dirname(py), "python.exe")
        py, me = (x.replace("'", "''") for x in (py, script or os.path.abspath(__file__)))
        return f"& '{py}' -I '{me}' {verb}"
    return f"{shlex.quote(sys.executable or 'python3')} -I {shlex.quote(os.path.abspath(__file__))} {verb}"


def job_read(label):
    """G5.27 (T107): one read of a launchd job of this account -> ("gone" | "there" | "unread", why). 113 is
    launchctl's own answer for a job it does not have and 0 its answer for one it holds; no other answer is a read."""
    rc = run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], timeout=10)[0]
    if rc == 0:
        return "there", ""
    if rc == 113:
        return "gone", ""
    return "unread", f"launchctl gave no answer about {label} (exit {rc})"


def no_screen_login():
    """Mac: `launchctl print gui/<uid>` answers 125 for an account that is not logged in at the Mac's screen, and for
    its jobs too; launchd holds no job for such an account. Only 125 means that: any other answer is a domain that
    is there, or no read."""
    return run(["launchctl", "print", f"gui/{os.getuid()}"], timeout=10)[0] == 125


def job_off(label):
    """G5.27 (T107), family rule 30: tell a launchd job off and READ it gone -> ("gone" | "there" | "unread", why,
    held): held is True where launchd held the job before this run told it off, False where it did not, None where
    that first read gave no answer. That read is for the words alone: the bootout is sent whatever it says.
    `launchctl bootout` returns before a job whose process is still ending is gone (seen on a Mac: such a job was
    still named by the first read after bootout and gone 0.2 s later), and a `bootstrap` over a job that is still
    there answers code 5 and leaves nothing loaded. So nothing loads a job again, and nothing says "off", before
    this has read it gone. An account with no login at the screen has no job to tell off: gone, said as that."""
    if no_screen_login():
        return "gone", NO_SCREEN, False
    held = {"there": True, "gone": False}.get(job_read(label)[0])
    run(["launchctl", "bootout", f"gui/{os.getuid()}/{label}"])
    t0 = time.time()
    while True:
        state, why = job_read(label)
        if state != "there":
            return state, why, held
        if time.time() - t0 >= OFF_WAIT_S:
            return "there", f"launchd still holds it, {int(OFF_WAIT_S)} s after it was told to let it go", held
        time.sleep(0.1)


def unit_read(unit, what, env):
    """G5.27 (T107): one read of a unit of ours -> (state, why, fields): "gone" (stopped, or the boot service whose
    work for this boot is done), "there" (on, or on its way) or "unread". A read is exit 0 with ActiveState AND
    SubState both there; a missing field, a bus that cannot be reached or no answer in time is no read. The fields
    are read from standard output alone; fields["failed"] is systemctl's exit code where it failed, and
    fields["no bus"] is set where its own words on standard error say it could not connect."""
    rc, out, err = run_err(["systemctl", "--user", "show", unit, "-p", "ActiveState", "-p", "SubState"],
                           timeout=10, env=env)
    f = dict(x.split("=", 1) for x in cut_lines(out) if "=" in x)
    active, sub = f.get("ActiveState", "").strip(), f.get("SubState", "").strip()
    if rc != 0:
        said = next((x.strip()[:160] for x in cut_lines(err) if x.strip()), "")
        f.update({"failed": str(rc), "no bus": "yes" if NO_BUS.search(err) else ""})
        return "unread", f"systemctl gave no answer about {what} (exit {rc}" + (f': "{said}"' if said else "") + ")", f
    if not active or not sub:
        return "unread", f"systemctl's answer about {what} had no ActiveState or no SubState", f
    if active in ("inactive", "failed"):
        return "gone", f"systemd says: {active}", f
    if unit == BOOT_UNITS[0] and (active, sub) == ("active", "exited"):
        return "gone", BOOT_DONE, f
    return "there", f"systemd says: {active}, {sub}", f


def last_run(unit):
    """G3.43 (T159): how a service of ours last ran, as the service manager holds it -> {"state": "failed" | "clean"
    | "unread", ...}. "failed" is systemd's own word for the unit (ActiveState), with when it went failed (as systemd
    prints it, and its monotonic stamp in usec, 0 where not given), its exit code and its result. A unit that never
    ran, or whose last run ended clean, is "clean". A failed state lasts only for this manager's life: it is of this
    start by construction. A non-zero exit or a field missing is no read, never "clean"."""
    if MAC:
        label = BOOT_JOBS[0] if unit == BOOT_UNITS[0] else BOOT_JOBS[1]
        rc, out = run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], timeout=10)
        if rc != 0:
            return {"state": "unread", "why": f"launchctl gave no answer about {label} (exit {rc})"}
        m = re.search(r"^\s*last exit (?:code|status) = (-?\d+)\s*$", out, re.M)
        if not m or m.group(1) == "0":
            return {"state": "clean"}
        return {"state": "failed", "when": "", "mono": 0, "code": m.group(1), "result": ""}
    rc, out, err = run_err(["systemctl", "--user", "show", unit, "-p", "ActiveState", "-p", "Result", "-p",
                            "ExecMainStatus", "-p", "StateChangeTimestamp", "-p", "StateChangeTimestampMonotonic"],
                           timeout=10, env=user_env())
    f = {k: v.strip() for k, v in (x.split("=", 1) for x in cut_lines(out) if "=" in x)}
    if rc != 0:
        said = next((x.strip()[:160] for x in cut_lines(err) if x.strip()), "")
        return {"state": "unread",
                "why": f"systemctl gave no answer (exit {rc}" + (f': "{said}"' if said else "") + ")"}
    if not f.get("ActiveState") or not f.get("Result"):
        return {"state": "unread", "why": "systemctl's answer had no ActiveState or no Result"}
    if f["ActiveState"] != "failed":
        return {"state": "clean"}
    mono = f.get("StateChangeTimestampMonotonic", "")
    return {"state": "failed", "when": shown_time(f.get("StateChangeTimestamp", "")),
            "mono": int(mono) if mono.isdigit() else 0, "code": f.get("ExecMainStatus", ""), "result": f["Result"]}


def shown_time(text):
    """G3.43 (T159), by the maintainer's limit: systemd's own time string is a value the tool did not write. It is shown
    only in a fixed form (letters, digits, spaces, colon, hyphen, plus; at most 40 characters); else no time at all.
    No wall time is made from the monotonic stamp: after a suspend it would be false."""
    return text if re.fullmatch(r"[A-Za-z0-9 :+-]{1,40}", text or "") else ""


def boot_failure_answered(r, lr):
    """G3.43 (T159): the way back to yes is the tool's own record, never the service manager: a revive of this boot
    that ended with every session back (exit code 0), later than the failed run. Later is read on the monotonic clock,
    the manager's and the run's own; where the failed run's stamp is not given (a Mac), a revive typed by hand counts.
    A WHOLE revive only (no --only), by the maintainer's limit."""
    if lr.get("boot") != boot_id() or lr.get("exit_code") != 0 or lr.get("whole_run") is not True:
        return False        # an only-NAME run does not (a dry run writes no record of its own)
    if r.get("mono"):
        return int(lr.get("mono_us") or 0) > r["mono"]
    return not lr.get("boot_run")


def boot_failed_why(r, lr):
    """G3.43 (T159), and T121's ruling (b): where the code is 10 and the run's own record says only that its count could
    not read which sessions run, it says that, and names no session as not back from the code"""
    code = r.get("code", "")
    if code == str(NOT_ALL_BACK):
        own = lr.get("boot") == boot_id() and lr.get("boot_run") and lr.get("exit_code") == NOT_ALL_BACK
        only_count = own and lr.get("cannot_tell") and not (lr.get("failed") or lr.get("down_again")
                                                             or lr.get("down_during"))
        return (f"exit code {code}: its count could not tell which sessions run" if only_count else
                f"exit code {code}: not every session was known to be back at its end")
    if code and code != "0":
        return f"exit code {code}"
    return f"systemd's result: {r.get('result') or 'not given'}"


LAST_RUNS = [{}]


def last_runs_answer(copy_differs=False):
    """G3.43 (T159): (answer, steps) from how the boot service and the record service last ran; ("", []) where
    neither stands against yes. Nothing is asked of or changed in the service manager. Where the installed copy is not
    the one setup wrote, the boot run's step is setup again, then revive."""
    lr = read_report()
    if not isinstance(lr, dict):
        lr = {}
    boot, rec = last_run(BOOT_UNITS[0]), last_run("windstorm-tardigrade-record.service")
    if boot["state"] == "failed" and boot_failure_answered(boot, lr):
        boot = dict(boot, state="answered")
    LAST_RUNS[0] = {"boot_service": boot, "record_service": rec}
    said, steps, unread = [], [], []
    for r, what in ((boot, "boot service"), (rec, "record service")):
        if r["state"] == "unread":
            unread.append(f"how the {what}'s last run ended ({r['why']})")
    if boot["state"] == "failed":
        at = f" at {boot['when']}" if boot.get("when") else ""
        said.append(f"the boot service's last run failed{at} ({boot_failed_why(boot, lr)}), and no revive has ended "
                    "with every session back since; " + ("run setup again, then revive (the commands are on lines of "
                                                         "their own below)" if copy_differs else
                                                         "run revive (the command is on a line of its own below)"))
        steps += ([own_line("setup")] if copy_differs else []) + [own_line("revive")]
    if rec["state"] == "failed":
        at = f" at {rec['when']}" if rec.get("when") else ""
        code = rec.get("code", "")
        why = f"exit code {code}" if code and code != "0" else f"systemd's result: {rec.get('result') or 'not given'}"
        said.append(f"the record has not been kept since the record service's last run failed{at} ({why}), and a "
                    "session started since then is on no record; read " + ("what that run wrote" if MAC else
                                                                           "that run's lines in the journal") +
                    " (the command is on a line of its own below)")
        # a Mac has no journal: launchd writes the job's words into the file plist() names (T83 (c), seen 2026-12-22)
        steps.append(f"tail -n 20 {shlex.quote(os.path.join(STATE, BOOT_JOBS[1] + '.out'))}" if MAC else JOURNAL_RECORD)
    if said:
        return "NOT WHOLE: " + "; ".join(said) + "".join(f"; {u} could not be read" for u in unread), steps
    if unread:
        return "could not be read: " + "; ".join(unread), []
    return "", []


JOURNAL_RECORD = "journalctl --user -u windstorm-tardigrade-record.service"


def manager_runs():
    """Linux, past the user bus: does a systemd user manager of this account run? -> "yes" | "no" | "unread".
    pgrep's own answers: 0 with a process number, 1 for none; any other exit is no read."""
    rc, out = run(["pgrep", "-u", str(os.getuid()), "-x", "systemd"], timeout=10)
    return "yes" if rc == 0 and out.strip() else "no" if rc == 1 else "unread"


def units_off(stop=True):
    """G5.27 (T107), family rule 30, Linux: every unit of ours read off -> [(unit, what, state, why, told)], state
    as unit_read's; told is "stop" where this run sent the unit a stop, "never" for a boot service that is on (it is
    never told), "" where nothing was sent: the unit is as it was found. stop=False: read only.
    THE BOOT SERVICE IS NEVER TOLD TO STOP, in any state. It starts the person's tmux server, and that server lives
    in the service's control group. Seen on a throwaway unit of the same shape: with its unit file gone a stop ended
    the tmux server every time, and with the file in place (KillMode=process) a stop ended it in six tries of
    eight. So it is read: ended (active, exited) it has done its work for this boot and counts as off; on its way
    it is named as still on (uninstall waits for it before it comes here).
    A stop goes only to the timer and to the record service, each by name in a call of its own, with its unit file
    in place or gone (a stop by name was seen to stop a unit whose file was gone). Neither can end anything of the
    person's: a timer has no process, and the record service's group holds the record run alone, which starts
    nothing that lives on and writes the record by rename. Its unit sets no KillMode, so a stop ends its whole
    group with the file in place too.
    Only when systemctl itself failed is the process list asked whether a user manager runs at all: none, and no
    unit of ours can run (gone, said as that); one that this shell cannot reach is still "could not be read", and so
    is an answer that came with a field missing."""
    env, res, manager = user_env(), [], None
    for unit, what in OUR_UNITS:
        state, why, f = unit_read(unit, what, env)
        told = ""
        if state == "there" and stop:
            if unit == BOOT_UNITS[0]:
                told = "never"
                why += "; uninstall never stops the boot service: the tmux server it starts lives in its group"
            else:
                run(["systemctl", "--user", "stop", unit], timeout=OFF_WAIT_S + 5, env=env)     # the ONE stop
                told = "stop"
                t0 = time.time()
                while True:
                    state, why, f = unit_read(unit, what, env)
                    if state != "there" or time.time() - t0 >= OFF_WAIT_S:
                        break
                    time.sleep(0.2)
                if state == "there":
                    why += f", {int(OFF_WAIT_S)} s after it was told to stop"
                elif state == "unread":
                    why += ", after this run told it to stop"
        if state == "unread" and f.get("failed"):
            manager = manager or manager_runs()     # asked once
            if manager == "no":
                state, why, told = "gone", NO_MANAGER, ""
            elif manager == "yes" and f.get("no bus"):
                why += "; " + NO_BUS_HERE
            elif manager == "unread":
                why += "; whether a systemd user manager runs for this account could not be read either"
        res.append((unit, what, state, why, told))
    return res


def boot_on_its_way():
    """Linux: systemd's words for a boot service that is neither off nor ended ("" when it is, or was not read)"""
    state, why, _ = unit_read(BOOT_UNITS[0], "the boot service", user_env())
    return why if state == "there" else ""


def not_off(offs, boot_on=False):
    """G5.27 (T107), family rule 30: uninstall's stop when a job or unit of ours was not read off. Nothing has been
    removed, so the step is a line that still works: this file's own, and never a systemctl line for the person.
    offs: (name, state, why, stopped): stopped is True where this run stopped the unit (or took the job off), False
    where it was off already, None where what it was before could not be read. boot_on: the boot service is on its
    way (it is never told to stop). -> the exit code: 1 when one was read still on, 3 when the only trouble is a
    read that gave no answer. The first line says which: "NOT off" only where one was read still on, because where
    nothing was read it is not known that anything of Tardigrade's is here at all."""
    kind = "job" if MAC else "unit"
    on = any(state == "there" for _, state, _, _ in offs)
    print(("Tardigrade is NOT off this computer, and nothing was removed: uninstall" if on else
           "Uninstall could not read whether everything of Tardigrade's is off, and removed nothing: it")
          + f" takes nothing away before it has read every {kind} of Tardigrade's off. What it read of each:")
    for name, state, why, stopped in offs:
        if state == "gone":
            print(f"  {name}: " + (("off, taken off by this run" if MAC else "off, stopped by this run") if stopped
                                   else "off already" if stopped is False else
                                   "off now; whether launchd held it before this run could not be read")
                  + (f" ({why})" if why else ""))
        elif state == "there":
            print(f"  {name}: STILL ON ({why})")
        else:
            print(f"  {name}: could not be read ({why})")
    print("Whatever of Tardigrade's is installed here stays as it is, and "
          + ("macOS loads it again at your next login at this Mac's screen" if MAC else
             "what is enabled starts again at the next boot or login") + ", until uninstall has run to its end.")
    starter = BOOT_JOBS[1] if MAC else BOOT_UNITS[1]        # what has a record taken every five minutes
    if any(name == starter and state == "gone" and stopped for name, state, _, stopped in offs):
        # the person may walk away here with Tardigrade installed: what this run switched off is said, with the way back
        print(("The record job was taken off by this run: no record is taken until your next login at this Mac's screen"
               if MAC else
               "The record timer was stopped by this run: no record is taken until the next boot or login")
              + ", and a restart before that brings sessions back from the record as it is now. To have records taken "
              f"again now, run setup again: {own_line('setup')}")
    print("Running sessions were not touched.")
    # family rule 7: "run it again" comes with what a second run can find different, and with what has to change
    # where it does not. The tool cannot tell a manager that is busy from one that will never answer, so it says both
    line, mgr = own_line("uninstall"), "launchd" if MAC else "systemd"
    if on:
        if boot_on:
            print("Next step: the boot service ends by itself when its wait (boot_wait_s, "
                  f"{int(float(CFG['boot_wait_s']))} s) and its run are over; after that, run: {line}")
        else:
            print("What a second run can find different: "
                  + ("a job whose process was still ending has gone, and the job is told off" if MAC else
                     "a record run that was going has ended by itself, and the stop is sent")
                  + f" again with another {int(OFF_WAIT_S)} s to take hold. If these same lines come back then, "
                  "running it again changes nothing: what is STILL ON has to go off first, and that is "
                  f"{mgr}'s to do (a restart of this computer gives your account a new {mgr}).")
            print(f"Next step: run: {line}")
        return 1
    if any(NO_BUS_HERE in why for _, _, why, _ in offs):
        print("Next step: this shell cannot reach your account's own systemd (it has no user bus), so run uninstall "
              f"again from a login of your own to this computer, such as ssh or a terminal at the screen: {line}")
    else:
        print(f"What a second run can find different: {mgr} answering. One that was busy or still starting answers a "
              "little later. If these same lines come back then, running it again changes nothing: what stands in "
              "the brackets above has to be put right first.")
        print(f"Next step: run uninstall again: {line}")
    return 3


BUS_ESC = {"a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11, "\\": 92, '"': 34, "'": 39}
NOT_AS_WRITTEN = "the service manager does not hold the start line of the "
HELD_BUT = "the service manager holds the start line of the "       # ours, as written, only not once and first
NO_WORD_LIST = "the service manager's word list could not be asked"
OLDER_SETUP = ("this setup kept no record of the start lines it wrote (it stopped before its end, or an older version of "
               "Tardigrade made it)")
NO_ARGUMENTS = "launchd answered, and this version did not find the job's arguments in its answer: "
HAS_DROPIN = "the unit has drop-in files of your own"
YOURS = []          # what boot_read() found on the units that is the person's own: said, never changed, no value in it
OVER = []           # the units whose start line differs while drop-in files of the person's own stand on them
UNREAD_PATHS = []   # G5.76 (T275): boot_read()'s unread lines that are a path of the tool's own read by lstat and not read


OWN_AFTER = "change or remove a drop-in that is not meant, then run setup again"
START_RECORD = "Start the record service with: systemctl --user start windstorm-tardigrade-record.service"
STEP_LINE = [""]    # the line of its own that carries the command of the step comes_back() named, or ""


def listing(units):
    """the service manager's own listing of the service(s) and their drop-in files, as a line that ENDS with the
    command: a person who pastes from the command on hands a shell the command and nothing else. Made of the tool's
    own unit names: no path and no value of theirs."""
    return "See the service and its drop-in files with: systemctl --user cat " + " ".join(units)


def step_line(missing, unread):
    """the line of its own that carries a step's command, or "": where a drop-in file of the person's own stands
    over the start line setup wrote, the listing (setup again is no step there: it would write the same file under
    the same drop-in); where the word list could not be asked, the start of the record service"""
    other = [m for m in missing if m.startswith((NOT_AS_WRITTEN, HELD_BUT))]
    if other and all(HAS_DROPIN in m for m in other):
        return listing(OVER)
    if not missing and unread and all(u.startswith(NO_WORD_LIST) for u in unread):
        return START_RECORD
    return ""


def bus_words(text):
    """busctl's plain answer as a list of (kind, value): a string in double quotes, with the escapes busctl writes (a
    letter, or three octal digits for a byte), is ("s", value); any other word is ("w", word). None when the text
    is not of that form. One reader for every systemd on the floor: the JSON form is not there before 240."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == '"':
            b, i = bytearray(), i + 1
            while i < n and text[i] != '"':
                if text[i] != "\\":
                    b += text[i].encode("utf-8", "surrogateescape")
                    i += 1
                elif text[i + 1:i + 2] in BUS_ESC:
                    b.append(BUS_ESC[text[i + 1]])
                    i += 2
                elif re.fullmatch(r"[0-3][0-7][0-7]", text[i + 1:i + 4]):
                    b.append(int(text[i + 1:i + 4], 8))
                    i += 4
                elif re.fullmatch(r"x[0-9a-fA-F]{2}", text[i + 1:i + 4]):
                    b.append(int(text[i + 2:i + 4], 16))
                    i += 4
                else:
                    return None
            if i >= n:
                return None
            out.append(("s", b.decode("utf-8", "surrogateescape")))
            i += 1
        else:
            j = i
            while j < n and text[j] not in " \t\r\n":
                j += 1
            out.append(("w", text[i:j]))
            i = j
    return out


def bus_ask(env, *words):
    """one question to the bus tool, with its own time limit: its plain answer as words, or None"""
    rc, out = run(["busctl", "--user", *words], timeout=10, env=env)
    return bus_words(out) if rc == 0 else None


def start_lines(w):
    """busctl's answer for a service's ExecStart as [(program, [words]), ...], one for each start line the manager
    holds; None when the answer has another form"""
    try:
        if w[0] != ("w", "a(sasbttttuii)") or w[1][0] != "w":
            return None
        out, i = [], 2
        for _ in range(int(w[1][1])):
            n = int(w[i + 1][1])
            words, rest = w[i + 2:i + 2 + n], w[i + 2 + n:i + 10 + n]
            if w[i][0] != "s" or w[i + 1][0] != "w" or len(words) != n or len(rest) != 8 or \
                    any(k != "s" for k, _ in words) or any(k != "w" for k, _ in rest):
                return None
            out.append((w[i][1], [v for _, v in words]))
            i += 10 + n
        return out if i == len(w) else None
    except (TypeError, IndexError, ValueError):
        return None


def string_list(w):
    """busctl's answer for a list of strings as a list; None when the answer has another form"""
    try:
        if w[0] != ("w", "as") or w[1][0] != "w" or len(w) != 2 + int(w[1][1]) or any(k != "s" for k, _ in w[2:]):
            return None
        return [v for _, v in w[2:]]
    except (TypeError, IndexError, ValueError):
        return None


def unit_held(unit, env):
    """what systemd HOLDS for a user service, asked over the manager's own bus: {"lines": every start line as
    (program, [words]), "variables": the NAMES of the unit's Environment entries (never a value: an entry of the
    person's own may hold a password), "dropins": how many drop-in files the unit carries}. None when a question
    had no answer (no bus tool, no user bus, a time limit, another form). What "systemctl show" prints is not used:
    it joins the words with spaces and reads the same for one word and for two."""
    bus = "org.freedesktop.systemd1"
    w = bus_ask(env, "call", bus, "/org/freedesktop/systemd1", bus + ".Manager", "LoadUnit", "s", unit)
    if not w or len(w) != 2 or w[0] != ("w", "o") or w[1][0] != "s":
        return None
    out = {}
    for key, face, prop, read in (("lines", "Service", "ExecStart", start_lines),
                                  ("variables", "Service", "Environment", string_list),
                                  ("dropins", "Unit", "DropInPaths", string_list)):
        out[key] = read(bus_ask(env, "get-property", bus, w[1][1], f"{bus}.{face}", prop))
        if out[key] is None:
            return None
    out["variables"] = [v.split("=", 1)[0] for v in out["variables"]]
    out["dropins"] = len(out["dropins"])
    return out


def older_words(unit, verb):
    """for a setup made by a version that kept no record of what it wrote: the unit file's own start line as its
    words, where the line holds nothing but plain words (letters, digits and . _ / - + : , = @) with one space
    between, which every reader takes alike, AND has the shape that version wrote: a Python by its whole path, -I,
    the installed copy by its whole path, the tool's own words. A line of plain words in another count is a path
    that was cut, not a record. None for any other line."""
    try:
        with open(os.path.join(HOME, ".config", "systemd", "user", unit), encoding="utf-8") as f:
            lines = [x[len("ExecStart="):] for x in f.read().split("\n") if x.startswith("ExecStart=")]
    except (OSError, UnicodeDecodeError):
        return None
    if len(lines) != 1 or not re.fullmatch(r"/[A-Za-z0-9._/+:,=@-]*( [A-Za-z0-9._/+:,=@-]+)*", lines[0]):
        return None
    words = lines[0].split(" ")
    if len(words) != 3 + len(verb) or words[1] != "-I" or words[3:] != verb or \
            not words[2].endswith("/.local/share/windstorm-tardigrade/tardigrade.py"):
        return None
    return words


def job_held(text):
    """a loaded launchd job's own arguments, one for each line of the "arguments = {" block that "launchctl print"
    gives, or None when the answer has no such block"""
    m = re.search(r"^([ \t]*)arguments = \{\n(.*?)^\1\}[ \t]*$", text, re.S | re.M)
    if not m:
        return None
    lines = m.group(2).split("\n")[:-1]
    lead = m.group(1) + "\t"
    if any(not x.startswith(lead) for x in lines):
        return None
    return [x[len(lead):] for x in lines]


def older_job(got, label):
    """for a Mac setup made by a version that kept no record of what it wrote: that version handed a shell ONE line
    with the paths in it. Its job counts as that version wrote it only where the line holds nothing but plain words
    (letters, digits and . _ / - + : , = @) in that version's own shape; any other job is not a record."""
    plain = r"/[A-Za-z0-9._/+:,=@-]*"
    lead, tail = (r"sleep [0-9]+; exec", "revive --boot") if "revive" in label else ("exec", "record")
    return len(got) == 3 and got[:2] == ["/bin/sh", "-c"] and bool(re.fullmatch(
        lead + " " + plain + " -I " + plain + r"/\.local/share/windstorm-tardigrade/tardigrade\.py " + tail, got[2]))


def files_as_written(py, script):
    """a comparison of TEXT, no belief about the manager: is each unit file's own start line, letter for letter,
    the line this version writes for this home?"""
    if not py:
        return False
    ud = os.path.join(HOME, ".config", "systemd", "user")
    try:
        for unit, _, verb in SERVICE_LINES:
            with open(os.path.join(ud, unit), encoding="utf-8") as f:
                if [x for x in f.read().split("\n") if x.startswith("ExecStart=")] != [
                        "ExecStart=" + exec_line(py, script, verb)]:
                    return False
    except (OSError, UnicodeDecodeError):
        return False
    return True


COPY_UNREAD = "whether the installed copy "
COPY_DIFFERS = "the installed copy "        # its line names the copy, then says it is not the one setup wrote
COPY_STRANGE = "what is at "                # something at the copy's place without our mark: setup does not write over it
COPY_DIFFERS_END = " is not the one setup wrote (its size or its sum is not what setup kept)"


def copy_figures(script):
    """G3.42 (T158): the size and the sha256 of the installed copy, read whole. Raises OSError where it cannot be read."""
    h, n = hashlib.sha256(), 0
    with open(script, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
            n += len(chunk)
    return n, h.hexdigest()


def copy_as_written(script):
    """G3.42 (T158): is the installed copy the one setup wrote? -> ("yes" | "no kept figures" | "differs" | "unread",
    why). Read whole, by the census and by setup only. No kept figures (a setup of an older version wrote the copy) is
    not a NO: what is said of an older copy stays as it was."""
    size, sha = CFG.get("service_copy_size"), CFG.get("service_copy_sha256")
    if not size and not sha:
        return "no kept figures", ""
    if not (isinstance(size, int) and not isinstance(size, bool) and size > 0 and isinstance(sha, str)
            and re.fullmatch(r"[0-9a-f]{64}", sha)):
        return "unread", "the size and sum setup kept for it could not be read"
    try:
        got = copy_figures(script)
    except OSError as e:
        return "unread", f"it could not be read whole ({e.strerror or e})"
    return ("yes", "") if got == (size, sha) else ("differs", "")


def boot_read():
    """G3.33 (T93), family rules 6 and 24: what a boot revive needs, read from the things themselves now, never from
    the auto_revive setting or the record: the installed copy, and the boot service enabled and the record timer
    active (on a Mac: both launchd jobs loaded). Returns (missing, unread, seen): what is not there, what could not be
    read (the program gave no answer), and one line of what was read."""
    missing, unread, seen = [], [], []
    del YOURS[:]
    del OVER[:]
    del UNREAD_PATHS[:]
    script = os.path.join(INSTALL_DIR, "tardigrade.py")
    state, why = path_state(script)     # G5.76 (T275): by lstat; on Windows isfile answers False on a copy it cannot read
    if state == "unread":
        UNREAD_PATHS.append(f"the installed copy {script} could not be read ({why})")
        unread.append(UNREAD_PATHS[-1])
    elif state == "none":
        missing.append(f"the installed copy {script} is not there")
    elif not is_ours(script, "copy"):       # G3.42 (T158): something is there, so it is never said to be missing
        try:
            if state == "file":
                open(script, "rb").close()
            missing.append(f"{COPY_STRANGE}{script} is not a copy that Tardigrade knows as its own ({NOT_OWN_KIND})")
        except OSError as e:
            UNREAD_PATHS.append(f"the installed copy {script} could not be read ({unread_why(e)})")
            unread.append(UNREAD_PATHS[-1])
    else:
        said, why = copy_as_written(script)
        if said == "differs":
            missing.append(f"{COPY_DIFFERS}{script}{COPY_DIFFERS_END}")
        elif said == "unread":
            unread.append(f"{COPY_UNREAD}{script} is the one setup wrote could not be read: {why}")
    if MAC:
        uid = str(os.getuid())
        py, wrote, older = CFG.get("service_python") or "", CFG.get("service_script") or "", False
        for label in BOOT_JOBS:
            rc, out = run(["launchctl", "print", f"gui/{uid}/{label}"], timeout=10)
            if rc == 0:
                seen.append(f"{label}: loaded")
                got = job_held(out)
                if got is None:
                    unread.append(NO_ARGUMENTS + label)
                elif not (py and wrote):        # a setup with no record: only that version's own shape counts
                    older = older or not older_job(got, label)
                else:                           # G5.31: the meant side is what setup wrote, its own record
                    meant = job_words(label, py, wrote)
                    wait = 4 if "revive" in label else -1       # the wait is a setting; any number of seconds is meant
                    if len(got) != len(meant) or any(g != m and not (i == wait and g.isdigit())
                                                     for i, (g, m) in enumerate(zip(got, meant))):
                        missing.append(NOT_AS_WRITTEN + label + " as setup wrote it")
            elif rc == 113:             # launchctl's own answer for a service it does not have
                seen.append(f"{label}: not loaded")
                missing.append(f"launchd has not loaded {label}")
            else:
                seen.append(f"{label}: no answer (exit {rc})")
                unread.append(f"launchctl gave no answer about {label} (exit {rc})")
        if older and not missing and not unread:
            unread.append(OLDER_SETUP)
    elif WIN:       # G5.69 (T239)
        sid, why = winapi().account()
        py, wrote = CFG.get("service_python") or "", CFG.get("service_script") or ""
        if not sid:
            unread.append(f"which account this is ({why}), so its two tasks were not asked for")
        for kind, what in WIN_TASKS if sid else ():
            state, got = task_read(task_name(kind, sid))
            if state == "there" and not task_ours(got):
                state, got = "not ours", ""
            faults = task_faults(kind, got, py, wrote) if state == "there" and py and wrote else []
            seen.append(f"{what[4:]}: " + ("could not be read" if state == "unread" else "not there" if state != "there" else
                                           "as setup wrote it" if py and wrote and not faults else "not as setup wrote it"))
            if state == "unread":
                unread.append(f"{what} ({got})")
            elif state != "there":
                missing.append(f"{what} is not there" + (" (another task has its name)" if state == "not ours" else ""))
            elif not (py and wrote):
                unread.append(OLDER_SETUP)
            elif faults:
                missing.append(f"{what} " + " and ".join(faults))
        state, why = program_state(py) if py and not missing else ("there", "")
        if state in ("gone", "not a program"):
            missing.append(f"the python the two tasks run with is {'gone' if state == 'gone' else 'not a program this user can run'}: {py}")
        elif state == "unread":
            unread.append(f"the python the two tasks run with, {py} ({why})")
    else:
        env = user_env()
        for unit, verb, good, what in ((BOOT_UNITS[0], "is-enabled", "enabled", "boot service"),
                                       (BOOT_UNITS[1], "is-active", "active", "record timer")):
            rc, out = run(["systemctl", "--user", verb, unit], timeout=10, env=env)
            word = (cut_lines(out.strip()) or [""])[0].strip()
            seen.append(f"{what}: {word or 'no answer'}")
            if word == good:
                continue
            if word:
                missing.append(f"the {what} is {word}")
            else:
                unread.append(f"systemctl gave no answer about the {what} (exit {rc})")
        if not missing and not unread:      # G5.31: enabled and active say nothing of WHAT would be started
            py, wrote = CFG.get("service_python") or "", CFG.get("service_script") or ""
            asked, older, other = True, False, []
            for unit, what, verb in SERVICE_LINES:
                got = unit_held(unit, env)
                if got is None:
                    asked = False
                    break
                meant = held_words(py, wrote, verb) if py and wrote else older_words(unit, verb)
                if meant is None:
                    older = True
                    continue
                # "set up" is said where the manager's list holds our line once, as written, and FIRST. Both
                # services are one-shot. That a one-shot unit's start lines run in the order of its list, and
                # that a later one does not run where an earlier one fails, was recorded 2026-11-25 for a trial
                # unit of two lines on systemd 237, 239, 245, 249 and 255, not for these services: a line of the
                # tool says what it READ (the list), never a run
                ours, times = (meant[0], meant), got["lines"].count((meant[0], meant))
                if times != 1 or got["lines"][0] != ours:
                    # ours not there (or there changed) is one thing; ours there as written, only not once and
                    # first, is another: the census says NO on the first alone, where it READ that ours is not held
                    other.append((NOT_AS_WRITTEN + what + " as setup wrote it" if times == 0 else
                                  HELD_BUT + what + f" as setup wrote it {times} times, not once" if times > 1 else
                                  HELD_BUT + what + " as setup wrote it, but not first: "
                                  f"{got['lines'].index(ours)} start line(s) stand before it")
                                 + (f" ({HAS_DROPIN}: {got['dropins']})" if got["dropins"] else ""))
                    if got["dropins"]:
                        OVER.append(unit)
                elif len(got["lines"]) > 1:
                    YOURS.append(f"Yours, not Tardigrade's, and left as it is: the {what} has {len(got['lines']) - 1} "
                                 "start line(s) of your own beside the one setup wrote. " + listing([unit]))
                if got["variables"]:        # the tool's service files set none: every entry is the person's own
                    names = sorted({v for v in got["variables"] if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", v)})
                    more = len(set(got["variables"])) - len(names)
                    YOURS.append(f"Yours, not Tardigrade's, and left as it is: the {what} has entries of your own "
                                 "for the variable(s) " + ", ".join(names + ([f"{more} more"] if more else []))
                                 + " (names only; setup's own service files set none).")
            if not asked:
                same = "yes" if files_as_written(py, wrote) else "no"
                seen.append("start lines: not asked")
                unread.append(f"{NO_WORD_LIST} (the bus tool busctl gave no answer); as text, the two service "
                              f"files' start lines are the lines this version writes for this home: {same}")
            elif older and not other:
                seen.append("start lines: from an older version")
                unread.append(OLDER_SETUP)
            else:
                seen.append("start lines: " + ("as written" if not other else "not as written" if any(
                    m.startswith(NOT_AS_WRITTEN) for m in other) else "as written, but not once and first"))
                missing += other
    # G5.26 (T101): the python each unit or launchd file names, read from the file: still there?
    by = {}
    for row in stored_programs():
        by.setdefault((row["state"], row["program"] or row["file"], row["why"]), []).append(row["what"])
    for (state, prog, why), whats in sorted(by.items()):
        who = "the python " + " and ".join(whats) + (" run with" if len(whats) > 1 else " runs with")
        if state == "gone":
            missing.append(f"{who} is gone: {prog}")
        elif state == "not a program":
            missing.append(f"{who} is not a program this user can run: {prog}")
        elif state == "unread":
            unread.append(f"{who}, {prog} ({why})")
    return missing, unread, "   ".join(seen)


def unread_step(unread=()):
    """the one next step when boot_read() got no answer; setup and the census both say it"""
    if unread and all(u.startswith("the python ") for u in unread):
        return "run setup again: it writes the python it is run with"
    if unread and all(u == OLDER_SETUP for u in unread):
        return "run setup again"
    if unread and all(u in UNREAD_PATHS for u in unread):      # G5.76 (T275): setup again would write where it cannot read
        return "nothing is to be run for it here: read it again where that path can be read"
    if unread and all(u.startswith(COPY_UNREAD) for u in unread):     # G3.42 (T158)
        return "run setup again: it writes the copy whole and keeps its size and sum"
    if unread and all(u.startswith(NO_WORD_LIST) for u in unread):
        # the manager answers, only its word list cannot be asked: a step by which the person sees it themselves.
        # The record service only reads and writes the record; the boot service is never named as a step.
        return ("see it yourself: wait a minute, start the record service (its command is on the next line), then "
                "run the census: where the service starts Tardigrade, \"Last record\" reads a few seconds; where it "
                "reads a minute or more, it does not, and uninstall is the step")
    if unread and all(u.startswith(NO_ARGUMENTS) for u in unread):
        # launchd is there and answered: logging in is no step for it. The form of its answer is what this version
        # could not read, and that is the maintainer's to hear, with the macOS it was met on
        return "tell the maintainer this line and this Mac's macOS version"
    if WIN:
        return "run setup again once Task Scheduler answers"
    return ("log in at this Mac's screen as this user, then run setup again" if MAC else
            "log out and in (this shell cannot reach the systemd user manager), then run setup again")


WIN_PASS_OLD_S = 1800       # the record task runs every 5 minutes


def win_record_stopped():
    """G3.60 (T241): the two tasks as setup wrote them say nothing of whether the record task works: its Python can be
    gone, or every run fail. What tells is when a record last read what runs -> "" (inside 30 minutes), or why whether
    sessions come back is not known, with the step"""
    st, d, why = read_json_whole(PASS_PATH)
    step = "Run record and read what it says."
    if st == "unread":
        return f"not known: when the record task last worked could not be read ({PASS_PATH}: {why}). {step}"
    at = d.get("at") if st == "read" else None
    if isinstance(at, bool) or not isinstance(at, (int, float)):
        return "not known yet: no record has run here. The record task runs every 5 minutes: run census again after that"
    old = time.time() - at
    if old < WIN_PASS_OLD_S:
        return ""
    return (f"not known: a record last ran {ago(old)} ago, and the record task should run one every 5 minutes. If this computer "
            f"was just asleep or just started, run census again in 5 minutes. If it still says so: {step[0].lower()}{step[1:]}")


def comes_back():
    """the census's short answer to: after a reboot, do the sessions come back?"""
    STEP_LINE[0] = ""
    if starts_nothing():        # what a restart runs is the installed copy, and an older one may start sessions
        said, what = installed_copy()
        step = f" (mend {CFG_FILE}, then run setup again)"
        return (f"not known: the installed copy is version {what}, not this version" + step if said == "older" else
                "not known: the installed copy could not be read" + step if said == "unread" else
                "NO: the settings file has to be mended first (its own line says why, and the step)")
    missing, unread, _ = boot_read_now()      # G3.56 (T232): the things decide, never setup's marker alone
    STEP_LINE[0] = step_line(missing, unread)
    if missing:
        # NO is said only on what was read. Where every reason is that our line IS held as written, only not once
        # and first, the tool has not read that nothing comes back: a third answer, neither yes nor no
        word = "not known: " if all(m.startswith(HELD_BUT) for m in missing) else "NO: "
        if STEP_LINE[0]:        # a drop-in file of the person's own: setup cures nothing there
            return (word + "; ".join(missing) + ". Next: " + OWN_AFTER + " (the next line lists the service and "
                    "its drop-in files)")
        # G3.43 (T159): where the copy is not the one setup wrote, T158's line first, then the failed runs
        if not WIN and any(m.startswith(COPY_DIFFERS) and m.endswith(COPY_DIFFERS_END) for m in missing):
            said, steps = last_runs_answer(copy_differs=True)
            if said.startswith("NOT WHOLE: "):
                STEP_LINE[0] = "\n".join(steps)
                return word + "; ".join(missing) + "; " + said[len("NOT WHOLE: "):]
        return word + "; ".join(missing) + (" (move it out of the way, then run setup)" if any(
            m.startswith(COPY_STRANGE) for m in missing) else " (run setup)")
    if UNREAD_PATHS:        # G5.76 (T275): a path of the tool's own that could not be read: no step is known to cure it
        return "cannot tell: " + "; ".join(unread)
    if unread:
        return "could not be read: " + "; ".join(unread) + ". Next: " + unread_step(unread)
    if WIN:         # G3.60 (T241): both tasks were read as setup wrote them (boot_read)
        return (f"NO: a skip folder is set (skip_cwd_prefix in the settings), so {SKIP_MEANS}"
                if CFG.get("skip_cwd_prefix") else win_record_stopped() or "yes, after you sign in to Windows")
    said, steps = last_runs_answer()     # G3.43 (T159): after T158's reads (the copy, the files): those come first
    if said:
        STEP_LINE[0] = "\n".join(steps)
        return said
    if MAC:
        return mac_story(*mac_facts())[0]
    return "yes, by itself" if linger_on() else "yes, after you log in (lingering is off)"


def who_logs_in():
    """Say plainly what must happen after a restart before sessions can come back."""
    out = []
    if MAC:
        out += mac_story(*mac_facts())[1]
    elif WIN:       # G5.69 (T239)
        out.append(f"They come back about {int(float(CFG['boot_wait_s']))} seconds after you sign in to Windows, each in a "
                   "window of its own on your desktop; nothing comes back while nobody is signed in. Signing out ends your "
                   "sessions as a restart does, and your next sign-in brings them back the same way.")
        if CFG.get("skip_cwd_prefix"):
            out.append("A skip folder is set (skip_cwd_prefix in the settings): on Windows that makes Tardigrade leave every "
                       f"Claude Code session alone, in that folder or not, so {SKIP_MEANS}. The "
                       "record task runs where nobody sees its screen. Remove skip_cwd_prefix from the settings to have "
                       "sessions brought back.")
        wsl = winapi().wsl()
        if wsl != "no":
            out.append(("You have a Linux under WSL here" if wsl == "yes" else "If you have a Linux under WSL here (that could "
                        "not be read)") + ": sessions inside it are not in these two tasks. Where Tardigrade is set up inside "
                       "that Linux, open a WSL window once after a restart: that starts it, and its sessions come back. "
                       "Tardigrade makes no task that starts WSL.")
    else:
        user = account()
        linger = "yes" if linger_on() else "no"
        if linger == "yes":
            out.append("Lingering is on: sessions come back about a minute after boot, with nobody logged in.")
        else:
            out.append("Lingering is OFF: sessions come back only after you log in to this machine.")
            out.append("They come back at your first login after a restart, whenever it comes: the boot window "
                       f"({float(CFG['boot_window_min']):g} minutes) counts from that login's start of your account's "
                       "service manager." if manager_start()[0] == "read" else late_login("this machine"))   # G2.67
            # T149, the limit as it is until 0.1.11: they run under this account's systemd, which ends soon after the
            # last login unless something of a login still runs. T152: once a session runs again, a record run lets
            # fewer than three that ended go (as closed by their owner), and revive reads the record's sessions only.
            out.append("Sessions that came back by themselves end soon after your last login on this machine ends (a "
                       "closed ssh connection is one), unless something you started in a login is still running; "
                       "your next login brings them back, as after a restart. With lingering on they stay."
                       if manager_start()[0] == "read" else
                       "Sessions that came back by themselves end soon after your last login on this machine ends (a "
                       "closed ssh connection is one), unless something you started in a login is still running, and "
                       "your next login brings nothing back. Run tardigrade revive first at that login, before you "
                       "start another session: once one is running, Tardigrade can take the ended ones as closed by "
                       "you within a few minutes, and revive then no longer brings them back. With lingering on they "
                       "stay.")       # G2.69 (T149): the second only where the start of the manager was not read
            out.append("To bring them back with nobody logged in, a person runs once: sudo loginctl enable-linger "
                       + shlex.quote(user))
    return out


def our_places(script):
    """(path, kind) of every file setup writes outside the state and settings folders"""
    if MAC:
        la = os.path.join(HOME, "Library", "LaunchAgents")
        units_at = [(os.path.join(la, label + ".plist"), "plist") for label in
                    ("ai.thewindstorm.tardigrade-revive", "ai.thewindstorm.tardigrade-record")]
    elif WIN:
        units_at = []       # G5.69 (T239): the two tasks are Task Scheduler's, not files
    else:
        ud = os.path.join(HOME, ".config", "systemd", "user")
        units_at = [(os.path.join(ud, name), "unit") for name in units("", "")]
    return [(script, "copy")] + units_at + [(made_list(), "made")]


def wants_links():
    """Linux: the two links `systemctl --user enable` makes for our units, each with the unit it points at"""
    ud = os.path.join(HOME, ".config", "systemd", "user")
    return [(os.path.join(ud, "default.target.wants", BOOT_UNITS[0]), os.path.join(ud, BOOT_UNITS[0])),
            (os.path.join(ud, "timers.target.wants", BOOT_UNITS[1]), os.path.join(ud, BOOT_UNITS[1]))]


def our_link(link, unit):
    """True when link is a link to our unit: the one `systemctl --user enable` made when setup asked for it"""
    try:
        return os.path.islink(link) and os.path.normpath(
            os.path.join(os.path.dirname(link), os.readlink(link))) == unit
    except OSError:
        return False


def made_list():
    return os.path.join(INSTALL_DIR, "folders-made.json")


# G5.80 (T282): winerror 448 is a read under a folder link that this logon cannot cross (seen on Windows 11 over an ssh
# logon); it fails the same way each time, so "run setup again" is not the next step there
CANNOT_YET = (" Tardigrade cannot set up there yet: on Windows a place under a folder link (a junction, or a link to a "
              "folder) cannot be read from this logon, and running setup again does not change that.")


def winerror_at(path):
    """G5.80 (T282): the winerror of a failed lstat of path, or None (it read, or the error carries none)"""
    try:
        os.lstat(path)
    except OSError as e:
        return getattr(e, "winerror", None)
    return None


def setup_unread(script):
    """G5.80 (T282): [(place, words)] for each place setup would write (its own folders, the folders of its files,
    then its files) that could not be read by lstat (path_state): on Windows every read under a folder link fails.
    A place under one already named is not named again"""
    out = []
    files = [p for p, _ in our_places(script)]
    for p in [INSTALL_DIR, STATE, CFG_DIR] + sorted({os.path.dirname(f) for f in files}) + files:
        if any(under(p, u) for u, _ in out):
            continue
        state, why = path_state(p)
        if state == "unread":
            out.append((p, f"could not be read ({why})"))
    return out


def not_there_yet():
    """G3.26 (T73): the folders setup, or `systemctl --user enable` for it, makes because they are not there:
    read before setup's first write, from the home down"""
    if MAC:
        tops = [INSTALL_DIR, STATE, CFG_DIR, os.path.join(HOME, "Library", "LaunchAgents")]
    elif WIN:
        tops = [INSTALL_DIR, STATE, CFG_DIR]
    else:
        tops = [INSTALL_DIR, STATE, CFG_DIR] + [os.path.dirname(link) for link, _ in wants_links()]
    out = []
    for top in tops:
        chain, d = [], top
        while d.startswith(HOME + os.sep):
            chain.append(d)
            d = os.path.dirname(d)
        for d in reversed(chain):
            if d not in out and path_state(d)[0] == "none":     # G5.76 (T275): by lstat; one that could not be read is not new
                out.append(d)
    return out


def read_made():
    """the folders an earlier setup made, as whole paths, or None when the list is not there or cannot be read. A
    path that is not inside this home makes the whole list unreadable: nothing is removed on its word."""
    if not is_ours(made_list(), "made"):
        return None
    d = read_json(made_list(), None)
    made = d.get("made") if isinstance(d, dict) else None
    if not isinstance(made, list) or not all(isinstance(x, str) and x for x in made):
        return None
    out = []
    for rel in made:
        p = os.path.normpath(os.path.join(HOME, rel))
        if os.path.isabs(rel) or ".." in re.split(r"[\\/]" if WIN else "/", rel) or not p.startswith(HOME + os.sep):
            return None
        out.append(p)
    return out


def write_made(new, older, source):
    """keep setup's own notes: the folders an earlier setup made and this one made, each only while it is a real
    folder, and the script setup ran from (G3.19: only a copy set up from the plugin's folder can say the plugin
    is gone). G5.81 (T283): a folder is read by lstat (path_state), never by a False from isdir, which on Windows is
    also the answer for a folder that cannot be read: one that could not be read stays on the list, so that
    uninstall names it. -> [(folder, why)] for each that could not be read"""
    keep, unread = set(), []
    for p in (older or []) + new:
        state, why = path_state(p)
        if state == "unread" and p not in keep:
            unread.append((p, why))
        if state in ("dir", "unread"):
            keep.add(p)
    made = sorted({os.path.relpath(p, HOME) for p in keep})
    d = {"written_by": "Windstorm Tardigrade setup", "made": made, "from": source}
    if WIN:
        d["at"] = int(time.time())      # G5.69 (T239): the sign-in task starts at sign-ins after this one (win_life_wait)
    text = json.dumps(d, indent=1)
    write_private(made_list(), text + "\n")
    return unread


def from_kept(source):
    """G5.25 (T100): what setup keeps of the script it ran from. Run from a plugin, only the part up to
    /plugins/cache: Claude Code removes a plugin's older version folder after an update, so nothing of ours names
    a path below that folder. That part is all the tool reads (the copy came from a plugin, and where Claude Code's
    folder is). A clone's path is kept whole. A list an older version wrote is cut the same way at the next setup."""
    m = re.fullmatch(r"(.+[\\/]plugins[\\/]cache)[\\/].+" if WIN else r"(.+/plugins/cache)/.+", source or "")
    return m.group(1) if m else source


def setup_from():
    """where setup ran from, as setup wrote it down (a clone's script, or a plugin cache folder; a list written
    before 0.1.11 holds the script's whole path there), or "" when that cannot be read"""
    if not is_ours(made_list(), "made"):
        return ""
    d = read_json(made_list(), None)
    src = d.get("from") if isinstance(d, dict) else ""
    return src if isinstance(src, str) else ""


def version_of(path):
    """the version a Tardigrade script says it is, or "" when that cannot be read"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            m = re.search(r'^VERSION = "([0-9]+(?:\.[0-9]+)*)"', f.read(40000), re.M)
    except OSError:
        return ""
    return m.group(1) if m else ""


def vkey(v):
    return tuple(int(x) for x in v.split("."))


PLUGIN = "windstorm-tardigrade"
UNINSTALL_LINE = "python3 -I ~/.local/share/windstorm-tardigrade/tardigrade.py uninstall"


def plugin_registry(base):
    """Claude Code's own list of installed plugins under its folder base. Three answers (family rule 24):
    ("rows", [...]) when it has rows for this plugin, ("no-row", []) when it reads fine and has none (an emptied
    row counts as none), ("unread", why) when the file is not there, cannot be read or is not the shape known.
    G5.24 (T99): EVERY row is given, under every key (Claude Code keeps one key per catalog the plugin was installed
    from, and under a key one row per scope), each as {"id", "scope", "version"}; a row whose version cannot be read
    is given with version "", never left out. The version is the row's own, never a folder's name."""
    p = os.path.join(base, "plugins", "installed_plugins.json")
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
    except OSError as e:
        return "unread", f"{p}: {e.strerror or e.__class__.__name__}"
    except ValueError:
        return "unread", f"{p} is not JSON"
    plugins = d.get("plugins") if isinstance(d, dict) else None
    if not isinstance(plugins, dict):
        return "unread", f"{p} does not look as expected"
    found = []
    for key, rows in plugins.items():
        if not (isinstance(key, str) and key.split("@")[0] == PLUGIN):
            continue
        for row in (rows if isinstance(rows, list) else [None]):
            v = row.get("version") if isinstance(row, dict) else None
            sc = row.get("scope") if isinstance(row, dict) else None
            found.append({"id": key, "scope": sc if isinstance(sc, str) else "", "version": v if isinstance(v, str) else ""})
    return ("rows", found) if found else ("no-row", [])


def plugin_facts():
    """G3.19 (T60) and G5.10 (T51): what Claude Code's registry says of the plugin, beside the installed copy.
    {"answer": ..., "line": the one line for the person or "", and both versions}. Answers:
    "no copy"; "removed" (the copy was set up from the plugin's folder, the registry reads fine and has no row);
    "same"; "differs"; "unread" (the registry or a version could not be read); "none" (no plugin to speak of).
    G5.24 (T99): with more than one row, "same" only when every row is the same, "differs" when any differs; "rows"
    lists each, and "plugin" is the one version they share, else the first that differs."""
    script = os.path.join(INSTALL_DIR, "tardigrade.py")
    out = {"answer": "none", "line": "", "installed": "", "plugin": "", "rows": []}
    if not is_ours(script, "copy"):
        return dict(out, answer="no copy")
    out["installed"] = version_of(script)
    m = re.fullmatch(r"(.+)[\\/]plugins[\\/]cache(?:[\\/].+)?" if WIN else r"(.+)/plugins/cache(?:/.+)?",
                     setup_from())      # G5.25: both what 0.1.11 keeps and older
    base = m.group(1) if m else os.path.join(HOME, ".claude")
    ans, x = plugin_registry(base)
    if ans == "unread":
        if not m and not os.path.lexists(os.path.join(base, "plugins", "installed_plugins.json")):
            return out          # set up from a clone, and Claude Code keeps no list here: no plugin to speak of
        why = f"Claude Code's list of plugins could not be read ({x})"
        return dict(out, answer="unread", line=why + ", so whether its Tardigrade plugin is there, and at which "
                    "version, is not known. Nothing changes: sessions are brought back as before.")
    if ans == "no-row":
        if not m:
            return out          # a copy set up from a clone never had a row: a missing row says nothing
        return dict(out, answer="removed", line="Claude Code removed the Tardigrade plugin. What setup installed is "
                    "still here: sessions are still brought back after a restart. To take it off: "
                    + (own_line("uninstall", script) if WIN else UNINSTALL_LINE))
    out["rows"], out["base"] = x, base
    if len(x) > 1:
        return plugin_rows_facts(out, x)
    x = x[0]["version"]
    out["plugin"] = x
    if not x or not out["installed"]:
        return dict(out, answer="unread", line="The version of the Claude Code plugin or of the installed copy could "
                    "not be read, so whether they match is not known.")
    if x == out["installed"]:
        return dict(out, answer="same")
    newer = vkey(x) > vkey(out["installed"])
    return dict(out, answer="differs", line=f"The Claude Code plugin is version {x}; the copy that runs at boot is "
                f"version {out['installed']}. " + ("Run setup again from the plugin to bring the copy up to it." if newer
                                                 else "Setup run from that plugin stops, so that it does not move this "
                                                 "computer back: update the plugin in Claude Code."))


UPDATE_SETTINGS = ("DISABLE_AUTOUPDATER", "DISABLE_UPDATES", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
                   "FORCE_AUTOUPDATE_PLUGINS")
CATALOG_SETTINGS = ("extraKnownMarketplaces", "strictKnownMarketplaces", "blockedMarketplaces")


def managed_dir():
    """the system folder Claude Code reads a company's managed files from, as its page on managed settings names it; in
    the tests (both keys), TARDIGRADE_FAKE_MANAGED_DIR names another"""
    d = os.environ.get("TARDIGRADE_FAKE_MANAGED_DIR", "") if TESTING else ""
    return d or ("C:\\Program Files\\ClaudeCode" if WIN else "/Library/Application Support/ClaudeCode" if MAC
                 else "/etc/claude-code")


def company_settings(cats, base):
    """G5.91 (T320, family rule 83): settings a company gives Claude Code stand above every file of the person's: the
    managed files, and Claude Code's own copy of what a company sends over the network. -> why they leave the answer on
    updates open: one of them bears on it, or could not be read; "" when none does. What they say is not worked out, and
    nothing of them is printed. A Mac profile and the Windows registry carry the same settings and are not read (README)."""
    folder = os.path.join(managed_dir(), "managed-settings.d")
    try:
        extra = sorted(x for x in os.listdir(folder) if x.endswith(".json") and not x.startswith("."))
    except FileNotFoundError:
        extra = []
    except OSError as e:
        return f"{folder}: it cannot be listed ({e.strerror or type(e).__name__})"
    for f in ([os.path.join(managed_dir(), "managed-settings.json")] + [os.path.join(folder, x) for x in extra]
              + [os.path.join(base, "remote-settings.json")]):
        state, d, why = read_json_whole(f)
        if state == "unread":
            return f"{f}: {why}"
        text = json.dumps(d, ensure_ascii=False) if state == "read" else ""
        if any(x in text for x in (*cats, *CATALOG_SETTINGS, *UPDATE_SETTINGS)):
            return f"{f} holds settings of a company that bear on updates, and Tardigrade does not work out what they say"
    return ""


def plugin_updates(rows, base):
    """G5.91 (T320, family rule 83): does Claude Code update the plugin by itself? By the catalogs the plugin's rows name:
    the switch as Claude Code writes it, on the catalog's entry in its settings.json and in its own record
    known_marketplaces.json, and the settings that switch updates off for every catalog, set here or in the env part of
    that settings.json. -> {"answer": "on", "off", "unread" or "" (no catalog named), "line", "catalogs"}. Read only: the
    switch is the person's."""
    cats = sorted({r["id"].split("@", 1)[1] for r in rows if "@" in r["id"]})
    out = {"answer": "", "line": "", "catalogs": {}}
    if not cats:
        return out

    def unread(why):
        return dict(out, answer="unread", line="Whether Claude Code updates the plugin by itself could not be read "
                    f"({why}). To look: in Claude Code type /plugin, open the Marketplaces tab and choose {cats[0]}.")
    why = company_settings(cats, base)
    if why:
        return unread(why)
    files = []
    for f, part in (("settings.json", "extraKnownMarketplaces"), (os.path.join("plugins", "known_marketplaces.json"), "")):
        state, d, why = read_json_whole(os.path.join(base, f))
        d = {} if state == "not there" else d
        got = d.get(part, {}) if part and isinstance(d, dict) else d
        if state == "unread" or not isinstance(d, dict) or not isinstance(got, dict):
            return unread(f"{os.path.join(base, f)}: {why or 'it does not look as expected'}")
        files.append((d, got))
    inner = files[0][0].get("env")
    inner = inner if isinstance(inner, dict) else {}
    here = {"DISABLE_AUTOUPDATER": os.environ.get("DISABLE_AUTOUPDATER"), "DISABLE_UPDATES": os.environ.get("DISABLE_UPDATES"),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": os.environ.get("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"),
            "FORCE_AUTOUPDATE_PLUGINS": os.environ.get("FORCE_AUTOUPDATE_PLUGINS")}
    is_set = {k: where for k, v in here.items() for where, x in (("Claude Code's settings.json", inner.get(k)),
              ("this shell", v)) if str(x if x is not None else "").strip().lower() not in (
                  # as Claude Code documents it: this one counts with any value that is not empty, also "0" and "false"
                  ("",) if k == "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC" else ("", "0", "false", "no", "off"))}
    if "FORCE_AUTOUPDATE_PLUGINS" in is_set:        # as Claude Code documents it: it keeps them on beside any of the three
        is_set = {}
    hosted = read_json_whole(os.path.join(base, "plugins", "known_marketplaces_claudeai.json"))[1]
    for c in cats:
        # as Claude Code documents it: the first that has the switch decides, the settings entry before its own record
        said = [e["autoUpdate"] for _, got in files for e in [got.get(c)] if isinstance(e, dict) and "autoUpdate" in e]
        if said and not isinstance(said[0], bool):
            return unread(f"for catalog {c} the switch is neither true nor false")
        entry = files[1][1].get(c)
        src = entry.get("source") if isinstance(entry, dict) else None
        src = src if isinstance(src, dict) else {}
        if said:
            out["catalogs"][c] = "on" if said[0] else "off"
        elif isinstance(hosted, dict) and c in hosted:      # no switch set: the default of a catalog added from claude.ai
            out["catalogs"][c] = "on"
        elif src.get("source") in ("github", "git", "url", "file", "directory") \
                and not str(src.get("repo") or "").lower().startswith("anthropics/"):
            out["catalogs"][c] = "off"
        elif not is_set:        # Anthropic's own catalogs differ, and a source not named here is not guessed
            return unread(f"no switch is set for catalog {c}, and the default for where it was added from is not known here")
    if is_set:
        return dict(out, answer="off", line="Claude Code does not update the plugin by itself: updates are off for every "
                    "catalog, by " + " and ".join(f"{k} (set in {w})" for k, w in sorted(is_set.items())) + ".")
    off = [c for c in cats if out["catalogs"][c] == "off"]
    if off:
        return dict(out, answer="off", line="Claude Code does not update the plugin by itself: auto-update is off for its "
                    f"catalog {' and '.join(off)}. To switch it on: in Claude Code type /plugin, open the Marketplaces tab, "
                    f"choose {off[0]}, and choose \"Turn on auto-update\".")
    return dict(out, answer="on", line="Claude Code updates the plugin by itself: auto-update is on for its catalog "
                f"{' and '.join(cats)}. After an update run setup: it is what brings the copy that runs at boot up to it.")


def plugin_rows_facts(out, rows):
    """G5.24 (T99): Claude Code holds the plugin more than once (from two catalogs, or for two scopes). Every row is
    named; one of another version than the installed copy is not hidden behind one that matches."""
    inst = out["installed"]
    ids = [r["id"] for r in rows]

    def named(r):
        return (r["id"] + (f" (scope {r['scope'] or 'not named'})" if ids.count(r["id"]) > 1 else "") + " at "
                + (f"version {r['version']}" if r["version"] else "a version that could not be read"))
    differ = [r for r in rows if r["version"] and inst and r["version"] != inst]
    unread = [r for r in rows if not r["version"]]
    versions = {r["version"] for r in rows}
    line = (f"Claude Code holds the Tardigrade plugin {len(rows)} times: " + "; ".join(named(r) for r in rows) + ". "
            + (f"The copy that runs at boot is version {inst}. " if inst else
               "The version of the copy that runs at boot could not be read. "))
    catalogs = sorted(set(ids))
    if len(catalogs) > 1:
        line += "That is more than one skill of one name: an agent may load any of them, and each runs its own script. "
    if any(vkey(r["version"]) < vkey(inst) for r in differ):
        line += "Setup run from an older one stops, so that it does not move this computer back. "
    if any(vkey(r["version"]) > vkey(inst) for r in differ):
        line += "Setup run from a newer one brings the copy up to it. "
    if len(catalogs) > 1:
        line += ("Next step: keep one. In a terminal, " + " or ".join(f"`claude plugin uninstall {i}`" for i in catalogs)
                 + " takes that one off; which one is yours to say.")
    return dict(out, line=line.strip(), plugin=(versions.pop() if len(versions) == 1 else
                                                (differ[0]["version"] if differ else "")),
                answer="differs" if differ else "unread" if unread or not inst else "same")


def group_accounts(gid):
    """every account in group gid: its member list, and every account whose primary group it is (raises when it
    cannot be read)"""
    import grp
    import pwd          # here, not at the top: neither exists on Windows, where setup says it is not supported
    return set(grp.getgrgid(gid).gr_mem) | {u.pw_name for u in pwd.getpwall() if u.pw_gid == gid}


def c_gid(gid):
    """a group number as the C call takes it: a Mac writes "nobody" (-2) as 4294967294, which os.getgrouplist
    refuses with OverflowError; given as the negative number it answers (seen on macOS 13 and 27, Python 3.9)"""
    return gid - 2 ** 32 if gid >= 2 ** 31 else gid


def account_ids(name):
    """(uid, the set of its group ids) of the account name (raises when it cannot be read)"""
    import pwd
    u = pwd.getpwnam(name)
    return u.pw_uid, {g % 2 ** 32 for g in os.getgrouplist(name, c_gid(u.pw_gid))}


def may(st, uid, gids, bit):
    """whether the account (uid, gids) has bit (4 read, 2 write, 1 pass) on a file with this stat"""
    if st.st_uid == uid:
        return bool(st.st_mode >> 6 & bit)
    if st.st_gid in gids:
        return bool(st.st_mode >> 3 & bit)
    return bool(st.st_mode & bit)


def who_can_write(d):
    """Another account that can really REACH and WRITE the folder d (family rule 28, WHEN A PERSON'S FOLDER IS
    NAMED): '' for none, None when it could not be read, else who. Write: writable by others, or by its group when
    that group has a member other than the owner, or owned by another account. Reach: every folder from / down to
    d lets that same account pass. (G3.29)"""
    chain, x = [], d
    while True:
        chain.append(x)
        if x == os.path.dirname(x):
            break
        x = os.path.dirname(x)
    try:
        sts = [os.stat(x) for x in reversed(chain)]
    except OSError:
        return None
    st, me = sts[-1], os.getuid()
    cands = []          # (who, uid, gids)
    if st.st_uid not in (me, 0):
        cands.append(("the account that owns it", st.st_uid, set()))
    if st.st_mode & 0o002:
        cands.append(("every account on this computer", -1, set()))
    unread = []
    if st.st_mode & 0o020:
        try:
            import pwd
            mine = pwd.getpwuid(me).pw_name
            names = sorted(group_accounts(st.st_gid) - {mine})
        except (KeyError, OSError, OverflowError, ValueError):
            return None
        for n in names:
            try:
                uid, gids = account_ids(n)
            except (KeyError, OSError, OverflowError, ValueError):
                unread.append(n)        # one account that cannot be read is said, and the walk goes on
                continue
            cands.append((f"the account {n} (in the folder's group)", uid, gids))
    for who, uid, gids in cands:
        if uid == me:
            continue
        if all(may(s, uid, gids, 1) for s in sts) and may(st, uid, gids, 2):
            return who
    return None if unread else ""


def open_folders():
    """[(folder, who)] for every folder from the home down to each thing of ours that runs or decides what runs (the
    installed copy, the units or plists, the settings, and the state folder where revive writes the start files it
    runs) that another account can write, or that could not be read (who None). None on Windows: a folder there takes its
    access list from the folder above it, and who can write it is not read"""
    if WIN:
        return []
    seen, out = set(), []
    tops = [os.path.dirname(p) for p, _ in our_places(os.path.join(INSTALL_DIR, "tardigrade.py")) if os.path.lexists(p)]
    for top in tops + [d for d in (CFG_DIR, STATE, launch_dir()) if os.path.isdir(d)]:
        chain, d = [], top
        while True:
            chain.append(d)
            if d == HOME or d == os.path.dirname(d):
                break
            d = os.path.dirname(d)
        for d in reversed(chain):
            if d not in seen:
                seen.add(d)
                who = who_can_write(d)
                if who != "":
                    out.append((d, who))
    return out


def folder_owner(d):
    """the user number that owns folder d (-1 when it cannot be read)"""
    try:
        return os.stat(d).st_uid
    except OSError:
        return -1


def open_folder_lines():
    """the numbered lines for the person, one per open folder, each with the one command that closes it"""
    lines = []
    for i, (d, who) in enumerate(open_folders(), 1):
        if who is None:
            lines.append(f"{i}. {d}: who can write it could not be read (the folder, a folder above it, or its group's "
                         "members), so Tardigrade cannot tell whether another account can replace what is in it.")
        elif who == "the account that owns it":
            lines.append(f"{i}. {d} belongs to another account: that account can replace anything in it, what Tardigrade "
                         "runs at boot included. Only that account or an administrator can close it.")
        elif folder_owner(d) != os.getuid():     # family rule 28: a folder the person does not own gets no command
            owner = "root, the administrator" if folder_owner(d) == 0 else "another account"
            lines.append(f"{i}. {d} belongs to {owner}, and {who} can write it: anything in it, what Tardigrade runs at "
                         "boot included, can be replaced by another account. You cannot change this folder; only an "
                         "administrator can close it.")
        else:
            lines.append(f"{i}. {d} can be written by {who}: anything in it, what Tardigrade runs at boot included, "
                         f"can be replaced by another account. To close it: chmod go-w {shlex.quote(d)}")
    if lines:
        lines.insert(0, "On the way to what runs at boot, another account can write these folders (Tardigrade does not "
                        "change a folder it cannot know it made):")
    return lines


def remove_ours(path, kind, kept, failed, gone=None, untold=None):
    """remove path when it is ours; a person's file there is kept and named (G3.28). What went is read back from
    the disk, never taken from the call (G5.12). G5.79 (T281): both reads are by lstat (path_state), never a False
    from lexists, which on Windows is also the answer for a path that cannot be read: a path that could not be read
    before is left and named so, and one whose read back could not be read is named so, never counted as removed."""
    untold = failed if untold is None else untold
    state, why = path_state(path)
    if state == "none":
        return
    if state == "unread":
        untold.append(f"{path}: could not be read, left ({why})")
        return
    if not is_ours(path, kind):
        kept.append(path)
        return
    try:
        os.remove(path)
    except OSError as e:
        failed.append(f"{path}: {e.strerror}")
        return
    state, why = path_state(path)
    if state == "unread":
        untold.append(f"{path}: its removal could not be read back ({why})")
    elif state != "none":
        failed.append(f"{path}: it is still there")
    elif gone is not None:
        gone.append(path)


def unread_folder(d, what, untold):
    """G5.81 (T283): True where folder d could not be read (path_state, by lstat), named once in untold as "what"
    that could not be read and stays; False for a folder that reads, and for one that is not there or not a folder"""
    state, why = path_state(d)
    if state != "unread":
        return False
    if not any(x.startswith(d + ": ") for x in untold):
        untold.append(f"{d}: {what} that could not be read, left ({why})")
    return True


def revive_holding():
    """the process number of a revive that holds the lock now (this boot's, its process alive); 0 where none does;
    the why where that could not be told (lock_holder), which uninstall waits on as on a revive"""
    state, got = lock_holder()
    return got if state in ("held", "unread") else 0


def still_on(sid=""):
    """G5.12 (T59), G5.27 (T107): after an uninstall's steps, asked of systemd or launchd itself once more: (what of
    ours still runs; what could not be read). On Linux a timer or a record service found running again is told to
    stop once more, by name, and read (units_off); the person is handed the command for the timer only where that
    did not stop it, and never one for the boot service. sid: on Windows the account uninstall read at its start, which
    names both tasks (a second read of it could fail, and a wrong name is never there)."""
    on, unread = [], []
    if MAC:
        uid = str(os.getuid())
        if no_screen_login():
            return on, unread       # not logged in at the screen: launchd holds no job for this account now
        for label in BOOT_JOBS:
            state, why = job_read(label)
            if state == "there":
                on.append(f"launchd still holds {label}. To make it let go: launchctl bootout gui/{uid}/{label}")
            elif state == "unread":
                unread.append(why)
    elif WIN:
        for kind, what in WIN_TASKS:
            state, got = task_read(task_name(kind, sid))
            if state == "there" and task_ours(got):
                on.append(f"{what} is there again")
            elif state == "unread":
                unread.append(f"{what} ({got})")
    else:
        for unit, what, state, why, _ in units_off():
            if state == "there":        # the tool's own stop did not do it: only then a command, and for the timer only
                on.append(f"{what} still runs ({why})." + (f" To stop it: systemctl --user stop {unit}"
                                                             if unit == BOOT_UNITS[1] else ""))
            elif state == "unread":
                unread.append(why)
    return on, unread


def in_folder(d):
    """the names in folder d at any depth, each file by its path inside d, never only counted (G3.69, T278: a
    person's file in the launch folder was said as "launch/ (1 inside)"). A folder that holds nothing, or could not be
    read, is named with / and which; a link is named by its own name and never followed. [] when d is not there or
    could not be read."""
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    out = []
    for n in names:
        q = os.path.join(d, n)
        if os.path.isdir(q) and not is_link(q):
            try:
                inner = os.listdir(q)
            except OSError as e:
                out.append(f"{n}/ (could not be read: {e.strerror})")
                continue
            deeper = in_folder(q) if inner else []
            if deeper:
                out.extend(os.path.join(n, x) for x in deeper)
            else:
                out.append(f"{n}/ (empty)")
        else:
            out.append(n)
    return out


def setup_places():
    """G3.26 (T73): (the links `systemctl --user enable` made for our units that are there now, the folders on
    setup's own list that are there now). G5.76 (T275): read by lstat; a link or a folder that could not be read is
    in the list too (unread_places() says why), never left out as not there"""
    links = [] if MAC else [link for link, unit in wants_links()
                            if path_state(link)[0] == "unread" or our_link(link, unit)]
    return links, [d for d in (read_made() or []) if path_state(d)[0] in ("dir", "unread")]


def unread_places(paths):
    """G5.76 (T275): {path: why} for each of paths that could not be read by lstat"""
    return {p: w for p, (s, w) in ((p, path_state(p)) for p in paths) if s == "unread"}


def unread_said(paths, d):
    """G5.76 (T275): each of paths as the census says it, with why after one that could not be read"""
    why = d["setup_places"]["unread"]
    return [f"{p} (could not be read: {why[p]})" if p in why else p for p in paths]


def after_uninstall_lines():
    """G3.32 (T92): for the census after an uninstall (the settings file says auto_revive false in so many words and
    no copy is installed): what is kept, and what a setup does with each"""
    raw = read_json(os.path.join(CFG_DIR, "config.json"), None)
    if not isinstance(raw, dict) or raw.get("auto_revive") is not False \
            or path_state(os.path.join(INSTALL_DIR, "tardigrade.py"))[0] != "none":    # G5.76 (T275): by lstat
        return []
    return ["Tardigrade was taken off this computer (uninstall). Kept, and what a setup does with each:"] + kept_lines()


def kept_lines():
    """G3.31, G3.32 (T82, T92): what is in Tardigrade's settings and state folders now, each with what a setup
    after this does with it. Only what is there is named. G5.76 (T275): read by lstat; a file that could not be read
    is named as such, never left out as not there"""
    lines, named = [], set()
    cfgf = os.path.join(CFG_DIR, "config.json")
    if os.path.isfile(cfgf) or CFG_READ["state"] == "unread":
        named.add(cfgf)
        lines.append(f"  your settings: {cfgf}. A setup after this does nothing until that file reads." if
                     CFG_READ["state"] == "unread" else
                     f"  your settings: {cfgf}. A setup after this uses them as they are and switches automatic "
                     "revive on again.")
    unread = unread_places([CFG_COPY, TABLE, LOG])
    if CFG_COPY in unread:
        named.add(CFG_COPY)
        lines.append(f"  Tardigrade's copy of your settings: {CFG_COPY} could not be read ({unread[CFG_COPY]}). Nothing "
                     "uses it.")
    elif os.path.isfile(CFG_COPY):        # kept only where the settings file could not be read
        named.add(CFG_COPY)
        lines.append(f"  your settings as last read whole, without your own command lines: {CFG_COPY} ({CFG_READ['date']}). "
                     "A setup after this does nothing with it until the settings file reads." if CFG_READ["copy"] == "read" else
                     f"  Tardigrade's copy of your settings, which could not be read: {CFG_COPY}. Nothing uses it.")
    if TABLE in unread:
        named.add(TABLE)
        lines.append(f"  your record: {TABLE} could not be read ({unread[TABLE]}).")
    elif os.path.isfile(TABLE):
        named.add(TABLE)
        unread_rec = record_unread()        # G1.23 (T142): never "0 session(s)" of a record that could not be read
        held = f"it could not be read: {unread_rec}" if unread_rec else f"{len(read_table()['lanes'])} session(s)"
        lines.append(f"  your record: {TABLE} ({held}). A setup after this keeps it: "
                     "the sessions still running then stay on it and are brought back after the next restart."
                     + (ONCE_MENDED if CFG_READ["state"] == "unread" or starts_nothing() else ""))
    if LOG in unread:
        named.add(LOG)
        lines.append(f"  the log: {LOG} could not be read ({unread[LOG]}).")
    elif os.path.isfile(LOG):
        named.add(LOG)
        lines.append(f"  the log: {LOG}. A setup after this goes on writing it.")
    for d in (CFG_DIR, STATE):
        rest = [n for n in in_folder(d) if os.path.join(d, n) not in named]
        if rest:
            lines.append(f"  also in {d}: {', '.join(rest)}")
    return lines


def marked_sessions():
    """G5.19 (T88): how many running tmux sessions carry the mark of the session this tool made them for, asked of
    every tmux server in this user's tmux folder. -> (how many, why for each server that could not be read). A
    socket nobody listens on (a server gone at a reboot) is not a failed read. Read only."""
    n, unread = 0, []
    for s in sockets():
        if not CFG["tmux"]:
            unread.append(f"tmux was not found, and a tmux socket is there ({s})")
            continue
        rc, out, err = run_err(tmux_own(s) + ["list-sessions", "-F", "#{" + OURS_MARK + "}"], timeout=6)
        if rc == 0:
            n += sum(1 for line in cut_lines(out) if line.strip())
        elif rc == 99 or not ("no server running" in err or "error connecting to" in err):
            unread.append(f"the tmux server at {s} did not list its sessions ("
                          + ("no answer within 6 s)" if rc == 99 else f"tmux ended with code {rc})"))
    return n, unread


def uninstall():
    if DRY:
        print(f"would remove {'the two scheduled tasks' if WIN else 'the boot service, the record timer'} and the installed "
              "copy; the record and the log stay")
        return 0
    # G5.12 (T59): a revive that is starting sessions is waited for, never cut under and never a refusal
    # G5.27 (T107): and a boot service that is on its way (its wait, then its revive) is waited for in the same
    # way: uninstall never stops it (see units_off)
    said, kind, lock, why = 0.0, "", os.path.join(STATE, "lock"), ""
    try:
        while True:
            pid = revive_holding()
            why = pid if isinstance(pid, str) else ""
            way = "" if pid or MAC or WIN else boot_on_its_way()
            if not pid and not way:
                break
            now_kind = "unread" if why else "held" if pid else "way"
            if time.time() - said >= 60 or now_kind != kind:      # said again when what it waits on changes
                said, kind = time.time(), now_kind
                if why:     # three answers: an owner that could not be read is waited on, never taken as none
                    print(f"Waiting: whether a revive holds its lock could not be told ({why}), and uninstall takes "
                          "nothing away while it cannot tell. Nothing has been removed yet. Uninstall goes on by itself "
                          "once it can tell; if no revive is running (the census names one that is), move "
                          f"{lock} out of {STATE} and it goes on.", flush=True)
                elif pid:
                    print(f"Waiting: a revive is starting sessions right now (process {pid}), and uninstall takes "
                          "nothing away under it. Nothing has been removed yet. Uninstall goes on by itself when that "
                          "revive ends; to stop waiting, press Ctrl-C and run uninstall again later.", flush=True)
                else:
                    print(f"Waiting: the boot service is on its way ({way}): its wait of "
                          f"{int(float(CFG['boot_wait_s']))} s, then this boot's revive. Uninstall never stops it, "
                          "because the tmux server it starts lives in its group. Nothing has been removed yet. "
                          "Uninstall goes on by itself when the service has ended; to stop waiting, press Ctrl-C and "
                          "run uninstall again later.", flush=True)
            time.sleep(0.2 if TESTING else 2)
    except KeyboardInterrupt:           # the person left the wait, as the line says they can: said, with the step
        if why:
            print("\nStopped waiting. Nothing was removed and nothing was told to stop. Next step: if no revive is "
                  f"running (the census names one that is), move {lock} out of {STATE}, then run uninstall again: "
                  f"{own_line('uninstall')}", flush=True)
        else:
            print("\nStopped waiting. Nothing was removed and nothing was told to stop. Next step: run uninstall "
                  f"again later: {own_line('uninstall')}", flush=True)
        return 130
    # A person's file in one of our folders never stops the leave (family rule 8): everything of ours goes, what
    # is theirs stays and is named, with why each folder stayed, and the exit code is success.
    # G5.27 (T107), family rule 30: every job or unit of ours is told off and READ off before anything is removed.
    # One that is not read off stops the leave here, with nothing removed: a copy and its keys are never taken from
    # under a job that may still run, and the step it prints is a line that still works.
    read, cleared = ([] if MAC or WIN else units_off()), []
    sid, sid_why = winapi().account() if WIN else ("", "")       # read once: every look at the tasks goes by it
    offs = ([(label,) + job_off(label) for label in BOOT_JOBS] if MAC else tasks_off(sid, sid_why) if WIN else
            [(unit, state, why, told == "stop") for unit, _, state, why, told in read])
    if WIN:         # a sign-in run that began after the look above has the sessions it starts as its children
        run_now = revive_holding()
        if run_now or any(state != "gone" for _, state, _, _ in offs):
            return tasks_not_off(offs, run_now, sid)
        if os.path.lexists(RECORD_LOCK):        # a record run is waited for: once this has its lock, it has ended
            record_unlock(record_lock()[0])
    if any(state != "gone" for _, state, _, _ in offs):
        return not_off(offs, any(state == "there" and told == "never" for _, _, state, _, told in read))
    kept, failed, gone, untold = [], [], [], []
    script = os.path.join(INSTALL_DIR, "tardigrade.py")
    places = our_places(script)
    made = read_made()          # G3.26: read before the list itself goes
    was_here = any(path_state(p)[0] != "none" for p, _ in places)     # G5.81 (T283): by lstat, never lexists
    # G3.70 (T279): which of the units and the copy were there before anything was removed: the first line says
    # "removed" only of what was, never of what was not there
    core = [p for p, kind in places if kind in ("copy", "unit", "plist")]
    found = [p for p in core if path_state(p)[0] != "none"]
    if not MAC and not WIN:
        env = user_env()
        run(["systemctl", "--user", "disable", BOOT_UNITS[1]], env=env)   # read stopped above; no stop from here on
        run(["systemctl", "--user", "disable", BOOT_UNITS[0]], env=env)
        for link, unit in wants_links():    # where systemd could not be asked, its links to our units go by our hand
            if our_link(link, unit):
                was_here = True
                try:
                    os.remove(link)
                    gone.append(link)
                except OSError as e:
                    failed.append(f"{link}: {e.strerror}")
    for p, kind in places[1:]:
        remove_ours(p, kind, kept, failed, gone, untold)
    if CFG_READ["state"] != "unread" and os.path.isfile(CFG_COPY):
        # G5.36: the copy holds nothing the settings file does not, so it goes; where the file could not be read it stays
        remove_ours(CFG_COPY, "settings copy", kept, failed, gone, untold)
    if not MAC and not WIN:
        run(["systemctl", "--user", "daemon-reload"], env=env)
        # a boot service stopped inside its wait is left "failed" by systemd (seen); its unit is gone, so that goes
        # too. What "cleared" stands on is a read after it, not reset-failed's exit code
        for unit, what, _, why, _ in read:
            if why == "systemd says: failed":
                rc = run(["systemctl", "--user", "reset-failed", unit], env=env)[0]
                cleared.append((what, rc) + unit_read(unit, what, env)[:2])
    remove_ours(script, "copy", kept, failed, gone, untold)
    cache = os.path.join(INSTALL_DIR, "__pycache__")
    try:        # G5.81 (T283): a folder that could not be read is named, never read as no folder
        names = sorted(os.listdir(cache)) if not unread_folder(cache, "a folder of Tardigrade's", untold) \
            and path_state(cache)[0] == "dir" else []
    except OSError as e:
        untold.append(f"{cache}: a folder of Tardigrade's that could not be read, left ({unread_why(e)})")
        names = []
    for f in names:            # Python's cache of our script only; anything else in there is the person's
        remove_ours(os.path.join(cache, f), "cache", kept, failed, gone, untold)
    try:                       # G5.19: the marks start files left
        marks = [] if unread_folder(launch_dir(), "a folder of Tardigrade's", untold) else \
            sorted(f for f in os.listdir(launch_dir()) if f.endswith(".mark"))
    except OSError:
        marks = []
    held = 0
    for f in marks:
        if WIN:     # the window of a session that still runs holds its mark's lock, and Windows removes no open file
            try:
                fd = win_claim(f[:-5])
            except OSError:
                fd = -1         # not told: the removal says what there is to say
            if fd is None:
                held += 1
                continue
            if fd >= 0:
                os.close(fd)
        remove_ours(os.path.join(launch_dir(), f), "mark", kept, failed, gone, untold)
    remove_ours(RECORD_LOCK, "record lock", kept, failed, gone, untold)     # G1.27 (T168): removed by nothing else
    stayed, went = [], []      # (folder, why) for each of our folders that is still there; folders taken away
    for d in (cache, INSTALL_DIR):
        if unread_folder(d, "a folder of Tardigrade's", untold) or path_state(d)[0] != "dir":
            continue
        try:
            os.rmdir(d)        # only when nothing is left in it
            went.append(d)
        except OSError:
            try:            # the names at its top, as before G3.69: a folder of ours in it has its own line
                inside = sorted(os.listdir(d))
            except OSError:
                inside = []
            stayed.append((d, "it holds " + (", ".join(inside[:5])
                                             + (f" and {len(inside) - 5} more" if len(inside) > 5 else "")
                                             if inside else "something that could not be read" if not WIN else
                                             "nothing: Windows keeps it while a window or a program stands in it")))
    # G3.26, G3.31: the folders setup made, by its own list, deepest first, each only when it is empty
    full = []
    for d in sorted(made or [], key=lambda x: (-x.count(os.sep), x)):
        if d in went or unread_folder(d, "a folder setup made", untold) or path_state(d)[0] != "dir":
            continue
        try:
            os.rmdir(d)
            went.append(d)
        except OSError:
            full.append(d)
    unread_settings = CFG_READ["state"] == "unread"
    if not unread_settings and CFG.get("auto_revive"):
        save_cfg_key("auto_revive", False)
    on, unread = still_on(sid)
    if not (on or unread):
        # setup's own record of the two paths it wrote into the service files (G5.31) goes with those files: a key
        # the tool wrote for itself is not left in the person's settings (G3.31). While a service is still on, or
        # could not be read, the record stays: the read back compares with it
        drop_cfg_keys(("service_python", "service_script", "service_copy_size", "service_copy_sha256"))
    cfgf = os.path.join(CFG_DIR, "config.json")
    if WIN:
        deleted, copy = any(told for _, _, _, told in offs), script in gone
        if not (was_here or gone or went or failed or on or unread or kept or untold or deleted):
            print("Tardigrade is already off this computer: its two scheduled tasks and its installed copy are not here.")
        elif on or unread:
            print("Tardigrade's files are taken away as listed below, but it is not all off yet.")
        else:
            print("Tardigrade's two scheduled tasks are " + ("deleted" if all(told for _, _, _, told in offs) else
                  "gone (one was not there before)" if deleted else "not there, and were not before")
                  + ", and its installed copy " + ("is removed." if copy else "was not here." if not found else
                                                   "was not removed: it is named below."))
        for what, _, why, _ in offs:
            if why:
                print(f"Not Tardigrade's, and not touched: {why}.")
    elif not (was_here or gone or went or failed or on or unread or kept or untold):
        print("Tardigrade is already off this computer: its boot service, its record timer and its installed copy "
              "are not here, and nothing of it runs.")
    elif on or unread:
        print("Tardigrade's units and installed copy are taken away as listed below, but it is not all off yet.")
    elif untold:
        print("Tardigrade's timer and boot service are off. What of its files and folders could not be read is named "
              "below, and is not said to be removed.")
    elif all(p in gone for p in core):
        print("Tardigrade's timer and boot service are off, and its units and installed copy are removed.")
    elif not found:
        print("Tardigrade's boot service, its record timer and its installed copy were not here, so uninstall removed "
              "none of them.")
    else:
        absent = [p for p in core if p not in found]
        print("Tardigrade's timer and boot service are off. "
              + ("Of its units and installed copy, what was removed is listed under Removed"
                 if any(p in gone for p in core) else
                 "None of its units and its installed copy was removed; what is there is named below")
              + ("; these were not here, so they were not removed: " + ", ".join(absent) if absent else "") + ".")
    if gone:
        print("Removed:")
        for x in gone:
            print(f"  {x}")
    if went:
        print("Removed, being empty now, these folders that setup had made:")
        for x in went:
            print(f"  {x}")
    if made is None and was_here:       # G3.40 (T147): which of the two it was
        there = os.path.lexists(made_list())
        print(f"No folder above them was removed: the list of the folders setup made ({made_list()}) "
              + ("is there and could not be read as Tardigrade writes it" if there else "is not there")
              + ", so Tardigrade cannot know which were made for it."
              + ("" if there else " A copy set up by a version before 0.1.11 has no such list."))
    if kept:
        print(f"Kept, because Tardigrade does not know them as its own (each {NOT_OWN_KIND}), and they stay as "
              "they are:")
        for x in kept:
            print(f"  {x}")
    for d, why in stayed:
        print(f"Kept the folder {d}: {why}.")
    if full:
        print("Folders setup had made that stay, because they are not empty: " + ", ".join(full))
    things = kept_lines()
    if things:
        print("Kept, and what a setup after this does with each:")
        for x in things:
            print(x)
    if unread_settings and (was_here or gone):
        print(f"Your settings file {cfgf} could not be read ({CFG_READ['why']}), so uninstall left it as it is, and "
              "automatic revive was not switched off in it.")
    elif os.path.isfile(cfgf) and not CFG.get("auto_revive") and (was_here or gone):
        print(f"Your settings now say that the {'sign-in task' if WIN else 'boot service'} is not installed (auto_revive false in {cfgf}): that "
              "line is setup's own mark, and a setup after this sets it again.")
    print("Running sessions were not touched.")
    if held:
        print(f"{held} of them run{'s' if held == 1 else ''} in a window that Tardigrade opened, which holds a small file in "
              f"{launch_dir()} until it ends. Nothing reads {'that file' if held == 1 else 'those files'} any more: delete "
              "that folder when the sessions have ended, or leave it.")
    for said in dict.fromkeys(why for _, _, why, _ in offs if why in (NO_SCREEN, NO_MANAGER)):
        # G5.27: where nothing could be asked, how "off" is known is said, never passed over
        print(("Not asked of launchd: " if MAC else "Not asked of systemd: ") + said + ".")
    for what, rc, state, why in cleared:
        if state == "gone" and why != "systemd says: failed":
            print(f"systemd listed {what} as failed from before; that entry is cleared now.")
        else:
            print(f"systemd listed {what} as failed from before. Clearing that entry gave exit {rc}, and the read "
                  "after it " + ("says it is still listed as failed" if state == "gone" else f"gave this: {why}")
                  + ". A failed entry starts nothing.")
    if any(why == BOOT_DONE for _, _, why, _ in offs):
        # family rule 8: what stays is named. Seen: with its unit file gone, a stop of this service ends its whole group
        print("systemd still lists the boot service as ended (active, exited), for as long as your account's systemd "
              "runs. It does nothing more. Uninstall did not stop it, and you should not: the tmux server it started "
              "lives in its group, and a `systemctl --user stop` of it can end that server and the sessions in it.")
    # G5.19, family rule 8: the mark on a tmux session the tool made stays (uninstall touches no session), and a
    # later setup reads it. So it is named here: a count, or that it could not be read, never "none" for that.
    marked, mark_unread = (0, []) if WIN else marked_sessions()
    if mark_unread:
        print(f"Whether a running tmux session still carries Tardigrade's mark (the tmux option {OURS_MARK}) could "
              "not be read: " + "; ".join(mark_unread) + ". Uninstall touches no session; a mark ends with its tmux "
              "session.")
    elif marked:
        one = marked == 1
        print(f"{marked} tmux session{'' if one else 's'} that Tardigrade made still carr{'ies' if one else 'y'} its "
              f"mark (the tmux option {OURS_MARK}: the id of the session {'it' if one else 'each'} was made for). "
              "Uninstall touches no session, so the mark is not taken off; it ends with "
              f"{'that' if one else 'each'} tmux session.")
    if failed:
        print("These are Tardigrade's, but they could not be removed:")
        for x in failed:
            print(f"  {x}")
        # T59: the step is one that works. The copy that runs this may have gone with the rest: its line runs no more
        print("Next step: cure what is said beside each, then " + (
              f"run uninstall again: {own_line('uninstall')}" if os.path.isfile(os.path.abspath(__file__)) else
              "delete each of them yourself. The installed copy that ran this is gone with the rest, so the same line "
              "cannot run again."))
    if untold:      # G5.79 (T281): neither removed nor kept: not read
        print("Could not be read, so uninstall does not say these are removed:")
        for x in untold:
            print(f"  {x}")
    for x in on:
        print("Still on: " + x)
    if unread:
        step = ("look in Task Scheduler for " + " and ".join(f'"{task_name(k, sid)}"' for k, _ in WIN_TASKS)
                + ", and delete each that is there" if WIN else
                f"log in at this Mac's screen as this user and run: launchctl print gui/{os.getuid()}/{BOOT_JOBS[0]}" if MAC else
                f"in a login where `systemctl --user` answers, run: systemctl --user stop {BOOT_UNITS[1]}")
        print("Could not be read, so it is not said to be off: " + "; ".join(unread) + (". Next: " + step + "." if WIN else
              ". The unit files are gone, so "
              "nothing of Tardigrade starts at the next boot or login; what may still run until then is the record "
              "timer. Next: " + step + "."))
    if failed or on:
        print("Tardigrade is not all off this computer yet: what is left is named above.")
        return 1
    if untold:
        print("Uninstall does not say Tardigrade is off this computer while what is named above cannot be read. Once "
              "it can be read, run uninstall again: it removes what is still there.")
    if unread or untold:
        return 3
    print("Tardigrade is off this computer: nothing comes back by itself any more. What stayed is named above.")
    if os.path.abspath(__file__) == script:
        # family rule 7: what the person must hear is a numbered line, the last thing before the stop. The line that
        # ran this cannot answer a second time: the copy it names went with the rest (leaving a stub would break G3.31)
        print("1. The line that ran this named the installed copy, and that copy is gone with the rest. If the same "
              "line is run again, Python answers that it cannot open the file: that answer means Tardigrade is off.")
    return 0


def settings_stop(did, until=""):
    """the words where a command writes nothing because the settings file could not be read: one numbered line"""
    at = CFG_READ["why"]
    return (f"{did} Your settings file could not be read ({at}), and Tardigrade does not write over it. The file is "
            f"as you left it.{until}\n1. Mend {CFG_FILE}, "
            + ("so that it reads as JSON" if not CFG_READ["held"] else
               " and ".join(f"so that {k} holds {kind_said(k)}" for k in CFG_READ["held"])) + ", then run this again.")


# ---------- adopt (G3.57, T233) ----------
def adopt_word(r, mine):
    """the word that names this running session to adopt: its name where no other running session has it, else its id"""
    n = r.get("name") or ""
    return n if n and sum(1 for x in mine if x.get("name") == n) == 1 else r["session_id"]


def top_spans(text):
    """the keys of a JSON object's text, in order, each with where its key starts and where its value starts and ends.
    Raises ValueError (or IndexError) where the text is not one object."""
    dec, ws = json.JSONDecoder(), re.compile(r"[ \t\n\r]*")
    i = ws.match(text).end()
    if text[i] != "{":
        raise ValueError("not an object")
    i = ws.match(text, i + 1).end()
    spans = []
    if text[i] == "}":
        return spans
    while True:
        k = i
        key, i = dec.raw_decode(text, i)
        if not isinstance(key, str):
            raise ValueError("a key that is not a text")
        i = ws.match(text, i).end()
        if text[i] != ":":
            raise ValueError("no colon after a key")
        a = ws.match(text, i + 1).end()
        b = dec.raw_decode(text, a)[1]
        spans.append((key, k, a, b))
        i = ws.match(text, b).end()
        if text[i] == ",":
            i = ws.match(text, i + 1).end()
        elif text[i] == "}":
            return spans
        else:
            raise ValueError("no comma or end after a value")


def set_list_key(key, value):
    """write one key into the settings file as text: every other byte of the file stays as it was (its other keys and
    its layout), the write is whole or not at all, and the file keeps its mode. "" where it was written; else why not,
    and nothing was written."""
    try:
        with open(CFG_FILE, encoding="utf-8") as f:
            text = f.read()
        mode = os.stat(CFG_FILE).st_mode & 0o7777
    except (OSError, UnicodeDecodeError) as e:
        return f"it could not be read again ({getattr(e, 'strerror', None) or type(e).__name__})"
    # G5.77 (T276), ruled 2026-12-17 (a): the file is the person's, so a byte-order mark at its head stays there
    mark = "\ufeff" if text.startswith("\ufeff") else ""
    text = text[len(mark):]
    try:
        spans, d = top_spans(text), json.loads(text)
    except (ValueError, IndexError, RecursionError):
        return "it is not a table of keys in JSON"
    new = json.dumps(value)
    at = [x for x in spans if x[0] == key]
    if at:                      # the last of a key given twice is the one JSON reads
        out = text[:at[-1][2]] + new + text[at[-1][3]:]
    elif spans:                 # after the last value, laid out as the file lays out its first key
        lay = text[text.index("{") + 1:spans[0][1]]
        end = spans[-1][3]
        out = text[:end] + "," + (lay or " ") + json.dumps(key) + ": " + new + text[end:]
    else:
        i = text.index("{") + 1
        out = text[:i] + json.dumps(key) + ": " + new + text[i:]
    try:
        same = json.loads(out) == dict(d, **{key: value})
    except ValueError:
        same = False
    if not same:
        return "the change could not be made in its text alone"
    try:
        write_whole(CFG_FILE, mark + out, mode)
    except OSError as e:
        return f"it could not be written ({e.strerror or e})"
    CFG[key] = value
    CFG_READ["raw"] = dict(d, **{key: value})
    keep_settings(CFG_READ["raw"])
    return ""


def loose_keep_now():
    """the list in the settings file, with three answers: (list, "") read, ([], "") not set, (None, the words) where
    it holds something other than a list of texts"""
    d = CFG_READ["raw"] if CFG_READ["state"] == "read" and isinstance(CFG_READ["raw"], dict) else {}
    cur = d.get("loose_keep")
    if cur is None:
        return [], ""
    if isinstance(cur, list) and all(isinstance(x, str) for x in cur):
        return list(cur), ""
    return None, (f"the setting loose_keep in {CFG_FILE} does not hold a list of texts, so nothing was written. "
                  "Mend it so that loose_keep holds a list of session ids, then run this again.")


def adopt_cmd():
    """G3.57 (T233): `adopt NAME` (or the session id) keeps one running session on the record although a loose_skip
    pattern matches it: its id goes into loose_keep, which the record reads before loose_skip, and a record pass writes
    its row at once, under the record's lock, so that `revive --only` finds it before the timer's next pass. It reads
    until it writes (G3.30): where it writes nothing it makes no folder and no file."""
    undo = "--undo" in ARGS
    want = next((w for w in ARGS if w != "--undo"), "")
    if not want:
        print("adopt: give the name or the session id of one running session, so nothing was done. adopt reads: "
              f"{WORDS['adopt'][0]}.")
        return 2
    if CFG_READ["state"] == "unread" or CFG_READ["held"]:
        print(settings_stop("Nothing was written."))
        return 4
    if undo:
        return adopt_undo(want)
    mine, _, _ = live(with_launch=False)
    bad = [x.why for x in PROCS_NOW + PANES_NOW if not x.ok]
    if bad:
        print(f"adopt: nothing was written: the running sessions could not be read ({'; '.join(bad)}), so which one "
              f"is {want!r} cannot be told. Run the census again in a minute:")
        print(own_line("census"))
        return 3
    hit = [r for r in mine if not r.get("unread") and want in (r.get("name"), r["session_id"])]
    if not hit:
        print(f"adopt: no running session of yours is named {want!r} (as a name or a session id), so nothing was "
              "written. The census lists each running session that will not come back, with its own step:")
        print(own_line("census"))
        return 1
    if len(hit) > 1:
        print(f"adopt: {len(hit)} running sessions are named {want!r}, so nothing was written. Run the line for the "
              "one you mean:")
        for r in hit:
            print(own_line(f"adopt {r['session_id']}"))
        return 1
    r = hit[0]
    why = left_out_why(r)
    if not why:
        how = ("it runs inside tmux" if r["host"] == "tmux" else
               "it is in loose_keep" if r["session_id"] in kept_loose() else "no loose_skip pattern matches it")
        print(f"adopt: {display(r)}: nothing leaves it out; it already comes back ({how}). Nothing was written.")
        return 0
    if not why.startswith(LOOSE_SKIPPED):
        print(f"adopt: {display(r)} is left out for another reason ({why}); adopt keeps only a session a loose_skip "
              "pattern leaves out, so nothing was written.")
        return 1
    cur, wrong = loose_keep_now()
    if cur is None:
        print("adopt: " + wrong)
        return 4
    READS[0] = False        # from here it writes: its own two folders first, closed to others (G3.30)
    private_dirs()
    no = set_list_key("loose_keep", cur + [r["session_id"]])
    if no:
        log(f"adopt: nothing was written: {CFG_FILE} {no}. The file is as you left it. Run this again once it can be "
            "written.")
        return 3
    log(f"adopt: {display(r)} ({r['session_id']}) is kept: its id is now in loose_keep in {CFG_FILE}, which the "
        "record reads before loose_skip. Writing its row now:")
    record()
    row = next((x for x in read_table()["lanes"] if x["session_id"] == r["session_id"]), None)
    if not row:
        log("adopt: its row is not on the record yet: the record pass was skipped (the line above says why). The "
            "timer's next record pass writes it; to write it yourself once that has passed:")
        log(own_line("record"), bare=True)
        return 1
    log(f"adopt: its row is on the record. After a reboot, or with revive --only, it comes back with this start line:")
    log(f"      tmux {os.path.basename(row['tmux_socket'])}:{row['tmux_session']}   {shown_line(row)[0]}")
    return 0


def adopt_undo(want):
    """`adopt --undo NAME` (or the session id): takes that id back out of loose_keep; an id not in it is said so, and
    nothing is written"""
    cur, wrong = loose_keep_now()
    if cur is None:
        print("adopt --undo: " + wrong)
        return 4
    hits = [want] if want in cur else []
    if not hits:
        named = {x["session_id"] for x in read_table()["lanes"] if x.get("name") == want}
        named |= {x["session_id"] for x in live(with_launch=False)[0] if x.get("name") == want}
        hits = [x for x in cur if x in named]
    if len(hits) != 1:
        print(f"adopt --undo: {want!r} is " + ("not in loose_keep (as a session id, or as the name of a session whose "
              "id is in it)" if not hits else f"the name of {len(hits)} sessions in loose_keep ({', '.join(hits)}): "
              "give the session id of the one you mean") + ", so nothing was written. loose_keep holds: "
              + (", ".join(cur) if cur else "nothing") + ".")
        return 1
    READS[0] = False
    private_dirs()
    no = set_list_key("loose_keep", [x for x in cur if x != hits[0]])
    if no:
        log(f"adopt --undo: nothing was written: {CFG_FILE} {no}. The file is as you left it. Run this again once it "
            "can be written.")
        return 3
    log(f"adopt --undo: {hits[0]} is out of loose_keep. While a loose_skip pattern matches that session, the next record "
        "pass leaves it out again, and it does not come back after a reboot.")
    return 0


def trust_cmd():
    arg = (ARGS or [""])[0]
    if arg in ("on", "off") and CFG_READ["state"] == "unread":
        print(settings_stop("Nothing was changed."))
        return 4
    if arg == "on":
        save_cfg_key("answer_trust", True)
    elif arg == "off":
        save_cfg_key("answer_trust", False)
    elif arg:
        print("say: trust on, or trust off")
        return 2
    if CFG["answer_trust"]:
        print("Trust answering is ON. When Tardigrade brings a session back and Claude Code asks \"do you trust this "
              "folder?\" for the folder that session was already running in, Tardigrade answers Yes for you. It answers "
              "no other question. Switch it off with: trust off")
    else:
        print("Trust answering is OFF. Tardigrade answers no question. A session that is asked \"do you trust this "
              "folder?\" waits there until you answer; the census marks it trust?. Switch it on with: trust on")
    return 0


def sessions_running(mine):
    """G1.21 (T112): of the running sessions, the ones a record writes down (one whose session file could not be read
    counts: it runs). While one runs, record --force lets go every session that is not running; where none runs,
    let-go lets every recorded session go."""
    return [r for r in mine if r.get("unread") or not left_out_why(r)]


def boot_run_to_come():
    """this boot's revive can still come: a boot run is installed (G3.56, T232: boot_run_installed()), no marker yet,
    and (G1.26, T152) this life's boot run can still come (inside the boot window where that was not read). None
    where whether a boot run is installed could not be read: neither that it comes nor that it does not. G2.89 (T234):
    not where a marker of this boot is there and it cannot be told whose (marker_read())."""
    if marker_read():
        return False
    inst = boot_run_installed()
    return None if inst is None else bool(inst) and boot_run_can_come()


def let_go():
    """G1.21 (T112): LETTING EVERY RECORDED SESSION GO WHILE NONE RUNS IS A WORD OF ITS OWN, never a flag of record, so
    that an agent which adds or forgets an argument can never empty the record. Nothing of the tool's own calls it. It
    takes the revive's lock (held by a live revive: 1; not taken for any other reason: 3), then the record lock
    (G1.27), and reads whether a session runs: could not be read, nothing let go, 3; one runs, nothing let go and the
    force word named, 1; none runs, every recorded session moved to the down list and named, 0. A dry run moves nothing,
    takes no lock that is not there, and ends with the code the run would end with."""
    if CFG_READ["held"]:
        log("let-go: nothing was let go, because what the settings file wants left alone could not be read.")
        return 1
    if CFG_READ["state"] == "unread" and CFG_READ["copy"] != "read":
        log("let-go: nothing was let go, because the settings file could not be read and no settings from before are "
            "kept.")
        return 1
    stop = start_stop(who="let-go") or record_unread_stop(who="let-go", done="nothing was let go and nothing was written")
    if stop:
        return stop
    lock = os.path.join(STATE, "lock")
    owner = os.path.join(lock, "owner")
    took = False
    if DRY:
        theirs = lock_not_ours(lock) if path_state(lock)[0] != "none" else ""     # G5.78 (T280): by lstat
        if theirs in LOCK_UNTOLD:
            log(lock_untold(lock, theirs, who="let-go"))
            return 3
        if theirs:
            log(f"let-go: the revive's lock {lock} is there and holds what {NOT_OWN} ({theirs}): "
                f"{NOT_OWN_KIND}, so it is not taken or removed, and nothing was let go. Move it out of this folder, "
                "then run let-go again.")
            return 3
        going = run_going()
        if isinstance(going, str):
            log(f"let-go: whether a revive is starting sessions could not be told (the revive's lock: {going}), so "
                "nothing was let go. If no revive is running (the census names one that is), move "
                f"{lock} out of {STATE}, then run let-go again.")
            return 3
        if going:
            log("let-go: a revive is starting sessions, so nothing was let go; run let-go again when it has ended "
                "(the census says when).")
            return 1
    else:
        try:
            took = take_lock(lock, owner, who="let-go")
        except OSError as e:
            if os.path.isdir(lock) and not lock_not_ours(lock):
                free_lock(lock)
            log(f"let-go: could not make the revive's lock in {STATE} ({e.strerror or e}), so nothing was let go. "
                "Run let-go again once that folder can be written.")
            return 3
        if took is not True:
            return took
    try:
        return _let_go()
    finally:
        if took is True:
            free_lock(lock)


def _let_go():
    fd, why = (None, "") if DRY else record_lock()
    if why == "held":
        log(f"let-go: another write of the record held its lock for {RECORD_LOCK_WAIT_S} s, so nothing was let go. "
            "Run let-go again.")
        return 1
    if why:
        log(f"let-go: {why}, so nothing was let go.")
        return 3
    try:
        mine, _, _ = live()
        bad = [x.why for x in PROCS_NOW + PANES_NOW if not x.ok]
        if bad:
            log(f"let-go: nothing was let go: {'; '.join(bad)}. Whether a session runs is not known; run let-go again "
                "once tardigrade census can read them.")
            return 3
        n = len(sessions_running(mine)) + len([u for u in UNREAD_NOW if u["row"] is None])
        if n:
            log(f"let-go: {n} session{' runs' if n == 1 else 's run'} now, so nothing was let go. While a session runs, "
                "the record command's force word lets go every session that is not running (the command is on the "
                "next line).")
            log(own_line("record --force"), bare=True)
            return 1
        t = read_table()
        planted_pause("letgo_read")
        lanes = t["lanes"]
        if not lanes:
            log("let-go: no session is on the list a revive reads, so there is nothing to let go.")
            return 0
        now = int(time.time())
        ids = {r["session_id"] for r in lanes}
        for r in lanes:
            log(f"let-go: {display(r)}: " + ("would be moved" if DRY else "moved") + " to the down list")
        if not DRY:
            gone = [dict({k: v for k, v in r.items() if k not in ("lost_since", "not_started_since", "not_started_why",
                                                                  "unread_at", "untold_since")},
                         down_since=now, ended="let-go")
                    for r in lanes]
            write_table(dict(t, lanes=[], down=[d for d in t["down"] if d["session_id"] not in ids] + gone))
        n = len(lanes)
        comes = boot_run_to_come()
        log(f"let-go: {n} session{'' if n == 1 else 's'} "
            + ("would be let go; a dry run moves nothing" if DRY else "let go")
            + f". Each comes back by its name with revive --only and the name, for {CFG['down_keep_days']} days."
            + ((" This boot's revive has not run yet, and the boot run " + ("would then start" if DRY else "will now start")
                + " none of them.") if comes else
               (" Whether a boot run is still to come cannot be told (whether the boot run is installed could not be "
                "read); if one comes, it " + ("would start" if DRY else "will start") + " none of them.")
               if comes is None else ""))
        return 0
    finally:
        record_unlock(fd)


# G2.72 (T156): THE WORDS EACH COMMAND READS, and nothing else. A word a command does not read (a mistyped
# `--dry-run`, `--only=NAME`, `--help` after a command) or an option whose value is missing stops the command
# before its first act: no folder, no log line, no start, exit 2, as an unknown command. Every word a released
# version's own service files and start lines type is here (`revive --boot`, `record`, `wait SESSION`), and so is
# every form the README, the skill and the tool's own steps name.
#   command: (the form as printed, words that stand alone, options followed by a value, plain words it takes)
WORDS = {
    "census": ("census [--json] [--save]", {"--json", "--save"}, (), ()),
    "status": ("status [--json] [--save]", {"--json", "--save"}, (), ()),
    "report": ("report", set(), (), ()),
    "record": ("record [--dry-run] [--force] [--accept NAME] [--no-herdr]",
               {"--dry-run", "--force", "--no-herdr"}, ("--accept",), ()),
    "revive": ("revive [--boot] [--only NAME] [--dry-run [--all] [--start-file]]",
               {"--boot", "--dry-run", "--all", "--start-file"}, ("--only",), ()),
    "open": ("open [--dry-run]", {"--dry-run"}, (), ()),
    "setup": ("setup [--dry-run] [--print-units] [--downgrade]", {"--dry-run", "--print-units", "--downgrade"}, (), ()),
    "uninstall": ("uninstall [--dry-run]", {"--dry-run"}, (), ()),
    "let-go": ("let-go [--dry-run]", {"--dry-run"}, (), ()),       # G1.21 (T112): no name, no other word
    "trust": ("trust, trust on, or trust off", set(), (), ("on", "off")),
    "wait": ("wait SESSION", set(), (), None),        # None: one word of any kind (the session's id)
    "launch": ("launch SESSION", set(), (), None),      # G2.90 (T238): the step revive runs in each tab on Windows
    "adopt": ("adopt NAME, or adopt --undo NAME", {"--undo"}, (), None),     # G3.57 (T233): NAME, or the session id
    "held": ("held SESSION [--since TIME]", set(), ("--since",), None),   # T261: the start file's look
}


def word_shown(w):
    return f"'{w}'" if w.isprintable() else ascii(w)


def words_refused(cmd, args):
    """G2.72: None where every word is one this command reads; else the one line that says what was not read, what
    the command reads, and that nothing was done. Asked before the command's first act."""
    form, alone, valued, plain = WORDS[cmd]
    why, i, seen = None, 0, set()
    while i < len(args) and why is None:
        w = args[i]
        if w in valued:
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                why = f"{w} needs its value as the next word"
            elif w in seen:
                why = f"{w} is given twice"
            seen.add(w)
            i += 2
            continue
        if w in alone:
            seen.add(w)
        elif plain is None and not w.startswith("-") and "plain" not in seen:
            seen.add("plain")
        elif plain and w in plain and "plain" not in seen:
            seen.add("plain")
        else:
            why = f"{word_shown(w)} is not a word {cmd} reads"
        i += 1
    if why is None and cmd == "revive" and "--dry-run" not in seen:
        lone = [w for w in ("--all", "--start-file") if w in seen]
        if lone:
            why = f"{lone[0]} is read only with --dry-run"
    if why is None:
        return None
    if cmd == "revive" and why.startswith("--all "):
        # a lone --all: the two ways, in plain words, in place of the form
        return (f"revive: {why}, so nothing was done. revive alone brings back every session that is down; "
                "revive --dry-run --all lists every start line and starts nothing.")
    if cmd == "let-go":     # G1.21: a name typed after it is not a way to let one session go
        return (f"let-go: {why}, so nothing was done. let-go takes no name: it lets every recorded session go, and only "
                f"where no session runs. let-go reads: {form}.")
    how = (" Type each option as a word of its own, exactly as written, with its value as the next word." if valued else
           " Type each option as a word of its own, exactly as written." if alone else "")
    return f"{cmd}: {why}, so nothing was done. {cmd} reads: {form}.{how}"


COMMANDS = {"wait": wait_screen, "held": held_cmd, "report": report_cmd, "trust": trust_cmd, "record": record, "revive": revive, "launch": launch_tab, "census": census, "status": census, "open": open_windows,
            "setup": setup, "uninstall": uninstall, "let-go": let_go, "adopt": adopt_cmd}

if __name__ == "__main__":
    # G2.57 (T114): THE TOOL NEVER ENDS ON A CHARACTER. A value it did not write (a folder's name, a session's name,
    # another program's words) may hold what the screen's encoding cannot say; such a character is written out as
    # a backslash form instead of raising in the middle of a run.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            pass
    # G2.83 (T208, family rule 55 (g)): a stream closed before the run (None; the loop above passes it by) is a
    # reader already gone; nothing has printed or opened a file before this line
    sys.stdout, sys.stderr = closed_before(sys.stdout), closed_before(sys.stderr)
    # G2.83 (T208, family rule 55): a line into a reader that has stopped ends with its own code, and the run goes on
    sys.stdout, sys.stderr = ReaderGuard(sys.stdout), ReaderGuard(sys.stderr)
    cmd = (sys.argv[1:] or ["census"])[0]
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        sys.exit(0)
    if cmd == "--version":
        print(VERSION)
        sys.exit(0)
    if cmd not in COMMANDS:
        print(f"unknown command: {cmd}\n{__doc__}")
        sys.exit(2)
    if words_refused(cmd, ARGS):        # G2.72 (T156): before the first act, as an unknown command
        print(words_refused(cmd, ARGS))
        sys.exit(2)
    # G5.46 (T170): a copy older than the record's newest writer says so first, and goes on: a restart, the record job
    # and a typed revive are never stopped by it. trust on/off and let-go change nothing from such a copy
    _newer = newer_writer() if cmd in OLDER_COPY else ""
    if _newer and (cmd != "trust" or ARGS):
        _stops = OLDER_COPY[cmd] and not DRY
        _said = older_copy_line(_newer)
        print(_said.replace("It goes on, and keeps what the newer one wrote.", "Nothing was changed.") if _stops else _said,
              file=sys.stderr if "--json" in ARGS else sys.stdout, flush=True)
        if _stops:
            sys.exit(1)
    # G3.29 (T80), family rule 28: nothing we make has a group or other write bit, whatever umask we were started
    # with (a job runner on a shared machine was seen starting every job with umask 000)
    os.umask(os.umask(0o022) | 0o022)
    # G3.30 (T81): a census, a report, a dry run and a bare `trust` only read; setup reads until its first write;
    # uninstall takes away and makes no folder
    READS[0] = DRY or cmd in ("census", "status", "report", "setup", "uninstall", "adopt", "launch", "held") or (cmd == "trust" and not ARGS)
    if cmd == "open" and not os.path.lexists(STATE) and not os.path.lexists(CFG_DIR):
        READS[0] = True     # G5.29 (T125): open is not a read, but where nothing is set up it makes nothing
        print("Nothing of Tardigrade's is set up in this home, so open makes no folder or file of its own.")
    private_dirs()
    if TESTING_IGNORED:     # G5.15: the first line of the run, on the screen (stderr, so --json stays whole) and in the log
        said = ("found TARDIGRADE_TESTING and ignored it: there is no test marker in this home, so this run behaves "
                "exactly as it does for a person (no shorter waits, no stand-in facts, nothing handed on)")
        print(said, file=sys.stderr, flush=True)
        try:        # a run that only reads adds this line to a log that is there, and makes none (G3.30)
            fd = os.open(LOG, os.O_WRONLY | os.O_APPEND | (0 if READS[0] else os.O_CREAT), 0o600)
            with os.fdopen(fd, "a", encoding="utf-8", errors="backslashreplace") as f:
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} {said}\n")
        except OSError:
            pass
    load_cfg()
    settings_first(cmd)
    keep_settings()
    sys.exit(COMMANDS[cmd]() or 0)
