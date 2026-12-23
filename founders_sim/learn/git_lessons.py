"""Git lessons: library shelf t2 ("Git by hand"; status, diff and undo belong to stage 2), from first commit to what is inside .git.

Data only: (id, title, what, examples, tip, try_it). bash_lessons.py adds them to
LESSONS. A lesson unlocks when the player first uses the matching git command
(gitcmd.LESSON_OF). Everything here is true of real git.
"""
from __future__ import annotations

LEVEL = 8
CD = "cd ~/company/product/code"

GIT_LESSONS = [
    ("git_status", "git status - where do I stand?",
     "Git keeps your project in three places. Picture packing for a move: the DESK is your folder, with files as they are now. "
     "The BOX is the staging area: what you picked for the next commit. The SHELF holds sealed, dated boxes: the commits. "
     "`git status` compares the three: desk against box ('not staged'), box against the last sealed one ('to be committed').",
     [(CD, "the product's code is a git repository"), ("git status", "what changed, and what is ready to be saved"),
      ("git status -s", "short form: left column = box, right column = desk"), ("git init", "turn a folder into a repository (creates .git)")],
     "Run it before and after every agent session. A clean status before the agent starts means everything you see afterwards is the agent's work.",
     f"{CD} && git status"),
    ("git_add", "git add - put it in the box",
     "Copies files, as they are at this moment, into the staging area. It is a real copy: change the file again and the box still holds the "
     "older version until you add it again. The box exists so that one commit can hold ONE idea, even when your desk is a mess.",
     [("git add src/app.py", "stage one file"), ("git add .", "stage everything from this folder down"),
      ("git diff --staged", "look inside the box before sealing it")],
     "Agents love `git add .` - it also picks up stray files and keys. Look at `git status` before every commit.",
     "git add ."),
    ("git_commit", "git commit - seal and label the box",
     "Saves the box as a commit: a snapshot of the WHOLE project (not only the changes), plus who, when, why, and which commit came "
     "before. The message should say why: in three months you read messages, not code.",
     [('git commit -m "Fix totals: round once, at the end"', "save what is staged"),
      ('git commit -am "..."', "stage every tracked file and commit"), ("git commit --amend", "replace the last commit (only if nobody else has it)")],
     "Small commits are cheap checkpoints, like saving before a boss fight. Commit before you let an agent loose; then any disaster in the code is one command away from undone.",
     'git commit -m "Describe why"'),
    ("git_diff", "git diff - what exactly changed?",
     "Shows changes line by line: `-` was there before, `+` is new, `@@ -8,6 +8,7 @@` means 'around line 8'. "
     "Alone it compares desk with box. With two names it compares any two commits or branches.",
     [("git diff", "my changes that are not staged yet"), ("git diff --staged", "what the next commit will contain"),
      ("git diff main...agent/run_001", "three dots: only what the branch did since it split off"), ("git diff --stat main...agent/run_001", "just the size, file by file")],
     "This is THE skill for working with agents. A report is a claim; the diff is what happened. Read the diff, not the report.",
     "git diff --stat HEAD~1"),
    ("git_log", "git log - the history",
     "Lists commits, newest first. Each commit knows only its parent, so history is a chain you walk backwards. HEAD means 'where I am now'; "
     "HEAD~1 is one step back, HEAD~2 two.",
     [("git log --oneline", "one line per commit"), ("git log --oneline --graph --all", "every branch, drawn"),
      ("git show HEAD", "one commit in full"), ("git log -p -- src/app.py", "everything that ever happened to one file")],
     "When something broke, the log answers 'since when, and by whom?' - also when 'whom' is one of six agents.",
     "git log --oneline --graph --all"),
    ("git_undo", "Undo: restore, revert, reset, stash",
     "Four tools, by what you want to undo. Unsaved edits: `restore` (the edits are gone for good). A commit others already have: `revert` - it adds a "
     "new commit that does the opposite. Your own latest commits: `reset` moves the branch back (--soft keeps the changes staged, --hard throws them away). "
     "Not now, later: `stash` puts edits in a drawer.",
     [("git restore src/app.py", "bring back the last staged/saved version"), ("git restore --staged src/app.py", "take it out of the box, keep the edit"),
      ("git revert HEAD", "undo a commit, safely"), ("git reset --hard HEAD~1", "drop the last commit and its changes"),
      ("git stash", "clear the desk; `git stash pop` brings it back")],
     "`reset --hard` and `restore` destroy unsaved work without asking. Let an agent run them only when everything you care about is committed.",
     "git restore README.md"),
    ("git_branch", "Branches - a label, not a copy",
     "A branch is a tiny file holding ONE commit id: a sticky note saying 'here'. Making one copies nothing, so it takes no time. Commit, and the note of "
     "the branch you are on moves forward. HEAD is the note saying which branch that is.",
     [("git switch -c try-dark-mode", "make a branch and stand on it"), ("git switch main", "go back: your files change with you"),
      ("git branch", "list them; * is where you are"), ("cat .git/refs/heads/main", "see for yourself: one id, nothing else")],
     "One agent, one branch. If the work is bad you peel off the note: `git branch -D`. Several agents at once each need their own folder too: that is what `git worktree` adds.",
     "git switch -c try-something"),
    ("git_merge", "git merge - bring work together",
     "Finds the commit where the two branches split (the 'merge base') and applies what each side did since. If main has not moved, git only slides the "
     "label forward: a fast-forward. Otherwise it makes a merge commit, with two parents.",
     [("git merge agent/run_001", "bring that branch into the one you are on"), ("git merge --no-ff agent/run_001", "always make a merge commit, so the branch stays visible"),
      ("git merge --abort", "too messy? back to before the merge")],
     "Merging is not releasing: merged code is in main, and customers get it only when you deploy. Two decisions, two moments to check.",
     "git merge agent/run_001"),
    ("git_conflict", "Merge conflicts - git asks you to decide",
     "If both sides changed the same lines, git cannot know which is right. It writes both into the file between <<<<<<<, ======= and >>>>>>>. "
     "Edit the file to what it SHOULD say, delete the three marker lines, then `git add` it and `git commit`.",
     [("git status", "lists the files under 'Unmerged paths'"), ("nano prices.py", "choose, combine or rewrite; remove the markers"),
      ("git add prices.py && git commit", "tell git it is solved")],
     "A conflict is not an error: it is two people (or agents) disagreeing, found early. An agent can solve it, but check that BOTH intentions survived.",
     "course drill g4"),
    ("git_reflog", "git reflog - the black box",
     "Git writes down every place HEAD has been. A commit that no branch points to is not deleted right away: it is only hard to find, and the reflog "
     "finds it. Real git cleans up such leftovers only much later (after 30 days by default).",
     [("git reflog", "every step, newest first"), ("git reset --hard HEAD@{1}", "go back to where I was one step ago"),
      ("git switch -c rescued a1b2c3d", "put a new label on a lost commit")],
     "If you committed it, you can almost always get it back. If you never committed, git can't help. That is the whole argument for committing often.",
     "git reflog"),
    ("git_objects", "Inside .git - blobs, trees, commits",
     "Git is a store of objects whose NAME is the hash (SHA-1) of their content. A blob is a file's content, without its name. A tree is a folder: names "
     "pointing to blobs and other trees. A commit points to one tree and to its parents. Change one letter and the blob gets a new name, so the tree does, "
     "so the commit does: that is why history cannot be changed in secret.",
     [("git cat-file -p HEAD", "open a commit: tree, parent, author, message"), ("git ls-tree HEAD", "open its folder"),
      ("echo hi | git hash-object --stdin", "same content, same id, on every computer"), ("find .git -type f", "it is all just files")],
     "You will rarely type these. But once you have seen that branches are labels and commits are snapshots, git commands stop being spells.",
     "git cat-file -p HEAD"),
    ("git_ignore", ".gitignore - what must never be saved",
     "A list of file patterns git leaves out: secrets (.env), logs, things a program can make again. It works only for files git does not track yet. "
     "A secret that was committed once stays in the history, even if you delete the file later.",
     [("cat .gitignore", "the rules of this repository"), ("git check-ignore -v .env", "which rule hides this file?"),
      ("git rm --cached .env", "stop tracking a file but keep it")],
     "If a key was ever pushed: revoke it first and make a new one. Rewriting history comes second, because copies may already exist.",
     "git check-ignore -v .env"),
    ("git_worktree", "git worktree - a second desk, the same shelf",
     "One folder can show only one branch at a time. A worktree is a second folder of the same repository, opened on another branch. Both have "
     "their own files (the desk) and staging area (the box), and share the commits (the shelf). In the new folder .git is not a folder but one line of "
     "text that says where the shelf is. A branch can be open on only one desk.",
     [("git worktree add ../fix -b fix", "a new folder next to this one, on a new branch"), ("git worktree list", "every desk, and the branch on it"),
      ("cat ../fix/.git", "just a signpost to the real .git"), ("git worktree remove ../fix", "put the desk away; its commits stay")],
     "This is how several agents work at once without overwriting each other. What is not committed on one desk is invisible from the others, "
     "and ignored files such as .env are not copied to a new desk.",
     f"{CD} && git worktree list"),
]

MAN = ("git - the stupid content tracker", "git <command> [<args>]",
       "Records snapshots of a folder (commits) in the hidden folder .git, so you can compare, go back, and work on branches.\n"
       "       The simulator computes the same object ids and prints the same messages as real git. Left out: anything that\n"
       "       needs a network (push, pull, clone), rebase, partial staging (add -p). Objects are stored as readable\n"
       "       text; the real ones are compressed, and during a conflict real `git diff` shows both sides at once (with ++).",
       [("init, config", "start a repository; set your name and email"), ("status, diff, log, show", "look, change nothing"),
        ("add, commit, rm", "stage and save"), ("restore, reset, revert, stash, reflog", "undo and recover"),
        ("branch, switch, checkout, merge, tag, worktree", "work in parallel"),
        ("cat-file, hash-object, ls-tree, ls-files, rev-parse, check-ignore", "look under the hood")],
       [("git log --oneline --graph --all", "the picture of all branches"), ("git diff main...agent/run_001", "what an agent really changed"),
        ("course t2", "the library shelf about git, with missions for your own computer")])
