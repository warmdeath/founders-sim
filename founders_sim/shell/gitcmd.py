"""The `git` command: what you type, and what git prints back.

Each subcommand is one function `git_xxx(ctx, args)`. The engine is in
gitcore.py. Messages follow real git (2.4x) word for word where possible:
reading git's hints is half of knowing git.
"""
from __future__ import annotations

import datetime
import posixpath
import re

from rich.text import Text

from ..vfs import HOME, VFSError
from .coreutils import game_date
from .gitcore import GitError, Repo, blob_id, count_changes, unified, ZERO

GITCONFIG = HOME + "/.gitconfig"
NETWORK = ("push", "pull", "fetch", "clone", "remote")
COMMANDS: dict = {}


def command(name):
    def wrap(fn):
        COMMANDS[name] = fn
        return fn
    return wrap


# ------------------------------------------------------------------ helpers
def short(sha: str) -> str:
    return sha[:7]


def clock(ctx, repo_holder: list):
    """Commit times: the game's date, plus some seconds for every object stored, so order is kept."""
    def now() -> int:
        day = game_date(max(1, ctx.fs.clock))
        base = int(datetime.datetime(day.year, day.month, day.day, 9, tzinfo=datetime.timezone.utc).timestamp())
        repo = repo_holder[0] if repo_holder else None
        path = f"{repo.common}/objects" if repo else ""
        return base + (20 * sum(not n.is_dir for n in ctx.fs.walk(path)) if repo and ctx.fs.is_dir(path) else 0)
    return now


def open_repo(ctx) -> Repo:
    holder: list = []
    repo = Repo.find(ctx.fs, ctx.sh.cwd, clock(ctx, holder))
    holder.append(repo)
    return repo


def read_config(text: str) -> dict[str, str]:
    out, section = {}, ""
    for line in text.splitlines():
        line = line.strip()
        found = re.match(r'\[(\w+)(?: "(.*)")?\]$', line)
        if found:
            section = found.group(1).lower() + (f".{found.group(2)}" if found.group(2) else "")
        elif "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            out[f"{section}.{key.strip()}".lower()] = value.strip()
    return out


def config(ctx, repo: Repo | None = None) -> dict[str, str]:
    out = read_config(ctx.fs.read(GITCONFIG)) if ctx.fs.is_file(GITCONFIG) else {}
    if repo:
        out.update(read_config(repo._get("config") or ""))
    return out


def author(ctx, repo: Repo) -> tuple[str, str]:
    cfg = config(ctx, repo)
    return cfg.get("user.name", "Founder"), cfg.get("user.email", "founder@company.example")


def rel(ctx, repo: Repo, path: str) -> str:
    """A repo path as seen from the folder you are standing in."""
    return posixpath.relpath(f"{repo.root}/{path}", ctx.sh.cwd) + ("/" if path.endswith("/") else "")


def inside(ctx, repo: Repo, arg: str) -> str:
    """What you typed -> path inside the repo ('' = the whole repo)."""
    full = ctx.fs.normalize(arg, ctx.sh.cwd)
    if full != repo.root and not full.startswith(repo.root + "/"):
        raise GitError(f"fatal: {arg}: '{arg}' is outside repository at '{repo.root}'")
    return full[len(repo.root) + 1:]


def under(path: str, spec: str) -> bool:
    return spec == "" or path == spec or path.startswith(spec + "/")


def split(args: list[str], values: tuple = ()) -> tuple[dict, list[str], list[str] | None]:
    """(options, words, paths after --). Options in `values` take the next word."""
    options: dict = {}
    words: list[str] = []
    args = list(args)
    while args:
        a = args.pop(0)
        if a == "--":
            return options, words, args
        if a.startswith("--") and "=" in a:
            key, _, value = a.partition("=")
            options[key] = value
        elif a in values:
            if not args:
                raise GitError(f"error: switch `{a.lstrip('-')}' requires a value", 129)
            options[a] = args.pop(0)
        elif a.startswith("-") and a != "-":
            if not a.startswith("--") and len(a) > 2 and not a[1:].isdigit():
                for i, ch in enumerate(a[1:], 1):                 # -am "text" = -a -m "text"
                    if f"-{ch}" in values:
                        options[f"-{ch}"] = a[i + 1:] or (args.pop(0) if args else "")
                        break
                    options[f"-{ch}"] = True
            else:
                options[a] = True
        else:
            words.append(a)
    return options, words, None


def allow(name: str, options: dict, *known: str) -> None:
    for o in options:
        if o not in known:
            kind = f"option `{o.lstrip('-')}'" if o.startswith("--") else f"switch `{o.lstrip('-')}'"
            raise GitError(f"error: unknown {kind}\n(this simulator's `git {name}` knows: {' '.join(known) or 'no options'}; "
                           "real git has more)", 129)


def emit(ctx, lines: list[str]) -> None:
    """Print a diff, coloured on screen and plain in a pipe."""
    if ctx.piped:
        for line in lines:
            ctx.line(line)
        return
    out = Text()
    for line in lines:
        style = ("bold" if line.startswith(("diff ", "index ", "--- ", "+++ ", "new file", "deleted file")) else
                 "green" if line.startswith("+") else "red" if line.startswith("-") else
                 "cyan" if line.startswith("@@") else "yellow" if line.startswith("commit ") else "")
        out.append(line + "\n", style=style)
    ctx.sh.io.print(out, end="", soft_wrap=True)


def patch(old: dict, new: dict, text) -> list[str]:
    """The full diff between two snapshots. `text(entry)` gives a file's content."""
    out = []
    for path in sorted(set(old) | set(new)):
        a, b = old.get(path), new.get(path)
        if a == b:
            continue
        out.append(f"diff --git a/{path} b/{path}")
        if a is None:
            out.append(f"new file mode {b[0]}")
        elif b is None:
            out.append(f"deleted file mode {a[0]}")
        elif a[0] != b[0]:
            out += [f"old mode {a[0]}", f"new mode {b[0]}"]
        if a and b and a[1] == b[1]:
            continue
        ids = f"index {short(a[1] if a else ZERO)}..{short(b[1] if b else ZERO)}"
        out.append(ids + (f" {a[0]}" if a and b and a[0] == b[0] else ""))
        hunks = unified(text(a) if a else "", text(b) if b else "")
        if hunks:
            out += [f"--- a/{path}" if a else "--- /dev/null", f"+++ b/{path}" if b else "+++ /dev/null"] + hunks
    return out


def stat(old: dict, new: dict, text) -> list[str]:
    """`--stat`: how much changed in each file."""
    rows = []
    for path in sorted(set(old) | set(new)):
        a, b = old.get(path), new.get(path)
        if a != b:
            rows.append((path, *count_changes(text(a) if a else "", text(b) if b else "")))
    if not rows:
        return []
    width = max(len(r[0]) for r in rows)
    digits = max(len(str(r[1] + r[2])) for r in rows)
    room = max(10, 80 - width - digits - 6)
    most = max(r[1] + r[2] for r in rows)
    scale = (lambda n: n) if most <= room else (lambda n: (1 + n * (room - 1) // most) if n else 0)
    out = [f" {p:<{width}} | {plus + minus:>{digits}} {'+' * scale(plus)}{'-' * scale(minus)}".rstrip() for p, plus, minus in rows]
    return out + [totals(rows)]


def totals(rows) -> str:
    n, plus, minus = len(rows), sum(r[1] for r in rows), sum(r[2] for r in rows)
    text = f" {n} file{'s' if n != 1 else ''} changed"
    if plus or not minus:
        text += f", {plus} insertion{'s' if plus != 1 else ''}(+)"
    if minus or not plus:
        text += f", {minus} deletion{'s' if minus != 1 else ''}(-)"
    return text


def modes(old: dict, new: dict) -> list[str]:
    out = []
    for path in sorted(set(old) | set(new)):
        if path not in old:
            out.append(f" create mode {new[path][0]} {path}")
        elif path not in new:
            out.append(f" delete mode {old[path][0]} {path}")
        elif old[path][0] != new[path][0]:
            out.append(f" mode change {old[path][0]} => {new[path][0]} {path}")
    return out


def blob_text(repo: Repo):
    return lambda entry: repo.blob(entry[1])


def need_head(repo: Repo) -> str:
    sha = repo.head()
    if sha is None:
        raise GitError(f"fatal: your current branch '{repo.head_branch()}' does not have any commits yet")
    return sha


# -------------------------------------------------------------- the basics
@command("init")
def git_init(ctx, args):
    options, words, _ = split(args, ("-b", "--initial-branch"))
    path = ctx.fs.normalize(words[0] if words else ".", ctx.sh.cwd)
    ctx.fs.mkdir(path, parents=True)
    if ctx.fs.is_file(path + "/.git/HEAD"):
        ctx.line(f"Reinitialized existing Git repository in {path}/.git/")
        return 0
    repo = Repo.init(ctx.fs, path)
    branch = options.get("-b") or options.get("--initial-branch") or config(ctx).get("init.defaultbranch", "main")
    repo._put("HEAD", f"ref: refs/heads/{branch}\n")
    ctx.line(f"Initialized empty Git repository in {path}/.git/")


@command("config")
def git_config(ctx, args):
    options, words, _ = split(args)
    allow("config", options, "--global", "--list", "-l", "--local")
    try:
        repo = open_repo(ctx)
    except GitError:
        repo = None
    if "--list" in options or "-l" in options:
        for key, value in config(ctx, repo).items():
            ctx.line(f"{key}={value}")
        return 0
    if len(words) == 1:
        value = config(ctx, repo).get(words[0].lower())
        if value is None:
            return 1
        ctx.line(value)
        return 0
    if len(words) != 2 or "." not in words[0]:
        raise GitError("usage: git config [--global] <section>.<name> [<value>]", 129)
    section, _, name = words[0].rpartition(".")
    if "--global" in options or repo is None:
        text = ctx.fs.read(GITCONFIG) if ctx.fs.is_file(GITCONFIG) else ""
        ctx.fs.write(GITCONFIG, _set_config(text, section, name, words[1]))
    else:
        repo._put("config", _set_config(repo._get("config") or "", section, name, words[1]))


def _set_config(text: str, section: str, name: str, value: str) -> str:
    lines, header = text.splitlines(), f"[{section}]"
    if header not in lines:
        return "\n".join(lines + [header, f"\t{name} = {value}"]) + "\n"
    i = lines.index(header) + 1
    while i < len(lines) and not lines[i].startswith("["):
        if lines[i].split("=")[0].strip().lower() == name.lower():
            lines[i] = f"\t{name} = {value}"
            return "\n".join(lines) + "\n"
        i += 1
    lines.insert(i, f"\t{name} = {value}")
    return "\n".join(lines) + "\n"


def changes(repo: Repo):
    """The comparisons behind `git status`: (staged, unstaged, untracked, unmerged)."""
    index, head, unmerged = repo.index(), repo.snapshot(repo.head()), repo.unmerged()
    work = repo.work_snapshot()

    def compare(old, new, paths):
        return [("new file" if p not in old else "deleted" if p not in new else "modified", p)
                for p in sorted(paths) if old.get(p) != new.get(p) and p not in unmerged]
    staged = compare(head, index, set(head) | set(index))
    unstaged = compare(index, work, set(index))
    untracked = [p for p in work if p not in index and p not in unmerged]
    folders = {}                                     # a folder with nothing tracked is shown once, as 'folder/'
    known = set(index) | set(unmerged)
    for p in untracked:
        parts, show = p.split("/"), p
        for i in range(1, len(parts)):
            prefix = "/".join(parts[:i]) + "/"
            if not any(k.startswith(prefix) for k in known):
                show = prefix
                break
        folders[show] = True
    return staged, unstaged, sorted(folders), unmerged


CONFLICT_WORDS = {(1, 2, 3): ("both modified", "UU"), (2, 3): ("both added", "AA"),
                  (1, 2): ("deleted by them", "UD"), (1, 3): ("deleted by us", "DU")}


@command("status")
def git_status(ctx, args):
    options, _, _ = split(args)
    allow("status", options, "-s", "--short", "-b", "-sb", "--branch", "--porcelain")
    repo = open_repo(ctx)
    staged, unstaged, untracked, unmerged = changes(repo)
    branch = repo.head_branch()
    if {"-s", "--short", "--porcelain"} & set(options):
        plain = "--porcelain" in options
        shown = (lambda p: p) if plain else (lambda p: rel(ctx, repo, p))
        if "-b" in options or "--branch" in options:
            ctx.line(f"## {'No commits yet on ' if repo.head() is None else ''}{branch or 'HEAD (no branch)'}")
        letter = {"new file": "A", "modified": "M", "deleted": "D"}
        rows = {p: [letter[k], " "] for k, p in staged}
        for k, p in unstaged:
            rows.setdefault(p, [" ", " "])[1] = letter[k]
        rows.update({p: list(CONFLICT_WORDS[tuple(sorted(s))][1]) for p, s in unmerged.items()})
        for p in sorted(rows):
            ctx.line(f"{''.join(rows[p])} {shown(p)}")
        for p in untracked:
            ctx.line(f"?? {shown(p)}")
        return 0
    first = repo.head() is None
    moved = any(why.startswith("checkout: ") for _, why in repo.reflog())      # a new worktree never 'moved' anywhere
    ctx.line(f"On branch {branch}" if branch else f"HEAD detached at {short(repo.head())}" if moved else "Not currently on any branch.")
    if first:
        ctx.line("\nNo commits yet")
    merging = repo._get("MERGE_HEAD") is not None
    if unmerged:
        ctx.line("You have unmerged paths.\n  (fix conflicts and run \"git commit\")\n"
                 "  (use \"git merge --abort\" to abort the merge)")
    elif merging:
        ctx.line("All conflicts fixed but you are still merging.\n  (use \"git commit\" to conclude merge)")
    gap = first or merging
    if staged:
        ctx.line(("\n" if gap else "") + "Changes to be committed:")
        if not merging:
            ctx.line("  (use \"git rm --cached <file>...\" to unstage)" if first
                     else "  (use \"git restore --staged <file>...\" to unstage)")
        for kind, p in staged:
            ctx.line(f"\t{kind + ':':<12}{rel(ctx, repo, p)}")
        gap = True
    if unmerged:
        ctx.line(("\n" if gap else "") + "Unmerged paths:\n  (use \"git add"
                 + (" <file>...\" to mark resolution)" if all(2 in s and 3 in s for s in unmerged.values())
                    else "/rm <file>...\" as appropriate to mark resolution)"))
        for p, stages in sorted(unmerged.items()):
            ctx.line(f"\t{CONFLICT_WORDS[tuple(sorted(stages))][0] + ':':<17}{rel(ctx, repo, p)}")
        gap = True
    if unstaged:
        gone = any(k == "deleted" for k, _ in unstaged)
        ctx.line(("\n" if gap else "") + "Changes not staged for commit:\n"
                 f"  (use \"git add{'/rm' if gone else ''} <file>...\" to update what will be committed)\n"
                 "  (use \"git restore <file>...\" to discard changes in working directory)")
        for kind, p in unstaged:
            ctx.line(f"\t{kind + ':':<12}{rel(ctx, repo, p)}")
        gap = True
    if untracked:
        ctx.line(("\n" if gap else "") + "Untracked files:\n  (use \"git add <file>...\" to include in what will be committed)")
        for p in untracked:
            ctx.line(f"\t{rel(ctx, repo, p)}")
        gap = True
    if staged or (merging and not unmerged):
        ctx.line()
    elif unstaged or unmerged:
        ctx.line("\nno changes added to commit (use \"git add\" and/or \"git commit -a\")")
    elif untracked:
        ctx.line("\nnothing added to commit but untracked files present (use \"git add\" to track)")
    elif first:
        ctx.line("\nnothing to commit (create/copy files and use \"git add\" to track)")
    else:
        ctx.line("nothing to commit, working tree clean")


def stage(repo: Repo, specs: list[str], tracked_only: bool = False) -> None:
    """Copy files from the working folder into the index."""
    index, unmerged, work = repo.index(), repo.unmerged(), repo.worktree()
    known = set(index) | set(unmerged)
    for p in sorted(set(work) | known):
        if not any(under(p, spec) for spec in specs) or (tracked_only and p not in known):
            continue
        unmerged.pop(p, None)
        if p in work:
            index[p] = (work[p][0], repo.write_blob(work[p][1]))
        else:
            index.pop(p, None)
    repo.write_index(index, unmerged)


@command("add")
def git_add(ctx, args):
    options, words, rest = split(args)
    allow("add", options, "-A", "--all", "-u", "-f", "--force")
    repo = open_repo(ctx)
    words += rest or []
    everything = "-A" in options or "--all" in options
    if not words and not everything and "-u" not in options:
        ctx.err("Nothing specified, nothing added.\nhint: Maybe you wanted to say 'git add .'?\nhint: Turn this message off by running\nhint: \"git config advice.addEmptyPathspec false\"")
        return 0
    specs = [inside(ctx, repo, w) for w in words] or [""]
    known = set(repo.index()) | set(repo.unmerged())
    work = repo.worktree()
    hidden = []
    for word, spec in zip(words, specs):
        full = f"{repo.root}/{spec}"
        if any(under(p, spec) for p in known | set(work)) or ctx.fs.is_dir(full):
            continue
        if ctx.fs.exists(full):
            hidden.append(spec)
        else:
            raise GitError(f"fatal: pathspec '{word}' did not match any files")
    if hidden and not ({"-f", "--force"} & set(options)):
        raise GitError("The following paths are ignored by one of your .gitignore files:\n" + "\n".join(hidden)
                       + "\nhint: Use -f if you really want to add them.\nhint: Turn this message off by running\nhint: \"git config advice.addIgnoredFile false\"", 1)
    stage(repo, specs, "-u" in options)
    if hidden:
        index = repo.index()
        for spec in hidden:
            index[spec] = ("100644", repo.write_blob(ctx.fs.read(f"{repo.root}/{spec}")))
        repo.write_index(index, repo.unmerged())


@command("rm")
def git_rm(ctx, args):
    options, words, rest = split(args)
    allow("rm", options, "--cached", "-r", "-f")
    repo = open_repo(ctx)
    index, head, work = repo.index(), repo.snapshot(repo.head()), repo.work_snapshot()
    unmerged = repo.unmerged()
    for word in words + (rest or []):
        spec = inside(ctx, repo, word)
        hits = [p for p in sorted({*index, *unmerged}) if under(p, spec)]
        if not hits:
            raise GitError(f"fatal: pathspec '{word}' did not match any files")
        if spec not in hits and "-r" not in options:
            raise GitError(f"fatal: not removing '{word}' recursively without -r")
        for p in hits:
            if unmerged.pop(p, None):                    # removing a conflicted file = 'the answer is: delete it'
                index[p] = head.get(p, ("", ""))
            elif "--cached" not in options and "-f" not in options and p in work and work[p] != index[p]:
                raise GitError(f"error: the following file has local modifications:\n    {p}\n"
                               "(use --cached to keep the file, or -f to force removal)", 1)
            elif "--cached" not in options and "-f" not in options and index[p] != head.get(p):
                raise GitError(f"error: the following file has changes staged in the index:\n    {p}\n"
                               "(use --cached to keep the file, or -f to force removal)", 1)
            del index[p]
            if "--cached" not in options:
                repo.drop_file(p)
            ctx.line(f"rm '{p}'")
    repo.write_index(index, unmerged)


def ask_message(ctx, repo: Repo, start: str) -> str:
    """No -m: git opens your editor and uses what you save."""
    text = ctx.sh.io.edit(start + "\n# Please enter the commit message for your changes. Lines starting\n"
                          "# with '#' will be ignored, and an empty message aborts the commit.\n", ".git/COMMIT_EDITMSG")
    lines = [line for line in (text or "").splitlines() if not line.startswith("#")]
    message = "\n".join(lines).strip()
    if not message:
        raise GitError("Aborting commit due to empty commit message." + ("" if text is not None else
                       "\nhint: give the message on the command line: git commit -m \"What changed and why\""), 1)
    return message


@command("commit")
def git_commit(ctx, args):
    options, words, rest = split(args, ("-m", "--message"))
    allow("commit", options, "-m", "--message", "-a", "--all", "--amend", "--no-edit", "--allow-empty", "-q")
    repo = open_repo(ctx)
    if "-a" in options or "--all" in options:
        stage(repo, [""], tracked_only=True)
    elif words or rest:
        stage(repo, [inside(ctx, repo, w) for w in words + (rest or [])])
    if repo.unmerged():
        for p in sorted(repo.unmerged()):
            ctx.line(f"U\t{p}")
        raise GitError("error: Committing is not possible because you have unmerged files.\n"
                       "hint: Fix them up in the work tree, and then use 'git add/rm <file>'\n"
                       "hint: as appropriate to mark resolution and make a commit.\n"
                       "fatal: Exiting because of an unresolved conflict.")
    head, index = repo.head(), repo.index()
    merging = (repo._get("MERGE_HEAD") or "").strip()
    amend = "--amend" in options
    if amend and head is None:
        raise GitError("fatal: You have nothing to amend.")
    old = repo.commit(head) if head else None
    parents = old["parents"] if amend else [p for p in (head, merging) if p]
    before = repo.snapshot(parents[0]) if parents else {}
    if index == (repo.snapshot(head)) and not (amend or merging or "--allow-empty" in options):
        git_status(ctx, [])
        return 1
    message = options.get("-m") or options.get("--message")
    if not message:
        start = old["message"] if amend else (repo._get("MERGE_MSG") or "")
        message = start if "--no-edit" in options or (merging and not ctx.sh.io.interactive) else ask_message(ctx, repo, start)
    sha = repo.write_commit(repo.write_tree(index), parents, message, author(ctx, repo), old["author"] if amend else "")
    subject = message.strip().splitlines()[0]
    kind = "commit (amend)" if amend else "commit (merge)" if merging else "commit (initial)" if head is None else "commit"
    repo.move_head(sha, f"{kind}: {subject}")
    if merging:
        if repo._get("MERGE_CONFLICTS"):
            ctx.sh.on_use("git_conflict", True)
        for name in ("MERGE_HEAD", "MERGE_MSG", "MERGE_CONFLICTS"):
            repo._drop(name)
    if "-q" in options:
        return 0
    ctx.line(f"[{repo.head_branch() or 'detached HEAD'} {'(root-commit) ' if not parents else ''}{short(sha)}] {subject}")
    if amend:
        ctx.line(" Date: " + date_text(old["time"]))
    if not merging:
        lines = stat(before, index, blob_text(repo))
        for line in lines[-1:] + modes(before, index):
            ctx.line(line)


# ----------------------------------------------------------------- looking
def decoration(repo: Repo, sha: str) -> str:
    """The '(HEAD -> main, agent/run_001)' behind a commit."""
    here = repo.head_branch()
    names = []
    if repo.head() == sha:
        names.append(f"HEAD -> {here}" if here else "HEAD")
    names += [f"tag: {t}" for t in reversed(repo.tags()) if (repo._get(f"refs/tags/{t}") or "").strip() == sha]
    if (repo._get("refs/stash") or "").strip() == sha:
        names.append("refs/stash")
    names += [b for b in reversed(repo.branches()) if b != here and repo.branch(b) == sha]       # real git's order: z to a
    return f" ({', '.join(names)})" if names else ""


def ordered(repo: Repo, tips: list[str], hide: set[str], graph: bool) -> list[dict]:
    """Commits newest first; with `graph`, each branch's commits stay together."""
    wanted: dict[str, dict] = {}
    for tip in tips:
        for x in repo.ancestors(tip) - hide:
            wanted[x] = wanted.get(x) or repo.commit(x)
    waiting = {x: 0 for x in wanted}                 # children not shown yet
    for c in wanted.values():
        for p in c["parents"]:
            if p in waiting:
                waiting[p] += 1
    ready = sorted((x for x in wanted if not waiting[x]), key=lambda x: wanted[x]["time"])
    out = []
    while ready:
        c = wanted[ready.pop()]
        out.append(c)
        for p in c["parents"]:
            if p in waiting:
                waiting[p] -= 1
                if not waiting[p]:
                    ready.append(p)
        if not graph:
            ready.sort(key=lambda x: wanted[x]["time"])
    return out


def date_text(time: int) -> str:
    when = datetime.datetime.fromtimestamp(time, datetime.timezone.utc)
    return f"{when:%a %b} {when.day} {when:%H:%M:%S %Y} +0000"


def commit_text(ctx, repo: Repo, c: dict, oneline: bool) -> list[str]:
    names = "" if ctx.piped else decoration(repo, c["sha"])
    if oneline:
        return [f"{short(c['sha'])}{names} {c['subject']}"]
    out = [f"commit {c['sha']}{names}"]
    if len(c["parents"]) > 1:
        out.append("Merge: " + " ".join(short(p) for p in c["parents"]))
    out += [f"Author: {c['name']} <{c['email']}>",
            f"Date:   {date_text(c['time'])}", ""]
    return out + [f"    {line}" if line else "    " for line in c["message"].rstrip("\n").split("\n")]


def draw_graph(commits: list[dict], text) -> list[str]:
    """The `--graph` picture: one column per line of history still open."""
    out: list[str] = []
    columns: list[str] = []
    shown = {c["sha"] for c in commits}
    for n, c in enumerate(commits):
        if c["sha"] not in columns:
            columns.append(c["sha"])
        at = columns.index(c["sha"])
        width = len(columns)
        parents = [p for p in c["parents"] if p in shown]
        bars = ["|"] * width
        first = " ".join(bars[:at] + ["*"] + bars[at + 1:])
        rows = []
        if len(parents) > 1:                         # a merge opens a new column to its right
            right = " " + " ".join("\\" for _ in bars[at + 1:]) if bars[at + 1:] else ""
            rows.append(" ".join(bars[:at] + ["|\\"]) + (" " + right if right else "  "))
            columns[at:at + 1] = parents[:1] + [parents[1]]
            first = " ".join(bars[:at] + ["*"]) + "   " + " ".join(bars[at + 1:])
        elif parents:
            columns[at] = parents[0]
        else:
            columns.pop(at)
        while len(set(columns)) < len(columns):      # two columns waiting for the same commit join up
            dup = next(i for i, x in enumerate(columns) if x in columns[:i])
            row = " ".join(["|"] * dup) + "/" + "".join(" /" for _ in columns[dup + 1:])
            rows.append(row.ljust(2 * width))
            columns.pop(dup)
        body = text(c)
        after = ("| " * len(columns)).ljust(2 * max(width, len(columns)))
        lines = [first.rstrip() + ("   " if len(parents) > 1 and not bars[at + 1:] else " ") + body[0]]
        for line in body[1:]:
            lines.append((rows.pop(0) if rows else after) + line)
        lines += rows
        if len(body) > 1 and n < len(commits) - 1:
            lines.append(after)
        out += lines
    return out


@command("log")
def git_log(ctx, args):
    options, words, paths = split(args, ("-n",))
    limit = options.pop("-n", None)
    for o in list(options):
        if o[1:].isdigit():
            limit = o[1:]
            del options[o]
    allow("log", options, "--oneline", "--graph", "--all", "--stat", "-p", "--patch", "--merges", "--decorate")
    repo = open_repo(ctx)
    hide: set[str] = set()
    tips = []
    if "--all" in options:
        tips = [repo.branch(b) for b in repo.branches()] + ([repo.head()] if repo.head() else [])
        tips += [repo.resolve("stash")] if repo._get("refs/stash") else []
    for word in words:
        a, dots, b = word.partition("..")
        if dots:
            hide |= repo.ancestors(repo.commit_id(a or "HEAD"))
            tips.append(repo.commit_id(b or "HEAD"))
        else:
            try:
                tips.append(repo.commit_id(word))
            except GitError:
                if not ctx.fs.exists(word, ctx.sh.cwd):
                    raise
                paths = (paths or []) + [word]
    commits = ordered(repo, tips or [need_head(repo)], hide, "--graph" in options)
    if paths:
        specs = [inside(ctx, repo, p) for p in paths]

        def touches(c):
            old, new = repo.snapshot(c["parents"][0] if c["parents"] else None), repo.snapshot(c["sha"])
            return len(c["parents"]) < 2 and any(old.get(p) != new.get(p) and any(under(p, x) for x in specs)
                                                 for p in set(old) | set(new))
        commits = [c for c in commits if touches(c)]
    if "--merges" in options:
        commits = [c for c in commits if len(c["parents"]) > 1]
    if limit is not None:
        commits = commits[:int(limit)]
    oneline = "--oneline" in options

    def text(c):
        out = commit_text(ctx, repo, c, oneline)
        if len(c["parents"]) < 2 and {"--stat", "-p", "--patch"} & set(options):
            old, new = repo.snapshot(c["parents"][0] if c["parents"] else None), repo.snapshot(c["sha"])
            out += ([] if oneline else [""]) + (stat if "--stat" in options else patch)(old, new, blob_text(repo))
        return out
    if "--graph" in options:
        emit(ctx, draw_graph(commits, text))
        return 0
    lines: list[str] = []
    for i, c in enumerate(commits):
        lines += ([""] if i and not oneline else []) + text(c)
    emit(ctx, lines)


@command("show")
def git_show(ctx, args):
    options, words, _ = split(args)
    allow("show", options, "--stat", "--oneline", "--name-only")
    repo = open_repo(ctx)
    name = words[0] if words else "HEAD"
    if not words:
        need_head(repo)
    sha = repo.resolve(name)
    kind, body = repo.read(sha)
    if kind == "blob":
        ctx.out(body)
        return 0
    if kind == "tree":
        ctx.line(f"tree {name}\n")
        for _, k, _, n in repo.tree_entries(sha):
            ctx.line(n + ("/" if k == "tree" else ""))
        return 0
    c = repo.commit(sha)
    lines = commit_text(ctx, repo, c, "--oneline" in options)
    if len(c["parents"]) < 2:
        old, new = repo.snapshot(c["parents"][0] if c["parents"] else None), repo.snapshot(sha)
        lines += [] if "--oneline" in options else [""]
        if "--name-only" in options:
            lines += [p for p in sorted(set(old) | set(new)) if old.get(p) != new.get(p)]
        else:
            lines += (stat if "--stat" in options else patch)(old, new, blob_text(repo))
    emit(ctx, lines)


@command("diff")
def git_diff(ctx, args):
    options, words, paths = split(args)
    allow("diff", options, "--staged", "--cached", "--stat", "--name-only")
    repo = open_repo(ctx)
    work_files = repo.worktree()
    work = repo.work_snapshot(work_files)
    contents = {blob_id(text): text for _, text in work_files.values()}

    def text(entry):
        return contents[entry[1]] if entry[1] in contents else repo.blob(entry[1])
    revs: list[str] = []
    paths = list(paths or [])
    sides = None
    for word in words:
        dots = re.fullmatch(r"(.*?)(\.{2,3})(.*)", word)
        if dots and not ctx.fs.exists(word, ctx.sh.cwd):
            a, b = repo.commit_id(dots.group(1) or "HEAD"), repo.commit_id(dots.group(3) or "HEAD")
            sides = (repo.merge_base(a, b) if dots.group(2) == "..." else a, b)     # A...B = what B did since they split
            continue
        try:
            revs.append(repo.commit_id(word))
        except GitError:
            if not ctx.fs.exists(word, ctx.sh.cwd):
                raise
            paths.append(word)
    index = repo.index()
    if sides:
        old, new = repo.snapshot(sides[0]), repo.snapshot(sides[1])
    elif len(revs) == 2:
        old, new = repo.snapshot(revs[0]), repo.snapshot(revs[1])
    elif "--staged" in options or "--cached" in options:
        old, new = repo.snapshot(revs[0] if revs else repo.head()), index
    elif revs:
        old = repo.snapshot(revs[0])
        new = {p: v for p, v in work.items() if p in old or p in index}
    else:
        old = {**index, **{p: s.get(2) or s.get(3) for p, s in repo.unmerged().items()}}
        new = {p: v for p, v in work.items() if p in old}
    if paths:
        specs = [inside(ctx, repo, p) for p in paths]
        old, new = ({p: v for p, v in side.items() if any(under(p, x) for x in specs)} for side in (old, new))
    if "--name-only" in options:
        emit(ctx, [p for p in sorted(set(old) | set(new)) if old.get(p) != new.get(p)])
    else:
        emit(ctx, (stat if "--stat" in options else patch)(old, new, text))


# ---------------------------------------------------------------- branches
def valid_name(name: str) -> bool:
    return bool(re.fullmatch(r"[\w][\w./-]*", name)) and ".." not in name and not name.endswith(("/", ".", ".lock"))


@command("branch")
def git_branch(ctx, args):
    options, words, _ = split(args, ("-d", "-D", "-m"))
    allow("branch", options, "-d", "-D", "-m", "-a", "-v", "--show-current", "--merged")
    repo = open_repo(ctx)
    here = repo.head_branch()
    if "--show-current" in options:
        if here:
            ctx.line(here)
        return 0
    if "-m" in options:
        old, new = (options["-m"], words[0]) if words else (here, options["-m"])
        sha = repo.branch(old or "")
        if sha is None:
            raise GitError(f"error: refname refs/heads/{old} not found\nfatal: Branch rename failed")
        repo._put(f"refs/heads/{new}", sha + "\n")
        repo._put(f"logs/refs/heads/{new}", repo._get(f"logs/refs/heads/{old}") or "")
        repo._drop(f"refs/heads/{old}")
        if here == old:
            repo._put("HEAD", f"ref: refs/heads/{new}\n")
        return 0
    if "-d" in options or "-D" in options:
        force = "-D" in options
        for name in [options.get("-D") or options.get("-d")] + words:
            sha = repo.branch(name)
            if sha is None:
                raise GitError(f"error: branch '{name}' not found", 1)
            if repo.desk_of(name):
                raise GitError(f"error: cannot delete branch '{name}' used by worktree at '{repo.desk_of(name).root}'", 1)
            if not force and sha not in repo.ancestors(repo.head()):
                raise GitError(f"error: The branch '{name}' is not fully merged.\n"
                               f"If you are sure you want to delete it, run 'git branch -D {name}'.", 1)
            repo._drop(f"refs/heads/{name}")
            repo._drop(f"logs/refs/heads/{name}")
            ctx.line(f"Deleted branch {name} (was {short(sha)}).")
        return 0
    if words:
        name = words[0]
        if not valid_name(name):
            raise GitError(f"fatal: '{name}' is not a valid branch name")
        if repo.branch(name):
            raise GitError(f"fatal: a branch named '{name}' already exists")
        if len(words) == 1 and repo.head() is None:
            raise GitError(f"fatal: not a valid object name: '{here}'")
        start = words[1] if len(words) > 1 else "HEAD"
        repo.set_branch(name, repo.commit_id(start), f"branch: Created from {start}")
        return 0
    rows = [("* ", f"(HEAD detached at {short(repo.head())})" if any(why.startswith("checkout: ") for _, why in repo.reflog()) else "(no branch)", repo.head())] if here is None else []
    names = [b for b in repo.branches() if "--merged" not in options or repo.branch(b) in repo.ancestors(repo.head())]
    rows += [("* " if b == here else "+ " if repo.desk_of(b) else "  ", b, repo.branch(b)) for b in names]
    width = max([len(r[1]) for r in rows] or [0])
    for mark, name, sha in rows:
        ctx.line(f"{mark}{name:<{width}} {short(sha)} {repo.commit(sha)['subject']}" if "-v" in options else mark + name)


def refuse_overwrite(edited: list[str], untracked: list[str], what: str, hint: str) -> None:
    if edited:
        raise GitError(f"error: Your local changes to the following files would be overwritten by {what}:\n"
                       + "".join(f"\t{p}\n" for p in edited) + f"Please commit your changes or stash them before you {hint}.\nAborting", 1)
    if untracked:
        raise GitError(f"error: The following untracked working tree files would be overwritten by {what}:\n"
                       + "".join(f"\t{p}\n" for p in untracked) + f"Please move or remove them before you {hint}.\nAborting", 1)


def travel(repo: Repo, new_sha: str) -> None:
    """Change the working folder and index from HEAD to another commit, keeping unrelated local edits."""
    old, new = repo.snapshot(repo.head()), repo.snapshot(new_sha)
    refuse_overwrite(*repo.blocked_by_local(old, new), "checkout", "switch branches")
    index = repo.index()
    repo.update_worktree(old, new)
    for p in set(old) | set(new):
        if old.get(p) != new.get(p):
            index.pop(p, None)
            if p in new:
                index[p] = new[p]
    repo.write_index(index)


def list_local(ctx, repo: Repo, sha: str) -> None:
    """After switching, git lists the unsaved changes you carried along (M = modified)."""
    head, index, work = repo.snapshot(sha), repo.index(), repo.work_snapshot()
    for p in sorted(set(head) | set(index)):
        now = work.get(p) if p in index else None
        if now != head.get(p):
            ctx.line(f"{'A' if p not in head else 'M' if now else 'D'}\t{p}")


def switch_to(ctx, repo: Repo, name: str, create: bool = False, start: str = "HEAD", detach: bool = False) -> int:
    if repo.unmerged():
        raise GitError("error: you need to resolve your current index first", 1)
    here = repo.head_branch() or repo.head()
    if create:
        if not valid_name(name):
            raise GitError(f"fatal: '{name}' is not a valid branch name")
        if repo.branch(name):
            raise GitError(f"fatal: a branch named '{name}' already exists")
        if repo.head() is None and start == "HEAD":
            repo._put("HEAD", f"ref: refs/heads/{name}\n")
        else:
            sha = repo.commit_id(start)
            travel(repo, sha)
            if start != "HEAD":
                list_local(ctx, repo, sha)
            repo.set_branch(name, sha, f"branch: Created from {start}")
            repo.point_head(name, sha, f"checkout: moving from {here} to {name}")
        ctx.err(f"Switched to a new branch '{name}'")
        return 0
    if detach:
        sha = repo.commit_id(name)
        travel(repo, sha)
        list_local(ctx, repo, sha)
        repo.point_head("", sha, f"checkout: moving from {here} to {name}", detach=True)
        ctx.err(f"HEAD is now at {short(sha)} {repo.commit(sha)['subject']}")
        return 0
    if name == repo.head_branch():
        if repo.head():
            list_local(ctx, repo, repo.head())
        ctx.err(f"Already on '{name}'")
        return 0
    free_branch(repo, name)
    left = repo.head() if repo.head_branch() is None else None
    travel(repo, repo.branch(name))
    list_local(ctx, repo, repo.branch(name))
    repo.point_head(name, repo.branch(name), f"checkout: moving from {here} to {name}")
    if left:
        ctx.err(f"Previous HEAD position was {short(left)} {repo.commit(left)['subject']}")
    ctx.err(f"Switched to branch '{name}'")
    return 0


def free_branch(repo: Repo, name: str) -> None:
    if repo.desk_of(name):
        raise GitError(f"fatal: '{name}' is already used by worktree at '{repo.desk_of(name).root}'")


@command("worktree")
def git_worktree(ctx, args):
    """A second working folder on another branch, sharing one history: how parallel agents stay out of each other's way."""
    action = args[0] if args else ""
    options, words, _ = split(args[1:], ("-b",))
    repo = open_repo(ctx)
    if action == "add" and 1 <= len(words) <= 2:
        allow("worktree add", options, "-b", "--detach", "-d")
        root = posixpath.normpath(posixpath.join(ctx.sh.cwd, words[0]))
        new, start = options.get("-b"), words[1] if len(words) > 1 else "HEAD"
        detach = "--detach" in options or "-d" in options
        try:
            sha = repo.commit_id(start)
        except GitError:
            raise GitError(f"fatal: invalid reference: {start}") from None
        name = new
        if not new and not detach:
            name = posixpath.basename(root) if len(words) == 1 else start
            if len(words) == 1 and repo.branch(name) is None:
                new = name
            elif repo.branch(name) is None:
                name, detach = None, True
        if new:
            ctx.err(f"Preparing worktree (new branch '{new}')")
            if not valid_name(new):
                raise GitError(f"fatal: '{new}' is not a valid branch name", 255)
            if repo.branch(new):
                raise GitError(f"fatal: a branch named '{new}' already exists", 255)
            repo._put(f"refs/heads/{new}", sha + "\n")
            repo._log(f"refs/heads/{new}", None, sha, f"branch: Created from {start}")
        elif detach:
            name = None
            ctx.err(f"Preparing worktree (detached HEAD {short(sha)})")
        else:
            sha = repo.branch(name)
            ctx.err(f"Preparing worktree (checking out '{name}')")
        if ctx.fs.is_file(root) or (ctx.fs.is_dir(root) and ctx.fs.listdir(root)):
            raise GitError(f"fatal: '{words[0]}' already exists")
        if name and not new:
            free_branch(repo, name)
        repo.add_desk(root, name, sha)
        ctx.line(f"HEAD is now at {short(sha)} {repo.commit(sha)['subject']}")
        return 0
    if action == "list" and not words:
        allow("worktree list", options)
        desks = repo.desks()
        width = max(len(d.root) for d in desks)
        for d in desks:
            where = f"[{d.head_branch()}]" if d.head_branch() else "(detached HEAD)"
            gone = "" if d is desks[0] or ctx.fs.exists(d.root + "/.git") else " prunable"
            ctx.line(f"{d.root:<{width}}  {short(d.head() or ZERO)} {where}{gone}")
        return 0
    if action == "remove" and len(words) == 1:
        allow("worktree remove", options, "--force", "-f")
        root = posixpath.normpath(posixpath.join(ctx.sh.cwd, words[0]))
        desks = repo.desks()
        desk = next((d for d in desks if d.root == root or d.root.endswith("/" + words[0])), None)
        if desk is None:
            raise GitError(f"fatal: '{words[0]}' is not a working tree")
        if desk is desks[0]:
            raise GitError(f"fatal: '{words[0]}' is a main working tree")
        if ctx.fs.exists(desk.root + "/.git"):
            if not options and (desk.work_snapshot() != desk.index() or desk.index() != desk.snapshot(desk.head())):
                raise GitError(f"fatal: '{words[0]}' contains modified or untracked files, use --force to delete it")
            ctx.fs.remove(desk.root)
        ctx.fs.remove(desk.git)
        if (ctx.sh.cwd + "/").startswith(desk.root + "/"):
            ctx.sh.cwd = desks[0].root                # real bash would leave you in a folder that no longer exists
        return 0
    if action == "prune" and not words:
        for d in repo.desks()[1:]:
            if not ctx.fs.exists(d.root + "/.git"):
                ctx.fs.remove(d.git)
        return 0
    ctx.err("usage: git worktree add [-b <new-branch>] <path> [<commit-ish>]\n   or: git worktree list\n"
            "   or: git worktree remove [-f] <worktree>\n   or: git worktree prune")
    return 129


@command("switch")
def git_switch(ctx, args):
    options, words, _ = split(args, ("-c", "--create"))
    allow("switch", options, "-c", "--create", "--detach", "-")
    repo = open_repo(ctx)
    create = options.get("-c") or options.get("--create")
    if create:
        return switch_to(ctx, repo, create, True, words[0] if words else "HEAD")
    if not words:
        raise GitError("fatal: missing branch or commit argument")
    name = previous_branch(repo) if words[0] == "-" else words[0]
    if "--detach" in options:
        return switch_to(ctx, repo, name, detach=True)
    if repo.branch(name) is None and name != repo.head_branch():
        if repo._base(name):
            raise GitError(f"fatal: a branch is expected, got commit '{name}'\n"
                           "hint: If you want to detach HEAD at the commit, try again with the --detach option.")
        raise GitError(f"fatal: invalid reference: {name}")
    return switch_to(ctx, repo, name)


def previous_branch(repo: Repo) -> str:
    for _, why in repo.reflog():
        found = re.match(r"checkout: moving from (\S+) to ", why)
        if found:
            return found.group(1)
    raise GitError("fatal: invalid reference: @{-1}")


@command("checkout")
def git_checkout(ctx, args):
    options, words, paths = split(args, ("-b",))
    allow("checkout", options, "-b", "--detach")
    repo = open_repo(ctx)
    if "-b" in options:
        return switch_to(ctx, repo, options["-b"], True, words[0] if words else "HEAD")
    if paths is not None:
        return git_restore(ctx, ([f"--source={words[0]}", "--staged", "--worktree"] if words else []) + ["--"] + paths)
    if not words:
        return git_status(ctx, ["-s"])
    name = previous_branch(repo) if words[0] == "-" else words[0]
    if repo.branch(name) or name == repo.head_branch():
        return switch_to(ctx, repo, name)
    if repo._base(re.split(r"[~^]", name)[0]):
        ctx.err(f"Note: switching to '{name}'.\n\nYou are in 'detached HEAD' state. You can look around, make experimental\n"
                "changes and commit them, and you can discard any commits you make in this\n"
                "state without impacting any branches by switching back to a branch.\n\n"
                "If you want to create a new branch to retain commits you create, you may\n"
                "do so (now or later) by using -c with the switch command. Example:\n\n  git switch -c <new-branch-name>\n")
        return switch_to(ctx, repo, name, detach=True)
    if inside(ctx, repo, words[0]) in repo.index():
        return git_restore(ctx, ["--"] + words)
    raise GitError(f"error: pathspec '{words[0]}' did not match any file(s) known to git", 1)


@command("merge")
def git_merge(ctx, args):
    options, words, _ = split(args, ("-m",))
    allow("merge", options, "--no-ff", "--ff-only", "--abort", "--continue", "--no-edit", "-m")
    repo = open_repo(ctx)
    merging = repo._get("MERGE_HEAD")
    if "--abort" in options:
        if not merging:
            raise GitError("fatal: There is no merge to abort (MERGE_HEAD missing).")
        hard_reset(repo, repo.head())
        return 0
    if "--continue" in options:
        if not merging:
            raise GitError("fatal: There is no merge in progress (MERGE_HEAD missing).")
        return git_commit(ctx, [])
    if repo.unmerged():
        raise GitError("error: Merging is not possible because you have unmerged files.\n"
                       "hint: Fix them up in the work tree, and then use 'git add/rm <file>'\n"
                       "hint: as appropriate to mark resolution and make a commit.\n"
                       "fatal: Exiting because of an unresolved conflict.")
    if merging:
        raise GitError("fatal: You have not concluded your merge (MERGE_HEAD exists).\n"
                       "Please, commit your changes before you merge.")
    if len(words) != 1:
        raise GitError("usage: git merge [--no-ff] [-m <message>] <branch>", 129)
    name = words[0]
    if repo._base(re.split(r"[~^]", name)[0]) is None:
        raise GitError(f"merge: {name} - not something we can merge", 1)
    ours, theirs = need_head(repo), repo.commit_id(name)
    base = repo.merge_base(ours, theirs)
    if base is None:
        raise GitError("fatal: refusing to merge unrelated histories")
    if base == theirs:
        ctx.line("Already up to date.")
        return 0
    old, target = repo.snapshot(ours), repo.snapshot(theirs)
    index = repo.index()
    if base == ours and "--no-ff" not in options:       # nothing happened on our side: just move the branch label
        ctx.line(f"Updating {short(ours)}..{short(theirs)}")
        refuse_overwrite(*repo.blocked_by_local(old, target), "merge", "merge")
        ctx.line("Fast-forward")
        travel(repo, theirs)
        repo._put("ORIG_HEAD", ours + "\n")
        repo.move_head(theirs, f"merge {name}: Fast-forward")
        for line in stat(old, target, blob_text(repo)) + modes(old, target):
            ctx.line(line)
        return 0
    if "--ff-only" in options:
        raise GitError("fatal: Not possible to fast-forward, aborting.")
    merged, written, unmerged, messages = repo.merge_snapshots(repo.snapshot(base), old, target, "HEAD", name)
    if index != old:
        refuse_overwrite([p for p in sorted(set(index) | set(old)) if index.get(p) != old.get(p)], [], "merge", "merge")
    edited, untracked = repo.blocked_by_local(old, {**merged, **{p: ("", "") for p in unmerged}})
    refuse_overwrite(edited, untracked, "merge", "merge")
    here = repo.head_branch()
    kind = "branch" if repo.branch(name) else "commit"
    message = options.get("-m") or f"Merge {kind} '{name}'" + (f" into {here}" if here not in ("main", "master", None) else "")
    repo._put("ORIG_HEAD", ours + "\n")
    repo.update_worktree(old, merged)
    for path, (mode, text) in written.items():
        repo.put_file(path, mode, text)
    repo.write_index(merged, unmerged)
    for line in messages:
        ctx.line(line)
    if unmerged:
        repo._put("MERGE_HEAD", theirs + "\n")
        repo._put("MERGE_MSG", f"{message}\n\n# Conflicts:\n" + "".join(f"#\t{p}\n" for p in unmerged))
        repo._put("MERGE_CONFLICTS", "yes\n")
        ctx.line("Automatic merge failed; fix conflicts and then commit the result.")
        return 1
    sha = repo.write_commit(repo.write_tree(merged), [ours, theirs], message, author(ctx, repo))
    repo.move_head(sha, f"merge {name}: Merge made by the 'ort' strategy.")
    ctx.line("Merge made by the 'ort' strategy.")
    for line in stat(old, merged, blob_text(repo)) + modes(old, merged):
        ctx.line(line)


# ------------------------------------------------------------------ undoing
def hard_reset(repo: Repo, sha: str) -> None:
    new = repo.snapshot(sha)
    known = set(repo.index()) | set(repo.unmerged()) | set(repo.snapshot(repo.head()))
    for p in known - set(new):
        repo.drop_file(p)
    repo.update_worktree({}, new)
    repo.write_index(new)
    for name in ("MERGE_HEAD", "MERGE_MSG", "MERGE_CONFLICTS"):
        repo._drop(name)


@command("restore")
def git_restore(ctx, args):
    options, words, rest = split(args, ("-s", "--source"))
    allow("restore", options, "--staged", "-S", "--worktree", "-W", "-s", "--source")
    repo = open_repo(ctx)
    words += rest or []
    if not words:
        raise GitError("fatal: you must specify path(s) to restore")
    staged = "--staged" in options or "-S" in options
    to_disk = not staged or "--worktree" in options or "-W" in options
    source = options.get("-s") or options.get("--source")
    index = repo.index()
    origin = repo.snapshot(repo.commit_id(source)) if source else repo.snapshot(repo.head()) if staged else index
    for word in words:
        spec = inside(ctx, repo, word)
        hits = [p for p in sorted(set(origin) | (set(index) if staged or source else set())) if under(p, spec)]
        if not hits:
            raise GitError(f"error: pathspec '{word}' did not match any file(s) known to git", 1)
        for p in hits:
            if staged:
                index.pop(p, None)
                if p in origin:
                    index[p] = origin[p]
            if to_disk:
                if p in origin:
                    repo.put_file(p, origin[p][0], repo.blob(origin[p][1]))
                else:
                    repo.drop_file(p)
    if staged:
        repo.write_index(index, repo.unmerged())
    return 0


@command("reset")
def git_reset(ctx, args):
    options, words, paths = split(args)
    allow("reset", options, "--soft", "--mixed", "--hard")
    repo = open_repo(ctx)
    target = "HEAD"
    if words and (repo._base(re.split(r"[~^]", words[0])[0]) or not ctx.fs.exists(words[0], ctx.sh.cwd)):
        target = words.pop(0)
    if words or paths:                                   # git reset <file> = unstage
        return git_restore(ctx, ["--staged", f"--source={target}", "--"] + words + (paths or []))
    sha, old = repo.commit_id(target), need_head(repo)
    if "--hard" in options:
        hard_reset(repo, sha)
    elif "--soft" not in options:
        repo.write_index(repo.snapshot(sha))
        repo._drop("MERGE_HEAD")
    repo._put("ORIG_HEAD", old + "\n")
    repo.move_head(sha, f"reset: moving to {target}")
    if "--hard" in options:
        ctx.line(f"HEAD is now at {short(sha)} {repo.commit(sha)['subject']}")
    elif "--soft" not in options:
        _, unstaged, _, _ = changes(repo)
        if unstaged:
            ctx.line("Unstaged changes after reset:")
            for kind, p in unstaged:
                ctx.line(f"{'D' if kind == 'deleted' else 'M'}\t{p}")


@command("revert")
def git_revert(ctx, args):
    options, words, _ = split(args)
    allow("revert", options, "--no-edit")
    repo = open_repo(ctx)
    if not words:
        raise GitError("usage: git revert [--no-edit] <commit>", 129)
    c, head = repo.commit(repo.commit_id(words[0])), need_head(repo)
    if len(c["parents"]) > 1:
        raise GitError(f"error: commit {c['sha']} is a merge but no -m option was given.\nfatal: revert failed", 1)
    old = repo.snapshot(head)
    if repo.index() != old or changes(repo)[1]:
        raise GitError("error: your local changes would be overwritten by revert.\n"
                       "hint: commit your changes or stash them to proceed.\nfatal: revert failed")
    before = repo.snapshot(c["parents"][0] if c["parents"] else None)
    merged, _, unmerged, messages = repo.merge_snapshots(repo.snapshot(c["sha"]), old, before, "HEAD",
                                                         f"parent of {short(c['sha'])} ({c['subject']})")
    if unmerged:
        raise GitError("\n".join(messages) + f"\nerror: could not revert {short(c['sha'])}... {c['subject']}\n"
                       "(in this simulator a revert that conflicts changes nothing; undo it by hand and commit)", 1)
    if merged == old:
        raise GitError("nothing to commit: that change is no longer in the project", 1)
    message = f"Revert \"{c['subject']}\"\n\nThis reverts commit {c['sha']}."
    sha = repo.write_commit(repo.write_tree(merged), [head], message, author(ctx, repo))
    repo.update_worktree(old, merged)
    repo.write_index(merged)
    repo.move_head(sha, f"revert: {message.splitlines()[0]}")
    ctx.line(f"[{repo.head_branch() or 'detached HEAD'} {short(sha)}] {message.splitlines()[0]}")
    for line in stat(old, merged, blob_text(repo))[-1:] + modes(old, merged):
        ctx.line(line)


@command("stash")
def git_stash(ctx, args):
    options, words, _ = split(args, ("-m",))
    allow("stash", options, "-m")
    repo = open_repo(ctx)
    action = words[0] if words else "push"
    log = repo.reflog("refs/stash")
    if action == "list":
        for i, (_, why) in enumerate(log):
            ctx.line(f"stash@{{{i}}}: {why}")
        return 0
    if action == "push":
        head = need_head(repo)
        index, work = repo.index(), repo.worktree()
        snap = {p: (m, repo.write_blob(t)) for p, (m, t) in work.items() if p in index}
        if snap == repo.snapshot(head) and index == snap:
            ctx.line("No local changes to save")
            return 0
        where = f"{repo.head_branch() or '(no branch)'}: {short(head)} {repo.commit(head)['subject']}"
        why = f"On {repo.head_branch()}: {options['-m']}" if "-m" in options else f"WIP on {where}"
        saved = repo.write_commit(repo.write_tree(index), [head], f"index on {where}", author(ctx, repo))
        sha = repo.write_commit(repo.write_tree(snap), [head, saved], why, author(ctx, repo), end="")
        old = (repo._get("refs/stash") or "").strip()
        repo._put("refs/stash", sha + "\n")
        repo._log("refs/stash", old, sha, why)
        hard_reset(repo, head)
        ctx.line(f"Saved working directory and index state {why}")
        return 0
    if action not in ("pop", "apply", "drop"):
        raise GitError(f"fatal: unknown stash command: {action} (here: push, pop, apply, drop, list)", 129)
    if not log:
        raise GitError("No stash entries found.", 1)
    sha = log[0][0]
    if action != "drop":
        c = repo.commit(sha)
        head = repo.snapshot(repo.head())
        merged, written, unmerged, messages = repo.merge_snapshots(repo.snapshot(c["parents"][0]), head, repo.snapshot(sha),
                                                                   "Updated upstream", "Stashed changes")
        refuse_overwrite(*repo.blocked_by_local(head, merged), "merge", "merge")
        repo.update_worktree(head, merged)
        for path, (mode, text) in written.items():
            repo.put_file(path, mode, text)
        repo.write_index({**repo.index(), **{p: v for p, v in merged.items() if p not in head}}, unmerged)
        for line in messages:
            ctx.line(line)
        git_status(ctx, [])
        if unmerged:
            ctx.err("The stash entry is kept in case you need it again.")
            return 1
    if action != "apply":
        lines = (repo._get("logs/refs/stash") or "").splitlines()[:-1]
        if lines:
            repo._put("logs/refs/stash", "\n".join(lines) + "\n")
            repo._put("refs/stash", lines[-1].split()[1] + "\n")
        else:
            repo._drop("logs/refs/stash")
            repo._drop("refs/stash")
        ctx.line(f"Dropped refs/stash@{{0}} ({sha})")


@command("reflog")
def git_reflog(ctx, args):
    repo = open_repo(ctx)
    options, words, _ = split(args, ("-n",))
    limit = options.get("-n") or next((o[1:] for o in options if o[1:].isdigit()), None)
    name = words[0] if words else "HEAD"
    entries = repo.reflog(name if name == "HEAD" else f"refs/heads/{name}")
    for i, (sha, why) in enumerate(entries[:int(limit)] if limit else entries):
        names = "" if ctx.piped else decoration(repo, sha)
        ctx.line(f"{short(sha)}{names} {name}@{{{i}}}: {why}")


@command("tag")
def git_tag(ctx, args):
    options, words, _ = split(args, ("-d",))
    allow("tag", options, "-d")
    repo = open_repo(ctx)
    if "-d" in options:
        sha = (repo._get(f"refs/tags/{options['-d']}") or "").strip()
        if not sha:
            raise GitError(f"error: tag '{options['-d']}' not found.", 1)
        repo._drop(f"refs/tags/{options['-d']}")
        ctx.line(f"Deleted tag '{options['-d']}' (was {short(sha)})")
    elif words:
        if repo._get(f"refs/tags/{words[0]}"):
            raise GitError(f"fatal: tag '{words[0]}' already exists")
        repo._put(f"refs/tags/{words[0]}", repo.commit_id(words[1] if len(words) > 1 else "HEAD") + "\n")
    else:
        for name in repo.tags():
            ctx.line(name)


# ---------------------------------------------------------- under the hood
@command("hash-object")
def git_hash_object(ctx, args):
    options, words, _ = split(args)
    allow("hash-object", options, "--stdin", "-w")
    texts = [ctx.stdin or ""] if "--stdin" in options else []
    for word in words:
        if not ctx.fs.is_file(word, ctx.sh.cwd):
            raise GitError(f"fatal: could not open '{word}' for reading: No such file or directory")
        texts.append(ctx.fs.read(word, ctx.sh.cwd))
    for text in texts:
        ctx.line(open_repo(ctx).write_blob(text) if "-w" in options else blob_id(text))


@command("cat-file")
def git_cat_file(ctx, args):
    options, words, _ = split(args)
    allow("cat-file", options, "-p", "-t", "-s")
    if not words or not options:
        raise GitError("usage: git cat-file (-t | -s | -p) <object>", 129)
    repo = open_repo(ctx)
    try:
        sha = repo.resolve(words[0])
        kind, text = repo.read(sha)
    except GitError:
        raise GitError(f"fatal: Not a valid object name {words[0]}")
    if "-t" in options:
        ctx.line(kind)
    elif "-s" in options:
        ctx.line((repo._get(f"objects/{sha[:2]}/{sha[2:]}") or "").split("\n")[0].split()[1])
    else:
        ctx.out(text)


@command("ls-tree")
def git_ls_tree(ctx, args):
    options, words, _ = split(args)
    allow("ls-tree", options, "-r", "--name-only")
    repo = open_repo(ctx)
    sha = repo.resolve(words[0] if words else "HEAD")
    tree = repo.commit(sha)["tree"] if repo.read(sha)[0] == "commit" else sha
    rows = ([(m, "blob", x, p) for p, (m, x) in sorted(repo.flatten(tree).items())] if "-r" in options
            else repo.tree_entries(tree))
    for mode, kind, x, name in rows:
        ctx.line(name if "--name-only" in options else f"{mode} {kind} {x}\t{name}")


@command("ls-files")
def git_ls_files(ctx, args):
    options, _, _ = split(args)
    allow("ls-files", options, "-s", "--stage")
    repo = open_repo(ctx)
    for (path, number), (mode, sha) in sorted(repo._index_rows().items()):
        ctx.line(f"{mode} {sha} {number}\t{path}" if options else path)


@command("rev-parse")
def git_rev_parse(ctx, args):
    options, words, _ = split(args)
    allow("rev-parse", options, "--short", "--show-toplevel", "--abbrev-ref")
    repo = open_repo(ctx)
    if "--show-toplevel" in options:
        ctx.line(repo.root)
    for word in words:
        if "--abbrev-ref" in options:
            ctx.line(repo.head_branch() or "HEAD" if word == "HEAD" else word)
        else:
            sha = repo.resolve(word)
            ctx.line(short(sha) if "--short" in options else sha)


@command("check-ignore")
def git_check_ignore(ctx, args):
    options, words, _ = split(args)
    allow("check-ignore", options, "-v")
    repo = open_repo(ctx)
    code = 1
    for word in words:
        hit = repo.ignored(inside(ctx, repo, word), ctx.fs.is_dir(word, ctx.sh.cwd))
        if hit:
            code = 0
            ctx.line(f".gitignore:{hit[0]}:{hit[1]}\t{word}" if "-v" in options else word)
    return code


# ------------------------------------------------------------- entry point
# git subcommand -> the lesson it practises (see learn/git_lessons.py)
LESSON_OF = {"worktree": "git_worktree", "init": "git_status", "status": "git_status", "add": "git_add", "commit": "git_commit", "log": "git_log", "show": "git_log",
             "diff": "git_diff", "restore": "git_undo", "revert": "git_undo", "reset": "git_undo", "stash": "git_undo",
             "branch": "git_branch", "switch": "git_branch", "checkout": "git_branch", "merge": "git_merge",
             "reflog": "git_reflog", "cat-file": "git_objects", "hash-object": "git_objects", "ls-tree": "git_objects",
             "check-ignore": "git_ignore"}


def cmd_git(ctx):
    args = list(ctx.args)
    if args[:1] == ["--version"]:
        ctx.line("git version 2.43.0")
        return 0
    if not args or args[0] in ("help", "-h"):
        ctx.line("usage: git <command> [<args>]\n\nCommands in this simulator:\n  " + " ".join(sorted(COMMANDS))
                 + "\n\nMore: man git")
        return 0 if args else 1
    name = args[0]
    if name in NETWORK:
        if name == "remote" and len(args) == 1:
            return 0                                     # no remotes: git prints nothing
        ctx.err({"clone": "fatal: unable to access the repository: Could not resolve host",
                 "remote": "fatal: this simulator has no remotes"}.get(name, "fatal: 'origin' does not appear to be a git repository"))
        ctx.err("  hint: the sim has no network. You do this one for real: `course t2.7` (a copy that survives your laptop).")
        return 128
    if name not in COMMANDS:
        import difflib
        close = difflib.get_close_matches(name, COMMANDS, n=1)
        ctx.err(f"git: '{name}' is not a git command. See 'git --help'."
                + (f"\n\nThe most similar command is\n\t{close[0]}" if close else ""))
        return 1
    try:
        code = COMMANDS[name](ctx, args[1:]) or 0
    except GitError as exc:
        ctx.err(exc.message)
        code = exc.code
    except VFSError as exc:
        ctx.err(f"fatal: {exc.path}: {exc.reason}")
        code = 128
    if code == 0 and name in LESSON_OF:
        ctx.sh.on_use(LESSON_OF[name], True)
    return code


def subcommands() -> list[str]:
    return sorted(COMMANDS)
