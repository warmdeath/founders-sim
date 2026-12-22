"""A small but honest git, working on the virtual filesystem.

How git works, in five sentences:

  1. Git stores OBJECTS. Each object's name is the SHA-1 hash of its content,
     so the same content always has the same name - on every computer.
  2. A BLOB is a file's content. A TREE is a folder: a list of names pointing
     to blobs and other trees. A COMMIT points to one tree (the whole project
     at that moment) and to the commit(s) that came before it (its parents).
  3. A BRANCH is a tiny text file holding one commit id. HEAD is another tiny
     file saying which branch you are on.
  4. The INDEX (staging area) is the list of files for the NEXT commit.
  5. Nearly everything else (merge, revert, stash...) is built from these parts.

The ids computed here are the REAL ones: `git hash-object` gives the same
answer in your own terminal (tests compare this module with the real git).

Simplified: objects are stored as readable text (real ones are compressed),
only the .gitignore in the top folder is read, renames show up as a delete plus
a new file, and there is no network.
"""
from __future__ import annotations

import difflib
import fnmatch
import hashlib
import re

from ..vfs import VFS, VFSError, Dir, File

ZERO = "0" * 40
EMPTY_BLOB = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


class GitError(Exception):
    """`message` is printed as real git prints it; `code` is the exit status."""

    def __init__(self, message: str, code: int = 128):
        super().__init__(message)
        self.message = message
        self.code = code


# ------------------------------------------------------------------ hashing
def object_id(kind: str, body: bytes) -> str:
    """The name of an object: SHA-1 of 'kind size NUL body'."""
    return hashlib.sha1(f"{kind} {len(body)}".encode() + b"\0" + body).hexdigest()


def blob_id(text: str) -> str:
    return object_id("blob", text.encode("utf-8"))


def _tree_bytes(entries: list[tuple[str, str, str]]) -> bytes:
    return b"".join(f"{mode.lstrip('0')} {name}".encode() + b"\0" + bytes.fromhex(sha) for mode, name, sha in entries)


# -------------------------------------------------------------- text merging
def merge3(base: str, ours: str, theirs: str, ours_name: str, theirs_name: str) -> tuple[str, bool]:
    """Three-way merge, line by line. If only one side changed a region, take
    that side. If both changed it differently, write conflict markers and
    let a human decide. Returns (text, has_conflicts)."""
    if ours == theirs or theirs == base:
        return ours, False
    if ours == base:
        return theirs, False
    b, o, t = (x.splitlines(keepends=True) for x in (base, ours, theirs))
    ours_at = {}
    for i, j, n in difflib.SequenceMatcher(None, b, o, autojunk=False).get_matching_blocks():
        ours_at.update({i + k: j + k for k in range(n)})
    theirs_at = {}
    for i, j, n in difflib.SequenceMatcher(None, b, t, autojunk=False).get_matching_blocks():
        theirs_at.update({i + k: j + k for k in range(n)})
    out: list[str] = []
    conflict = False
    ib = io = it = 0
    anchors = [i for i in range(len(b)) if i in ours_at and i in theirs_at] + [len(b)]
    for i in anchors:                                   # lines all three versions share
        jo = ours_at[i] if i < len(b) else len(o)
        jt = theirs_at[i] if i < len(b) else len(t)
        cb, co, ct = b[ib:i], o[io:jo], t[it:jt]
        if co == ct or ct == cb:
            out += co
        elif co == cb:
            out += ct
        else:
            conflict = True
            pre = 0
            while pre < min(len(co), len(ct)) and co[pre] == ct[pre]:
                pre += 1
            post = 0
            while post < min(len(co), len(ct)) - pre and co[-1 - post] == ct[-1 - post]:
                post += 1
            out += co[:pre]
            out += [f"<<<<<<< {ours_name}\n"] + _closed(co[pre:len(co) - post])
            out += ["=======\n"] + _closed(ct[pre:len(ct) - post]) + [f">>>>>>> {theirs_name}\n"]
            out += co[len(co) - post:]
        if i < len(b):
            out.append(b[i])
        ib, io, it = i + 1, jo + 1, jt + 1
    return "".join(out), conflict


def _closed(lines: list[str]) -> list[str]:
    return lines[:-1] + [lines[-1] + "\n"] if lines and not lines[-1].endswith("\n") else lines


# --------------------------------------------------------------------- diffs
def unified(old: str, new: str) -> list[str]:
    """The @@ hunks between two texts (no file header)."""
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    out = []
    for group in difflib.SequenceMatcher(None, a, b, autojunk=False).get_grouped_opcodes(3):
        i1, i2, j1, j2 = group[0][1], group[-1][2], group[0][3], group[-1][4]

        def span(start: int, stop: int) -> str:
            n = stop - start
            return f"{start + 1 if n else start}" + ("" if n == 1 else f",{n}")

        # after the @@ git shows the nearest line above that starts at the margin (e.g. a function name)
        name = next((a[k].rstrip() for k in range(i1 - 1, -1, -1) if re.match(r"[A-Za-z_$]", a[k])), "")
        out.append(f"@@ -{span(i1, i2)} +{span(j1, j2)} @@" + (f" {name[:80]}" if name else ""))
        for op, x1, x2, y1, y2 in group:
            rows = [(" ", line) for line in a[x1:x2]] if op == "equal" else \
                [("-", line) for line in a[x1:x2]] + [("+", line) for line in b[y1:y2]]
            for sign, line in rows:
                out.append(sign + line.rstrip("\n"))
                if not line.endswith("\n"):
                    out.append("\\ No newline at end of file")
    return out


def count_changes(old: str, new: str) -> tuple[int, int]:
    """(lines added, lines removed)"""
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    plus = minus = 0
    for op, x1, x2, y1, y2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            minus += x2 - x1
            plus += y2 - y1
    return plus, minus


Snapshot = dict  # path -> (mode, blob id): a whole project, flattened


class Repo:
    """One repository: `root` is the project folder, `root/.git` the database."""

    def __init__(self, fs: VFS, root: str, now=lambda: 0):
        self.fs = fs
        self.root = root
        self.git = self.common = root + "/.git"
        if fs.is_file(self.git):    # a second desk (git worktree): .git is a file that says where its private part is
            self.git = fs.lookup(self.git).content.partition("gitdir: ")[2].strip()  # type: ignore[union-attr]
            self.common = self.git.rpartition("/worktrees/")[0]
        self.now = now              # () -> unix time for new commits

    # -------------------------------------------------------- finding/creating
    @classmethod
    def find(cls, fs: VFS, cwd: str, now=lambda: 0) -> "Repo":
        """Walk up from `cwd` until a folder contains .git - exactly what git does."""
        path = cwd.rstrip("/")
        while True:
            if fs.is_file(path + "/.git/HEAD") or fs.is_file(path + "/.git"):
                repo = cls(fs, path or "", now)
                if repo._get("HEAD") is None:
                    raise GitError(f"fatal: not a git repository: {repo.git}")
                return repo
            if not path:
                raise GitError("fatal: not a git repository (or any of the parent directories): .git")
            path = path.rpartition("/")[0]

    @classmethod
    def init(cls, fs: VFS, root: str, now=lambda: 0) -> "Repo":
        repo = cls(fs, root.rstrip("/"), now)
        for d in ("objects", "refs/heads", "refs/tags", "logs/refs/heads"):
            fs.mkdir(f"{repo.git}/{d}", parents=True)
        repo._put("HEAD", "ref: refs/heads/main\n")
        repo._put("config", "[core]\n\trepositoryformatversion = 0\n\tfilemode = true\n\tbare = false\n")
        return repo

    # ------------------------------------------------------ files inside .git
    def _path(self, name: str) -> str:
        """All worktrees share objects, branches and settings; HEAD and the index are private to each."""
        shared = name.startswith(("objects/", "refs/", "logs/refs/")) or name == "config"
        return f"{self.common if shared else self.git}/{name}"

    def _get(self, name: str) -> str | None:
        path = self._path(name)
        return self.fs.lookup(path).content if self.fs.is_file(path) else None  # type: ignore[union-attr]

    def _put(self, name: str, text: str) -> None:
        path = self._path(name)
        self.fs.mkdir(path.rpartition("/")[0], parents=True)
        self.fs.write(path, text, force=True)

    def _drop(self, name: str) -> None:
        if self._get(name) is not None:
            self.fs.remove(self._path(name))

    # ---------------------------------------------------------------- objects
    def _store(self, kind: str, body: bytes, text: str) -> str:
        sha = object_id(kind, body)
        name = f"objects/{sha[:2]}/{sha[2:]}"
        if self._get(name) is None:             # same content = same name = stored once
            self._put(name, f"{kind} {len(body)}\n{text}")
        return sha

    def write_blob(self, text: str) -> str:
        return self._store("blob", text.encode("utf-8"), text)

    def write_tree(self, snapshot: Snapshot, prefix: str = "") -> str:
        """Turn a flat snapshot into nested tree objects; returns the top one's id."""
        entries: dict[str, tuple[str, str]] = {}
        for path in snapshot:
            if not path.startswith(prefix):
                continue
            name, slash, _ = path[len(prefix):].partition("/")
            if slash and name not in entries:
                entries[name] = ("040000", self.write_tree(snapshot, f"{prefix}{name}/"))
            elif not slash:
                entries[name] = snapshot[path]
        # git sorts folders as if their name ended with '/'
        rows = sorted(((mode, name, sha) for name, (mode, sha) in entries.items()),
                      key=lambda r: (r[1] + ("/" if r[0] == "040000" else "")).encode())
        text = "".join(f"{m} {'tree' if m == '040000' else 'blob'} {sha}\t{name}\n" for m, name, sha in rows)
        return self._store("tree", _tree_bytes(rows), text)

    def write_commit(self, tree: str, parents: list[str], message: str, author: tuple[str, str],
                     written: str = "", end: str = "\n") -> str:
        """`written` keeps the original author line when a commit is amended."""
        who = f"{author[0]} <{author[1]}> {self.now()} +0000"
        text = (f"tree {tree}\n" + "".join(f"parent {p}\n" for p in parents)
                + f"author {written or who}\ncommitter {who}\n\n{message.rstrip()}{end}")
        return self._store("commit", text.encode("utf-8"), text)

    def read(self, sha: str) -> tuple[str, str]:
        """(kind, readable content)"""
        raw = self._get(f"objects/{sha[:2]}/{sha[2:]}")
        if raw is None:
            raise GitError(f"fatal: bad object {sha}")
        head, _, text = raw.partition("\n")
        return head.split()[0], text

    def blob(self, sha: str) -> str:
        return "" if sha == ZERO else self.read(sha)[1]

    def commit(self, sha: str) -> dict:
        kind, text = self.read(sha)
        if kind != "commit":
            raise GitError(f"error: object {sha} is a {kind}, not a commit")
        head, _, message = text.partition("\n\n")
        out = {"sha": sha, "parents": [], "message": message}
        for line in head.splitlines():
            key, _, value = line.partition(" ")
            if key == "parent":
                out["parents"].append(value)
            else:
                out[key] = value
        name, _, rest = out["author"].partition(" <")
        email, _, when = rest.partition("> ")
        out.update(name=name, email=email, time=int(when.split()[0]), subject=message.split("\n")[0])
        return out

    def tree_entries(self, tree: str) -> list[tuple[str, str, str, str]]:
        rows = []
        for line in self.read(tree)[1].splitlines():
            meta, _, name = line.partition("\t")
            mode, kind, sha = meta.split()
            rows.append((mode, kind, sha, name))
        return rows

    def snapshot(self, commit: str | None) -> Snapshot:
        """Every file of a commit: path -> (mode, blob id)."""
        return self.flatten(self.commit(commit)["tree"]) if commit else {}

    def flatten(self, tree: str, prefix: str = "") -> Snapshot:
        out: Snapshot = {}
        for mode, kind, sha, name in self.tree_entries(tree):
            if kind == "tree":
                out.update(self.flatten(sha, f"{prefix}{name}/"))
            else:
                out[prefix + name] = (mode, sha)
        return out

    # ------------------------------------------------------- branches and HEAD
    def head_branch(self) -> str | None:
        """The branch you are on, or None when HEAD points straight at a commit ('detached')."""
        text = (self._get("HEAD") or "").strip()
        return text[len("ref: refs/heads/"):] if text.startswith("ref: refs/heads/") else None

    def head(self) -> str | None:
        """The commit you are on (None before the first commit)."""
        branch = self.head_branch()
        return self.branch(branch) if branch else (self._get("HEAD") or "").strip() or None

    def branch(self, name: str) -> str | None:
        text = self._get(f"refs/heads/{name}")
        return text.strip() if text else None

    def _names(self, folder: str) -> list[str]:
        base = f"{self.common}/{folder}"
        if not self.fs.is_dir(base):
            return []
        return sorted(n.path()[len(base) + 1:] for n in self.fs.walk(base) if isinstance(n, File))

    def desks(self) -> list["Repo"]:
        """Every working folder of this repository: the main one first, then the `git worktree`s."""
        found, base = [Repo(self.fs, self.common.rpartition("/")[0], self.now)], f"{self.common}/worktrees"
        for node in self.fs.listdir(base) if self.fs.is_dir(base) else []:
            where = f"{base}/{node.name}/gitdir"
            if self.fs.is_file(where):
                root = self.fs.lookup(where).content.strip().removesuffix("/.git")  # type: ignore[union-attr]
                desk = Repo(self.fs, root, self.now)
                desk.git, desk.common = f"{base}/{node.name}", self.common        # also right when its folder was deleted
                found.append(desk)
        return [found[0]] + sorted(found[1:], key=lambda d: d.root)

    def desk_of(self, branch: str) -> "Repo | None":
        """The working folder where this branch is open (a branch can be open in only one)."""
        return next((d for d in self.desks() if d.head_branch() == branch), None)

    def add_desk(self, root: str, branch: str | None, sha: str) -> "Repo":
        name, n = root.rpartition("/")[2], 0
        while self.fs.exists(f"{self.common}/worktrees/{name}{n or ''}"):
            n += 1
        private = f"{self.common}/worktrees/{name}{n or ''}"
        self.fs.mkdir(root, parents=True)
        self.fs.mkdir(private, parents=True)
        for file, text in (("gitdir", f"{root}/.git\n"), ("commondir", "../..\n"),
                           ("HEAD", f"ref: refs/heads/{branch}\n" if branch else sha + "\n")):
            self.fs.write(f"{private}/{file}", text)
        self.fs.write(f"{root}/.git", f"gitdir: {private}\n")
        desk = Repo(self.fs, root, self.now)
        desk._log("HEAD", None, sha, "")
        desk._log("HEAD", sha, sha, "reset: moving to HEAD")        # real git fills the new folder with a reset
        desk.update_worktree({}, desk.snapshot(sha))
        desk.write_index(desk.snapshot(sha))
        return desk

    def branches(self) -> list[str]:
        return self._names("refs/heads")

    def tags(self) -> list[str]:
        return self._names("refs/tags")

    def _log(self, ref: str, old: str | None, new: str, why: str) -> None:
        name = f"logs/{ref}"
        self._put(name, (self._get(name) or "") + f"{old or ZERO} {new} {self.now()}\t{why}\n")

    def set_branch(self, name: str, sha: str, why: str) -> None:
        old = self.branch(name)
        self._put(f"refs/heads/{name}", sha + "\n")
        self._log(f"refs/heads/{name}", old, sha, why)
        if self.head_branch() == name:
            self._log("HEAD", old, sha, why)

    def move_head(self, sha: str, why: str) -> None:
        """Advance whatever HEAD means now: the current branch, or HEAD itself."""
        branch = self.head_branch()
        if branch:
            self.set_branch(branch, sha, why)
        else:
            old = self.head()
            self._put("HEAD", sha + "\n")
            self._log("HEAD", old, sha, why)

    def point_head(self, target: str, sha: str, why: str, detach: bool = False) -> None:
        old = self.head()
        self._put("HEAD", (sha if detach else f"ref: refs/heads/{target}") + "\n")
        self._log("HEAD", old, sha, why)

    def reflog(self, ref: str = "HEAD") -> list[tuple[str, str]]:
        """[(commit id, what happened)], newest first."""
        lines = (self._get(f"logs/{ref}") or "").splitlines()
        return [(line.split()[1], line.partition("\t")[2]) for line in reversed(lines)]

    # ------------------------------------------------------------- revisions
    def resolve(self, name: str) -> str:
        """'HEAD~2', 'main', 'a1b2c3d', 'v1^', 'HEAD^{tree}', 'HEAD:README.md' -> object id."""
        bad = GitError(f"fatal: ambiguous argument '{name}': unknown revision or path not in the working tree.\n"
                       "Use '--' to separate paths from revisions, like this:\n"
                       "'git <command> [<revision>...] -- [<file>...]'")
        rev, colon, path = name.partition(":")
        if colon and rev:
            snap = self.snapshot(self.resolve(rev))
            if path in snap:
                return snap[path][1]
            raise GitError(f"fatal: path '{path}' does not exist in '{rev}'")
        found = re.match(r"^(.*?)((?:~\d*|\^\{\w+\}|\^\d*)*)$", name)
        base, steps = found.group(1), found.group(2)
        sha = self._base(base)
        if sha is None:
            raise bad
        for step in re.findall(r"~\d*|\^\{\w+\}|\^\d*", steps):
            if step == "^{tree}":
                return self.commit(sha)["tree"]
            if step.startswith("^{"):
                continue
            n = int(step[1:] or 1)
            for _ in range(n if step[0] == "~" else 1):
                parents = self.commit(sha)["parents"]
                pick = 0 if step[0] == "~" else n - 1
                if step == "^0":
                    break
                if pick >= len(parents):
                    raise bad
                sha = parents[pick]
        return sha

    def _base(self, name: str) -> str | None:
        found = re.match(r"^(.*)@\{(\d+)\}$", name)
        if found:
            ref = found.group(1) or "HEAD"
            ref = ref if ref == "HEAD" else "refs/stash" if ref == "stash" else f"refs/heads/{ref}"
            log = self.reflog(ref)
            return log[int(found.group(2))][0] if int(found.group(2)) < len(log) else None
        if name in ("HEAD", "@", ""):
            return self.head() if name else None
        if name in ("MERGE_HEAD", "ORIG_HEAD"):
            return (self._get(name) or "").strip() or None
        for place in ("refs/heads/", "refs/tags/", "refs/"):
            text = self._get(place + name)
            if text:
                return text.strip()
        if re.fullmatch(r"[0-9a-f]{4,40}", name):
            folder = f"{self.common}/objects/{name[:2]}"
            if self.fs.is_dir(folder):
                hits = [name[:2] + n.name for n in self.fs.listdir(folder) if (name[:2] + n.name).startswith(name)]
                if len(hits) == 1:
                    return hits[0]
        return None

    def commit_id(self, name: str) -> str:
        sha = self.resolve(name)
        self.commit(sha)
        return sha

    # --------------------------------------------------------------- history
    def ancestors(self, sha: str | None) -> set[str]:
        seen: set[str] = set()
        todo = [sha] if sha else []
        while todo:
            x = todo.pop()
            if x not in seen:
                seen.add(x)
                todo += self.commit(x)["parents"]
        return seen

    def merge_base(self, a: str, b: str) -> str | None:
        """The newest commit both histories share: where the branches split."""
        shared = self.ancestors(a) & self.ancestors(b)
        older = set()
        for x in shared:
            older |= self.ancestors(x) - {x}
        best = sorted(shared - older, key=lambda x: self.commit(x)["time"])
        return best[-1] if best else None

    # ----------------------------------------------------- index (staging area)
    def index(self) -> Snapshot:
        return {p: v for (p, stage), v in self._index_rows().items() if stage == 0}

    def unmerged(self) -> dict[str, dict[int, tuple[str, str]]]:
        """Files with an unresolved conflict: path -> {1: base, 2: ours, 3: theirs}"""
        out: dict = {}
        for (path, stage), v in self._index_rows().items():
            if stage:
                out.setdefault(path, {})[stage] = v
        return out

    def _index_rows(self) -> dict:
        rows = {}
        for line in (self._get("index") or "").splitlines():
            meta, _, path = line.partition("\t")
            mode, sha, stage = meta.split()
            rows[path, int(stage)] = (mode, sha)
        return rows

    def write_index(self, entries: Snapshot, unmerged: dict | None = None) -> None:
        rows = {(p, 0): v for p, v in entries.items()}
        for path, stages in (unmerged or {}).items():
            rows.pop((path, 0), None)
            rows.update({(path, stage): v for stage, v in stages.items()})
        self._put("index", "".join(f"{m} {sha} {stage}\t{p}\n" for (p, stage), (m, sha) in sorted(rows.items())))

    # ---------------------------------------------------------- working folder
    def ignored(self, path: str, is_dir: bool = False) -> tuple[int, str] | None:
        """The (line number, pattern) of .gitignore that hides this path, or None."""
        gi = f"{self.root}/.gitignore"
        if not self.fs.is_file(gi):
            return None
        hit = None
        parts = path.split("/")
        for n, line in enumerate(self.fs.lookup(gi).content.splitlines(), 1):  # type: ignore[union-attr]
            pattern = line.strip()
            if not pattern or pattern.startswith("#"):
                continue
            negate = pattern.startswith("!")
            body = pattern.lstrip("!")
            only_dir, body = body.endswith("/"), body.rstrip("/")
            anchored, body = "/" in body, body.lstrip("/")
            for i in range(1, len(parts) + 1):          # a hidden folder hides everything inside it
                folder = i < len(parts) or is_dir
                if only_dir and not folder:
                    continue
                target = "/".join(parts[:i]) if anchored else parts[i - 1]
                if fnmatch.fnmatchcase(target, body):
                    hit = None if negate else (n, pattern)
        return hit

    def worktree(self) -> dict[str, tuple[str, str]]:
        """Files as they are on disk now: path -> (mode, content). Ignored files that aren't tracked are left out."""
        tracked = {p for p, _ in self._index_rows()}
        out = {}

        def visit(folder: Dir, prefix: str) -> None:
            for node in folder.children.values():
                path = prefix + node.name
                if isinstance(node, Dir):
                    if node.name != ".git" and ".git" not in node.children:
                        visit(node, path + "/")
                elif path != ".git" and (path in tracked or not self.ignored(path)):
                    out[path] = ("100755" if node.mode & 0o111 else "100644", node.content)  # type: ignore[union-attr]
        visit(self.fs.lookup(self.root or "/"), "")  # type: ignore[arg-type]
        return out

    def work_snapshot(self, files: dict | None = None) -> Snapshot:
        files = self.worktree() if files is None else files
        return {p: (mode, blob_id(text)) for p, (mode, text) in files.items()}

    def put_file(self, path: str, mode: str, text: str) -> None:
        full = f"{self.root}/{path}"
        self.fs.mkdir(full.rpartition("/")[0], parents=True)
        self.fs.write(full, text, mode=0o755 if mode == "100755" else 0o644, force=True)

    def drop_file(self, path: str) -> None:
        """Delete a file, and the folders it leaves empty (git doesn't track empty folders)."""
        full = f"{self.root}/{path}"
        if self.fs.is_file(full):
            self.fs.remove(full)
        folder = full.rpartition("/")[0]
        while folder != self.root and self.fs.is_dir(folder) and not self.fs.listdir(folder):
            self.fs.remove(folder)
            folder = folder.rpartition("/")[0]

    def update_worktree(self, old: Snapshot, new: Snapshot) -> None:
        """Make the files on disk match `new`, touching only what differs from `old`."""
        for path in old:
            if path not in new:
                self.drop_file(path)
        for path, (mode, sha) in new.items():
            if old.get(path) != (mode, sha):
                self.put_file(path, mode, self.blob(sha))

    def blocked_by_local(self, old: Snapshot, new: Snapshot) -> tuple[list[str], list[str]]:
        """Files that moving from `old` to `new` would overwrite: (edited, untracked)."""
        index, work = self.index(), self.work_snapshot()
        edited, untracked = [], []
        for path in sorted(set(old) | set(new)):
            if old.get(path) == new.get(path):
                continue
            if path in index or path in old:
                if (index.get(path) != old.get(path) or work.get(path) != index.get(path)) and work.get(path) != new.get(path):
                    edited.append(path)
            elif path in work and work[path] != new.get(path):
                untracked.append(path)
        return edited, untracked

    # ---------------------------------------------------------------- merging
    def merge_snapshots(self, base: Snapshot, ours: Snapshot, theirs: Snapshot, ours_name: str, theirs_name: str):
        """Three-way merge of whole projects.
        Returns (merged snapshot, files to write {path: (mode, text)}, unmerged stages, messages)."""
        merged: Snapshot = {}
        written: dict[str, tuple[str, str]] = {}
        unmerged: dict[str, dict] = {}
        messages: list[str] = []
        for path in sorted(set(base) | set(ours) | set(theirs)):
            b, o, t = base.get(path), ours.get(path), theirs.get(path)
            if o == t or t == b:
                pick = o
            elif o == b:
                pick = t
            elif o and t:
                messages.append(f"Auto-merging {path}")
                text, conflict = merge3(self.blob(b[1]) if b else "", self.blob(o[1]), self.blob(t[1]),
                                        ours_name, theirs_name)
                mode = t[0] if b and o[0] == b[0] else o[0]
                if conflict:
                    messages.append(f"CONFLICT ({'content' if b else 'add/add'}): Merge conflict in {path}")
                    unmerged[path] = {k: v for k, v in ((1, b), (2, o), (3, t)) if v}
                    written[path] = (mode, text)
                    merged[path] = o
                    continue
                pick = (mode, self.write_blob(text))
            else:                                       # one side deleted it, the other changed it
                kept, left = (ours_name, theirs_name) if o else (theirs_name, ours_name)
                messages.append(f"CONFLICT (modify/delete): {path} deleted in {left} and modified in {kept}.  "
                                f"Version {kept} of {path} left in tree.")
                unmerged[path] = {k: v for k, v in ((1, b), (2, o), (3, t)) if v}
                keep = o or t
                written[path] = (keep[0], self.blob(keep[1]))
                merged[path] = keep
                continue
            if pick:
                merged[path] = pick
        return merged, written, unmerged, messages

    # ----------------------------------------------- used by the game's agents
    def commit_on_branch(self, branch: str, start: str, changes: dict[str, str], message: str,
                         author: tuple[str, str]) -> str:
        """Commit files straight onto a branch without touching your working folder
        (as if someone worked in their own copy)."""
        tip = self.branch(branch) or start
        snap = self.snapshot(tip)
        old = dict(snap)
        clean = self.head_branch() == branch and self.index() == old and \
            {p: v for p, v in self.work_snapshot().items() if p in old} == old
        for path, text in changes.items():
            snap[path] = ("100644", self.write_blob(text))
        sha = self.write_commit(self.write_tree(snap), [tip], message, author)
        self.set_branch(branch, sha, f"commit: {message.splitlines()[0]}")
        if clean:                                       # you are standing on it: bring your files along
            self.update_worktree(old, snap)
            self.write_index(snap)
        return sha

    def merge_into(self, target: str, source: str, message: str, author: tuple[str, str]) -> tuple[str, list[str]]:
        """Merge branch `source` into `target` with a merge commit. Where both changed the same lines, keep both
        (git calls that a 'union' merge). Returns (why it was impossible or "", files where both were kept)."""
        a, b = self.branch(target), self.branch(source)
        if a is None or b is None:
            return f"branch '{target if a is None else source}' no longer exists", []
        if b in self.ancestors(a):
            return "", []                               # you already merged it yourself
        old = self.snapshot(a)
        merged, written, unmerged, _ = self.merge_snapshots(self.snapshot(self.merge_base(a, b)), old, self.snapshot(b),
                                                            target, source)
        markers = (f"<<<<<<< {target}\n", "=======\n", f">>>>>>> {source}\n")
        for path, (mode, text) in written.items():
            merged[path] = (mode, self.write_blob("".join(x for x in text.splitlines(True) if x not in markers)))
        here = self.head_branch() == target
        if here:
            if self._get("MERGE_HEAD"):
                return "you are in the middle of another merge", []
            edited, untracked = self.blocked_by_local(old, merged)
            if edited or untracked:
                return "your local changes would be overwritten: " + ", ".join(edited + untracked), []
            index = self.index()
        sha = self.write_commit(self.write_tree(merged), [a, b], message, author)
        self.set_branch(target, sha, f"merge {source}: Merge made by the 'ort' strategy.")
        if here:
            self.update_worktree(old, merged)
            for path in set(old) | set(merged):         # staged work on other files stays staged
                if merged.get(path) is None:
                    index.pop(path, None)
                elif merged[path] != old.get(path):
                    index[path] = merged[path]
            self.write_index(index)
        return "", list(unmerged)


__all__ = ["Repo", "GitError", "VFSError", "blob_id", "object_id", "merge3", "unified", "count_changes", "ZERO"]
