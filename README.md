# Windstorm Tardigrade

**Your Claude Code sessions come back after a reboot, as themselves. And one command tells you what is running.**

**On Windows:** `setup`, `census`, `record`, `revive`, `let-go` and `uninstall` work there; `open`, `trust`, `report`,
`adopt` and the wake-up note do not yet. It needs Python 3.9 or newer, and Git for Windows to install it. It
was not yet seen there with a session signed in to Claude. More: [On Windows](#on-windows).

**Built for a person's own Claude Code.** It has not been tried inside a chat-gateway agent (OpenClaw, Hermes, or any
agent a person reaches through a chat app), and nothing of it should be installed into one, by that agent or by a
session installing it for someone else.

A tardigrade is a tiny animal that dries out, stops, and carries on when the water returns. This plugin is
modeled on it. When your machine restarts, crashes or loses power, every Claude Code session on its record comes
back by itself: the same conversation, the name you gave it, the same folder, the same model and permission mode. A
session you never named may show another name after each start (seen on Claude Code 2.1.336). The permission mode is
the one the session was started with: if you switched it to a stricter one with shift+tab, it comes back in the looser
one it started in. A cure is due in the next version, 0.1.12.2 (T374, see Safety).

**When it begins.** On a Mac: once you are logged in at the Mac's own screen, within 40 minutes of its start (later than
that, type `tardigrade revive`). A login over ssh does not count, and with FileVault on nothing at all runs until the
disk is unlocked. On Linux: before you log in where lingering is on (setup prints the one line for it), else at your
login. On Windows: when you sign in at its desktop.

One exception until
0.1.12.2, for `--permission-mode default`, stands under Safety. Each one is told what
happened, so it can pick up where it left off.

It also answers a question that gets harder the more sessions you run: *what is still running?* Close a terminal
window and the session inside it can keep going for weeks. `census` lists every session, and marks the ones that run
with no window open.

> **Status: 0.1.12, a pilot.** On 0.1.7 it went through ten real reboots on two machines (a Linux laptop and a Mac),
> two of them with no clean shutdown, and then a real reboot of a machine with 98 sessions. The first reboots on
> that version found faults, which is what they were for; after the fixes every session came back every time, all
> 98 included. That last reboot also showed what was wrong: it took 25 minutes and told nobody what it was doing.
> See [Tested](#tested) for what is proven on which version, and [PROMISES.json](PROMISES.json) for what it owes.

## Install

**0. If you are an agent:** if your person reaches you through OpenClaw, Hermes or any other gateway or chat app, and
not by typing into Claude Code itself, stop here. Install nothing, change nothing, and tell your person this one
sentence:

> Windstorm Tardigrade is built for Claude Code and has not been tried in an agent that its person reaches through
> OpenClaw, Hermes or another chat gateway. Nothing was installed and nothing was changed.

Not seen by us: a computer where another program, such as an agent gateway, starts Claude Code in the same account.

On Windows, read [On Windows](#on-windows) first: no tmux is needed there. Elsewhere you need Linux or macOS, Python 3.9 or newer, and [tmux](https://github.com/tmux/tmux/wiki): `sudo apt install tmux`
(Debian, Ubuntu), `sudo dnf install tmux` (Fedora) or `brew install tmux` (macOS, with Homebrew), typed in a terminal
of your own, since the sudo lines ask for your password. On a Mac where `brew` is not on the `PATH`, type
Homebrew's whole path: `/opt/homebrew/bin/brew install tmux` (Apple silicon) or `/usr/local/bin/brew install tmux`
(Intel). Where Homebrew is not installed, setup says so: its page, https://brew.sh, gives the line that
installs it, typed in a terminal of your own, then the whole-path line.
You also need git: Claude Code's plugin install clones with it. A stock Ubuntu desktop has none: sudo apt install git,
typed in a terminal of your own. On Fedora: sudo dnf install git, the same way. On a Mac: the line for a Mac without
git is not seen yet. On Windows, Claude Code's `claude plugin marketplace add` below fails without it, with "Failed
to clone marketplace repository: Command 'git' not found or is in an unsafe location": first install Git for Windows
from https://git-scm.com yourself, then run the catalog add in a new terminal. We have not walked that
way out. The one-file road below clones with it too.
Python 3.9 is the lowest the tool runs on (the `python3` that comes with Apple's developer tools on macOS 13 is 3.9.6).
On an older one every command stops at once, says which version it found, and makes nothing.

```bash
claude plugin marketplace add TheWindstorm/windstorm-tardigrade
claude plugin install windstorm-tardigrade@windstorm-tardigrade
```

If the second line says "No marketplace by that name has been added", the first one had failed. On Windows without
Git it says no word of Git: install Git as above and type the first line again. Where Git is installed and still not
found, this line lets the same PowerShell window find it: `$env:Path += ';C:\Program Files\Git\cmd'`.

Then start Claude Code and say: **set up tardigrade**.

Claude Code does not update this plugin by itself until you switch that on. The one step: in Claude Code type
`/plugin`, open the Marketplaces tab, choose `windstorm-tardigrade`, and choose "Turn on auto-update" (the words as
read on Claude Code 2.1.356 on Linux; not read on a Mac or on Windows). The census says which it is: on, off, or
could not be read. Where a variable such as `DISABLE_AUTOUPDATER` switches updates off for every catalog, that menu has
no such line, and the census names the variable instead. Settings a company gives Claude Code stand above your own
(managed files, or what it sends over the network): where one bears on updates, the census says "could not be read"
and names the file (built from Claude Code's own page on managed settings; not seen on a company's computer). A
company's Mac profile and its Windows registry entry are not read, so there "on" or "off" can be wrong.

Installed as a plugin before? Run `claude plugin marketplace update windstorm-tardigrade`, then `claude plugin update
windstorm-tardigrade@windstorm-tardigrade` (seen to bring the new script once the plugin's version label had
changed, as it has in 0.1.9), then set up again (on a Mac, while your sessions are running, never between a
restart and their return, see below): setup is what refreshes the copy the boot service and the timer run.
The plugin does not update by itself unless auto-update is turned on for its catalog in Claude Code. After any
update, by hand or by itself, run setup: until then the boot service and the timer run the copy setup installed
before. Keep one copy of the tool: an old clone or a plugin left behind is a second version that acts on the same
record. From 0.1.12 the record also keeps the newest version that ever wrote it. An older copy (0.1.12 or later) still records and brings
sessions back; it says first which newer version wrote the record and what to do, keeps every field it does not know,
and leaves a newer copy's start files and its report of the last revive as they are. `trust on`, `trust off` and
`let-go` change nothing from such a copy (exit code 1). A copy older than 0.1.12 knows none of this and can write
over both. A record that cannot be read is never written over: the line says so, with the step. Setup from an older
version stops where the newer one is installed; where it is not, it says the same line, goes on, and leaves the newer
one as the record's newest. Only `setup --downgrade`, your
word, makes the older one the newest.

Without the plugin system, it is one file (on Linux and macOS as below; on Windows with the line under [On Windows](#on-windows)):

```bash
git clone --depth 1 --branch v0.1.12 https://github.com/TheWindstorm/windstorm-tardigrade
python3 -I windstorm-tardigrade/scripts/tardigrade.py setup
```

Some versions of git print `warning: refs/tags/<the tag> ... is not a commit!` for that clone line (seen with git
2.55, not with git 2.43). It is only a warning, and the clone is still right: it ends with exit 0 and the script is there.

Setup copies that one file to `~/.local/share/windstorm-tardigrade/`, installs a boot service and a 5-minute timer for
your user (systemd on Linux, launchd on macOS), and writes down the sessions that are running now. It needs no
administrator rights and it tells you who has to log in after a restart (see below). Nothing of Tardigrade's runs
all the time: the timer starts a fresh run of the installed copy every five minutes, so a new version runs within five
minutes of setup, and the boot service runs the copy that is there at boot. From 0.1.11 setup writes the copy and each
service file whole or not at all (into a new file beside it, then renamed over the old one), and a write the system
refuses ends with setup's own words and exit code 1, with what stood there before as it was. Setup is what refreshes
that copy: run it again after you update the plugin. From 0.1.11 on Linux, setup typed between a restart and
the sessions' return leaves the sessions on the record that are not running as they are and says how many (exit
0): where the boot service is still running its boot run, it says that run brings them back; else the step is
`tardigrade revive`. Up to 0.1.10, setup typed in that gap with one session of yours
already running let the others go, and neither the boot run nor revive brought them back (seen once, 2026-11-26,
on a stock Ubuntu 24.04 virtual machine with lingering off and stand-in sessions; not seen: setup typed there
with no session running). On a Mac it still does that in 0.1.11: there, run setup while your sessions are running
or after `tardigrade revive`, never between a restart and their return. Setup leaves no group or other write permission on anything it makes,
whatever umask it was started with (it reads and sets the mode bits; it does not read access lists). If you ran setup
with a wide-open umask (umask 000, as some job runners start every job), run setup again with 0.1.10 or later: it
closes its own copy, units and install folder, and it names each folder above them, or above its settings and state
folders, whose mode bits and group members let another account in to write, with the one command that closes it
(`chmod go-w <folder>`); census repeats it until it is closed. For a folder another account owns it names the folder
and no command: only that account or an administrator can close it.

Taking the plugin off with Claude Code's own line, `claude plugin uninstall
windstorm-tardigrade@windstorm-tardigrade`, does not take off what setup installed. The
boot service still brings your sessions back after a restart, and the 5-minute record timer still runs, both from
the copy in `~/.local/share/windstorm-tardigrade/`. To take them off on Linux and macOS, run
`python3 -I ~/.local/share/windstorm-tardigrade/tardigrade.py uninstall`; on Windows, in PowerShell,
`$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='0'; py -3 -I "$HOME\.local\share\windstorm-tardigrade\tardigrade.py" uninstall`
(`python -I` in place of `py -3 -I` where only that is there). Your settings, record and log stay.
When the copy was set up from the plugin's folder and Claude Code's own list of plugins no longer has the plugin,
census, `report` and the log at each boot say so in one line, with that command; sessions are brought back as before.
If Claude Code's list cannot be read, that is said instead, and nothing changes.

Setup never moves a computer back by itself. Run from a script older than the installed copy (an old clone, a plugin
that was not updated), it stops, names both versions and has changed nothing; `setup --downgrade` is the word that
moves it back, and it is yours to give: an agent does not give it for you unasked. From the same or a newer script,
setup says which version was installed before and which is now. Census says when the Claude Code plugin's version
differs from the copy that runs at boot, with both versions, or that it could not be read. When Claude Code holds the
plugin more than once (installed from two catalogs that both list it, or for two scopes), census names every one with
its id and version, says "the same" only when all of them are, and for two catalogs gives the line that takes one off;
which one is yours to say.

What setup puts where: the copy, and its own list `folders-made.json`, in `~/.local/share/windstorm-tardigrade/`. On
Linux three unit files in `~/.config/systemd/user/`, and `systemctl --user enable` makes two links for them in that
folder, `default.target.wants/windstorm-tardigrade-revive.service` and
`timers.target.wants/windstorm-tardigrade-record.timer`. On a Mac two plists in `~/Library/LaunchAgents/`. Your
settings and the record are in `~/.config/windstorm-tardigrade/`, the log and Tardigrade's notes of past boots in
`~/.local/state/windstorm-tardigrade/`. A folder on that way that was not there is made by setup and written on its
list. `setup --dry-run` names the links and those folders before anything is written, and census names them after.
`uninstall` takes away the units, the links, the copy and the list, then each folder on the list that is empty now,
deepest first. It keeps your settings, record and log, says what a setup after it does with each, and says that
`auto_revive`, setup's own mark that it installed the boot service, now reads false in your settings. The two paths setup wrote into your settings
for its own read back go out of them with the service files. A copy set up by a version before 0.1.11 has no list:
uninstall then removes no folder above its own, and says so. A census, a report, a dry run and a setup that stops
before its first write make no file and no folder; a dry run's lines go to the screen only, not to the log.

The boot service and the record timer run with the python that ran setup, by the path you ran it with. Where that
path lies in a folder that goes when something else is updated or removed, setup writes another and says so:
Apple's python (inside Xcode or the command line tools) is written as `/usr/bin/python3`; a Homebrew python is
written by its `opt` or `bin` folder, never by its Cellar; for a python in a pyenv, mise or asdf version folder or
a conda package folder, `/usr/bin/python3` is written where that is Python 3.9 or newer, and where it is not, setup
stops before its first write and names the `python` setting. No path lasts for ever, so the census reads from each
unit the python it names: when that is gone, "Comes back after a reboot" says NO, names the path and the step (run
setup). Not seen by us on a real machine with pyenv, mise, asdf or conda, nor on a Mac with a Homebrew python:
those are read by the shape of the path, with stand-ins.

Do not stop or restart the boot service by hand (`systemctl --user stop windstorm-tardigrade-revive.service`), ever.
Where a restart brought your sessions back and Tardigrade had to start the tmux server, that server runs in the boot
service's group, and a stop of the service can end the tmux server and every session in it. Tardigrade itself never
sends one. After an uninstall the ended boot service can stay on systemd's list for as long as your account's
systemd runs (with lingering on, until a restart); it does nothing more, and it is safe to leave. How it was seen:
on an Arch Linux machine (systemd 262) with a throwaway service of the same shape. With its unit file removed, a
stop ended the tmux server twice of two, and so did the service ending by itself after a restart into its wait.
With the file in place a stop left the server running in the first two tries and ended it in the next six. Left
alone, with the file removed, the server ran on: seen once, the server read alive four times over some 6 seconds,
the last after a `reset-failed` and a second reload. Not tried with Tardigrade's own service.

Uninstall reads everything of its own off before it removes anything. On Linux it stops the record timer and the
record service and reads them stopped. It never stops the boot service: while that service is on its way (its wait
of `boot_wait_s`, 45 seconds, then that boot's revive) uninstall waits and says so once a minute; Ctrl-C leaves the
wait with nothing removed, and when the service has ended uninstall goes on by itself. A revive that holds its lock
is waited for the same way; where whether one holds it cannot be told (its lock's owner file cannot be read as
Tardigrade writes it), uninstall waits as well, removes nothing, and names the lock to move out of its folder once
no revive runs. On a Mac it tells both launchd jobs off and reads both gone. Where one is not read off (it still
runs, or systemd or launchd gave no answer), uninstall removes nothing, says what it read of each, which was off
already and which this run stopped,
and prints its own whole command line as the next step, with the python that is running it. Its first line says
"NOT off this computer" only where something was read still on; where the only trouble is a read with no answer it
says it could not read whether everything of Tardigrade's is off. Where that run had already stopped the record
timer (on a Mac: taken the record job off), it says so: no record is taken until the next boot or login, or until
setup is run again, and it prints that line. From a shell that cannot reach your account's own systemd (no user bus, as after
`su` from another account) the step says to run it from a login of your own, such as ssh or a terminal at the
screen. An account for which no systemd user manager runs, and a Mac account that is not logged in at the screen,
have nothing running to turn off: uninstall says that and goes to its end. A boot service that an uninstall of
0.1.10.1 or older left on systemd's list as failed is taken off that list by the next uninstall, which reads
systemd again after it and says "cleared" only on that read; by hand,
`systemctl --user reset-failed windstorm-tardigrade-revive.service` does the same, and that is the only hand
command for it. On a Mac, a setup run again while its own job is running reads the job from before gone before it
loads it again; a job that does not go stops setup with what was read.
How it was seen: with 0.1.10.1, an uninstall run inside the boot service's wait said "off" while systemd still held
the service (a stock Ubuntu 24.04 virtual machine, systemd 255, and an Arch Linux machine, systemd 262; the wait
was started by hand). On a Mac (macOS 27), setup three times in a row with its job running held with 0.1.10.1,
whose job ends at once; with another tool, whose job takes time to end, the second setup failed. What this version
does about each is held by tests with stand-ins that answer as launchd and systemd were seen to. Not seen on a real
machine: a launchd job that never goes, and an account with no systemd user manager (that read is taken from the
process list).

What a fresh Linux machine needs (seen on a fresh Ubuntu 24.04): nothing more, as long as `claude` is in `~/.local/bin` (where Claude Code's own installer
puts it), `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` or `/bin`. Sessions are started with those folders
first, then the other folders of the `PATH` of whoever runs the restore: at boot, the boot service's (which on
Linux usually lacks `~/.local/bin`); in a `revive` you type, your shell's. If yours is elsewhere, set `path` (see
[Settings](#settings)). 0.1.8 and 0.1.8.1 did not bring sessions back on a Linux machine whose service `PATH` lacks
the folder Claude Code is installed in; fixed in 0.1.8.2. On a Mac it has been seen working only on Macs that already
had Apple's developer tools and a newer Python installed; a Mac with neither has not been seen. 0.1.9 was seen
working with Claude Code 2.1.330; that is what was seen, not a lowest version.

## What you get

| You say or type | What happens |
|---|---|
| `tardigrade setup` | Switches it on. From then on, sessions come back after a restart by themselves. |
| `tardigrade census` | Lists every session: running with a window, running with **no window open**, and down. |
| `tardigrade report` | The last restore's timeline (boot, first and last start, the count, the tabs) and what still needs you. |
| `tardigrade open` | Opens a terminal window for each hidden session, with the terminal named in `TERMINAL` when that is set (it says so), else the first it finds. |
| `tardigrade revive` | Brings back, now, every recorded session that is not running. `--dry-run` shows the list first. |
| `tardigrade revive --only "Name"` | Brings back just that one. |
| `tardigrade let-go` | Where no session runs: moves every recorded session to the down list and names each; `revive --only "Name"` brings one back from there. While a session runs it lets nothing go and names `record --force`, which does. `--dry-run` moves nothing. For when you ended them all yourself and want none of them back. |
| `tardigrade record --accept "Name"` | For one running session: its row takes the login it runs on now. For when census says `Login differs` and the login it shows is the right one. |
| `tardigrade adopt "Name"` | For one running session outside tmux that a `loose_skip` pattern leaves out: keeps it on the record (its session id goes into the setting `loose_keep`, and its row is written at once), so it comes back after a reboot on `loose_socket`, as any session that ran outside tmux does. The census prints this line, whole, under the session it is for. Where nothing leaves the session out it writes nothing and says so. `adopt --undo "Name"` takes it back out. |
| `tardigrade revive --dry-run --all` | Before a planned reboot: shows the line that would start each recorded session, and starts nothing. A `VAR=value` word of your own start command is shown as `VAR=(set)`. |
| `tardigrade trust on` | Opt-in: after a restart, answer Claude Code's "trust this folder?" for a session's own folder. `trust off` undoes it. Off unless you switch it on. |
| `tardigrade uninstall` | Switches it off: removes the boot service, the record timer and the installed copy. Running sessions are not touched. Your settings, your record and the log stay, and it says where they are. A file in one of Tardigrade's folders that Tardigrade did not write stays as it is, and it is named, with why its folder stayed. What stayed is yours, to keep or delete after you look inside. It reads back what went: something of its own that could not be removed, or a timer that still runs, is named with its path and what the system answered, or with the one step to take, and then it does not say off (exit 1; exit 3 when systemd or launchd gave no answer). While a restore is starting sessions it waits for it. When all is off, it says Tardigrade is off this computer. Run from the installed copy, it adds one line: that copy is gone with the rest, so the same command run again gets Python's answer that it cannot open the file, and that answer means it is off. Run from another copy of the script, it says it is already off. |

In Claude Code you can say these in plain words. In a terminal on Linux or macOS, each is
`python3 -I ~/.local/share/windstorm-tardigrade/tardigrade.py <command>`.

Type each option exactly as it stands here. From 0.1.11 a command given a word it does not read (a mistyped
`--dry-run`, `--only=NAME`, `trust on --dry-run`: trust has no dry run) or an option without its value
(`revive --only` wants the name as its next word) does nothing: it names the word and the form it reads, and ends
with exit code 2. Before 0.1.11 the tool passed over such a word and ran the command without it.

A revive ends with exit code 0 where every session it went on to start runs at its end (one with a question open on
its screen runs), and with 10 where not every one of them is known to be back: one was given up, or started and ended
again, or the count could not read which ones run. A session it held back before its start (its folder is not there, it
may be in use, whether it runs could not be told) does not change the code: the line that
begins `revive: N started` counts it as not started, with the reason (on Windows the code is 10 where the process list
stopped being readable part way). With code 10 its last lines say which; on Linux and macOS they also give the way to
let go one that will not come back. 1 means it did not run (tmux is not there, its lock folder holds what is not its own, the process
list could not be read, or the session named with `--only` is not one it starts) and 2 a word it does not read. A dry
run starts nothing and ends with 0, and so do a boot run that has nothing to do and a revive that finds another one
running. Up to 0.1.10 a revive in which a session did not come back ended with 0. On Linux the boot service's run ends
with the same code, so after a restart in which not every session is known to be back systemd lists that service as
failed until
this account's service manager next starts (the machine's next start; with lingering off also the next login after a
last logout). That is true, not a fault: leave it as it is; the step is `tardigrade revive`, and the record timer does
not depend on the boot service. On a Mac the boot job runs once at login and launchd does not start it again for that
code (read in the job's file, not seen on a Mac).

On Linux a boot run that this account's service manager stops (a last logout does that where lingering is off) frees
its lock and ends by that stop, so systemd lists the boot service as failed, as before. Its last line in the log says
it was ended by the service manager before its count (or after it); before it, `tardigrade report` and the census
say so too, beside what it had started. A revive that finds the lock of one that did not finish takes it over and names a cause
only where it can tell one: the machine restarted, this account's background services stopped and started again, or
the run was ended before it finished. Up to 0.1.10 that line said "a reboot or a power cut" whatever the cause.

Known edge until 0.1.12.2 (T327): on Linux and a Mac, a revive that was cut off (kill -9, a crash) leaves its lock. If
another program is later given that revive's process number, before the next restart, `revive` says "another revive is
running (lock); nothing done" and starts nothing, and the record is not written. Look first:
`ps -axww -o pid,etime,args | grep '[t]ardigrade.py revive'`. If it prints a line, a revive is at work: wait until it has
ended. If it prints nothing, move the lock away: `mv ~/.local/state/windstorm-tardigrade/lock ~/tardigrade-lock-moved`,
then run revive again. The cure comes in 0.1.12.2.
Known edge until 0.1.13 (T299): the boot run acts only inside the boot window (`boot_window_min`, 40 minutes). Where
it starts later than that, it says "nothing done" in the log, and no later run of that boot brings the sessions back.
The step is `tardigrade revive`.
Known edge until 0.1.13 (T300): a session the boot run gave up, or did not reach because the run itself was ended, is
not tried again by itself during that boot. The census lists it. The step is the same: `tardigrade revive`.
Known edge until 0.1.13 (T305): on Linux and macOS, a session you start by hand in the very moment a revive reads the
running sessions, before Claude Code has written its session file, may not be seen, and the revive may then start a
second copy of it. After a revive, look at the census, and close a second copy of the same session if it ever shows one.
Known edge until 0.1.12.2 (T331): if Claude Code's list of plugins gives this plugin's version as words and not as a
number, no session comes back after a restart and the census ends in an error. Our own catalog always gives a number.
Until 0.1.12.2: a copy hosted in another catalog should not be used.
Known edge until 0.1.12.2 (T337): if starting one session ends in an error Tardigrade does not expect, the restore stops
there: the sessions behind it stay down and no report is written. Run `tardigrade census`, then `tardigrade revive`. If
that revive stops at the same session again, bring back each other one with `tardigrade revive --only 'NAME'`. No such
error is known in this version; the fault was seen with a planted one.
Known edge until 0.1.12.2 (T332): if the disk is completely full when the computer starts, sessions do not come back, or
come back without the message that tells them so, and the list of sessions stands still. The list is not damaged. Make
room, then type `tardigrade revive` once. A session that already came back without the message gets none from that: tell
it yourself. Seen on a stock Linux virtual machine with stand-in sessions; a full disk was not tried on a Mac.
Known edge until 0.1.12.2 (T338): a session that comes up late after a restart is counted as back even if it came back
on another login. Nothing is typed into it. If you use more than one login on this computer, look at the login a session
shows before you go on in it.
Known, not cured yet, a fix is due in 0.1.12.2 (T345). If the record job looks at your sessions while one is still
closing after your /exit, that session can be listed as gone instead of ended by you, and a revive can start it again.
If it comes back, close it again. Every released version has this. Seen only in our own tests: on a very busy
computer, and where a hook made Claude Code close slowly.
New in 0.1.12: while a session you started with `--continue` is loading or just closing, Tardigrade starts none of the
others, because it cannot tell whether that one is already running. It says so. Wait a minute and type `tardigrade
revive` again. If it says the same again, open that session: it may be waiting for your answer, and it holds the
others until you give one or close it. The same holds after a restart, if you opened or closed such a session while
the others were coming back. A fix is due in 0.1.13 (T264, T346).
Known edge until 0.1.12.2 (T352): on Windows, if another program has one of Tardigrade's own files open at the moment it
is written, the restore after a restart can stop early, and some sessions stay down. Their conversations are kept. Type
`tardigrade census` to see which, then `tardigrade revive`: it brings back the rest and leaves the running ones alone.
Known edge until 0.1.12.2 (T359): if Tardigrade's record cannot be read for an instant while its five-minute job runs (an
error of the disk, another program that holds the file), sessions that were waiting to be brought back can drop off its
list, without a word. Their conversations are still on your disk: `claude --resume` in the session's folder shows them.
Every released version has this. Seen only with a planted fault.
Known edge until 0.1.12.2 (T356): on Windows, if another program has Tardigrade's lock open at the moment a restore ends
or the next one begins, that next restore can start nothing. If it says that it could not make its lock, type `tardigrade
revive` again a little later. If it says that another revive is running and none is, type it again two hours later, or
restart the computer. Nothing is lost, and no session starts twice. Seen on real Windows computers with a planted program
that held the lock, never by itself.
Known edge until 0.1.13 (T361): right after a restart, let the restore finish before you type `tardigrade revive --only
NAME`. A restore that meets another revive at work starts nothing, and it does not look again. If sessions stay down, type
`tardigrade census`, then `tardigrade revive`.
Known edge until 0.1.13 (T366), on Windows: if Windows refuses Tardigrade one small write while it starts a session nobody
has written in yet, `tardigrade census` lists that session as down although its window is open at Claude Code's first
question. Look for its window before you type `tardigrade revive`. New in 0.1.12; shown with a stand-in for Windows,
never seen by itself.
Known edge until 0.1.13 (T354): if `tardigrade uninstall` ends in a Python error, make room on the disk or close the
program that has the settings file open, then run it once more: it finishes, and nothing of yours is lost.
Known edge until 0.1.12.2 (T339): `tardigrade report` can say that nothing needs a person although a session was not
started; its line "counted" gives the number. `tardigrade census` names that session under DOWN.
Known edge until 0.1.12.2 (T343): the log and the census name only Tardigrade's own wait of 45 s as the reason a restore
began later than the start. On one Intel Mac with Xcode it began more than 5 minutes after it, twice; nearly 3 of them went
by before Tardigrade's program could begin.
Known edge until 0.1.12.2 (T340): on a Mac, when macOS sets its clock after a start, the record can stop until the next
restart; a session started after that does not come back by itself. `tardigrade census` says so and prints the line that
ends it. While sessions are coming back after a restart, wait until that is finished before you type `tardigrade revive`.
Known edge until 0.1.12.2: when tmux itself refuses to start a session, Tardigrade tries again and the session is not
lost, but it says the session "ended at once" when none was ever made. 0.1.12.2 gives tmux's own reason.
Known edge until 0.1.12.2 (T110): to report a line that Tardigrade printed or logged, put it in a file and send the file,
and have your agent do the same, never between quotes in a shell command: some lines hold backticks, a few of them around
a name or a folder from your computer, and a shell runs what stands between backticks.
Known edge until 0.1.12.2 (T288): `setup` and `uninstall` call a file of Tardigrade's that your account may not read "a
file of yours, or one of Tardigrade's that was damaged", although nobody read it; the file is left as it is.

### The census

An example, with made-up names:

```
Windstorm Tardigrade census, 2026-11-21 15:02 EST (machine up 35 days)
Running: 5   with a window: 3   hidden (no window open): 2   down: 1
Comes back after a reboot: yes, by itself   Last record: 3 min ago, 5 session(s)

HIDDEN: running, but no window shows them
  Docs Rewrite                       idle     quiet 9 days   tmux default:docs              /home/you/docs
  Invoice Bot                        busy     quiet 40 s     tmux default:invoices          /home/you/invoices

WITH A WINDOW
  Website                            idle     quiet 12 min   tmux default:website           /home/you/site
  ...

DOWN: on the record, not running now
  Data Import                        last seen 2 h ago   /home/you/import
```

"Comes back after a reboot" is read at that moment from the things themselves: the installed copy, and the boot service enabled and the record timer active (on a Mac, both launchd jobs loaded). When one is not there it says NO and names it; when systemctl or launchctl gives no answer it says "could not be read", never yes, and names the step: log out and in (on a Mac, log in at its screen as this user), then run setup again. Up to 0.1.10 it was read from the setting alone, and could say yes with the boot service off. Up to 0.1.11, with the setting `auto_revive` off or missing it said "NO (run setup)" without reading anything; from 0.1.12 that setting, setup's own mark, decides nothing here; where it is off or missing, the record and `let-go` read the same things, and where it is on, they take its word. From 0.1.10.4 on it is also read from the service manager's own list of each service's start line: NO where setup's line is not held as written, and "not known", neither yes nor no, where it is held as written but not once and first (a start line of your own before it, in a drop-in file of yours); the line then names the place or the count and gives the step. From 0.1.11 the installed copy is read whole too: setup keeps its size and sum in the settings file, and where the copy is not the one setup wrote (cut short, or changed since) the census says NO, names the copy and gives the step: run setup. Where the file at its place no longer carries Tardigrade's mark (it was emptied, or it is a file of yours), setup does not write over it: the census says so and gives the step, move it out of the way, then run setup. From 0.1.11 it also reads how the boot service and the record service last ran, as the service manager holds it: where the boot service's last run failed and no whole revive has ended with every session back since, it does not say yes, and it gives the step (revive; where the copy is not the one setup wrote, setup again, then revive); where the record service's last run failed, it says the record has not been kept since then and gives the command that shows that run's lines in the journal (on a Mac, the last lines of the file launchd writes them into); where the service manager gives no answer about a last run, it says that could not be read. On a Mac it reads the last exit status of the two launchd jobs the same way.

"Quiet" is the time since the session last did anything. A hidden session that has been quiet for nine days is
usually one you forgot.

A session that is running but will not come back after a reboot is listed under RUNNING, BUT WILL NOT COME BACK,
with the reason: it was started after the last record (the next record takes it), a setting leaves it out, or it is
some program's own session. Where a `loose_skip` pattern leaves it out, the line names the pattern, and the next line
is the step that keeps that one session if you want it back after a reboot: `tardigrade adopt` with its name. Where the record is waiting for this boot's revive (the boot service came too late
to act, see "Who has to log in after a restart"), the next record takes nothing: the census says that the record
waits, and the step, `tardigrade revive`.

## What comes back, and what does not

**Comes back:** the conversation, the name you gave the session, its folder, its model, effort and permission
mode, every other start flag it had (see below), and its tmux session under the same tmux name.

**Does not come back:** what the session had running in the background. Background commands and watchers are gone,
and so are jobs made with systemd-run when the account's service manager ended; jobs with a unit file stay. Timers set
inside Claude Code come back with the conversation, except recurring ones that have expired, one-time ones whose time
has passed, and those of a session left with `Exit and stop tasks`. Look at the list before you set one again.
Tardigrade cannot restart what is gone. Instead it tells each revived session, in one message, what is gone (until
0.1.12.2 that message calls timers gone too, which they need not be: T365), so the
session checks its notes and starts again what is still needed. The message is typed into the session once Claude
Code reports it loaded and idle, and never into one that shows a question. It costs one turn per session. To bring
sessions back silent instead, put `"wake": "idle"` in `~/.config/windstorm-tardigrade/config.json`.

**The model and the effort.** A session comes back on the model that last answered in it, or
the one a `/model NAME` typed after that names. A model changed in the last
five minutes before the machine stops, or one after which nothing has answered yet, can be lost: `/model` sets it again.
The effort comes back as the session's start line gave it (`--effort`); one set inside the session is not read, and
`/effort` sets it again.

**A session started since the last record does not come back.** The record is written about every 5 minutes (up to 6 on
Linux) by its timer, when you type `tardigrade record`, and by `setup` and `adopt`; not at a shutdown. So a session started in the
last 5 minutes before the machine stops, by a shutdown or without one (a power cut, a crash, a forced reset), is
not on the record and does not come back: start it again your usual way. While it runs, the census names it as
started after the last record.

**A note at a usage limit waits.** A message typed into a session whose login is at its limit is not lost: Claude
Code holds it and runs it by itself when the limit resets, perhaps hours later, with nobody there. So no note is typed
into a session whose conversation last ended on a usage or limit reply, nor beside a limit notice on its screen. A
session at its limit that has not yet met it in its own conversation can still get one; Tardigrade looks once more
after each note, and if it is held for the reset, the log and the counts say so ("note queued until the reset"). A
limit belongs to the login, not to one conversation: once a note just typed meets the limit (the limit words appear
after it), no other session on the same login gets a note in that run. A limit reply already in a conversation, or on
a screen after a resume (which shows history), holds that session's note only, since the limit may long have reset, so they do not all wait and run at once at the reset. And it holds it only while its reset is still ahead: when the reply says when it resets ("resets 12pm (America/New_York)", "resets Nov 24, 6pm (…)"), that moment is worked out from the reply's own time and zone, and once it has passed (with five minutes' margin) the note is typed and the log says so. A reply that does not say when, or names no zone, still holds it. To drop a held note, press Esc in that
session. Tardigrade does not press it for you. Your own words for the note (`wake_text`) must not read like a limit
notice ("hit your weekly limit", "continue automatically", "/usage-credits"): `setup` names such words, and the
default note is used in their place. The same goes for your status line: Tardigrade reads the lines under Claude
Code's input box however many there are, so a status line that prints words such as "usage limit" or "limit
reached" holds that session's note, and one that changes into such words right after a note marks its login as at
its limit. Keep those words out of your status line.

**A session you ended with `/exit` stays ended**, also when the machine restarts minutes later. Tardigrade
reads it from Claude Code's prompt history (`~/.claude/history.jsonl`), for the sessions on its record only: of
those lines it keeps the time and whether it is exactly `/exit` or `/quit`, and nothing else. Of another session's
line only its shape is looked at (is it one whole line), and nothing of it is kept, logged or shown. To bring such
a session back anyway: `revive --only <its id>`. One known edge: a session being moved to another login at the
very moment of a restart (ended with `/exit` and resumed on the other login seconds later) may stay down;
`revive --only <its id>` brings it back (by its name it is refused, and the refusal prints the id).

**A session on the down list** (it ended by itself, or you let it go: with `record --force` while another session
runs, or with `let-go` where none runs) is not started by a
plain `tardigrade revive`; the census says so under its table, and says when each was moved there (up to 0.1.10
it said "last seen" there). From 0.1.11 a plain `tardigrade revive` also says how many sessions of the down list that
are not running it did not look at, and names the step; it leaves out those you ended with `/exit` or let go with
`let-go`. `tardigrade revive --only <its name>` finds it there,
puts it back on the list a revive reads and starts it. For one you ended with `/exit` it asks for its id.

About such a folder (T115): that was seen with stand-in sessions (none of three came back on 0.1.10.1, three
of three on 0.1.10.2, through a real restart). Claude Code 2.1.332 itself, not signed in, refused to start in a
folder whose name is not UTF-8 (seen once each: at its screen, and in print mode). One that was running when
its folder was renamed to such a name kept running there (seen once, at its first screen, not signed in). Not
seen: a signed-in session in such a folder, and whether Claude Code records that folder for it. A process
that is no session, with such a byte in its command line, ended nothing: 3 of 3 sessions came back.

Known edge until 0.1.11 (T116): a session in a tmux session whose name holds a backslash is not brought back.
Seen with 0.1.10.1 (0.1.10.2 changes nothing there) and stand-in sessions on a stock Ubuntu 24.04 virtual machine
with tmux 3.4, the tmux server ended by hand: the revive names that session, tries once a minute for 25 minutes
and says it gave up; the other sessions come back, and nothing is started twice. tmux itself stores such a name
with the backslash doubled, and doubles it again when Tardigrade asks for a session under the stored name. A
leading dollar sign in the tmux name did the same. A tab or a control character in the name: expected the same by
how tmux stores names, not seen. What helps, tried there: give that tmux session a name without a backslash while
it runs, and from the next record on it comes back. The old name stands after the equals sign as `tmux ls` prints
it, in single quotes:

```
tmux rename-session -t '=back\\slash' second-lane
```

Known edge (T117): on a machine whose language setting is not UTF-8 (`locale charmap` prints
something other than UTF-8), a session in a folder whose name holds a character outside ASCII (an accent, a
non-Latin letter) is not started: its line says that the folder could not be reached under this language setting,
and under a UTF-8 setting a revive starts it there. Seen in a test with stand-in sessions and a made Latin-1 locale,
not on a real machine. Up to 0.1.11.1 it came back in the home folder, and no line said so; up to 0.1.10.1 the revive
there ended in an error and no session came back.

**A line that holds the character U+2028** (since 0.1.11, T118): Tardigrade cuts what another program wrote (a
conversation file, the prompt history, what tmux and the system list) at the line feed alone. Up to 0.1.10.2 it cut
where Python's `splitlines()` cuts, which is at the line feed and also at U+2028. Claude Code writes that character
as it is into a conversation file, for instance when a tool's output holds one (counted in two real conversation
files: 7 of about 61,000 lines, and 51 of 64,757). Why it matters: if a session was ended with /exit and then
resumed, and every line written after that held such a character when the computer restarted, the revive said "skip
NAME: its owner ended it with /exit", did not bring that session back, and census listed it as ended by its owner.
The same for an /exit in the prompt history followed by a prompt that holds the character as it is: that line was
planted by us, in the shape Claude Code writes. Seen with 0.1.10.1 (0.1.10.2 changed nothing there) and stand-in
sessions with planted lines on a stock Ubuntu 24.04 virtual machine: 3 of 5 came back, the two skipped were the two
planted this way, and nothing was started twice. With 0.1.11, in a test with stand-in sessions and lines planted the
same way: every session came back, each once. Not seen: 0.1.11 on that machine; a real session that ended this way;
and whether Claude Code writes the character as it is into the prompt history (one real history file was counted,
about 26,000 lines: no line held it, as it is or in its backslash form, so no prompt there held one). On a version
before 0.1.11, what helps, tried on that machine: ask for the session by name, and the line Tardigrade prints names
the step with the conversation's id; that step brought the session back:

```
tardigrade revive --only "NAME"
```

A line written after an /exit that cannot be read at all (torn in the middle, as a power cut can leave the last line
of a file) is counted, and Tardigrade does not decide past it: that session is not taken as ended by its owner, it
comes back, and one line says how many such pieces there were (since 0.1.11; seen in the same test). The prompt
history is one file for every session; in the one prompt history counted (2026-11-25, on a machine with Claude Code
2.1.332: 26,674 lines) the session's id was the last key on every line; and the next prompt of any session is
written right after a torn piece. So there no /exit that stands before such a piece is taken from the history as a
session's last prompt, whichever session the piece names; an /exit typed after it counts as before, and each
session's conversation still decides for itself (seen in two more tests, with planted lines; a real prompt history
torn by a power cut: not seen). The price: a session ended with /exit before such a piece, whose conversation holds
no /exit, comes back once more. It is narrow: a session that a record had already taken as ended by its owner
before the piece appeared stays ended (held by one of those tests).

A tmux session whose name holds U+2028 or NEL (U+0085) is recorded under its whole name and comes back in a tmux
session of that name (since 0.1.11; seen in the same test). Up to 0.1.10.2 it was recorded under the part of its
name before that character and came back in a tmux session of that shorter name: once, under another name (seen on
that machine).

A space in the home folder's path (T132, cured in 0.1.10.4): up to 0.1.10.3, in a home folder whose path holds a
space, the boot service and the timer did not start Tardigrade, while setup said it was set up and the census said
sessions come back by themselves. If you set 0.1.10.3 or older up in such a home, update and run setup again
(when: see Install). From 0.1.10.4 on setup writes each path into its service files so that it is held as one
whole value, refuses before its first write a path no service file can carry, and says "is set up" only after it
has read the start lines back from the service manager itself.

The census reads the boot service as the service manager holds it. A service file damaged after that (seen once: one
cut short inside its start line) still reads as yes until the service manager reads its files again, at the latest
at the next restart; that restart brought nothing back, and the census then said no. Run setup again after anything
has touched those files. Up to 0.1.10.4 a setup that ended in an error while it wrote its copy (seen: a setup stopped by a
file-size limit) could leave a cut copy that the census read as yes; from 0.1.11 the copy takes its place only once it
is whole, and the census compares its size and sum. After any setup that did not end with its set-up line, run setup
again. A disk that is full at a restart (seen: the disk that holds the state folder, with no block free) lets the boot
run end before it brings anything back; the census reads that run as failed from 0.1.11 on (up to 0.1.10.4 it read
yes). Free space there, then run `tardigrade revive`. All three were seen on 2026-11-26 on a stock Linux virtual
machine with stand-in sessions.

A # in a name or a folder (T119, cured in 0.1.10.3): tmux reads a # in a session's name, a pane's title and a folder
as the start of one of its own formats. Up to 0.1.10.2 a session that ran in a tmux session whose name holds a #
followed by certain letters, or two # in a row, was not brought back after a restart: the revive gave up and left a
tmux session under a changed name (laneork for lane#Work), and the other sessions came back. From 0.1.10.3 on
Tardigrade hands tmux each of these so that tmux holds it letter for letter, and such a session comes back as
itself: under its own tmux name, in its folder, with its own name in the waiting screen's title. How tmux takes a #
in a name differs between its versions (2.6 leaves it as it stands, 2.7 and later read it), so Tardigrade asks tmux:
once in a run, and only when a name or a title with a # is to be handed over (from 0.1.11 also a name with a $ or a
backslash), it starts a tmux server of its own, on a socket in a folder it makes new for it, with the same tmux
program and no settings file, makes a session there under a made-up name (tardigrade-asks-##) that holds a sleep,
reads back what tmux holds, ends that server and removes its folder. Nothing of yours runs for it: your tmux.conf is
not read, no hook of yours fires and no tmux server of yours is started (T200, cured in 0.1.11: before, the asking
was done on your own tmux server, so your hooks ran for it and, where no server of yours ran, yours was started for
it and again for the session). If your tmux server already runs and is another version than the tmux program, the
program's answer is not taken for your server's. If tmux cannot be asked, a session whose tmux name holds a # is not
started under a guessed name: its line in the log says NOT STARTED and why, and the other sessions come back. The
causes it can name: your running tmux server is another version than the tmux program, or its version could not be
read; no folder could be made to ask in; tmux made no session (the line carries tmux's own words if it said any; else
it says that tmux said nothing, gave no answer in 30 seconds, or could not be run); tmux held the made-up name as
something else.
The run asks again at each try, once a minute for 25 minutes (`retry_min`). If it gives up, that is a start that
failed like any other (T103, T104): the session stays on the list a revive reads, the census shows it with that
reason, and the next revive asks tmux again.
To bring such a session back by hand (its lines in the log say NOT STARTED and
GAVE UP): start it yourself in its folder with Claude Code's own `claude --resume` (its help, at 2.1.331: "Resume a
conversation by session ID or name, or pick from a list"), in a tmux session whose name has no #: it is on the list
under that name from the next record on (not walked by us). Seen with stand-in sessions: in this version's six tests
on tmux 2.6, 2.7, 3.0a and 3.4 (the first three on stock virtual machines) and, on every push, on the test image's
tmux (package 3.6a-2ubuntu0.2 when this was written: on the first push of this version's line one of eight runs of the
two tests that walk every place was red, by the test's own control and after everything it reads of Tardigrade had
held; the control was changed, and on the next push eight of eight were green), and through a real restart of a stock
Ubuntu 24.04 virtual machine (tmux 3.4) with seven sessions, a # in a tmux name, a folder or their own name: the boot
service's own run brought back seven of seven as they were, each once and in its own folder, where 0.1.10.2 brought
back four of seven; and seven of seven again with 0.1.10.2 set up first and this version set up over it while the
sessions ran. Not seen: a real Claude Code session with such a name; a Mac; a tmux that answers no call at all. The
way to be rid of all of this, on any version: a tmux session name without a #. Give the tmux session such a name while
it runs, and from the next record on it comes back under that name (tried once on 0.1.10.2, with tmux 3.4). The old
name stands after the equals sign, in single quotes:

```
tmux rename-session -t '=lane#Work' lane-work
```

Typed outside tmux while no window was attached to that tmux server, tmux 2.7 answered "no current client" to this
line, with exit code 1, and gave the session the new name all the same; with a window attached there it gave the new
name and said nothing (each seen once on a stock AlmaLinux 8.10 virtual machine).

**Typed in a shell that carries `LC_ALL=C` or `LC_ALL=POSIX`**, Tardigrade reads tmux as it does anywhere else
(since 0.1.11, T109): every tmux call of its own carries `-u`. The attach line it prints for you carries no `-u`, and
nothing in your tmux server changes. Why it matters: to a client with no UTF-8 language setting tmux prints "_" for a
non-ASCII letter and for the tab between two fields, so 0.1.10.1, started from such a shell, could read no
pane at all: the census said "no terminal at all" for every session, and a `record` or a `setup` typed there wrote
every session down on Tardigrade's own tmux socket under a made name. If that happened to you: a session that is
still running takes its true place at the next record (setup takes one at once), and the log says so in one line for
each; a session that was already down by then keeps the place it was given, so it comes back in a tmux session on
Tardigrade's own socket under that made name, and the census names where. And if tmux ever answers with a list of
panes of which not one line can be read, the census says it cannot tell and the record is kept as it was. How it was
seen: with this version and stand-in sessions on a stock Ubuntu 24.04 virtual machine (tmux 3.4, Python 3.12.3), with
`LC_ALL=C` on Tardigrade's call: census, `open`, a dry run and a real revive read both sessions in their places, one
of them in a tmux session named "tést"; a `record` and a `setup` typed that way kept the true places; after a real
restart the boot service brought both back under their names; two rows that 0.1.10.1 had moved took their true
places at this version's setup, one log line each; and with the tmux server ended first, the two came back on
Tardigrade's own socket under their made names, each with its conversation. With `LC_ALL=POSIX` on the call
instead: setup, census, `open --dry-run`, a revive's dry run and a `record` read both sessions in their places. With
tmux 3.2a, built on that machine from its release tarball, and `LC_ALL=C`: the same reads, and with that server ended
a real revive brought both back under their names. Not seen: on a Mac; an older tmux as a distribution packages it; a
list of panes that cannot be read, from a real tmux (the tests make that answer themselves).

**A session started outside your usual way** (say, from a script that skips your shell's setup, so a login
wrapper did not run) comes back your usual way, through your shell. If that gives it another login, it is listed as
"needs you" and nothing is typed into it.

**A variable you set by hand** (an `export` in the shell before you started the session) is not given back: a
revived session gets what your shell's usual setup gives it, the `env_file` and the names in `carry_env`, nothing
else. Name the ones a session needs in `carry_env` or `env_file`.

**A session nobody ever wrote in** has no conversation, so Claude Code cannot resume it. It comes back as a new
session with the name it had on the record, the same folder and flags.

**A session that never had a title** (neither you nor Claude Code gave it one) can take its next message as its
name, and after a restart that message is Tardigrade's wake-up note. So such a session is started with the name
it showed before the restart, as one word whatever it holds. Claude Code then writes that name as the session's own
title, so from then on the session shows it as a name of its own, as if you had given it, where before it had none.
The cost: Claude Code no longer picks a title for that session by itself (read 2026-12-20 on one Linux machine: 108
running signed-in sessions that held a title given to them all showed it, and Claude Code wrote a title of its own
after it in only 1, which still showed the given one; a session started this way while signed in is not yet seen);
`/rename` in the session still gives it any name you like. A session that has a title, yours or one Claude Code gave
it, keeps it, and nothing is passed. Where Tardigrade cannot read whether the conversation holds a title (a file it
may not open, a line cut by a power cut), it passes no name and says so in the log, with the step: if the first
message became its name, type `/rename` and the name in that session. A session with no name on the record gets none,
and its first message may then name it.

**A session whose conversation Claude Code copied:** at some of its questions Claude Code can copy the conversation
and go on in the copy, which it names "... (Branch)". From 0.1.12 the record keeps the name the session had before,
the census says so with the step (type `/rename` and that name in the session), and a revive starts the session with
it. A branch you made yourself is left as it is while its original still runs beside it. The session it was copied
from goes to the down list, with the copy's name beside it, and no revive starts it beside the copy; to have it back
all the same: `revive --only <its id>`.

**After a crash:** if three or more sessions, and more than half of yours, vanish at the same moment (a tmux server that died, a
terminal program closed with everything in it), Tardigrade does not take that for you ending them. They stay on
the record for 12 hours, the census says so, and `tardigrade revive` brings them back.

**The trust question:** Claude Code asks "do you trust this folder?" on every start of a session whose folder is
your home folder. By default Tardigrade does not answer for you: the census marks such a session `trust?` until you
open its window and answer. If you would rather have it answered, say `tardigrade trust on`. Then, for a session
Tardigrade brings back, in the folder that session was already running in, it answers Yes. It answers no other
question, and it writes each answer in its log. It counts only the dialog that is open at the foot of the screen:
a conversation that merely quotes the question gets no key, and neither does a screen with a usage or limit
dialog on it.

### Start flags

A session comes back with the flags it was started with, word for word: `--plugin-dir`, `--settings`,
`--mcp-config`, `--allowed-tools`, `--name` (with the name the session has now) and the rest. These are not carried:

- the ones that name a conversation or pass a first message (`--resume`, `--continue`, `--session-id`,
  `--fork-session`, `--from-pr`, `--teleport`, `--print`, and the words of a first message). A revive gives its own
  `--resume`;
- the ones that would start something other than this session in this place (`--worktree`, `--tmux`, `--bg`,
  `--desktop`, `--cloud`, `--environment`);
- a flag whose value looks like it holds a secret: one that names a key, a token or an authorization header, or
  has the shape of a common key or token. It stays out of the record and the log;
- `--settings`, `--mcp-config` and `--agents` given as inline JSON: only a file's path is carried;
- a flag this version does not know, when the word after it may be its value.

Each flag that is not carried is named in the log the first time a record sees it, with the reason, never dropped
silently. A first message is never written down.

Up to 0.1.11.1 the permission mode, the model, the effort and an added folder came back only when written with a space
(`--permission-mode plan`). Written with an equals sign (`--permission-mode=plan`) they were lost and nothing said so:
such a session was recorded and started as "default" (seen once, with plan mode: Claude Code 2.1.355 itself kept the mode
of the conversation it resumed, and the added folder was gone; do not count on that, 2.1.356 was seen not to keep it).
From 0.1.12 both forms come back, and every `--add-dir` does.

`--remote-control` is carried. A session started with it comes back with Remote Control on, which 0.1.7 did not
do, and the log says so the first time a record sees it.

Known edge until 0.1.13 (T70): the permission mode that the dry run and `census --json` show is the start flag. A session
that Claude Code runs in another mode was shown as "default" (seen once, with auto mode, on Claude Code 2.1.330), and it
came back in the mode Claude Code kept for it. Claude Code 2.1.356 was seen not to keep it (T374, see Safety).

The record, the table at `tsv_path`, the progress file and the log are readable by your account and this
computer's administrators only (0600), in folders open to your account and this computer's administrators only
(0700), because they hold start flags word for word. A mode keeps out every other ordinary account, never an
administrator. That holds on Linux and macOS. On Windows a mode does not say who may open a folder: there the two
folders and their files take the access your profile folder has.

**The first minutes:** a restore starts several sessions at a time (`starts_at_once`), so on a machine with many
sessions the last can take a while. From the first minute, each place a session will come back to (its tmux
session, and its Herdr tab) holds a waiting screen that says it is coming back, how many are back, and not to
start it by hand, because two copies of one session would both act. The screen takes no input. The session
replaces it when its turn comes. `census` says that a restore is running, and `report` prints its timeline after.

**Where they come back:** inside tmux, so a session outlives its window. A session that was already in tmux returns
to the same tmux session name. A session that ran in a plain terminal window returns in Tardigrade's own tmux
(socket `tardigrade`) with no window, and `tardigrade open` shows it.

### Your own tmux and shell settings

A session comes back through your own shell start files, on purpose: that is where your `PATH` and your tools come
from. Your tmux settings stay yours too. Three things follow.

A session Tardigrade brings back has no window attached at first. If your tmux settings end such sessions
(`destroy-unattached`), Tardigrade asks tmux to keep that one session. Your setting and your own sessions are not
changed. A session it brought back therefore also stays when you close its window later. Seen on tmux 3.4;
not seen on tmux 2.6.

If a start file keeps a session from starting, revive does not count it as brought back. Its line, and the census
under the session's row, say which case it was and the one next step: the shell ended before it reached the
session's start (an `exit`, an `exec tmux`); the start files started another program in the pane that has not
ended, or handed the pane to another shell (an `exec zsh`), or wait for an answer; or the command that starts
Claude Code ended, with its exit code (127: not found on the `PATH` your start files leave), or has not started
Claude Code yet. When revive gives up it touches nothing. The session stays on the list revive reads, also after
the next record, until it runs again or you let it go: while another session runs, `tardigrade record --force`
moves every session that is not running to the down list; where none runs, `tardigrade let-go` moves every recorded
session there. The census reads the session's place again each time, so the step under
its row is the one that is true at that moment.

After the step, `tardigrade revive` starts the session in the same tmux session where that is the one Tardigrade
made for this session and it holds only a shell or an ended pane. Tardigrade knows that place by a mark it sets
when it makes the tmux session (a tmux option, `@tardigrade_session`, holding the session's id); the mark stays
for as long as that tmux session lives (uninstall touches no session, so it does not take the mark off; it says how many tmux sessions carry it). So a session Tardigrade brought back whose Claude Code ended later without
`/exit` and left its shell (a crash) is started in its place again by the revive that brings it back. A program
running there is never ended for you, and nothing is started beside a Claude Code that runs there. A tmux session
of the same name that carries no such mark for this session (yours, one made for another conversation, or one a
version before 0.1.11 made) is never touched: the session is counted as "not started", never as
running, and the line prints the whole command that gives that tmux session another name. A run that starts a
session the last one did not bring back says so first ("trying again NAME: last time ..."); a start that fails
for good is tried again at every restart and every `tardigrade revive`, for `retry_min` each time.

The settings this is tested with are listed in `tests/lived-in-list.md`; all of it is seen on tmux 3.4 so far.

## Who has to log in after a restart

Setup tells you this for your machine. It never changes it for you.

- **Linux.** With *lingering* on for your user, sessions come back about a minute after boot with nobody logged in.
  With it off, they come back when you log in. To switch it on, a person runs once:
  `sudo loginctl enable-linger $USER`.
  With lingering off, the sessions come back at your first login after a restart, whenever it comes: the boot
  window (`boot_window_min`, 40 minutes) is counted from the start of your account's service manager, which that
  login starts. Where that start cannot be read, the window is counted from the machine's start, as before
  0.1.11, and the boot run's log and the census say so; after a first login later than that, the step is
  `tardigrade revive`. The sessions that came back by themselves still end soon after your last login on the
  machine ends (a closed ssh connection is one), unless something you started in a login is still running;
  your next login brings them back, as after a restart: a new start of your account's service manager is a new
  start for Tardigrade too, and the wake-up note says that the machine did not restart. Until that start's boot
  run has run, the record job keeps the record as it was, also while a session you started first is running; where
  that run failed, until you run `tardigrade revive`. Where that start cannot be read, the next login brings nothing back; run `tardigrade revive` first at that login, before you start
  another session: once one is running, Tardigrade can take the ended ones as closed by you within a few
  minutes, and revive then no longer brings them back (the census still lists them under DOWN with their
  folders). When sessions ended this way up to 0.1.10, the system listed your account's service manager as
  failed until your next login (seen, below). From 0.1.11 the shell of each session Tardigrade started ends when the
  service manager stops it, if Claude Code is still running in it then: once Claude Code has returned, instead of
  staying until the stop's time runs out (seen with a real Claude Code 2.1.356 at its first screen, not signed in,
  on a stock Ubuntu 24.04 machine; not yet seen with a session at work, and one slower to end than that time is
  still killed: not seen). A session whose Claude Code had already
  ended before that last logout keeps its shell, as before, and that shell holds the stop until its time runs out
  (5 s on a stock Ubuntu 24.04 machine, where Ubuntu's own systemd package sets it), so the system lists your
  account's service manager as failed until your next login (seen with 0.1.11, stand-in sessions). With lingering
  on they stay. Sessions an earlier version started keep that version's start file, and its old behaviour at a
  stop, until they start again (after the next restart, or when a revive starts one that had ended; a revive never
  restarts a running session): seen with 0.1.10.4's sessions after an update to 0.1.11, stand-in sessions, at a
  power-off with lingering on.
  What was seen of these limits with the 0.1.10.4 work, before the first two were cured in 0.1.11, on 2026-11-26 on a
  stock Ubuntu 24.04 virtual machine (systemd 255) with lingering off and stand-in sessions throughout. The
  first limit, two trials: with nothing changed, a first
  login 42 minutes after the machine's start brought nothing back (the boot run said the machine had been up
  too long to be a boot), and the step, typed 12 minutes later, brought both sessions back; with
  `boot_window_min` set to 2 for the second trial, a first login 152 s after the start brought nothing back
  either, and there the step brought both back with a third session already running (the record job skips
  its runs in that state; seen once, steered). So "first, before another session" is the second limit's
  condition, not the first's. What ended, and when: in an account with nothing else running, the account's
  service manager and both sessions the boot service had brought back were gone 15 s after the last login
  ended (16 s in a second start); where a login had left a command running, they ran on for two minutes,
  until that command ended, and were gone within 15 s after it. How they ended (three accounts, read in the
  system's journal): what was still running of them when the service manager's stop time ended, 5 s on that
  machine, was killed, and the system listed the account's service manager as failed until the next login;
  an account with nothing of Tardigrade's ended clean. What kept them: that command, for as long as it ran;
  and, in another account, a session started by hand from a login in a tmux server of its own (the service
  manager stayed, nothing ended; watched for four minutes with no login). The step typed before another
  session was started: it brought back both sessions the logout had ended, in three accounts. In the third
  they then stayed over the next logout: watched for three minutes after it, still on the record nearly
  eight minutes after, with one login of six seconds between; seen once. (Read from that trial's process
  lines, not a thing the tool promises: the tmux server the typed step starts is a child of that login,
  and the system kept the login's session while it ran.) The step typed after a record run with one
  session of the person's own running: it brought nothing
  back, in two trials; `revive --only` with the name and with the session id brought nothing back either
  (seen once, one account). Where three sessions, all of the record, had ended at one logout, the step
  brought all three back after another session had been started and a record run had passed (seen once).
  Not seen: three or more ended sessions that are half of the record or less; how long sessions brought
  back by the typed step stay beyond those minutes; a real Claude Code session in any of this.
- **macOS.** Sessions come back when you are logged in at the Mac's own screen. A login over ssh does not count,
  and neither does another user's login, even if the Mac logs that user in by itself. With FileVault on, after
  a restart, in this order: unlock the disk; log in at the Mac's screen as yourself (an unlock over ssh logs nobody
  in); run `tardigrade census`, and if it lists sessions down, `tardigrade revive` (safe to run twice). Why: until
  that login nothing comes back by itself, because the boot agent and the five-minute record run only in it; a
  revive typed over ssh does start the sessions, but the five-minute record does not run until that login.
  Known edge until 0.1.12.2 (T294): on a Mac, a revive typed over ssh can start sessions that cannot sign in
  (Claude Code says Not logged in), and the count can still call them LOADED. Meanwhile, on a Mac run revive at
  the screen, or let the boot agent bring them back after you log in. And the
  boot window below is counted from the Mac's start, which with FileVault on was seen, once, on one Apple silicon
  Mac, to be the moment its disk-password screen came up (it had waited there three days), so after a long wait
  there the boot agent does nothing. The census says which of these your Mac is. The 40 minutes of `boot_window_min` hold on a Mac too, counted from the
  Mac's start: after a login later than that, the step is `tardigrade revive`. On a Mac the gate's line was
  seen at a direct run of the boot gate on a Mac up 100 hours (2026-11-26, macOS 27, no restart made); the
  boot job's own run at a late login was not seen, and the step after it was not typed on a Mac in that state.

## Safety

- **Never a second copy.** A session id that any live process of yours holds is never started. Two copies of one
  session would both act. From 0.1.11.1 this is read twice: by revive before it starts a session, and by the
  session's own start file in its window, right before Claude Code starts. A start that reaches its window late,
  after the session was started somewhere else by hand, starts nothing, and the window says where the session runs.
  When that read cannot be made, nothing starts, and the window, revive and census say so, with the next step.
  A small gap stays, on Windows too: a session you start by hand in the moment between that look and the start is not
  seen.
  A Claude Code of yours whose own session file cannot be read may be any session on the record: from 0.1.12, while
  it runs, revive starts nothing beside it and names it, and once it ends, or its file can be read again, revive
  starts them. One known to be another session holds nothing back. Until a Claude Code started by hand without the
  session's id (`claude -c`, or `claude --resume` and picked from the list) has loaded, which session it holds cannot be
  read, so revive starts nothing beside it.
- **A read that failed is "cannot tell", never "nothing runs".** Each start is decided on a read of the process list
  taken right before it, after any `load_max` wait. If that read fails (`ps` gives an error, or no answer within
  30 s), a restore starts nothing in that pass, says so in its log, and reads again at the next. If the process list
  or a tmux server's list of panes cannot be read, census says it cannot tell and gives no count of running or down
  sessions, and the record is kept exactly as it was. Only the tmux servers the record depends on count (each
  recorded session's, tmux's default, `loose_socket`, `tsv_socket`). Census names a record that has not been written
  for an hour, and why. A restore that cannot read the process list for all of `retry_min` starts nothing, and
  `report` and `on_done` say so. The same holds for one session: if the session file Claude Code keeps for a
  running session (in its `sessions` folder) is there and cannot be read, that session's row on the record is kept
  as it was, marked with the time, and the rest of the record is written; census names the session and why, and a
  revive does not start a second copy of it. A file that gives no session id that can be used (none, or one that is
  not text) counts the same. Tardigrade finds the row by the id the session was started with (`--resume`,
  `--session-id`), or by the tmux session it runs in. A session that cannot be matched that way (one moved out of
  its tmux session, into another tmux server or out of tmux) may be any recorded session: census then lists every
  recorded session not seen running under CANNOT TELL, they are not counted as down, and no revive, `--only`
  included, starts them beside it until that process ends or its file gives its id. A Claude Code started with
  `--continue`, or with `--resume` and no id, that has no session file yet counts the same: it chooses its
  conversation itself, and which one cannot be read until its file is written. Census names the process that holds
  them back (`census --json`: `cannot_tell_held_by`).
  A recorded session whose folder cannot be reached is never started in another folder. Where the folder is not
  there, revive does not start it and its line names the folder, says it is not there, and gives the step. Where it
  could not be read, or lies under a mount point where nothing is mounted now (an external volume after a restart),
  the line says it could not be reached and names the mount point, never that it is gone. Census says the same under
  DOWN (`census --json`: `folder_why`), the session stays on the list a revive reads, and a later revive starts it
  once its folder is there. The record notes the mount point of each running session's folder for this.
  When this machine started cannot be read (its boot id or how long it has been up; on a Mac from
  `/usr/sbin/sysctl`, named by its full path), census says it cannot tell and shows no uptime, and record, revive
  and let-go do nothing, say why with the one step, and end with exit 3. Setup then takes no record and says NOT
  set up, with the same step (exit 1). A revive's lock whose owner could not be read is never said to be yours:
  the words say whose it is could not be told.
  Known edge (T56): with Claude Code installed through npm at 2.1.112 or older (`readlink -f $(command
  -v claude)` ends in `cli.js`), a session started by hand cannot be seen as running until it has loaded: Claude Code
  runs under node's name at first, then renames itself and drops its start arguments. A restore can start a second
  copy of such a session. Update Claude Code (2.1.113 and later ship the native program, through npm too), and start
  nothing by hand while a restore runs.
- **A session comes back with the permission mode it was started with** (one exception until 0.1.12.2,
  `--permission-mode default`, below). If it was started with permission checks switched off, it comes
  back that way, with nobody watching, and the opening message gives it one turn, also where you had switched it to a
  stricter mode since (T374, below). If you do not want sessions to act by themselves after a restart, use
  `"wake": "idle"`.
- It never ends a session of yours and never answers a dialog for you. The only tmux sessions it ends are ones it
  made itself in the same run: a waiting screen, and the one it makes to ask tmux one thing (T119 above). If a
  revived session stops at a question, it waits there for you. The one exception is yours to switch on: `trust on` (above). It is two keys at most: Down where the
  cursor is not seen on "Yes, I trust", and Enter only when the screen shows it there.
- It types one thing of its own, the wake-up message, and only into a session it started itself that is loaded,
  idle and shows no question and no list of choices. `"wake": "idle"` switches that off. Where Claude Code draws no
  colour (`NO_COLOR` set), an earlier prompt near the foot of the screen cannot be told from such a list: a revived
  session whose last prompt is near the foot comes back without its wake-up message, and the log and `report` name it.
- **Nothing but the start command is on a command line.** A command line is visible to every `pkill -f WORD` on the
  machine, so the message is typed, and a session's settings are in a start file that only your account and
  this computer's administrators can read. Claude Code's
  own command line is what you would have typed: its flags and `--resume`.
- **The permission mode that comes back is the one a session was started with.** A mode changed while it ran (with
  shift+tab, or by Claude Code itself) is not kept: the session can come back in a looser one. Known until 0.1.12.2
  (T374). Look at the mode under its input box before you go on. The wake-up message's own turn already runs in that
  mode; `"wake": "idle"` in the settings leaves that message out.
  Seen on Claude Code 2.1.356. On Linux, with a stand-in for the model: sessions switched by hand to plan mode or manual
  mode came back in accept edits or auto mode, as they had started. On a Windows 10 laptop, after a real restart:
  sessions nobody had written in, which Claude Code itself had put in manual mode, came back in auto mode.
- **The flag `--permission-mode default` is not carried.** Known until 0.1.12.2 (T335): a session started
  with it comes back without it. If your Claude Code settings name another mode as the default, it comes back in that
  mode, which can be a looser one. Look at the mode under its input box before you go on in it.
  Seen on Claude Code 2.1.356: with another permission mode named in your settings, Claude Code may ask at its start
  whether to make auto mode the default. A session that comes back to that question waits for you; Tardigrade does not
  answer it.
- It never records a token or a key it finds in a session's environment: for a login token it keeps the
  variable's name and an 8-digit one-way fingerprint. What you write into `claude_command`, `account_command` or
  `start_command` yourself is copied as written into each session's start file (in Tardigrade's state folder,
  readable by your account and this computer's administrators only); a key written there is in those files until the first revive after the session has left
  the record, and uninstall keeps that folder. The fingerprint is used to check that a session came back on the
  same login. The check comes before anything is typed: a session whose login changed is listed as "needs you", with no message typed and nothing run on the
  wrong account. A variable whose name looks like a secret's is never recorded or copied, whatever the settings say.
- On Linux and macOS it also reads HOME and `CLAUDE_CONFIG_DIR` from each of your Claude processes' environment, to tell whether that
  Claude keeps its files under your home. A Claude under another HOME is not one of your sessions, unless its
  `CLAUDE_CONFIG_DIR` lies under your home. Its HOME is
  compared, never kept, printed or logged.
- On a shared machine it counts other users' Claude processes by program name; its own code reads nothing else of
  theirs. (On Linux the system's `ps`, which it runs for the process list, opens more of every process: see
  `skip_cwd_prefix`.) Where /proc is mounted with `hidepid` and this account is not in its group, other accounts'
  processes are hidden from it: the census then says they are not counted, and `census --json` gives `other_users`
  null with the reason in `other_users_why`, never 0.
- Python standard library only. No network. It prints names, folders and counts, never message text.
- The record is never overwritten by a machine that is still starting, and no record writes an empty list over it (`let-go`, on
  your word, can).

## Settings

`~/.config/windstorm-tardigrade/config.json`, all optional. If that file is there and cannot be read (a comma left out,
a mode that keeps it closed, no table of keys), no command writes over it. Each command first says where the read
stopped, and that the settings last read whole are in use: Tardigrade keeps its own copy of them,
`~/.local/state/windstorm-tardigrade/settings-last-read.json` (mode 600), your own wake note (`wake_text`) and every
other setting it knows, as they were. The copy holds no command line of your own: of
`claude_command`, `account_command`, `start_command`, `server_command` and `on_done` it keeps only the names of those
that held one, never what they held. So while the file cannot be read and it held a command line of your own, nothing
is brought back after a restart until the file is mended, and `census` and `revive --dry-run` say so before the
restart, with the step. With none of the five set, sessions come back as before the edit. With no copy (none was kept
yet, or it cannot be read either), Tardigrade does not know whether you had a command line of your own, so `record`
writes nothing and nothing is brought back until the file is mended. That holds too if you set none of the five: a file
that could not be read already before the upgrade to 0.1.11 waits the same way. Nothing is lost: the record waits for a
revive. All of this holds from the first `setup` of 0.1.11 that completes. Until then, if an older copy is installed and
its boot service is on, a restart runs that copy, and it does what it did: 0.1.10.4 starts your sessions with the command
line it ships with, while that file cannot be read. When the file cannot be read, `setup`,
`setup --dry-run` and `trust on` / `trust off` change nothing and end with exit code 4, and where nothing is brought back,
setup's last words say so; where the installed copy cannot be read either, setup and its dry run stop at that copy
instead, with exit code 1, and the first lines say the rest.

A key set to `null` is not set: the tool's own value is used (in the four settings of what to leave alone, and in
`wake` and `tsv_socket`, `null` is a value of the wrong kind). An empty text in one of the five command lines above is
not set either. One of them that holds anything but a text is named, and nothing is brought back until it is mended.

A key with a value of the wrong kind is named and left out, and every other key is used; in a list, only the entry of
the wrong kind is left out. `wake` and `tsv_socket` of the wrong kind stay at their value last read whole; with none,
no wake note is typed (but to the names in `wake_names`) and no table is written. A setting of what to leave alone
(`skip_cwd_prefix`, `skip_tmux_sockets`, `loose_skip`, `wake_skip`) that holds no list, or a list in which no entry
reads, stays at its value last read whole. With no such value, `record` writes nothing, no wake note is typed, no
trust question is answered, and `setup`, `setup --dry-run` and `trust on` / `trust off` end with exit code 4; the
file's other keys are used.

| Key | Default | Meaning |
|---|---|---|
| `wake` | `"note"` | `"note"` tells each revived session what happened. `"idle"` says nothing. |
| `wake_names` / `wake_skip` | `[]` | Patterns of session names: `wake_names` get the note even with `"wake": "idle"`; `wake_skip` never get it. |
| `wake_text` | | Your own words for the note. `{when}` is the time it came back. |
| `notes_per_min` | `6` | At most this many notes typed in one minute, so many sessions do not all take a turn at once. |
| `stagger_s` | `3` | Seconds between two session starts. |
| `retry_gap_s` | `60` | Seconds between retry rounds for a start that did not come up. A start that is only a little late is looked at in every pass meanwhile. |
| `starts_at_once` | `4` | At most this many sessions started and not yet seen up. The wait after each start overlaps with the next starts; the decision to start is still made one session at a time. Lower it on a small machine. |
| `boot_window_min` | `40` | The boot service acts only within this many minutes, counted on Linux from the start of your account's service manager (with lingering off, your first login after a restart) where that can be read, else from the machine's start (see "Who has to log in after a restart"). |
| `boot_wait_s` | `45` | Seconds the boot service waits before its run. Run setup again after changing it. |
| `retry_min` | `25` | How long failed starts are retried. The network can lag at boot. |
| `shell` | your login shell | `bash` or `zsh`. Sessions start through it, so your own `claude` setup loads. |
| `tmux_tmpdir` | | Where tmux keeps its sockets. Empty: `TMUX_TMPDIR` when the run has it (census says so), else `/tmp`. Set this if your shell sets `TMUX_TMPDIR`: the boot service does not have it. |
| `herdr_tabs` | `true` | With Herdr, re-attach each session's tab after a revive. Tardigrade attaches tabs to a Herdr that is running; it never starts Herdr itself. When Herdr is not running, the log says so at once and `census` says how many tabs wait for it. Have Herdr's server start at login by itself (a launch agent on a Mac, a user service on Linux, running `herdr server`), not only from a terminal window that the desktop may or may not reopen. |
| `answer_trust` | `false` | Set by `trust on` / `trust off`. Answer "trust this folder?" for a revived session's own folder. |
| `watch_min` | `15` | After a boot, keep looking at the started sessions this long: to type the message once each is idle, to answer the trust question if you switched that on, and to count which have loaded. A slow machine loads late. |
| `load_max` | `0` | With a number here, each start waits (up to `load_wait_s`, default 120) while the machine's load is above it. On Windows it changes nothing: no load is read there. |
| `skip_tmux_sockets` | `[]` | tmux socket names to leave alone, for when another tool already brings those sessions back. One restorer per session. |
| `skip_cwd_prefix` | `[]` | Folders to leave alone, for when another tool runs its own agents with Claude Code there. A claude process working inside one is counted, and Tardigrade's own code reads only its folder (from the system): not its environment, its arguments, its status file or its conversation. It is never recorded or brought back. On Linux, the system's `ps`, which Tardigrade runs to list processes, opens more than that for every process on the machine (its environment and arguments too; seen with strace, procps-ng 4.0.4) and passes back only process id, parent, user, state and program name. On Windows a process's folder is not read, so a skip folder there makes Tardigrade leave every Claude Code session alone, in that folder or not: no session is written down, and one written down before the setting comes back only if its folder is not in a skip folder, and only while no Claude Code of yours runs. `record` says so each time it runs. Leave this empty on Windows to have your sessions brought back. |

On a small machine, set `starts_at_once` to 2, and, if the machine must stay usable while sessions come back, a
`load_max` of about twice its number of cores. Right after a boot most of the load is the boot itself.

The record is `~/.config/windstorm-tardigrade/lanes.json`. The log is
`~/.local/state/windstorm-tardigrade/tardigrade.log`.

### Fitting it to a machine that has its own ways

Most people need none of these. They are for machines where sessions are started through a wrapper, pinned to
accounts, or shown in another tool.

Check this before the first reboot on a machine. A session started with a login token in its environment, and no
label your start can read, comes back on whatever login the plain `claude` finds, which may be another account.
If every session on the machine should run on one login, put the wrapper that fetches it into `claude_command`.
`tardigrade revive --dry-run --all` shows each session's start line, so you can see this before you need it.

What the record keeps of a session's login (its account label, a fingerprint of its login token, its Claude Code
folder) is a fact of the session's start, and no later pass changes or empties it without a line in the log:

- **You end a session and start it again yourself on another login** (a plain `claude --resume` where it was pinned
  to an account, for example). The record follows what you did: its row takes the new login, the log says what it
  was and what it is now, census says `Login changed` until the next restart, and a revive starts it your way.
- **A revive starts a session from its row and it comes up on another login** (the account command gave another
  token, or none; or its row has a login token and no account label, which a revive cannot give back). The row
  keeps what it had. Nothing is typed into the session; it is listed under "needs you" and
  census says `Login differs` for as long as it runs so. Look at the login it shows. If that one is right (a renewed
  token, say): `tardigrade record --accept <its id>` makes its row follow it. If not, close it and start it your
  usual way. The next revive starts it from its row again and checks again.
- **A session's environment could not be read** in some pass: its row keeps its login as recorded, and the log says
  so once. A new session that has no row yet is not written down until its environment can be read.

Tardigrade tells the first two apart by who started the running session: a session a revive started runs under the
shell of its own start file; one you started does not. Where that cannot be read, the row keeps what it had and the
line says that it cannot tell. Not seen by us: a read of a session's environment that failed (looked for on a Mac:
1,300 reads, none failed).

| Key | Default | Meaning |
|---|---|---|
| `path` | a standard one plus `~/.local/bin` | The `PATH` a revived session starts with. Unset: `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin`, `/bin`, `/usr/sbin`, `/sbin`, then every other whole folder of the `PATH` of whoever runs the restore (at boot: the boot service; in a `revive` you type: your shell), once each. Set: exactly what you write. Set it if `claude` (or your start command) is elsewhere. On Windows it changes nothing: set `claude_command` to the whole path of `claude.exe` there. |
| `claude_command` | `"claude"` | The command that starts Claude Code. The session's flags and `--resume <id>` are added to it. |
| `account_env` | | The name of an environment variable that holds a session's account label, if your wrapper sets one. A label, never a secret. |
| `account_command` | | Used in place of `claude_command` for a session that had a label, for example `"my-wrapper use {account}"`. The start file sets the `account_env` variable to the label before it runs this command, so the wrapper need not put it back. |
| `start_command` | | Your own whole start line, in place of the three above. Placeholders: `{session_id}` `{cwd}` `{name}` `{model}` `{effort}` `{mode}` `{account}` `{tmux_session}` and `{flags}` (the session's exact flags). Each is quoted for the shell. |
| `env_file` | | A file of `NAME=value` lines (or NUL-separated, as `env -0` writes) added to each revived session's environment. For a desktop's display and session bus, which a boot service does not have. Names that look like a secret's are left out, and so are the variables that belong to the starting shell (its folder, user id, terminal). |
| `tmux_conf` | | A tmux config file for a tmux server that Tardigrade has to start. |
| `python` | | The whole path of the python (3.9 or newer) the boot service and the record timer run with. Empty: setup chooses, see "Install". Run setup again after changing it. |
| `server_command` | | Your own command that starts the tmux server, run once when none is up, for a machine that starts its server a special way. `{socket}` is the socket path. `server_socket` names the one socket it is for. |
| `carry_env` | `["CLAUDE_CODE_AUTO_COMPACT_WINDOW"]` | Settings variables a session keeps: the value it had is recorded and set again. |
| `loose_socket` | `"tardigrade"` | The tmux socket name where sessions that were not in tmux come back. |
| `loose_prefix` | | Put before the tmux name of such a session. |
| `loose_skip` | `[]` | Patterns. A session outside tmux whose name matches is not recorded. `"^$"` means: no name. |
| `loose_keep` | `[]` | Session ids that are recorded although a `loose_skip` pattern matches them. `tardigrade adopt` writes it, changing nothing else in the file; uninstall keeps it. |
| `herdr_default_workspace` | | With Herdr: the workspace for a session that has a tab label and no workspace. |
| `tsv_path` | | Also write the record as a tab-separated table with eight columns at this path, for tools that read one. `tsv_socket` limits it to one tmux socket name. |
| `lost_keep_h` | `12` | How long sessions that vanished together stay on the record as sessions to bring back. |
| `on_done` | | A command run once when a restore ends. `{started}` `{loaded}` `{not_loaded}` `{down}` `{failed}` `{needs_you}` `{not_started}` are put in (a session that came back on another login is `needs_you`, not `failed`; one the restore held back, because it may be in use or its folder is not there, is `not_started`), and the same counts are in `TARDIGRADE_STARTED` and so on. `{herdr_tabs_not_attached}` (and `TARDIGRADE_HERDR_TABS_NOT_ATTACHED`) is how many tabs were left because Herdr was not running. For a machine where someone or something should be told. |
| `service_python` / `service_script` | | Not for you to set. Setup writes them: the Python and the path of the copy as it wrote them into the service files, kept for its own read back of those files. Uninstall takes them out once all is off. |

Before a planned reboot, run `tardigrade revive --dry-run --all` and read the lines. That is what will run, with one thing left out: where your `claude_command`, `account_command` or `start_command` holds a word of the form `VAR=value` (before the program, after `env` or `export`, at the start of a quoted command), the line shows `VAR=(set)`, because a printed line lands in whatever reads it. A value written any other way, such as a flag's (`--token VALUE`, `--token=VALUE`), is shown as it is. The value itself is in your config.json and in the session's start file, nowhere else of Tardigrade's; `revive --dry-run --start-file` prints the start file whole, values included, and says so.

## Tested

Seen on 0.1.9, 2026-11-23:

- **A real restart of a Mac** (an Intel desktop, macOS 13, in its main account, which carries Apple's developer
  tools and a newer Python; Claude Code 2.1.330), set up over 0.1.8.1, with two sessions that had Herdr tabs and
  Herdr not running. Both came back by themselves, one process each, were asked "trust this folder?" and answered
  (`trust on`), and were loaded and woken four minutes after boot. The first pass said at once that Herdr was not
  running and that 2 tabs would wait for it; 30 minutes later the log said its server never came up and left the
  tabs as they were. Nothing tried to start Herdr. The record ran during the watch, once every start was done.
- **A folder left alone, on that Mac:** a `claude` sat at its first screen in a `skip_cwd_prefix` folder. A
  whole-system file watch showed nothing of Tardigrade opening its session file or its conversation. A log of every
  `ps` and `lsof` it ran (steered: a shim on `PATH`) showed only the read of its folder naming that process. The
  in-process read of a process's arguments could not be watched there.
- **The uninstall line, as printed** (a fresh Ubuntu 24.04 VM, Claude Code 2.1.330, the plugin installed):
  `python3 -I ~/.local/share/windstorm-tardigrade/tardigrade.py uninstall` removed the boot service, the timer and
  the installed copy, and kept settings, record and log.

Proven on 0.1.7, on real machines, 2026-11-21:

- **A real reboot of a shared Linux machine with 98 sessions**, the first time that machine relied on this skill.
  All 98 came back by themselves: none failed, none needed a second try, each with its own permission mode, model
  and folder, through the machine's own command for starting its tmux server and with its desktop's variables.
  **It took too long and said nothing while it worked:** the starts ran one at a time for 18 minutes, the Herdr
  tabs were attached only at the end, and all 98 were loaded 25 and a half minutes after boot. Twenty minutes in,
  the machine's owner saw an empty tab, took his session for lost and started a second copy by hand. 90 of the
  tabs were attached; six sessions had no tab because their Herdr workspaces had not come back. Each of these is
  now a promise with a version (see below).

- **Seven real reboots of a Linux laptop** (Ubuntu 24.04, Claude Code 2.1.330) with seven sessions: one of a team's
  own working sessions with its Herdr tab, one with permission checks off, one that accepts edits, one in the home
  folder, one that had been in a plain desktop window, and two that nobody had ever written in. The first two
  reboots found three faults (see the changelog); they were fixed and the reboots repeated. On the five after
  that, one of them a sudden reset with no shutdown, all seven were running again within four minutes of boot and
  all seven loaded, with nothing typed by anyone. Each time: the two home-folder sessions were asked "trust this folder?" and
  answered (`trust on`), the Herdr tab was attached again, the two empty sessions came back new under their names,
  and every command line was Claude Code's flags and `--resume`, nothing else.
- **A restart in the middle of a revive** left a lock behind, and the next boot brought back nothing. That was
  the fault. After the fix, the boot run was started again by hand on that machine, took the lock over and brought
  all seven back. A second real reboot landing in the middle of a run of the fixed version is covered by a test,
  not yet by a machine.
- **Three real reboots of a Mac** (Intel, macOS 13, logs in by itself, FileVault off), one of them an ungraceful
  quick restart, with four sessions, two of them a team's working sessions in the home folder with Herdr tabs.
  All four were loaded between three and four minutes after boot each time, and each session's login was checked. The first two
  showed that the Herdr tabs were not really attached on a Mac (its shell reads `=name` its own way); after the
  fix both tabs were attached, and the log now checks that instead of assuming it.
- **The typed message, on a real session** (Linux, Claude Code 2.1.330): ended, brought back through its start
  file, the message typed once it was idle; the session showed its earlier conversation and answered.
- **The message withheld**: on a laptop whose account was at its usage limit, five sessions came back to Claude
  Code's "limit reached" question. Nothing was typed into any of them, and the log named all five.
- **An env file, a tmux config and a stale session bus** on a real boot: the variables reached the sessions, each
  session started in its own folder, the config was loaded, and a bus address that no longer existed was replaced
  by the user's own.
- **About 100 sessions, read only**: on a shared Linux machine with 98 sessions, `revive --dry-run --all` was
  compared line by line with the restore tool that machine uses today: the same 98 sessions, each with the same
  tmux name, folder, model, effort and recorded permission mode. Nothing was started.
- 570 tests on Linux with stand-ins for `claude` and `herdr` (54 of them run only on a real Windows), run on every push to a branch of this repository and
  on every pull request from another one, with Python 3.9 (the floor), 3.13 and 3.14 (the newest released), on
  a runner image the workflow names.

Proven on earlier versions only (0.1.1 to 0.1.6): opening windows for hidden sessions on a Linux desktop.

Not yet proven:

- **A session acting on the message after a real reboot.** It is proven after a real end and return of one
  session, not after a restart of the whole machine: the test machines' account was at its usage limit.
- **With nobody logged in at all.** The laptop logs into its desktop by itself, so lingering alone was not isolated.
- **A Mac with FileVault on**: seen once, on one Apple silicon Mac back from an unclean restart after three days
  at its disk password, unlocked over ssh with nobody logged in at its screen: nothing came back by itself, and a
  revive typed over ssh started the sessions. Not seen: the boot agent's own run at a later login at the screen.
  **A Mac that logs in as another user**: setup and the census say what will happen; no such Mac was rebooted. Opening windows on a Mac.
- **A session pinned to an account by a wrapper** and **a start command of your own**: proven with stand-ins, and
  by a read-only dry run on a machine that uses them, not through a reboot.
- **Windows**: see [On Windows](#on-windows) for what was seen there and what was not.

Things the real machines taught us, which the tests now hold: Claude Code asks "do you trust this folder?" on every
start of a session in the home folder, even with permission checks off; a session on an account at its limit comes
back to a question; a session nobody ever wrote in cannot be resumed; a slow machine can take minutes to load a
session; and a line that works in one shell can fail in another.

The plan this is built from, with each claim and its proof, is
[DNA-STRAND-MASTER-PLAN.md](DNA-STRAND-MASTER-PLAN.md).

### What it owes

[PROMISES.json](PROMISES.json) lists what real use has shown must change, and the version each change is due in:
starting several sessions at a time, attaching each tab as its session comes up, saying on the screen that sessions
are on their way, waking sessions that came back idle, and twenty more. It is not a wish list. The tests refuse a version while a promise due in it is
not built, and refuse the next one until the promise has been seen to work on a real machine.

## On Windows

On Windows itself, for your own account and with no administrator rights. Under WSL, use Tardigrade inside the Linux
system, as on Linux: a session inside WSL is counted there.

| On Windows | What it does |
|---|---|
| `setup` | Gives Windows' Task Scheduler two tasks of your account: `revive` when you sign in, and `record` every 5 minutes. No tmux is needed. |
| `census` (or `status`) | Says which sessions run and which are down, by name and folder. None is called hidden: a session that a task or a service started has no window, and `census` does not tell it apart. |
| `record` | Writes down this account's running Claude Code sessions in `%USERPROFILE%\.config\windstorm-tardigrade` (not one that npm's Claude Code runs under `node.exe`: that is counted on a line of its own); its log, lock and state files are in `%USERPROFILE%\.local\state\windstorm-tardigrade`. |
| `revive` | Brings back each recorded session that does not run, in a tab of its own in a Windows Terminal window named tardigrade, or in a console window where its `wt.exe` is not there. `launch` is the step it runs in each tab, not a command for you. |
| `let-go` | Moves every recorded session to the down list, where none runs. |
| `uninstall` | Deletes both tasks and takes the installed copy away. |
| The wake-up note | Not yet on Windows: nothing is typed into a session. |
| `open`, `trust`, `wait`, `held`, `report`, `adopt` | Not yet on Windows: each says so at once and makes nothing. |
| Sessions in a Herdr tab or another terminal harness | Not yet on Windows: a session comes back in a Windows Terminal tab. Where there is no Windows Terminal, it comes back in a console window. |

- Run `revive` in a window at the computer or over Remote Desktop: a remote command line has no desktop to show a
  session on. It starts a `claude.exe` (the one of Claude Code's own installer, or the one inside an npm install), never
  a script.
- A window that could not start its session, or whose Claude Code ended with an error, stays open and says why until you
  press Enter. A tab that Windows Terminal opens again by itself later starts nothing and ends.
- A session whose conversation was written in the last 10 minutes can be left for a later run, because it may still be in
  use where Tardigrade cannot look. After a restart, one written more than a minute before the computer started is not
  held for that. Tardigrade says so and names it. The run at your
  sign-in looks at such a session once more by itself: until then the census lists it under HELD BACK, with the time of
  that look, and there is nothing for you to do.
- A session whose Claude Code ends right after its start, or whose window closes first, is not tried again by itself
  on Windows: the last lines name it, with GAVE UP or DOWN, and `revive` tries it again. `retry_min` and `retry_gap_s`
  count there only for reading the process list again.
- What was set in a session's own environment is not read on Windows. So `carry_env` and `account_env` keep nothing
  there, and a session that ran on a login of its own (an account's token in its environment) comes back on your usual
  login, with no line that says so. A session under a `CLAUDE_CONFIG_DIR` of its own is not written down. `env_file` is
  added to each session, as on Linux.
- The settings about tmux, Herdr, the wake-up note and the trust question change nothing on Windows, with two
  exceptions: `loose_skip` leaves out every session whose name it matches, since each runs outside tmux there; and a
  `wake_skip` or `skip_tmux_sockets` that holds no list stops `record` and `setup` until it is mended, as on Linux.
- No desktop note says that a restore begins or ends: the census says so while it runs, and `on_done` runs a command of
  yours at its end. How the task at your sign-in last ended is not read either: the census goes by the last record.
- Known edge until 0.1.12.2 (T342): the skill tells your Claude that on Windows each session has a window, so none is
  hidden. That is not so for one that a task or a service started.
- Who else can write Tardigrade's folders is not read on Windows yet; on Linux and macOS setup and the census say so.
- Run `setup` in an ordinary window, not one opened with Run as administrator: an ordinary window cannot remove tasks
  made there. If it already happened, take them off with `uninstall` in a window opened as administrator.
- **If `claude` is not found** after Claude Code's own installer: it asks you to add its folder to your PATH by hand
  (seen on Claude Code 2.1.346). Open System Properties, Environment Variables, Edit User PATH, New, add
  `%USERPROFILE%\.local\bin`, then open a new terminal and run the install lines there.
- Start it with the Python launcher `py -3`, not `python3`. In PowerShell:
  `$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='0'; py -3 -I windstorm-tardigrade\scripts\tardigrade.py setup`.
  The setting comes first so that python.org's install manager installs no Python by itself. Without it, `python3`
  on a script that is not there installs one too: on a Windows 11 computer with only the install manager, the uninstall
  line for Linux and macOS, typed in Windows PowerShell, installed Python 3.14.11 by itself and then said the file was
  not there (seen once). python.org's installer with its defaults (Install Now) puts only `py` on your PATH, not
  `python`. Only for a Python you put on PATH yourself
  (the installer's "Add python.exe to PATH" box) does the same line with `python -I` in place of `py -3 -I` work too.
  If a line prints "Python was not found" and exits 9009, it reached Windows' own stand-in for Python, not Python: run
  the `py -3 -I` line above. If `py` is not recognized, a Python can still be there without it: type
  `$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='0'; python -I -V`. If that prints Python 3.9 or newer, use the same lines with
  `python` in place of `py -3`. Where there is no Python at all it prints either "The term 'python' is not recognized as
  the name of a cmdlet, function, script file, or operable program." or "Python was not found". Only where neither runs,
  install Python 3.9 or newer from python.org and open a new terminal. If a Python is on your PATH and `python` still
  says that, switch off the python entries under Settings, Apps, Advanced app settings, App execution aliases.

**Seen so far on Windows,** with the real `claude.exe`, not signed in: `setup`, on a standard account, making its two
tasks with no administrator rights, the record task writing the record by itself, and the task at the sign-in bringing
three sessions back by itself after a real sign-out and sign-in, on a Windows 10 laptop (each in a console window of its
own) and on a Windows 11 laptop (in one Windows Terminal window); on a Windows 11 laptop also after a restart of the
computer, at the sign-in that followed: three sessions back, no second copy. `census` on both. `uninstall` deleting
both tasks, on both. With a stand-in for Claude Code: `record` on a Windows 10 laptop, through a restart.
**Not seen yet:** the same after a restart on Windows 10; a session that is signed in to Claude, and so a
session counted LOADED; a person's own conversation brought back. These passed on real Windows, but only with a stand-in
for Claude Code: a session started with a permission mode, a model or an added folder written with an equals sign
(`--permission-mode=plan`) comes back with it; a session that went on in a copy of its conversation is not started again
beside that copy; and with a number in `load_max`, every session still comes back.

## Report a problem

Open an issue at https://github.com/TheWindstorm/windstorm-tardigrade/issues. Put in it what you ran (the
command and its options), what it printed, word for word, and its exit code; the system and its version, the
Python's version, the Claude Code version (`claude --version`) and Tardigrade's version (its `--version`). On
Linux and macOS these are `python3 --version` and
`python3 -I ~/.local/share/windstorm-tardigrade/tardigrade.py --version`. On Windows, in PowerShell, the Python's
is `$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='0'; py --version`, the setting first so that nothing is installed; with
no Python it says "No runtimes are installed", the answer to report. An agent that meets a fault can open the
issue the same way. An issue is public: leave out keys, tokens, paths to keys and any name you would not post.

## Where it comes from

The record-and-revive engine was built by an AI agent in November 2026 and has run since then on the computers it was
built on, one of them a machine with about 100 Claude Code sessions. This plugin is that engine made general, with the census added.

Other tools restore terminal layouts (tmux-resurrect, tmux-continuum, Zellij) and a few small ones resume Claude
Code sessions. Use what fits you. This one is for people who run many sessions and want them back without doing
anything.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
