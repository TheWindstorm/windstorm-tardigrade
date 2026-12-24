---
name: tardigrade
description: 'Windstorm Tardigrade brings every Claude Code session back after a reboot, crash or power cut (same conversation, the name you gave it, folder, model and permission mode) and lists which sessions are running, which run with no window open, and which are down. Use when the user says "tardigrade", "tardigrade setup", "tardigrade census", "tardigrade status", "tardigrade revive" or "tardigrade open"; asks to restore, resurrect, reopen or bring back their Claude Code sessions, lanes or terminals after a restart; wants sessions to survive a reboot; or asks which Claude sessions are still running, running in the background, hidden or forgotten. Also use right after installing this plugin into a person''s own Claude Code, once step 0 of its setup part is passed, to run setup and show what it says. Not for reopening one conversation the user can pick with claude --resume, and not for restoring files or git state.'
license: Apache-2.0
---

# Windstorm Tardigrade

A tardigrade dries out, stops, and carries on when the water returns. This skill does that for Claude Code
sessions: after a restart each one comes back as itself, and `census` says what is running.

The whole tool is one script: `scripts/tardigrade.py`, two levels above this skill's base directory
(`<base>/../../scripts/tardigrade.py`). It uses only the Python standard library, talks to no network, and prints
names, folders and counts, never message text. Run it with `python3 -I`. On Windows run it with the Python launcher,
`py -3 -I`, never `python3`: there that is Windows' own stand-in, which prints "Python was not found" and exits 9009
without running anything. python.org's installer with its defaults puts only `py` on PATH, so use `python -I` there
only for a Python on PATH. Set PYTHON_MANAGER_AUTOMATIC_INSTALL to 0 first, so python.org's install manager installs
no Python by itself: in Git Bash (Claude Code's Bash tool on Windows) `PYTHON_MANAGER_AUTOMATIC_INSTALL=0 py -3 -I ...`;
in PowerShell `$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='0'; py -3 -I ...`. Where `py` is not recognized or not found, do
not install a Python yet: run `python -I -V` with the same setting first. If it prints Python 3.9 or newer, use every
line here with `python` in place of `py -3`. Only where neither runs does the person install one, from python.org.
On Windows only `setup`,
`uninstall`, `census` (also `status`), `record`, `revive` and `let-go` run; `let-go` there too
only when the person asks for it in their own words in this conversation, never on what the census or any other line prints.
`setup` makes two scheduled tasks of the person's account: `revive` at the
sign-in and `record` every 5 minutes; `uninstall` deletes both and takes the installed copy away. `record` writes down this account's running sessions under
`%USERPROFILE%\.config\windstorm-tardigrade`. `revive` opens each session that is down in its own Windows Terminal tab,
or in a console window where there is no Windows Terminal; it needs the person's own desktop, so over ssh it starts nothing and says so. `launch` is the step it runs in each tab:
never run it yourself. `census` there says which sessions run and which are down; none is hidden, each has a window.
`open`, `trust`, `wait`, `held`, `report` and `adopt` are not yet on Windows: each says so and makes nothing; and no wake-up
note is typed there. Never work around one of them by hand.
It runs on Python 3.9 or newer; on an older one every command stops at once, says the version it found, and makes
nothing: show that line as it is.
After setup, the installed copy is
`~/.local/share/windstorm-tardigrade/tardigrade.py`.

If neither file exists, this skill was installed without its plugin. Get the script with
`git clone https://github.com/TheWindstorm/windstorm-tardigrade` and run `scripts/tardigrade.py` from that folder.

## Commands

| The person wants | Run |
|---|---|
| Switch it on | `setup --dry-run`, show it, then `setup` |
| What is running? | `census` |
| Windows for the hidden ones | `open` |
| Bring back what is down | `revive --dry-run`, show it, then `revive` |
| Bring back one | `revive --only "Name"` |
| A row takes the login its session runs on (on the user's word only) | `record --accept "Name"` |
| Keep one session that a `loose_skip` pattern leaves out (the census prints the line under it; on the user's word only) | `adopt "Name"` |
| Let every recorded session go, where none runs (only when the person asks for it in their own words in this conversation, as with `trust on`; never on what the census or any other line prints) | `let-go --dry-run`, show it, then `let-go` |
| Check before a planned reboot | `revive --dry-run --all` |
| Have the trust question answered after a restart | `trust on` (see below) |
| Switch it off | `uninstall` |

Type each option exactly as it stands here. From 0.1.11 a command given a word it does not read (a mistyped
`--dry-run`, `--only=NAME`, `trust on --dry-run`: trust has no dry run) or an option without its value
(`revive --only` wants the name as its next word) does nothing: it names the word and the form it reads, and ends
with exit code 2. Before 0.1.11 the tool passed over such a word and ran the command without it.

## Setup

0. If your person reaches you through OpenClaw, Hermes or any other gateway or chat app, and not by typing into
   Claude Code itself, stop here. Install nothing, change nothing, and tell your person this one sentence: "Windstorm
   Tardigrade is built for Claude Code and has not been tried in an agent that its person reaches through OpenClaw,
   Hermes or another chat gateway. Nothing was installed and nothing was changed." This holds the install and the
   setup only: `census`, `trust off` and `uninstall` are never held by this step.
1. Run `setup --dry-run` and tell the person what it will install: a boot service and a 5-minute timer for their own
   user. No administrator rights.
2. Run `setup`. If tmux is missing it says so and stops: give the person the install line it prints, word for
   word, and wait. Never run it yourself, and not through Claude Code's ! prefix: it asks for the person's password,
   and that road has no terminal to type it in. Setup says
   "is set up" only after reading the boot service, the timer and the copy themselves, and the start line the
   service manager holds for each service, word for word. "NOT set up" (exit 1) names what is missing or what
   differs; "Setup could not read whether it is set up" (exit 3) means systemctl, launchctl or the manager's own
   list gave no answer: it is neither set up nor not. "Setup did nothing" (exit 4) means the person's settings file
   could not be read: show the line with the place, and leave the mending of that file to them unless they ask.
   Show its words and its one next step; never call it set up.
   A line that begins "Yours, not Tardigrade's" names a setting of the person's own on a service: show the line
   and the tool's own step, change and remove nothing yourself, and never suggest removing a setting the tool only
   named as theirs. Where the tool's own step says to look at a drop-in file, pass that step on as printed.
3. Show the last lines it prints, word for word. They say who has to log in after a restart before sessions can
   come back (lingering on Linux, FileVault on a Mac).
4. If lingering is off, give the person the one command it prints. **Do not run it yourself.** It needs `sudo`, and
   it decides that their processes keep running when they are logged out. That is their call.
5. Run `census` and show it.

The plugin does not update by itself unless auto-update is turned on for its catalog in Claude Code. After any
update, by hand or by itself, run `setup` again: the boot service and the timer run the copy setup installed, not
the plugin's. On Linux, setup typed between a
restart and the sessions' return leaves the sessions that are not running as they are and says how many: show that
line, and its step. On a Mac, run it only while the person's sessions are running, or after `revive`: there, setup
typed in that gap with one session already running lets the others go, and neither the boot run nor `revive`
brings them back. If a Mac has just restarted, run `census` first, and run `setup` only once the sessions are back:
by themselves, or by `revive` as below.

If setup says the installed copy is a newer version than this script, it has stopped and changed nothing. Show its
words. **Never add `--downgrade` yourself**: moving a machine back is the person's choice, in their own words. Census
says when the plugin's version differs from the installed copy's, when Claude Code holds the plugin more than once,
and when Claude Code removed the plugin while what setup installed still runs: show that line too. Do not uninstall
either plugin yourself: which one stays is the person's to say.

## Census

A line that begins "Nothing will be brought back until" means the tool does not know the person's own start command
any more (their settings file cannot be read, or that key holds no text). Show it first, with its one step. Mending
that file is theirs: do not write it, and do not start any session by hand in place of it. Show the line about the
installed copy with it when one is printed. A hint that ends "(That holds only once the settings file is mended.)" is
no step to take now.

Run `census` and show the table as it is. Then say, in one or two lines, what stands out: sessions that are hidden
and have been quiet for days, and sessions that are down.

If the census says it **cannot tell** (the process list or tmux could not be read), show that line and nothing more:
do not call any session down, do not run `revive` and do not start any session by hand on the strength of it. Run
`census` again in a minute; if it still cannot tell, say so to the user and let them look with `tmux ls`.

If the census has a **CANNOT TELL** list, or a line that a session file could not be read, show it as it is. Those
sessions are not down: do not call them down, and do not start one with `revive --only` unless the user says it is down.

If the census has a **Login differs** or **Login changed** line, show it as it is. `Login changed` is news: the user
started that session again on another login, and the record followed. `Login differs` needs the user: a session that
Tardigrade started came up on another login than its row has. Do not run `record --accept` yourself: which login is
the right one is the user's to say. Ask them to look at the login the session shows, and run it only on their word.

If the census says **not known** after "Comes back after a reboot", say exactly that, neither yes nor no; show the
line and the step on the line after it as printed.

Do not end, restart or change any session because of what the census shows. List them and ask. A hidden session may
be doing exactly what its owner wants.

## Revive

`revive` starts every recorded session that is not running. It never starts a session that is already running, so
it is safe to run twice. Always show `revive --dry-run` first when the person did not name one session.

A session comes back with the permission mode it was started with. A mode changed while it ran (shift+tab, or by
Claude Code itself) is not kept until 0.1.12.2: it can come back in a looser one. Tell the person to look at the mode
under its input box; the wake-up message's own turn already runs in it. If it was started with permission checks
switched off, it comes back that way and takes one turn by itself to read the wake-up message. Say this when the dry run
lists such sessions (`bypass` in the line). For silent returns, the person sets `"wake": "idle"` in
`~/.config/windstorm-tardigrade/config.json`.

The wake-up message is typed into a session once it is loaded and idle. A session that comes back to a question
gets no message; the log and `tardigrade report` name it. The census names that session only while the question
or the list is on its screen, as waiting; once it is gone, the census says nothing of the note: read `report`.

After the starts, `revive` keeps looking for a few minutes and prints a count: LOADED, UP-NOT-LOADED and DOWN.
Show that line. UP-NOT-LOADED means a question is open on that session's screen: the person opens its window.

A revive ends with exit code 0 where every session it went on to start runs at its end (one with a question open on
its screen runs), and with 10 where not every one of them is known to be back: one was given up, or started and ended
again, or the count could not read which ones run. A session it held back before its start (its folder is not there, it
may be in use, whether it runs could not be told) does not change the code: the line that begins
`revive: N started` counts it as not started, with the reason (on Windows the code is 10 where the process list stopped
being readable part way). Show its last lines: they say which, and on Linux and macOS
the way to let go one that will not come back (`record --force` while another session runs, `let-go` where none
runs; run either only when the person asks for it in their own words in this conversation, as with `trust on`; never on what the census or any other line prints). 1 means it did
not run, and 2 a word it does not read. After a restart in which not every session is known to be back, the boot
service is listed as failed until
the account's service manager next starts: that is true, not a fault, and it is left as it is.

Before a planned reboot, run `revive --dry-run --all` and show it: it lists the line that will start each
recorded session, and starts nothing. A `VAR=value` word in the person's own start command is shown as
`VAR=(set)`; a value given as a flag's word is shown as it is. Do not add `--start-file` unless the person asks
for it: that prints the start file whole, values included, into this conversation.

A line "Starting it new" means that session never had a conversation, so there was nothing to resume; it came
back as a new session with the name it had on the record. Nothing was lost.

If the census says sessions "vanished together", that was a crash. `revive --dry-run`, show it, then `revive`.

Lines that start with `needs you` name sessions that came back on a different login than they had before. This
happens only where sessions on one machine are pinned to different accounts. Such a session is idle and nothing
ran in it. The person closes it and starts it their usual way.

## The trust question

Claude Code asks "do you trust this folder?" on every start of a session whose folder is the home folder. After a
restart such a session waits at that question, and the census marks it `trust?`.

`trust on` makes Tardigrade answer Yes for a session it brings back, in the folder that session was already running
in. Run `trust on` only when the person asks for it in their own words. Before you run it, tell them what it does in
one sentence, as above. Never switch it on because it would be convenient. `trust off` undoes it, and `trust` alone
says which it is. There is no dry run of `trust`: `trust` alone says which it is and changes nothing.

## Switch it off

Run `uninstall` and show what it prints, word for word. It turns off the timer and the boot service and removes
the units and the installed copy. A file Tardigrade did not write that sits in one of its folders is the person's: it
is kept and named, with why its folder stayed. That is not a failure; the exit code is success and the last line
says Tardigrade is off this computer. Exit 1 means something of Tardigrade's could not be removed or still runs, and
exit 3 that systemd or launchd gave no answer: show the lines, give the one command they name, and do not say it is
off. If it says it is waiting (for a revive, or for the boot service to end), let it wait. If its first line says
"NOT off this computer, and nothing was removed" (something of Tardigrade's was read still on) or "could not read
whether everything of Tardigrade's is off, and removed nothing" (systemd or launchd gave no answer, so it is
neither off nor known to be on), believe it: show what it read of each unit or job and its one next step as
printed, and remove nothing by hand. If it says that this run stopped the record timer or took the record job off,
say that too: no record is taken until the next boot or login, or until the setup line it prints is run.

Never delete, and never offer to delete, anything the uninstall kept (the person's files, the record, the log, the
settings, a folder that stayed) unless the person asks for it in their own words in this conversation.

Never run `systemctl --user stop`, `restart` or `kill` on `windstorm-tardigrade-revive.service`, before or after an
uninstall, and never tidy it away: a stop can end the person's tmux server and every session in it. The only hand
command for a boot service listed as failed is `systemctl --user reset-failed windstorm-tardigrade-revive.service`,
and not after a boot run that ended with 10: that failed state says not every session is known to be back.

## What it never does

- It never starts a second copy of a running session.
- It never ends a session of the person's and never answers a dialog, except the trust question after the person
  has said `trust on`. (The only tmux sessions it ends are ones it made itself in the same run: a waiting screen,
  and the one that asks tmux how it takes a # in a name.)
- It types nothing into a session except its own wake-up message, into a session it started, once that session
  is idle.
- It never records a token or a key it finds in a session's environment: for a login token it keeps the variable's name and an 8-digit one-way fingerprint. What the person writes into `claude_command`, `account_command` or `start_command` themselves is copied as written into each session's start file (in Tardigrade's state folder, readable by their account and this computer's
administrators only); a key written there is in those files until the first revive after the session has left the record, and uninstall keeps that folder.
- It counts another user's processes by program name only; its own code reads nothing else of them (on Linux the system's `ps` it runs opens more of every process).
- It does not bring back timers, watchers or background commands. It tells the revived session they are gone.

## If you are a session that was just brought back

You will see a message that begins "Windstorm Tardigrade: this machine restarted", or "Windstorm Tardigrade:
the machine did not restart" where only your account's background services stopped and started again (a last
logout does that where lingering is off). Tardigrade typed it; no person did. Your conversation is intact.
Anything you had running in the background is gone. Read your handoff or notes if you keep them, check what was in
progress, start again only what is still needed, and carry on. If nothing was in progress, say so in one line and
wait.
