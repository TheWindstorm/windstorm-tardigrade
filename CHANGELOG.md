# Changelog

## 0.1.12 (2026-12-30)

- **Known, not built yet, due in 0.1.12.2, no later than Mon 2027-01-04 (T294, #348).** On a Mac, a revive typed
  over ssh can start sessions that cannot sign in (Claude Code says Not logged in), and the count can still call
  them LOADED. Meanwhile, on a Mac run revive at the screen, or let the boot agent bring them back after you log
  in.

- **Known, not cured yet, due in 0.1.12.2 (T374).** If you switched a session to a stricter permission mode while it ran
  (with shift+tab), it comes back in the mode it was started with, which can be a looser one, and the wake-up message's
  own turn already runs in that mode. Look at the mode under its input box before you go on; `"wake": "idle"` in the
  settings leaves that message out. The README said a mode is never made looser: that was not so. Every released version
  has the fault.
- **Known, not cured yet, due in 0.1.12.2 (T340).** On a Mac, when macOS sets its clock after a start, the record can
  stop until the next restart; a session started after that does not come back by itself. `tardigrade census` says so
  and prints the line that ends it. While sessions are coming back after a restart, wait until that is finished before
  you type `tardigrade revive`. Every released version has the fault.
- **Known, not cured yet, due in 0.1.12.2 (T341).** Not seen to happen by itself: one Ctrl-C can fail to end the wait of
  `tardigrade uninstall`, and once the wait is over it goes on and takes Tardigrade off this computer. Press Ctrl-C until
  it says "Stopped waiting". If it has already gone on, run setup again: your record and your settings are still there.
  Every released version has the fault.
- **Known, not cured yet, due in 0.1.12.2 (T339).** `tardigrade report` can say that nothing needs a person although a
  session was not started; its line "counted" gives the number. `tardigrade census` names that session under DOWN. Every
  released version that has `report` has the fault.
- **Known, not cured yet, due in 0.1.12.2 (T343).** The log and the census say when the restore after a restart began, and
  name only Tardigrade's own wait of 45 s as the reason. On a Mac nearly 3 more minutes were seen to go by before the
  program could begin, twice, on one Intel Mac with Xcode installed. Every released version has the fault.
- **Known, not cured yet, due in 0.1.12.2 (T352).** On Windows, if another program (a virus scan, a backup) has one of
  Tardigrade's own files open at the moment it is written, the restore after a restart can stop early, and some sessions
  stay down. Their conversations are kept. `tardigrade census` shows which; `tardigrade revive` brings back the rest and
  leaves the running ones alone. Seen with a planted program that held the file, never by itself.
- **Known, not cured yet, due in 0.1.12.2 (T359).** If Tardigrade's record cannot be read for an instant while its
  five-minute job runs (an error of the disk, another program that holds the file), sessions that were waiting to be
  brought back can drop off its list, without a word. Their conversations are still on your disk: `claude --resume` in the
  session's folder shows them. Every released version has this. Seen only with a planted fault, never by itself.
- **Known, not cured yet, due in 0.1.12.2 (T356).** On Windows, if another program has Tardigrade's lock open at the moment
  a restore ends or the next one begins, that next restore can start nothing. If it says that it could not make its lock,
  type `tardigrade revive` again a little later. If it says that another revive is running and none is, type it again two
  hours later, or restart the computer. Nothing is lost, and no session starts twice. Seen on real
  Windows computers with a planted program that held the lock, never by itself.
- **Known, not cured yet, due in 0.1.13 (T361).** If you type `tardigrade revive --only NAME` right after a restart, while
  the restore is about to begin, that restore finds another revive at work, starts nothing and does not look again. Let
  the restore finish first. If sessions stay down, type `tardigrade census`, then `tardigrade revive`. Released versions
  have this too.
- **Known, not cured yet, due in 0.1.12.2 (T365).** The message a revived session gets calls its timers gone. Timers set
  inside Claude Code come back with the conversation, except recurring ones that have expired, one-time ones whose time
  has passed, and those of a session left with `Exit and stop tasks`. Look at the list before you set one again. Released
  versions have this too.
- **Known, not cured yet, due in 0.1.13 (T366).** On Windows, if one small write is refused while a session nobody has
  written in yet is started, the census lists it as down although its window is open at Claude Code's first question.
  Look for its window before you type `tardigrade revive`. New in 0.1.12. Shown with a stand-in for Windows, never seen by
  itself.
- **Known, not cured yet, due in 0.1.13 (T354).** If the settings file cannot be written (a full disk, another program that
  has it open), `tardigrade uninstall` has done its work and then ends in a Python error. Make room on the disk or close
  that program, then run it once more: it finishes, and nothing of yours is lost. Released versions have this too.
- **Known, not cured yet, a fix is due in 0.1.12.2 (T345).** If the record job looks at your sessions while one is
  still closing after your /exit, that session can be listed as gone instead of ended by you, and a revive can start
  it again. If it comes back, close it again. Every released version has this. Seen only in our own tests: on a very
  busy computer, and where a hook made Claude Code close slowly.
- **New in 0.1.12, a fix is due in 0.1.13 (T264, T346).** While a session you started with `--continue` is loading
  or just closing, Tardigrade starts none of the others, because it cannot tell whether that one is already running.
  It says so. Wait a minute and type `tardigrade revive` again. If it says the same again, open that session: it may
  be waiting for your answer, and it holds the others until you give one or close it. The same holds after a
  restart, if you opened or closed such a session while the others were coming back.
- **Known, not cured yet, due in 0.1.12.2 (T342).** On Windows the skill tells your Claude that each session has a window,
  so none is hidden. That is not so for one that a task or a service started: it has no window, and `census` does not
  tell it apart. The README says it right.
- **Known, not cured yet, due in 0.1.12.2 (T110).** To report a line that Tardigrade printed or logged, put it in a file
  and send the file, never between quotes in a shell command: some lines hold backticks, a few of them around a name or a
  folder from your computer, and a shell runs what stands between backticks. Released versions have this too.
- **Known, not cured yet, due in 0.1.12.2 (T288).** `setup` and `uninstall` call a file of Tardigrade's that your account
  may not read "a file of yours, or one of Tardigrade's that was damaged", although nobody read it; the file is left as
  it is. Every released version has the fault.

- **A session that comes up late no longer ends the whole restore (T336).** While a restore tried several sessions
  again, one that came up during the wait for another one's start was counted twice, and the run ended in an error: the
  sessions behind it stayed down until somebody typed `tardigrade revive`, none got its wake-up message, and no report
  was written. It needs two or more sessions that were not up at their first look, as on a computer under load after a
  restart. Released versions from 0.1.8 to 0.1.11.1 have it. Now it is counted once and the run goes on. Found by a
  test; not seen on a person's computer.
- **A failed read of the service manager's start no longer makes the record say a finished revive has not finished
  (T234, #252).** The boot run ran, ended and wrote its marker, named by the boot id and the start of the account's
  service manager. Then `/proc` was remounted with `hidepid`, the manager's start could not be read any more, the
  marker's name was worked out again from the boot id alone, and the record said "the machine just started and this
  boot's revive has not finished". Past the boot window it would have stood still until the next reboot. Now the
  marker keeps the key it was named by. Where the manager's start cannot be read and a marker of this boot is there,
  the record says it cannot tell whether this boot's revive ran, and goes on. Every recorded session that is not
  running stays on the list a revive reads, unless its owner ended it, so nothing is moved to the down list on a guess.
  The record names them, and the census shows them in a section of their own, COULD NOT TELL, never under DOWN
  (`census --json`: `could_not_tell`). Its step is `tardigrade revive --dry-run` first, then `tardigrade revive`:
  some may be sessions their owner ended by closing them. Once the record can tell again, each goes where it belongs.
  One road is left: where an administrator hides processes from you, `tardigrade record`, typed by you, can say that
  the restore after a restart has not finished, although it has. A fix is due in 0.1.13.

- **The census's count line about the down list now equals the rows it heads (T235, #253).** It said "2 of the
  sessions under DOWN are on the down list" under three rows that each read "moved to the down list", because it left
  out a session its owner ended with /exit and a print-mode run. Now it counts every row that says it, and its step
  says what each kind takes: `revive --only NAME`, the session id for one its owner ended, and a print-mode run is
  never brought back. In `census --json`, `down_list` counts the same rows, and the new keys `down_list_exit` and
  `down_list_print` say how many of them each kind is.

- **Known, not cured yet, due in 0.1.12.2 (T327).** On Linux and a Mac, a revive that was cut off (kill -9, a crash)
  leaves its lock. If another program is later given that revive's process number, before the next restart, `revive` says
  "another revive is running (lock); nothing done" and starts nothing, and the record is not written. Look first:
  `ps -axww -o pid,etime,args | grep '[t]ardigrade.py revive'`. If it prints a line, a revive is at work: wait until it
  has ended. If it prints nothing, move the lock away:
  `mv ~/.local/state/windstorm-tardigrade/lock ~/tardigrade-lock-moved`, then run revive again. The cure comes in
  0.1.12.2.
- **A session started with `--permission-mode=plan` no longer comes back in the mode "default" (T322).** Written with an
  equals sign, the permission mode, `--model=`, `--effort=` and `--add-dir=` were lost, and nothing said so. Now both
  forms are read, the last one counts, as in Claude Code, and every `--add-dir` comes back, not only the first. Seen on
  a stock Ubuntu machine with Claude Code 2.1.355: 0.1.11.1 recorded the session as "default" and started it again
  without its added folder. Its screen still came back in plan mode, because Claude Code keeps the mode of a
  conversation it resumes; a session with no conversation yet, which is started new, has only the start line.
- **On Windows, a session the run at your sign-in holds back is no longer listed as DOWN while that run is to look at it
  again (T325).** The census said "Every start is done" with starts still to come, and gave the step that takes such a
  session off the record. Now it is HELD BACK, with the time of the next look and "Nothing to do until then". The record's
  line and the run's own last line say the same. Once that run has gone, or the time it named has gone by, they are DOWN
  with the steps as before. The fault was seen on a real Windows 11.
- **On Windows, a lock that a revive left behind no longer counts as held because another program has its process number
  (T326).** Windows soon gives a number out again. A revive that was ended before it was done (its window closed, a sign-out)
  left its lock; once any other program had its number, each later revive before the next restart said "another revive is
  running" and brought nothing back, the record was not written any more, and uninstall waited. Now the lock and the
  progress file hold the time that process was made too. Where whether it still runs cannot be told, Tardigrade says so
  and starts nothing. Found by reading.
- **On Windows, a revive with `load_max` in the settings no longer ends before its first start (T330).** Python on Windows
  reads no load, and the revive stopped with an error there. Now the setting holds nothing back on Windows. It is off
  unless you set it. Found by reading.
- **On Windows, a revive keeps the start of this boot before it writes anything by it (T237).** Only the record did, and
  after a restart the run at your sign-in is at work first. Where Windows set its clock right meanwhile, that run's lock
  read as one left from before the restart, and a revive typed then could have started a second copy.
- **The census no longer calls the installed copy "not there" when something is there (T158).** Where the file at its
  place was emptied, or is a file or folder of yours, the census said "is not there (run setup)", and setup refused that
  step. Now it says what is there is not a copy it knows, and gives the step that works: move it out of the way, then run
  setup. Where the file cannot be opened it says "cannot tell", with the reason. Found on a Mac.
- **On a Mac, the step for a failed record run is a command a Mac has (T83).** It named `journalctl`. Now it is
  `tail` on the file launchd writes that run's words into. Found on a Mac.
- **A setup that launchd stopped part way is no longer called "made by an older version" (T83).** After the next login the
  census could not read what that setup had written, and gave a wrong reason. Now it names both ways that can be. The
  step, run setup again, was right and stays. Found on a Mac.
- **You are told that Claude Code does not update this plugin by itself (T320).** Claude Code leaves auto-update off for
  a catalog you add. The README's install steps now say so, with the one step that switches it on, and the census says
  which it is: on, off, or could not be read (`census --json`: `plugin.updates`). It names a setting that switches
  updates off for every catalog. Where a company's settings for Claude Code bear on updates, it says "could not be read"
  and names the file. Tardigrade never turns the switch itself.
- **On Windows, where `py` is not there, the words have you try `python` before you install one (T321).** Seen on three
  computers with a real Python and no `py`: the README and the skill sent the person to install a Python they had.
- **On Windows the census no longer calls a session down that stands at Claude Code's first question (T318).** Seen on a
  real Windows 11: Tardigrade had started a session nobody had ever written in, it stood at that question on the
  screen, and the census said it was down. Now it is counted and listed as UP, NOT LOADED, with the step: look at its
  window, do not start it a second time. `census --json` has it as `up_not_loaded`. A revive read this right before,
  too, and starts no second copy.
- **The record no longer says that the boot run "has not run yet" while that run is at work (T319).** It says that the
  run is at work and has not finished. Seen on the same Windows 11 at a sign-in; on Linux the line had the same fault.
- **A session whose conversation Claude Code copied keeps the name it had (T317).** Claude Code can copy a session's
  conversation and go on in the copy, for example at its question about a session that belongs to another account; the
  copy is then named "... (Branch)". Seen on one machine: 26 of 111 live sessions had lost their names that way, and
  the record held the lost name. Now the record keeps the name from before beside it, the census says so with the step
  (`/rename` and that name), and a revive starts the session with it. A branch you made yourself, whose original still
  runs, is left as it is. Where the conversation cannot be read, the record says so once and keeps no other name.
- **A session that goes on in a copy of its conversation is not started again beside the copy (T323).** Where three or
  more sessions, and more than half of them, were copied so between two records, each in another place than before
  (outside tmux, on Windows, or in another tmux session), the originals counted as vanished together, and a revive
  started each beside its running copy. Read in the code and seen in the test world, not on a machine. Now such an
  original goes to the down list with the copy's name, a revive that runs before the next record leaves it too, and
  `revive --only` with its id brings it back.
- **A revived session keeps the name it showed: the wake-up note no longer becomes its name (T289, #341).** Seen on a
  Linux machine with many sessions: of 23 sessions revived with the note, the 4 whose conversation held no title each
  took a new name after the restart, 3 of them the note's opening words. A conversation with no title can take its next
  message as its name, and after a restart that message is the note. Such a session is now started with the name it
  showed (`--name`, one word whatever it holds). Claude Code then writes that name as the session's own title, so
  from then on the session shows it as a name of its own, as if you had given it, where before it had none. The cost:
  Claude Code no longer picks a title for it by itself (read on one machine's 108 signed-in sessions; not yet seen
  after a revive); `/rename` still works. A session with a title, the person's or Claude Code's own, is left as it
  was. Where the conversation cannot be read, no name is passed and the log says so, with the step.
- **An older copy of Tardigrade no longer spoils what a newer one wrote (T170, #183).** Two copies of different
  versions can act on one record: the installed one, and an old clone or a plugin that was not updated. The record
  now keeps the newest version that ever wrote it. A copy older than that goes on, so a restart always brings the sessions back, and
  says in its first line which version wrote the record and the one step: run setup from the newer copy. It keeps
  every field it does not know, and writes its start files and its report beside the newer copy's, not over them.
  `trust on`, `trust off` and `let-go` change nothing from such a copy. A record that cannot be read is never written
  over, and the line says so with the step. Setup from the older version stops where the
  newer one is installed; where it is not, it says the same line, goes on, and leaves the newer one as the newest. Only
  `setup --downgrade` makes the older one the newest. Copies older than 0.1.12 cannot
  be changed: after an update run setup, and keep one copy of the tool.
- **On Windows, `setup` makes sessions come back by themselves (T239, #266).** It makes two scheduled tasks for your
  account alone, with no administrator rights: one starts `revive` about 45 seconds after you sign in, one writes down
  every 5 minutes which sessions run. It says "is set up" only after it has read both back from Task Scheduler. It
  stops, with nothing made, where the Python it would name is the program that opens the Microsoft Store, is older than
  3.9 or gives no answer, and where a task of the same name is not Tardigrade's. A session the sign-in run held back,
  because it may be in use, gets one more look when its ten minutes are over. Sessions inside WSL are not in these
  tasks: where you have a Linux there, setup prints the one step for them. Seen on Windows 10 and 11: both tasks made and
  read back, and the one at the sign-in bringing sessions back after a real sign-out and sign-in; on
  Windows 11 also after a restart of the computer.
- **The README and the skill say part by part what works on Windows and what does not yet (T242, #269).** `setup`,
  `uninstall`, `census`, `record`, `revive` and `let-go` run there. `open`, `trust`, `wait`, `report` and `adopt`, the
  wake-up note and sessions in another terminal harness do not yet: each of those commands says so and makes nothing.
  The README also says what to do where `claude` is not found after its installer on Windows.
- **No command line Tardigrade builds on Windows hides its text (T249, #286).** Microsoft Defender can end a command
  at its launch when it carries encoded text that it decodes and runs. Tardigrade starts plain programs with plain
  words only: your Python, Task Scheduler's own tool, Windows Terminal and `claude.exe`; and, only where you set `on_done`, your own line through
  `cmd.exe`. A test reads every line the Windows version builds. Seen on a Windows 10 laptop: Defender's own log held no
  find and no block.
- **On Windows, `census` says what is running and what is down (T241, #268).** Each session of your account by name and
  folder, from the same reads as `record`. Where the process list cannot be read it says it cannot tell and calls none
  down. A session still waiting at the trust question in your home folder is marked `trust?`. Sessions inside WSL are
  counted by Tardigrade inside that Linux. `let-go`, the step that census, record and revive can name, runs there too.
- **On Windows, `uninstall` takes away what `setup` made (T240, #267).** It deletes the two scheduled tasks and reads
  each gone before it removes any file, then removes the installed copy. Where a task is still there or could not be
  read, it removes no file, says which task it deleted, and does not say that Tardigrade is off. Other tasks and your own files stay, and your files
  in its folders are named. Sessions that run are not touched; one that Tardigrade brought back keeps a small file open
  until it ends, and uninstall says where.
  A task made by a run with administrator rights (such as a terminal run as administrator) cannot be deleted from an
  ordinary one: Windows says "Access is denied.", and uninstall says so with the step that works (uninstall in a
  terminal run as administrator; on an account that is not an administrator, the names of the tasks to delete in Task
  Scheduler). Setup in the same case says to run uninstall there, then setup in an ordinary terminal. Seen in a Windows
  11 virtual machine at administrator level over ssh, not in a window opened at the screen.
- **On Windows, `revive` brings sessions back (T238, #265).** Each recorded session that does not run comes back in
  a tab of its own, in a Windows Terminal window named tardigrade, or in a console window where its `wt.exe`
  is not there: same conversation, folder, model and permission mode. Windows Terminal is given only the tool's own words and
  the session's id, so a name or a folder with a ";" in it starts that session and nothing else. The count LOADED,
  UP-NOT-LOADED and DOWN is read from session files. It needs your own desktop: over a remote command line it starts
  nothing and says so. A session whose conversation was written in the last 10 minutes can be left for a later run, because it may be running where the tool cannot look. After a restart that does not
  hold back one written more than a minute before the computer started. A session that Claude Code's own files say is
  open in a Claude Code the tool is not allowed to read is never started a second time, at any age. The line that
  begins `revive: N started` counts each session held back, with its reason and, for this one, in how many minutes to run revive again;
  `on_done` is given their number as `{not_started}` (on every system). A script
  such as `claude.cmd` is not started (it runs through cmd.exe, which reads the words a second time): where npm installed
  Claude Code, the `claude.exe` inside that install is. No wake-up note is typed on Windows. Seen so far with the real
  Windows Terminal and the real `claude.exe`, not signed in: on Windows 11 after a real restart and a real sign-out,
  and on Windows 10 (which has no Windows Terminal) after a real sign-out, each started by a task of the test's own;
  and on both, started by setup's own task at the sign-in, after a real sign-out; on Windows 11 also after a restart of
  the computer. Not seen yet: that on Windows 10, and a session signed in to Claude.

- **Words: the plugin does not update by itself (T176, #319).** The README and the skill now say so: unless
  auto-update is turned on for its catalog, you update it yourself, and after any update setup is run, because the
  boot service and the timer run the copy setup installed.

- **Known, not built yet, due in 0.1.13 (T299, T300).** A boot run that starts later than the boot window brings
  nothing back, and a session a boot run gave up or did not reach is not tried again by itself during that boot.
  The step for both is `tardigrade revive`.
- **Known, not built yet, due in 0.1.13 (T305).** On Linux and macOS a session started by hand in the very moment a
  revive reads the running sessions, before it has its session file, may not be seen, and a second copy may start.
  After a revive, look at the census, and close a second copy of the same session if it ever shows one.
- **Known, not built yet, due in 0.1.12.2.** When tmux itself refuses to start a session, Tardigrade tries again and
  the session is not lost, but it says the session "ended at once" when none was ever made. 0.1.12.2 gives tmux's own
  reason.

- **A correction to 0.1.11's T118 (#127).** Its row said Claude Code 2.1.332 was the version read when raw U+2028
  characters were counted in a conversation file. The lines themselves say 2.1.330 wrote them.

- **A revive says it is watching as soon as a session it started waits, and then watches for the whole time it names
  (T257, #309; T218, #224).** Seen in the suite under load: when the starts took long, the run ended with no
  "watching" line, or printed it after a give-up, and the watch after the last start was cut short. Now the line
  comes when a session first waits, the end of the starts prints the clock time the watch ends ("until 03:41:12 at
  the latest"), the census names that time while the run watches, and the run keeps it.

- **A waiting screen left without its mark is known as Tardigrade's, and its step brings its session back (T247,
  #281).** Seen on a real Mac running 0.1.9: one session stood about two days at its waiting screen ("The restore
  that was bringing it back has stopped"). The mark that tells a revive the screen is its own was not on it, so every
  try read the screen as someone's busy program; the record then moved the session to the down list, which a plain
  revive does not read; and the screen's own step, a bare `tardigrade revive`, is "not found" in a shell. Now a pane
  whose own process is this tool's waiting program, for the session whose id it waits for, is that session's screen
  with or without the mark. The census names it under WAITING, STOPPED, also from the down list, with the command on
  a line of its own; the screen prints that same command; the record never moves to the down list a session whose
  screen stands; and `tardigrade revive` and `revive --only` start it once, in that place. A program of the same file
  name anywhere else is never taken for a screen.

- **The README says how to get git on each system it names, and on Windows before the catalog add (T230, #240).** It
  gave the line for a stock Ubuntu desktop only. Now it gives Fedora's too, says a Mac's line is not seen yet, and
  says that on Windows Claude Code's `claude plugin marketplace add` fails without Git, in its own words ("Failed to
  clone marketplace repository: Command 'git' not found or is in an unsafe location"), with the one next step: install
  Git for Windows from git-scm.com yourself, then run the catalog add in a new terminal. Seen on a lab Windows 11
  seat with no Git, and again on a lab Windows seat whose state was read clean before the walk. The README also names
  what the install line itself says then ("No marketplace by that name has been added"), which does not speak of Git:
  typed on a real Windows 10 and a real Windows 11 with Git left off the PATH.

- **On Windows the README and the skill lead with `py -3 -I`, with the install manager's setting first (T250).**
  python.org's installer with its defaults (Install Now) puts only `py` on the PATH, so the README's own line,
  `python -I`, reached Windows' stand-in for Python ("Python was not found", exit 9009), and its step for that
  (install from python.org, open a new terminal, switch off the aliases) could not help. Now both lead with
  `py -3 -I`, name `python -I` only for a Python on PATH, and set PYTHON_MANAGER_AUTOMATIC_INSTALL to 0 first, so
  python.org's install manager installs no Python by itself: the README in PowerShell's form, the skill in Git
  Bash's and PowerShell's, each shell named. The words for a Python older than 3.9 on Windows give the same:
  `py -3 --version` with the setting, `python --version` only for a Python on PATH. Seen on a Windows 11 Pro desktop.

- **The census reads whether a boot run will come from the boot service, the record timer and the installed copy (on a
  Mac, both launchd jobs), never from the setting `auto_revive`; the record and `let-go` read the same where that setting
  is off or missing (T232, #245).** That
  setting is setup's own mark that it installed the boot service, and the boot run never reads it. Where a settings
  file written anew lacked it while the boot service was installed, the census said "NO (run setup)", and after a
  boot run that failed the record moved the sessions it was holding to the down list. Where whether the boot run is
  installed cannot be read, the record is skipped (a skipped record loses nothing; the next one reads again), and the
  census and `let-go` say it could not be read.
- **Changed wording (T232).** With the boot service not installed, the census's NO now names what is missing, as it
  already did with the setting on. Uninstall's line about `auto_revive` no longer says that the line keeps a record
  made by hand from waiting for a boot revive: from 0.1.12 the boot service, the timer and the copy decide that, so
  that reason no longer holds. The line now says the setting is setup's own mark and that a setup after this sets it
  again.
- **Where other accounts' processes are hidden from this account (/proc mounted with any `hidepid` value but 0 or
  off, ptraceable included; this account not in its group), the census no longer counts them as none (T216,
  #222).** There another account's Claude processes are simply absent from this account's process list, so the old
  count read 0 and the text census left its line out. Now `census --json` gives `other_users` null with the reason
  in the new key `other_users_why` (empty where the count is read), and the text census says in one line that other
  accounts' processes are hidden on this computer and are not counted. Mount options that cannot be read count the
  same way; the last /proc mount decides; root, and an account in the mount's group, are counted as before.
- **A conversation a running Claude Code holds is never started a second time when that session's own file gives no
  session id that can be used (T226, #236).** Seen with the id planted as a number (Claude Code writes text) and the
  session moved out of its recorded tmux session: the record moved its row to the down list while it ran, and
  `revive --only` started a second copy of the same conversation beside it. An id given as a list ended a revive in a
  traceback. Now a file whose id is missing, empty or not text is read like a file that could not be read: the row
  the record holds for that session stands in, found by the id the process was started with (`--resume`, `-r` or,
  new, `--session-id`) or by its tmux session. Where it cannot be matched to a row, it may be any recorded session,
  wherever that was last seen: the record keeps every recorded session not seen running, the census lists them under
  CANNOT TELL and never under DOWN, and no revive starts them beside it, `--only` and the boot run included, until
  that process ends or its file gives its id. Each revive reads this again just before each start. A Claude Code
  started with `--continue` (or `-c`), or with `--resume` and no id, that has no session file yet counts the same:
  Claude Code chooses its conversation itself, and which one cannot be read until its file is written; before, it
  was read as holding none, and a revive started a second copy beside it. The census names the process that holds
  these rows back and gives their own step: once it ends, or its file gives its id, `tardigrade revive` starts
  them (`census --json`: `cannot_tell_held_by`).
- **A recorded session whose folder cannot be reached is never started in another folder (T171, #184).** Up to now
  a session whose folder was not a folder at that moment was started in the home folder, and no line said so: a
  folder on an external volume that was not mounted yet after a restart was taken for one that is gone. Now there
  are three answers. The folder is there: as before. It is not there: the session is not started, and its line names
  the folder, says it is not there and gives the step. It could not be read, or it lies under a mount point where
  nothing is mounted now: the session is not started, and its line says the folder could not be reached and names
  the mount point, never that it is gone. The mount point is read from what the record notes for each running
  session's folder, from /etc/fstab, and from where volumes are usually mounted (/Volumes, /media, /run/media,
  /mnt). Revive reads this before each start; the start file's `cd` ends the start rather than going on elsewhere.
  The census says the same under DOWN (`census --json`: `folder_why`), the session stays on the list a revive
  reads, and a later revive starts it once its folder is there. Under a language setting that is not UTF-8, a
  folder whose name holds characters outside ASCII is said to be one that could not be reached, and is no longer
  started in the home folder (T117's own cure, the folder found under that setting, is still to come).
- **Changed since 0.1.11.1: one Claude Code that cannot be read can keep your other sessions waiting (T261, T226).** In
  0.1.11.1, a Claude Code of yours whose own session file could not be read, and that already ran when a revive began,
  kept no session down. It may be any of your sessions, and starting that one a second time costs work, so a revive now
  starts nothing beside it. The revive and the census name its process; once it ends, or its file can be read again,
  `tardigrade revive` starts the rest. One that was started by the id of another session holds nothing back.
- **Changed wording (T226).** The CANNOT TELL section and a revive's skip line no longer say "last seen outside
  tmux", and the skip line no longer offers `revive --only <id>` as a way past it. Both, and the record's line about
  rows it keeps, now say the running Claude Code "holds a conversation that could not be read", with the process and
  why.
- **A Claude Code of your account that runs under another HOME no longer holds your sessions back (T244, #275).** Since
  T226, a Claude started with `--continue` (or `--resume` with no id) that has no session file yet counts as one that
  may be about to take any recorded conversation, so a revive starts nothing beside it and the record holds every
  row. A Claude run with another HOME keeps its files, and the conversations it can take, under that HOME, so
  Tardigrade never found its file and held everything for as long as it ran. Seen in this repository's own test run,
  where a real session started with `-c`, and the stand-ins of a second test run, held the test worlds' rows. Now Tardigrade reads HOME and
  `CLAUDE_CONFIG_DIR` from each of your Claude processes' environment, and one under another HOME with no
  `CLAUDE_CONFIG_DIR` is not a session of yours. Its HOME is compared, never kept or printed. One whose environment
  cannot be read still counts as "cannot tell". On a Mac, where the environment is read through `ps`, a `HOME=` in a
  command's arguments is not taken as its HOME, and two HOMEs read, or a HOME of yours that holds a blank, make no
  Claude "under another HOME".
- **On a Mac no word of a command's arguments is read as its environment (T245, #277).** On a Mac Tardigrade reads a
  Claude process's environment through `ps`, which prints the command's arguments first. A session started with a
  prompt holding `CLAUDE_CODE_CHILD_SESSION=` read as a child of another session and got no row, so it would not
  have come back after a restart; a token's name in a prompt gave a wrong login, and `CLAUDE_CONFIG_DIR=` pointed
  the session-file read elsewhere. Now the arguments are read alone too and taken off the front, and every value
  comes from the environment alone; where the two reads do not agree, the environment counts as not read. Linux
  was not affected. Seen on a Mac on 2026-12-23, with stand-ins for Claude Code.
- **The test suite runs on Windows, and every push runs it there (T243, #270).** CI has a job on windows-2025 with
  native Python 3.9 and 3.14, PYTHONUTF8 and PYTHONIOENCODING taken away first, as on a person's Windows. The suite
  imported nowhere but Linux and macOS: it asked for the account's number and for SIGHUP, which Windows does not
  have, and for /tmp. Now it imports there, uses the system's temporary folder, and its loud stand-ins are .cmd
  files. The run's home is moved by USERPROFILE too, which is where Python on Windows reads the home (it never reads
  HOME there); the run's first test reads both on every system, and the guard stops, before its setUp, any test that
  would start with the home outside the suite's own folder. A test that cannot run on Windows is marked with its
  reason, and on Windows no test starts a child by a bare program name. The gate counts what passed, what was marked
  as not run here and what failed; run_whole is green only when the three add up, and its green line says them.
  This row changes the tests only.

## 0.1.11.1 (2026-12-15)

- **Before 0.1.11.1, a start that reached its window late could start a second copy of a session already running
  somewhere else; 0.1.11.1 checks first and starts nothing beside it (T261, #315).** A revive checks that a session
  is down before it starts it, but its start runs later, in the session's own window. When the session was started
  by hand in that time, two copies of one session ran at once. The start file now asks, right before it starts
  Claude Code, whether any running Claude Code holds the session's id, and starts Claude Code only on a plain no.
  When the session runs, the window says where and starts nothing. When the answer cannot be read (the process list
  could not be read, four tries in a few seconds, or a running Claude Code of yours that could not be read or
  placed and began after revive decided the start, or whose begin could not be read), nothing starts, and revive
  and census say so, with the next step.
  Such a Claude Code that was already running when revive decided keeps no session down, as in 0.1.11. The check
  is the running copy's own `held` command, so the start file and the check are always the same version. Where
  revive found tmux through `TMUX_TMPDIR` alone, the check is handed that folder too; Claude Code is not.
- **The release gate at a patch (T262).** At a version such as 0.1.11.1, rows of the version it patches that are not
  yet proven on a real machine are named, not refused; they are refused at the next version that is not a patch of
  it, as before. Every other row is asked as before.

Known: 34 rows of 0.1.11 are not yet proven on a real machine. This patch names them and leaves them owed to 0.1.12.

Known: where tmux gives no answer, a GAVE UP line can name a reason that is not the one (#315; due 0.1.12).

## 0.1.11 (2026-12-08)

This version is about two things: the way back in after a restart, and that every line the tool prints says only
what it read. Each item names its row in [PROMISES.json](PROMISES.json) and its issue. Every row due in this version
has a test, and the tests ran on Python 3.9, 3.13 and 3.14.

### The record

- **Before 0.1.11, a record that could not be read was taken for no sessions, and the next record could write over
  the good copy beside it; 0.1.11 says it could not be read and changes nothing (T142, #156).** Reading the record
  has three answers: read, not there, could not be read. The census, a revive (the boot run and a dry run too) and
  `let-go` say why it could not be read, start nothing and write nothing. Where the copy beside it reads, the line
  says how many sessions that copy holds and from when, and gives the commands that put it back. The tool never
  runs them itself.
- **Before 0.1.11, one session whose Claude Code file gave a value of an unexpected kind could stop a restart from
  bringing back any session; 0.1.11 leaves that one out, says so, and brings back the rest (T140, #154).** A record
  never writes a row the tool cannot use. A running session whose Claude Code file gives no session id as text is not
  written down, and the tool says so in one line, at most once an hour. The census says so every time it runs.
  The tool never guesses a folder.
- **Every file the tool writes whole is written to a new file, flushed to disk, then put in place of the old one
  (T146, #162; T140, T158).** This covers the record and its copy, the settings, the lock, the start files, the
  reports, the markers, the installed copy and the service files. A write the system refuses leaves the old file
  as it was. On Windows the folder itself cannot be flushed, so that step is skipped there by design.
- **One lock is held from a record's read to its write (T168, #181)**, whether the write comes from the timer, a
  `record` you type, a revive writing a row from the down list, or `let-go`.
- **A session whose own file cannot be read keeps its row as it was**, marked with when it could not be read. The
  rest of the record is still written (T54, #59).
- **A row's account is never changed or emptied without a log line** saying what it was and what it is now, and the
  census names the change (T57, #63).
- **Every record names the version that wrote it (T72, #78).**
- **A session a revive was starting stays on the list a revive reads** until it is seen running, ended by its owner,
  replaced, or let go (T103, #111).
- **Under DOWN, "last seen" counts from the last record that saw the session running (T105, #113).**
- **No line names a step that does nothing (T112, #120).** `record --force` typed where no session runs keeps the
  record and says so. Letting every recorded session go is its own command, `tardigrade let-go`, never a flag of
  `record`.
- **Sessions that ended with your account's service manager, and not by your hand, are not let go by the record
  job (T152, #152).**

### Coming back after a restart or a login

- **On Linux with lingering off, sessions come back at your first login after a restart, whenever it comes (T137,
  #147).** The boot window is counted from the start of your account's service manager wherever that start can be
  read.
- **A login that starts your account's service manager anew brings back what the record holds, as after a restart
  (T149, #150).** The wake-up note never says "this machine restarted" when it did not.
- **On Linux, setup typed between a restart and the sessions' return no longer keeps them from coming back, and no
  longer lets them go (T153, #163).** On a Mac, still run setup while your sessions are running.
- **A session Tardigrade started whose Claude Code is still running at a last logout no longer leaves your
  account's service manager listed as failed (T154, #164).** Its shell ends once Claude Code has returned. A session
  whose Claude Code had already ended keeps its shell, as before, and that shell still leaves the service manager
  listed as failed until your next login (seen with 0.1.11, stand-in sessions).
- **A revive that finds the lock of a run that did not finish names a cause only where it can tell one (T155,
  #165).** A boot run that a logout ends says so in the log.
- **Where the record job is skipped because this boot's revive has not run, the census header says so (T150,
  #148).** It gives since when, why, and the one step that ends it.
- **When this machine started is read, or said to be unreadable with why, never made up (T202, #199).** On a Mac,
  sysctl is called by its full path. Where the start cannot be read, `record`, `revive` and `let-go` do nothing,
  say so and end with exit 3.
- **Setup never says it is set up while the machine's start cannot be read (T203, #200).**

### Revive

- **A command given a word it does not read does nothing, names the word, and ends with exit code 2 (T156,
  #166).** In 0.1.10.4 a mistyped `--dry-run` with `revive` started the sessions for real, and `revive --only` with
  no name started every session that was down.
- **The exit code of a revive says whether every session is back (T121, #131).** 0 means all are back, and 10
  means not every session is known to be back. The README and the skill name each code.
- **A revive stopped part way, then run again, starts each session at most once (T85, #92).**
- **A revive never starts a second copy of a session from a shell that is no longer that session's pane (T198,
  #195).**
- **`tardigrade revive --only NAME` finds a session of the down list too (T104, #112).** It either starts the
  session or says in one line why not, with the one next step.
- **A revive whose lock the system refuses ends in the tool's own words, never a traceback (T160, #167).** For a
  full disk it says there is no space left there.
- **No wake-up note is typed while a choice list is open on the screen (T182, #206).**
- **`tardigrade report` never says "failed to start" of a session that runs (T209, #214).**
- **What a program the tool starts gets from your environment is named (T88, #95).** The tmux server a revive
  starts gets a set of variables chosen by name. The sessions get your environment through your own shell's start.

### Names, tmux, and what other programs write

- **Every tmux call of the tool's own carries `-u` (T109, #117)**, so tmux is read whole in a shell set to
  `LC_ALL=C` and from the timer and the boot service.
- **The tool never ends on a character it did not write (T114, #122):** a folder's name, a session's name, a line of
  a transcript or of another program's output.
- **A line is cut at the line feed alone (T118, #127)**, so a line that holds U+2028 or NEL is read whole.
- **A session whose tmux name holds a backslash or a dollar sign comes back once, under the name it had (T116, #124;
  T199, #196).** How tmux keeps such a name is asked of a tmux server of Tardigrade's own, which runs nothing of
  yours (T200, #197).
- **No argument handed to tmux ends a tmux command early, and no target names another session (T131, #141).**
- **Under a tmux setting that ends sessions with no window attached, the session the tool makes to ask tmux lives
  until its answer is read (T148, #159).** Your setting and your sessions are not changed.
- **On a Mac, a window's line reaches osascript as an argument, never inside the script's text (T126, #134).**
- **A line written to a reader that has stopped reading still ends with the exit code it promises (T208, #205).**
  You get at most one line on stderr and never a traceback.

### Setup, uninstall and the installed copy

- **Setup from a script older than the installed copy stops and changes nothing (T51, #55).** It moves a machine
  down only with `setup --downgrade`, which is the person's choice. The census and the boot report name a Claude
  Code plugin whose version differs from the installed copy's (T99, #106).
- **The census and setup say yes for the installed copy only where it is the copy setup wrote, read whole (T158,
  #169).**
- **Setup decides by what is on the disk and in systemd or launchd now, and reads back what a boot revive needs
  before it says "set up" (T91, #98).**
- **On Linux, where the user manager cannot be reached, setup stops before its first write (T95, #102).** It says
  what systemd answered, that nothing was installed, and the one next step. On a Mac, where this account is not
  logged in at the screen, it does the same (T83, #90). Row T134 (#144) holds the walk of that step.
- **On a Mac, a job is taken off and read gone before it is loaded again (T107, #115).**
- **The service files name a Python that no update of something else takes away (T101, #109).**
- **Setup writes your config.json only when a value changes (T96, #103).**
- **Reading the settings has three answers, and the settings last read whole stay in use (T143, #157).** What is
  said of an older installed copy is said only where it is known (T167, #180).
- **Uninstall reads each step's answer (removed, not there, or could not be removed) and leaves the home as setup
  found it (T59, #65; T73, #79; T82, #89).** It removes the empty folders setup made, deepest first. Its last lines
  say what a later setup does with each kept thing (T92, #99).
- **A command that only reads, and every dry run, leaves the disk as it was (T81, #88; T125, #133).**
- **The boot service and the timer go on until this tool's own `uninstall` (T60, #66).** Nothing setup writes names a
  path inside a plugin cache version folder (T100, #108).
- **A file in one of the tool's folders that does not begin as the tool's own files do is named as not known to be
  the tool's, never as yours (T147, #158).**
- **Every marker the tool keeps is readable by your account and this computer's administrators only (T69, #75).**

### The census

- **A missing history file is said as not there, never as could not be read (T89, #96).**
- **The census says Herdr is not running only from Herdr's own answer, or says what was read and when (T94,
  #101).**
- **A `VAR=value` word in a start line is shown as `VAR=(set)` (T106, #114).**
- **The census reads how the boot service's last run ended (T159, #170).**
- **The line for the claude runs not counted as sessions says what was read of them, never who started them
  (T165, #178).**

### Windows

- **On Windows, every command but `--version` and help stops with "Windows is not supported yet" and makes nothing
  (T185, #207).** Use WSL instead. Output there is set to UTF-8 first (T191, #210), and the command named for
  Windows is `python`, or `py -3`, never `python3` (T192, #211). Every file of the repository keeps LF line ends
  (T190, #209).

### The texts

- **The README's first 20 lines say Tardigrade is built for a person's own Claude Code (T205, #202).** The README,
  the plugin and the skill say a session comes back with the name you gave it (T186, #208).
- **The README has a "Report a problem" section (T194, #213).**
- **Where a text of ours says who can read a file, it says "your account and this computer's administrators"
  (T193, #212).**
- **The install lines for tmux and git are given for each system, typed in a terminal of your own (T174, #187;
  T177, #189).** A clone line's "is not a commit!" warning is said to be only a warning (T90, #97).
- **The README names Python 3.9 as the lowest version (T58, #64), its status line names the script's version (T63,
  #69), and the repository's own catalog entry stays pinned to the newest release (T64, #70).**

### CI and the suite

- **Every CI job names its runner image, and each head is run once (T61, #67).** The validator step fails when it
  cannot run (T62, #68).
- **What decides that a run is green sits outside the test process (T108, #116).** A proven line counts for the gate
  only when nothing is owed on it (T111, #119).
- **The suite signals a process only after showing it is the test's own (T86, #93; T113, #121)**, and the guard's
  remaining parts are in place (T87, #94).

### Not in this version

Rows moved to 0.1.12 are listed there in [PROMISES.json](PROMISES.json). These include T56, T70, T135 and T136,
which the README names as known edges.

## 0.1.10.4 (2026-11-30)

- **After a boot run that came too late, your own revive lets the record go on (T138).** Where the boot service
  ran on a machine that had been up for longer than `boot_window_min` (40 minutes), it did nothing, and from then
  on the record job was skipped for the rest of that start, also after a revive by hand: a session started in
  that time was not recorded, while the census said "the next record takes it". Seen on 2026-11-26 on a stock
  Ubuntu 24.04 virtual machine (systemd 255) with this version's work before the change: 5 record runs skipped in
  24 minutes, 2 of them after a revive by hand. Now a revive by hand that is no dry run, has no `--only` and
  reaches its report outside that window counts as this boot's revive, and the next record writes. It does not
  count inside the window, where the boot run is still to come, and never over a record file that is not whole:
  then the run says in one line that it is not counted as this boot's revive, the record job stays skipped and
  that file is left as it is. While the record waits, the census says that it waits, and the step,
  `tardigrade revive`: of a session that is not on the record, and over sessions started new under a new id.
- **Two limits of lingering off, said where setup and the README say who has to log in.** Until 0.1.11 the boot
  window is counted from the machine's start and not from your login: after a first login later than 40 minutes,
  nothing comes back by itself, and the step is `tardigrade revive`. On a Mac the gate's line was seen at a
  direct run of the boot gate on a Mac up 100 hours (2026-11-26, macOS 27, no restart made); the boot job's own
  run at a late login was not seen, and the step after it was not typed on a Mac in that state. And with
  lingering off the sessions that came back by themselves end soon after your last login on the machine ends,
  unless something you started in a login is still running, and the next login brings nothing back. The step
  is `tardigrade revive`, first at that login, before you start another session: once one is running,
  Tardigrade can take the ended ones as closed by you within a few minutes, and revive then no longer brings
  them back. After that no command of this version brings them back (read in the code; `revive` and
  `revive --only` with the name and with the session id were typed, and none did); the census still lists
  them under DOWN with their folders. When sessions end this way, the system lists your account's service
  manager as failed until your next login. Lingering on keeps the sessions. Seen on 2026-11-26 on that
  virtual machine, lingering off, stand-in sessions throughout: with nothing else of the account running,
  the sessions were gone 15 s after the last login ended, and what was still running of them at the end of
  the service manager's stop time was killed; a command a login had left running kept them until it ended,
  and a session started by hand in a tmux server of its own kept them too; the step typed before another
  session was started brought back what the logout had ended (three accounts), and in one of them they then
  stayed over the next logout (watched for three minutes, seen once); typed after a record run with one
  session of the person's own running, it brought nothing back (two trials); where three sessions, all of
  the record, had ended at one logout, it brought all three back even then (seen once). Not seen: three or
  more ended sessions that are half of the record or less; how long sessions brought back by the typed step
  stay; a real Claude Code session in any of this.
- **When to run setup again after an update, said in the README and in the skill.** While your sessions are
  running, or after `tardigrade revive`; never between a restart and their return. Until 0.1.11, setup typed
  in that gap with one session of yours already running lets the others go, and neither the boot run nor
  revive brings them back: seen once on 2026-11-26 on that virtual machine, lingering off, stand-in sessions.
  Not seen: setup typed there with no session running.
- **Type each option exactly as the skill's table shows it (T156, #166).** This version passes over a word
  after the command that it does not read, and runs the command without it. So a mistyped `--dry-run` with
  `revive` starts the sessions for real (with `record`, `open`, `setup` and `uninstall` the same is read in the
  code), `trust on --dry-run` switches trust answering on (`trust` has no dry run), and `revive --only` with no
  name after it, or `revive --only=NAME`, starts every session that is down, not one. Seen on 2026-11-26 with
  stand-in sessions, not on a machine. Row T156 is due in 0.1.11: there the command names the word, does nothing
  and ends with exit 2.
- **A home folder whose path holds a space, and every other path a service file reads in its own way (T132).** Up
  to 0.1.10.3 setup wrote two paths into its two service files as they stood: the Python that ran setup, and its
  installed copy, which lies under the home folder. A service file reads some characters in its own way, so a path
  that holds one of them was not read as one whole value. In a home folder whose path holds a space, the boot
  service and the timer did not start Tardigrade, while setup said it was set up and the census said sessions come
  back by themselves. Seen with 0.1.10.3 on a stock Ubuntu 24.04 virtual machine (systemd 255). Now setup writes
  each of the two paths so that the service manager holds it as one whole value. The same start lines, placed by
  hand in unit files on stock virtual machines with systemd 237, 239, 245 and 249 (Ubuntu 18.04, AlmaLinux 8.10,
  Ubuntu 20.04 and 22.04), were held by each manager as on 255, and the record service started there with each
  path whole; setup itself was not run on those four.
- **A path the service file cannot carry is refused before the first write.** On Linux that is a Python whose
  path holds a double quote, an apostrophe, a backslash or a dollar sign: the service manager's start line has no
  way to hold one of these in a program's own path. On Linux and on a Mac it is a Python or a home folder whose
  path holds a control character (a line break or the like). Setup says so in one line that names what it found,
  gives the command that runs it with another Python, and installs nothing: no file is written. Where the path
  holds a backtick, a dollar sign before a parenthesis, or a character a line breaks on or a terminal acts on, the
  line shows the path changed (a question mark for each) and says so. The tool's older lines that show a path
  show it as it stands (T135, due 0.1.11).
- **Setup and the census read back what the service manager holds.** "Enabled" and "active" say that a service is
  there, not what it would start. From this version on, "is set up" and "Comes back after a reboot: yes" are said
  only after the service manager's own list of each service's start line has been asked (over its bus, with
  `busctl`) and is, word for word, what setup wrote. What setup wrote is its own record in the settings
  (`service_python`, `service_script`), never what the terminal that asks happens to have as its home or its Python.
  If the manager holds something else: "NOT set up" (exit 1), and the census says NO. Where the reload that setup
  asks of the manager after writing the files did not answer 0, setup says that too, and the step is to run setup
  again. If the list cannot be asked (no `busctl`, or no answer in 10 seconds): "could not read" (setup: exit 3),
  with one step by which you see it yourself. A setup made by an older version kept no record: after the update the
  census says "could not be read" and that the step is to run setup again, except where the older service file's
  line holds only plain words, which every reader takes alike.
  The census reads the boot service as the service manager holds it. A service file damaged after that (seen once:
  one cut short inside its start line) still reads as yes until the service manager reads its files again, at the
  latest at the next restart; that restart brought nothing back, and the census then said no. Run setup again after
  anything has touched those files. A setup that ends in an error while it writes its copy (seen: a setup stopped by
  a file-size limit) can leave a cut copy that the census still reads as yes, before and after a restart that brings
  nothing back; after any setup that did not end with its set-up line, run setup again. A disk that is full at a
  restart (seen: the disk that holds the state folder, with no block free) lets the boot run end before it brings
  anything back, and the census still reads yes; free space there, then run `tardigrade revive`. All three were seen
  on 2026-11-26 on a stock Linux virtual machine with stand-in sessions.
- **What is yours on a service is named as yours, and left as it is.** A drop-in file of your own on one of the two
  services is never changed, and never a fault. Environment entries of your own are named by the variable's name
  only, never a value (a value may be a password). A start line of your own beside the one setup wrote is counted,
  never shown, and Tardigrade stays set up as long as the manager's list holds setup's own line once, as written
  and first. If a drop-in of your own changes that (setup's line gone, changed, held twice or not first), setup says
  "NOT set up" and that the file is yours; it does not send you to uninstall. It says what to do (change or remove
  a drop-in that is not meant, then run setup again), and gives the service manager's own listing of that service
  and its drop-in files (`systemctl --user cat` and the service's name) as the last thing on a line of its own;
  the census does the same. The census says NO only where it read that setup's line is not held, or held changed.
  That NO is more than it read: the list differs, and what the held line starts was not read. It errs to the
  safe side (T136, due 0.1.11).
  Where the line is held as written, only not once and first, it says "not known", neither yes nor no, and names
  the place or the count: Tardigrade read the manager's list, not what the service then does. Recorded on stock
  virtual machines with systemd 237, 239, 245, 249 and 255, with drop-in files of made-up values: each manager's
  answers had the same form.
- **On a Mac** the two launchd files hold each argument as a string of its own, and no path stands in a line a shell
  reads. Where launchd answers and this version does not find a job's arguments in its answer, setup and the census
  say so, and the step is to tell the maintainer that line and the macOS version, not to log in at the Mac's screen.
- The line that says how to switch lingering on gives the account's name as one shell word, and takes it from the
  account itself, not from the terminal's variables.
- Where systemctl gives no answer, the step "log out and in" stood beside the words "this login has no systemd user
  manager to ask". On a virtual machine one was running and the shell could not reach it, so the words now say
  that: "this shell cannot reach the systemd user manager" (T133). The step itself has not been walked (T134,
  due 0.1.11).
- The README's count of tests was behind in 0.1.10, 0.1.10.1 and 0.1.10.2 (119 written; 130, 132 and 133 ran), and
  on this version's branch until this change (139 written). It is the number of tests again, and a test holds it.

## 0.1.10.3 (2026-11-27)

- **A # in a name or a folder no longer changes what comes back.** tmux reads a # in a session's name, a pane's
  title and a folder as the start of one of its own formats. Up to 0.1.10.2 Tardigrade handed these to tmux as they
  stood on its record. A session that ran in a tmux session whose name holds a # before certain letters, or two # in
  a row, was not brought back after a restart: the revive gave up and left a tmux session under a changed name
  (laneork for lane#Work), while the other sessions came back. A session in a folder with a # came back in its own
  folder, but tmux held a changed folder for its tmux session; and the waiting screen's title, made from the
  session's own name, was changed the same way. Seen with 0.1.10.2 and tmux 3.4 in a test with stand-in sessions:
  three of ten sessions not brought back. Now each of these is handed over so that tmux holds it letter for letter,
  and such a session comes back as itself: under its own tmux name, in its folder, its own name in the title. The
  folder goes over with each # doubled, which tmux gives back as one (every tmux tried reads a folder that way: 2.6,
  2.7, 3.0a, 3.2a, 3.4, 3.7c and 3.8). For a name and a title it depends on the tmux: 2.6 leaves them as they stand,
  2.7 and later read them. Tardigrade knows no versions; it asks the tmux it finds. Once in a run, and only when a
  name or a title with a # is to be handed over, it makes one tmux session of its own under a made-up name (tmux
  then shows it as tardigrade-asks-# or tardigrade-asks-##; it holds a sleep that ends by itself), reads back what
  tmux holds, and ends that session. Like a waiting screen, it is a tmux session of Tardigrade's own making, in the
  same run; it ends no other. If tmux cannot be asked (a tmux session of that made-up name is already there, which
  is left alone; tmux made no session, with its own words if it said any, and else that it said nothing, gave no
  answer in 30 seconds or could not be run; tmux held the name as something else), a session whose tmux name holds a
  # is not started under a guessed name: its line says NOT STARTED and which of the three, the run asks again at
  each try, and the other sessions come back. If the run gives up on it, its give-up line points to the README's
  edge on starts that failed, which says how one such session is brought back by hand. A title never stops a start:
  with no answer it goes over without its #. A run with no # in any name, title or folder asks nothing and does what
  0.1.10.2 did. Seen with this version and stand-in sessions, in its six new tests: on tmux 3.4 in the whole suite
  on a Linux workstation, and once each on stock virtual machines with tmux 2.6 (Ubuntu 18.04, with Python 3.8 added
  from that release's own archive), tmux 2.7 (AlmaLinux 8.10, Python 3.9) and tmux 3.0a (Ubuntu 20.04, Python 3.8).
  They also run on every push with the whole suite, on the tmux of the test image (package 3.6a-2ubuntu0.2 when this
  was written, which answers "tmux 3.6" when asked for its version). The first push of this version's line ran the
  suite there four times, and one of the eight runs of the two tests that walk every place was red: everything those
  tests read of Tardigrade had held, and the test's own control, which comes after, waited 40 seconds for a sign
  from tmux that did not come. The control was changed (in the test only: the client that asks tmux now stays until
  the sign is there), and on the next push eight of eight were green. Three of the six tests hold what comes back
  and what is said when tmux cannot be asked; a fourth walks each of the three causes, and a fifth a start that
  fails for a cause of its own once tmux could be asked. And through a real restart of a stock Ubuntu 24.04 virtual
  machine (tmux 3.4), with seven stand-in sessions, a # in a tmux name, a folder or their own name: the boot
  service's own run of this version brought back seven of seven as they were, each once and in its own folder, where
  0.1.10.2 in the same world brought back four of seven; and seven of seven again on a machine where 0.1.10.2 was
  set up first, this version set up over it, 0.1.10.2 over that and this version once more, the seven sessions
  running through all of it. When the session it asked with was the only one on that tmux server, tmux ends the
  server with it, and a start that reaches the server just then fails (tmux 3.4 alone: in 2 of 300 tries in one
  trial and in 1 of 300 in another; and once in this version's own test run): Tardigrade waits until that server is
  gone, 3 seconds at most. A sixth test holds that with a stand-in whose server takes a second and a half to end.
  Not seen: a real Claude Code session with such a name; a Mac; a tmux that answers no call at all. Found on the way
  and not changed here: a revive in which a start failed still ends with exit code 0 in this version (T121, due
  0.1.11). Nothing else changed. Still on 0.1.10.2 and met it? Give that tmux session a name without a # while it
  runs, and from the next record on it comes back (the README of 0.1.10.2 has the line) (T119).

## 0.1.10.2 (2026-11-25)

- **One folder with an odd name no longer stops every session from coming back.** Up to 0.1.10.1, when one recorded
  session was in a folder whose name is not UTF-8 (a name written long ago in another encoding), the revive after a
  restart ended in an error before it started anything: no session came back, the ones in ordinary folders
  included, and census ended in the same error. Seen with 0.1.10.1 and stand-in sessions on a stock Ubuntu 24.04
  virtual machine through a real restart: 0 of 3 back by the boot service and 0 of 3 by hand, each time with
  "UnicodeEncodeError" and the words "surrogates not allowed". Now such a name ends no command: on the screen and in
  the log its odd byte is written as a backslash form, every other session comes back, and that session too, in its
  own folder (seen with this version on the same machine through a real restart: 3 of 3 back, the boot
  service ending with success, census listing all three). On a Mac's own disk such a folder cannot be made
  (macOS 27, APFS: "Illegal byte sequence"). Whether Claude Code itself can be in such a folder: version 2.1.332,
  not signed in, refused to start in one (seen once each: at its screen, and in print mode); one that was
  running when its folder was renamed to such a name kept running there (seen once, at its first screen). Not
  seen: a signed-in session in such a folder, and whether Claude Code records that folder for it. A process
  that is no session, with such a byte in its command line, ended nothing (3 of 3 sessions back). Nothing else
  changed. Still on 0.1.10.1 and met it? A session in an ordinary folder comes back by its name, one at a time:

      tardigrade revive --only "Name"

  Not cured by this version, due in 0.1.11 (T114): a session whose recorded NAME holds half of an emoji (a lone
  surrogate) still ends a revive, and no session comes back (seen in a test with stand-in sessions, not on a real
  machine); odd characters in other names and in what other programs print are not read yet either (T115).
  Found while this version was tried, and not cured by it either: a session in a tmux session whose name holds a
  backslash is not brought back, while the others are (T116; seen on a stock virtual machine with tmux 3.4); and
  under a language setting that is not UTF-8, a session whose folder name holds a character outside ASCII comes
  back in the home folder, not its own (T117; seen in a test with a made locale, not on a real machine; 0.1.10.1
  brought back none there). And a session ended with /exit, then resumed, whose every line after that holds the
  character U+2028 as it is, is skipped by the revive as ended by its owner; a tmux session name that holds
  U+2028 or NEL comes back cut at it (T118; seen with stand-in sessions and planted lines on a stock virtual
  machine; that Claude Code writes the character as it is was counted in two real conversation files). The
  README's known edges say what helps.

## 0.1.10.1 (2026-11-24)

- **Census no longer says "comes back after a reboot: yes" when nothing would.** Up to 0.1.10 the answer was read from
  the setting and lingering alone, never from the boot service: with the boot service off, its units gone or the
  installed copy missing (an uninstall cut part way, a service switched off by hand, a home copied without its units)
  census still said "yes, by itself" (seen on 0.1.10 in a scratch home holding only the setting). It now reads the
  installed copy, the boot service (enabled) and the record timer (active), on a Mac both launchd jobs (loaded), at
  that moment: NO names what is missing and says to run setup; "could not be read" when systemctl or launchctl gives
  no answer, never yes, with the step to take (Linux: log out and in; Mac: log in at the screen; then setup again). Setup's "is set up" is the same read, made as its last act: exit 0 only when it passes, 1
  with what is missing, 3 when it could not be read (T93).

## 0.1.10 (2026-11-24)

- **Set up under a wide-open umask? Run setup again.** Up to 0.1.9, setup started with umask 000 (as some job runners
  start every job) made the installed copy and the three units at mode 666 and the folders it created at 777
  (`~/.local/share/windstorm-tardigrade`, `~/.config/systemd/user`, `~/.local/state` and the folders above them it had
  to make). The boot service runs that copy as you, so another account that could reach those folders could have
  changed what runs at your next boot (seen in a scratch home on 0.1.9; no separate notice for 0.1.9, since it takes
  that umask AND a home another account can enter). From 0.1.10 the tool adds 022 to whatever umask it is given, and
  setup takes group and other write off its own copy, units and install folder when an earlier run left them open
  (T80).
- **The folders above are named, not changed.** A file is only as closed as the folders above it. Setup, the boot run
  and census walk every folder from your home down to each thing of Tardigrade's that runs or decides what runs (the
  copy, the units, the settings folder, and the state folder where the start files are written). A folder it cannot
  know it made, whose mode bits and group members let another account reach it and write it, is named in a numbered
  line with the one command that closes it (`chmod go-w <folder>`); census repeats it until it is closed. A folder of
  your own private group with nobody else in it is not named. A folder another account owns is named with its owner
  and no command. What is read is the mode bits and the groups' members; access lists are not read. Seen on a stock
  Linux machine, and on two Macs in test accounts. On macOS 27, logged in at the screen: setup (exit 0), census and
  uninstall. On macOS 13, with no login at the screen: setup stopped (exit 1, launchd took no job), and census and
  uninstall ran. On both, the walk named nothing at a home of 700 and named a folder opened to the group every Mac
  account is in; an open launch agents' folder was not steered (T80).
- **Only what Tardigrade wrote.** Setup, revive and uninstall overwrite or remove only files Tardigrade wrote, known by
  their own marks (seen on 0.1.9 in a scratch home: setup wrote over a person's own `tardigrade.py`, uninstall removed
  it and a person's `__pycache__` folder whole, a revive removed a person's folder named `lock` and a person's file in
  the start-file folder). Setup now stops, names the file and installs nothing; a folder named `lock` holding something
  else stops a revive, which says so; nothing deletes a folder whole any more (T79).
- **Uninstall goes to its end.** A file of yours in one of Tardigrade's folders no longer makes it a failure: everything
  of Tardigrade's goes, what stayed is named as yours with why each folder stayed, the exit code is success, and the
  last line says Tardigrade is off this computer. 0.1.9's README said, for the settings, record and log, "to remove them
  as well, delete `~/.config/windstorm-tardigrade` and `~/.local/state/windstorm-tardigrade` afterwards". That would
  take a file of yours in them too, so from 0.1.10 what stayed is yours, to keep or delete after you look inside, and
  no folder is offered for deleting whole (T79).
- **`TARDIGRADE_TESTING` alone changes nothing.** The test behaviour (shorter waits, stand-in facts) now takes the
  setting AND a marker file the test suite writes in the scratch home it made. With the setting alone, a run says on
  its first line that it found the setting and ignored it. The repository's `environment.json` lists every environment
  setting the tool reads, as a person's, a fact from the host, or a test setting; a test holds the list to the code (T78).
- The README's clone line names the release tag, and a test reads every clone line (T76). Nothing Tardigrade shows or
  runs removes the plugin catalog, which would uninstall every plugin from it (T77). The test suite runs under the
  skill family's clock shift at 0, 1, 7 and 30 days ahead before each tag; the tool has no clock offset of its own (T75).
- Moved to 0.1.11, to cut 0.1.10 small for T80: T12, T14, T19, T27, T30, T32, T47, T51, T54, T56, T57, T58, T59, T60,
  T61, T62, T63, T64, T69, T70, T71, T72, T73 and T74. The known edges of 0.1.9 for T47, T54, T56, T57 and T70 hold
  until 0.1.11.

## 0.1.9 (2026-11-23)

- **If you installed through the plugin system** (`claude plugin install`) at 0.1.8 or 0.1.8.1, you may still be
  running that version. The plugin's manifest (`.claude-plugin/plugin.json`) said 0.1.7 in 0.1.8, 0.1.8.1 and
  0.1.8.2, and Claude Code keys a plugin's folder on that label. Seen on a stock Ubuntu VM with Claude Code 2.1.330:
  installed at 0.1.8, then `claude plugin marketplace update` and `claude plugin update` said "already at the
  latest version (0.1.7)" and kept 0.1.8's script, so running setup again installed 0.1.8 again. From 0.1.9 the
  manifest says the script's version, and the suite fails when they differ (T50); with the label changed, `claude
  plugin update` was seen to update. Then run setup again: it refreshes the copy the services run.
- **A read that failed is "cannot tell", never "nothing runs"** (T52, T53, T55; seen in a probe on 0.1.8.2, each read
  made to fail in turn). In every earlier version a process-list read that failed or timed out came back as an empty
  list. Then:
  - a restore could start a second copy of a session that was already running, for example one started by hand;
  - census said "Running: 0 ... down: N" while those sessions ran;
  - when tmux's pane list failed, record rewrote where each session lives.
  Now a restore starts nothing in a pass whose read failed and reads again at the next. Census and `report` say they
  cannot tell and give no counts. A restore's count and `on_done` say "unknown". The record is kept as it was.
  A stale tmux socket left after a reboot still counts as no panes. Only the tmux servers the record depends on count:
  each recorded session's, tmux's default, `loose_socket` and `tsv_socket`. A record skipped for an hour or more is
  named by census ("RECORD NOT WRITTEN since ..."). A restore whose first read keeps failing for `retry_min` starts
  nothing; this boot's report and `on_done` say so (`TARDIGRADE_CANNOT_TELL`). Each start is decided on a read taken right before
  it: with `load_max` set, the load wait now comes before that read, not after it, so a session started by hand during
  the wait is seen, not started again (T52, found in a trace on a loaded machine).
- Known edge until 0.1.10 (T54): a running session whose own session file cannot be read, and that was not started
  with `--resume` of a recorded id, is counted by record as ended, so the next restart does not bring it back.
- Known edge until 0.1.10 (T56): with Claude Code installed through npm at 2.1.112 or older (run by node), a session
  started by hand cannot be seen as running until it has loaded, and a restore can start a second copy of it. Update
  Claude Code (2.1.113 and later ship the native program); start nothing by hand while a restore runs. The occasional
  G4.4 failure in CI was this window, seen through the test's stand-in: the suite now starts its stand-in so that it
  is named "claude" from its first instant, as the native program is.
- Known edge until 0.1.10 (T57): a session started on an account has been seen to lose its label from its record
  row, so the next restart started it on the machine's own login without a word. After starting such a session, check
  that its line in `revive --dry-run --all` ends in `[account NAME]`.
- Not in 0.1.9, moved by the skills' department head: T12, T14, T19, T27, T30 and T32 to 0.1.10 (the checks before a
  planned reboot), T11, T16 and T22 to 0.1.11. What you can meet before then is in the README: a session moved
  between logins at a restart, a session started with a login token in its environment, a variable set by hand,
  and sessions that come back with no window.

- Known edge (T41, G1.15; fix due in 0.1.10, T47): of a process in a `skip_cwd_prefix` folder, Tardigrade's own
  code reads only its folder. On Linux the system's `ps`, which it runs for the process list, opens more of every
  process on the machine (environment and arguments too; seen with strace, procps-ng 4.0.4) and passes back only
  process id, parent, user, state and program name.

## 0.1.8.2 (2026-11-22)
A fix to how a session is started at boot (G2.49, T48). **0.1.8 and 0.1.8.1 did not bring sessions back on a Linux
machine whose service `PATH` lacks the folder Claude Code installs into** (`~/.local/bin` for its own installer), when
no shell startup file adds that folder: every start said "claude: command not found". A stock Ubuntu machine is
such a machine. Since 0.1.8 each start at boot replaces its waiting screen through `tmux respawn-pane`, and tmux gives
that pane the `PATH` of whoever asks, which was the boot service. Now that pane gets the same clean environment as a
new one. Its `PATH` is the `path` setting exactly as written, or, with none, a standard `PATH` plus `~/.local/bin`
first and then every other whole folder of the `PATH` of whoever runs the restore (at boot: the boot service), so a
session never has less than before.

One more change, from the same line: with no `path` setting, a session started in a new pane (not one replacing a
waiting screen) also gains those other folders now. Before, a new pane had the standard `PATH` plus `~/.local/bin`
only. The default still comes first, so nothing is lost; a `revive` typed by hand passes on the folders of the shell
it is typed in.

Note added 2026-11-22, after the release: the plugin manifests of 0.1.8, 0.1.8.1 and 0.1.8.2 named an older version
(0.1.7). Claude Code keys an installed plugin on that label, so for a plugin install `claude plugin update` reported
"already at the latest version" and kept the old script. Corrected on main on 2026-11-22: the manifest now says
0.1.8.2. The tagged commit v0.1.8.2 itself still carries the old label; the script is the same.

Note added 2026-11-23, a known edge of 0.1.8.x found in a probe: a failed read of the process list came back as an
empty list. On a machine so loaded that `ps` fails or does not answer within 30 s, census can then report running
sessions as down, and a restore can start a second copy of a session that was started by hand meanwhile; with
`load_max` set, a session started by hand during a restore's load wait can also be started again. Fixed in 0.1.9
(T52, T53). Until then: start nothing by hand while a restore runs, and check with your terminal multiplexer
(`tmux ls`) before believing "down".

## 0.1.8.1 (2026-11-22)
A fix to what 0.1.8 counts as a session (G1.14, T40). A `claude -p` run, which Claude Code marks "interactive"
in its status file, was written down as a session when it ran in a terminal or a tmux pane, and a restart could
have started it again as an interactive session. Now a print-mode run, a run through an SDK, a process whose
input is not a terminal, and a process started inside another Claude session are never recorded, listed or
started; they are counted as helpers. "Inside another session" means a claude among its parents below the tmux
pane, Herdr, terminal window, editor or ssh login it lives in: a session in a Herdr server or a terminal that
someone opened from a Claude session is still a session.

Known edge: after upgrading on a machine where no session is running, look at the census before the next
reboot. A record that finds no live session keeps the record before it, so a print-mode run that 0.1.8 wrote
down can stay on it, and a reboot would start it. With any session running, the next record clears such a
row by itself (it moves to the down list, which is never started). 0.1.9 adds a guard (T43).

## 0.1.8 (2026-11-22)
Built from DNA Strand Master Plan 1.8, from the lessons of the first real reboot with 98 sessions (`PROMISES.json`
T1 to T21, T24) and four found on real machines while getting ready for the next ones (T25, T26, and two inside
T13). Every row due in 0.1.8 is built and named in the plan next to its test.

The first minutes after a reboot:

- **A start that is a little late is looked after at once** (G2.44), not at the next retry round 60 s later. On a
  Mac, the first start after login waits on the network for its login and missed the first look.
- **Several sessions start at a time** (G2.34): at most `starts_at_once` (default 4) started and not yet seen up.
  Each start is still decided on its own, right before it, with a fresh process list.
- **A waiting screen holds each place from the first minute** (G4.4). Each session to be started gets its tmux
  session at once, holding a small program (not a shell) that says the session is coming back, how many are back,
  and not to start it by hand. It takes no input. Its Claude replaces it in the same pane. A restore that stopped
  says so on the screen, and `census` counts what it left as "waiting, stopped" (G4.9).
- **Herdr tabs are attached at the start, and tried again in every pass** (G4.3). A workspace that is gone is
  made again under its old label, never focused (G4.5), and the tab it comes with is used, not left blank (G4.7).
  `revive --only` says what it did about the tab (G4.8).
- **The boot run says when it began and why** (G5.8): how long after boot the user's services came up, then its
  own wait, now the setting `boot_wait_s` (default 45 s). **`report`** prints the last restore's timeline (G3.8).
- **While a restore runs, census says so** (G3.6), with a desktop note and a Herdr notification at its start and
  end. With **`on_done`** set, a command of yours is run with the counts when it ends (G2.38).

What comes back:

- **Every start flag** (G2.39): `--plugin-dir`, `--settings`, `--name` and the rest, word for word. 0.1.7 carried
  only the permission mode, model, effort and added folders. A flag that cannot be carried is named in the log;
  README lists them. On macOS the argument list is now read from the kernel, so an argument with spaces stays one.
  **Visible change:** a session started with `--remote-control` now comes back with Remote Control on; 0.1.7
  brought it back without. The log says so the first time a record sees it. `--settings`, `--mcp-config` and
  `--agents` are carried as file paths only, never as inline JSON, and a value with the shape of a key or token
  is never carried.
- **The record, the table, the progress file and the log are yours only** (G2.42): files 0600, Tardigrade's
  folders 0700. They hold start flags word for word, and a Mac's home is open to other users by default.
- **A session its owner ended with `/exit` stays ended** (G2.36), and is not counted in a crash. Claude Code
  2.1.330 often writes no `/exit` into the conversation (seen on two real machines), so the end of its prompt
  history is read too, for the sessions on the record only. Of what a person typed there, only the time and
  whether it is exactly `/exit` or `/quit` is kept, and nothing of it is logged or shown. If the history cannot be
  read, nobody is taken as ended by it, and the log says so.
- **`census` marks as "started by hand" only what was** (G3.7). On a real machine it marked two sessions that share
  a name, and sessions the restore itself had started new under a new id. Now a session in a tmux session the
  restore made, or with any id coming back under its name, is never marked. While a restore is still watching
  sessions that are all back, `census` says so instead of speaking of others on their way.
- **`on_done` hands on "needs you" as its own count** (G2.38), `{needs_you}`, not as `failed`: on a real Mac a clean
  restore with one session on another login was handed on as one failure. The record's copy (`lanes.json.prev`) is
  0600 like the record (G2.42), and `uninstall` leaves no compiled copy behind.
- **A lane started new under a new id is not listed as down** (G3.16). On a real Mac, `census` said "down: 14"
  for a clean restore until the next record; now it lists those lanes as started new, with both ids.
- **A session with no conversation is started new even when it is slow to say so** (G2.43). On a Mac whose
  start fetches a login first, 0.1.7 counted such a session up, then lost it.
- **A pinned session keeps its account label** (G2.41): the start file sets it, so a login wrapper need not.
- **Tab and workspace labels** from Herdr, the record before, or the `tsv_path` table (G5.6).

The wake-up note:

- **Per session, in its own words, spaced** (G2.37): `wake_names`, `wake_skip`, `wake_text`, and at most
  `notes_per_min` a minute (default 6). It says when /tmp was emptied. It is typed only into an empty input box; a
  dim placeholder in the box counts as empty (found on a real machine before any reboot).
- **Never beside a usage or limit notice** (G2.40), whatever its form. 0.1.7 missed Claude Code's "Usage limit
  reached ... /usage-credits" notice under an empty box and would have typed its note there (found on two real
  machines before any reboot).
- **Never into a conversation that ended on a usage limit, and a note held for the reset is named** (G2.45).
  On a real reboot, 0.1.7's note went into two sessions at their weekly limit; Claude Code held it, to run by
  itself at the reset about 9 hours later. A session at its limit that has not met it in its own conversation is
  not covered by the first part; the second part tells you its note is waiting ("note queued until the reset").
  And a limit belongs to the login: once a note just typed on a login meets the limit (limit words that appear
  after it; an old limit reply in a conversation or on a resumed screen holds only its own session), no other session on that login gets a note in that
  run. A `wake_text` that reads like a limit notice is refused (setup names the words; the default note is used), so many sessions sharing one login do not all run stale notes at once at the reset.

A name is not an identity:

- **`revive --only NAME` refuses a name two sessions carry** (G2.35) and lists them with their ids.
- **census lists names more than one session carries** (G3.7), and marks a session started by hand while its
  namesake was coming back.
- **census names each running session that will not come back, and why** (G3.12).
- **PROMISES.json**: twenty-four lessons from the first real reboot with 98 sessions, twelve of them from the agent
  that ran that machine, each with the version it is due in, and one lesson declined with its reason. Five tests
  (class `Promises`) refuse a version while a promise due in it is not built. No change to the script.
- README and plan: what that reboot proved, and what it did badly.

## 0.1.7 (2026-11-21)
Built from DNA Strand Master Plan 1.7. The fleet this skill came from is moving to it from its own restore kit;
this release is that kit's author's list of everything the kit does.

- **Nothing but the start command is on a command line** (G2.19). A command line is visible to every `pkill -f`.
  0.1.6 passed the wake-up message as an argument. Now each session's shell is started with "read this file", and
  the file, readable by you only, holds the settings and the start line.
- **The wake-up message is typed** (G2.2, G2.20), once Claude Code reports the session loaded and idle and its
  screen shows no question. A session that comes back to a question gets no message. A login is checked before
  anything is typed (G2.11).
- **A count after the starts** (G2.24): LOADED, UP-NOT-LOADED and DOWN, the last two by name. Loaded means Claude
  Code has written the session's own file, not that a process is up.
- **Sessions that vanish together stay on the record** (G1.11): more than half at once, and at least three, is a
  crash. They stay revivable for 12 hours.
- **A permission mode comes back word for word, never looser** (G2.14). This was already so; now a test says it.
- **For machines with their own ways**: `account_env` + `account_command` (a session pinned to an account starts
  through its wrapper, G2.15), `start_command` (G2.16), `env_file` (G2.17), `carry_env` (G2.18), `loose_socket`,
  `loose_prefix`, `loose_skip` (G1.9), `tsv_path` (G1.10), `load_max` (G2.23).
- **`revive --dry-run --all`** (G2.21): the exact start line of every recorded session, before a planned reboot.
- **Mac: who has to log in** (G5.3). Setup and the census now say that the boot agent runs only when you are
  logged in at the Mac's screen, and name the case of a Mac that logs in by itself as another user.
- **Herdr tab re-attach has a test** (G4.2), with a stand-in for the `herdr` command.
- `trust_wait_min` is now `watch_min`; the old name still works.

Found in review by the kit's author, before any machine ran this version:

- **The trust answer could have pressed keys into another dialog** (G2.25). 0.1.6 looked for the question anywhere
  on the screen. A resumed session redraws its old conversation, which can quote that dialog, and the keys would
  have gone to whatever dialog was really open. Now only the dialog at the foot of the screen counts, nothing is
  sent when a usage or limit dialog is near, and the screen is read again right before Enter. If you switched
  `trust on` under 0.1.6, update.
- **A machine's own tmux server** (G2.26): `tmux_conf`, or `server_command` for a server that has to be started
  a special way. The server now also gets the `env_file`'s variables.
- **An `env_file` no longer carries the starting shell's own variables** (folder, user id, terminal), and each
  start file ends by changing to the session's own folder (G2.27).
- **One process list per pass** (G2.28), for machines with thousands of processes.

Found by the first real reboot on this version (a Linux laptop, seven sessions):

- **Sessions that were up waited while another start was retried** (G2.29). Two sessions could not be started, and
  for the 25 minutes of retries nobody looked at the five that were up: no trust answer, no note, no Herdr tab.
  Now the sessions that are up are looked after in every pass.
- **A second restart during a revive no longer blocks the next one** (G2.31). The lock that keeps two revives
  apart outlived a reboot, and for two hours the next boot would have brought nothing back. The lock now says
  which boot and process took it. Found by reading the code before the second reboot, not by losing sessions.
- **A session nobody ever wrote in cannot be resumed** (G2.30). Claude Code keeps no conversation for it and says
  "No conversation found". Such a session now comes back as a new one with the same name, folder and flags.

## 0.1.6 (2026-11-21)
Built from DNA Strand Master Plan 1.6.

- **`trust on` / `trust off`** (G2.12, G2.13, G5.5): an opt-in. With it on, when a session Tardigrade brings back is
  asked "do you trust this folder?" for the folder it was already running in, Tardigrade answers Yes and logs it. It
  keeps looking for the question for up to 15 minutes after a boot, because a slow machine asks late. Off by default:
  without it Tardigrade still answers nothing.

## 0.1.5 (2026-11-21)
Built from DNA Strand Master Plan 1.5.

- **census marks a session parked at "trust this folder?"** as `trust?` and counts it as waiting (G3.5). Claude Code
  asks this on every start of a session in your home folder; such a session has not loaded and would otherwise look
  as if it were only slow.

## 0.1.4 (2026-11-21)
Built from DNA Strand Master Plan 1.4. Also found by the Mac.

- **A session that is still loading is running, not down** (G1.8). On a slow machine just after boot Claude Code
  can take minutes to load a session. 0.1.3 called it "down" for that time, and a record taken then would have
  dropped it from the list. The census now shows it as "starting" and the record keeps it.
- README and plan say what the Mac reboot proved.

## 0.1.3 (2026-11-21)
Built from DNA Strand Master Plan 1.3. Found by a real reboot of a Mac.

- **Machines where the `claude` command supplies the login token** (common on a Mac reached over ssh): 0.1.2
  refused to start any session that carried a token, so on such a machine it brought back nothing. Now sessions start
  through your own shell and command as before, and each one's login is checked afterwards against an 8-digit
  one-way fingerprint (G2.8).
- **Sessions pinned to different accounts** come back silent and are checked before anything can run on the wrong
  account (G2.11).
- **setup on a Mac** says whether the Mac logs in by itself after a restart.

## 0.1.2 (2026-11-21)
Built from DNA Strand Master Plan 1.2. The release that went through real reboots.

- **Proven on a real machine**: two reboots of an Ubuntu laptop, one a sudden reset with no shutdown. Every test
  session came back both times. Details in the README under Tested.
- **census** counts the sessions that are stopped at a question or a dialog: "Waiting for you: N" (G3.4).
- **open** detaches the windows it opens, so it returns at once, and gives each window the session's name.

## 0.1.1 (2026-11-21)
Built from DNA Strand Master Plan 1.1.

- **`skip_tmux_sockets`** (G1.7): name the tmux sockets another tool already restores, and Tardigrade leaves those
  sessions to it. Two restorers for one session is how a session gets started twice.
- **setup tells the truth**: after enabling, it asks systemd (or launchd) whether the boot service is on, and says
  "NOT set up" when it is not.
- The skill file says what to do when it was installed without the script.

## 0.1.0 (2026-11-21)
The pilot release. Built from DNA Strand Master Plan 1.0.

- **record**: every 5 minutes, writes down each live Claude Code session of yours: id, name, folder, model, effort,
  permission mode and where it lives. Never during a boot, never an empty list, never a token.
- **revive**: after a boot, starts each recorded session that is not running, as itself, inside tmux, 3 seconds
  apart, never a second copy, and tells it what happened. `--dry-run` and `--only NAME`.
- **census**: what is running, what runs with no window open, what is down. Other users' sessions are counted, not read.
- **open**: a terminal window for each hidden session.
- **setup / uninstall**: a boot service and a record timer for your own user (systemd or launchd). Setup says who
  has to log in after a restart.

Proven by 25 tests on Linux and one real session. Not yet proven through a real reboot, and not yet run on macOS.
