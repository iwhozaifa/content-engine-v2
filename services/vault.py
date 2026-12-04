"""Obsidian vault backend: the same interface as services.notion.Notion, over Markdown notes.

One note per row: <folder>/<title>.md. YAML frontmatter holds the properties (same names as in Notion),
relations are [[wikilinks]]. A note you create by hand works too: its id is its path ("Idea Bank/My idea").
"""
import datetime
import hashlib
import os
import re
import subprocess
import uuid
from pathlib import Path

import yaml

from services.notion import Notion, NotionError, ReadOnlyError, plain, prop_value
from services.props import values
from services.query import match

BAD_NAME = re.compile(r'[\\/:*?"<>|#^\[\]]')
LINK = re.compile(r"\[\[([^\]|#]+)[^\]]*\]\]")
DATE = re.compile(r"\d{4}-\d\d-\d\d(T[\d:.+\-Z]+)?")
SEPARATOR = re.compile(r"\|[\s:|-]+\|?")
LIST_TYPES = ("bulleted_list_item", "numbered_list_item", "to_do")


class VaultError(NotionError):
    """A missing vault, folder or note. Subclasses NotionError so ping and callers catch it the same way."""

    def __init__(self, message):
        Exception.__init__(self, f"Vault: {message}")
        self.status, self.code = 404, "not_found"


def _rt(s):
    return [{"type": "text", "text": {"content": s}, "plain_text": s}]


def _cell(s):
    return s.replace("|", "\\|").replace("\n", "<br>")


def _cells(line):
    s = line.strip()
    s = s[1:-1] if s.endswith("|") and len(s) > 1 else s[1:]
    return [c.strip().replace("\\|", "|").replace("<br>", "\n") for c in re.split(r"(?<!\\)\|", s)]


def _row(cells):
    return "| " + " | ".join(_cell(plain(c)) for c in cells) + " |"


def to_md(blocks):
    """Notion-style blocks (as services.props / services.cards build them, or as the API returns them) -> Markdown."""
    out, prev = [], None
    for b in blocks or []:
        t = b["type"]
        body = b.get(t, {})
        text = plain(body.get("rich_text"))
        kids = body.get("children") or b.get("children") or []
        if t.startswith("heading_"):
            md = "#" * int(t[-1]) + " " + text
        elif t == "bulleted_list_item":
            md = "- " + text
        elif t == "numbered_list_item":
            md = "1. " + text
        elif t == "to_do":
            md = f"- [{'x' if body.get('checked') else ' '}] {text}"
        elif t == "code":
            lang = body.get("language", "")
            md = f"```{'' if lang == 'plain text' else lang}\n{text}\n```"
        elif t == "table":
            rows = [_row(r["table_row"]["cells"]) for r in kids]
            md = "\n".join(rows[:1] + ["|" + " --- |" * len(kids[0]["table_row"]["cells"])] + rows[1:]) if rows else ""
        elif t in ("toggle", "callout", "quote"):
            inner = to_md(kids).rstrip("\n")
            md = f"> [!note]- {text}" + "".join(f"\n> {line}".rstrip() for line in inner.split("\n") if inner)
        else:
            md = text
        if md:
            out.append(("\n" if prev in LIST_TYPES and t in LIST_TYPES else "\n\n") + md if out else md)
            prev = t
    return "".join(out) + "\n" if out else ""


class VaultStore:
    # Pure readers built on children(): reused as is, so the vault reads exactly like Notion.
    page_text = Notion.page_text
    page_table_rows = Notion.page_table_rows
    table_row_blocks = Notion.table_row_blocks

    def __init__(self, root, writable=False, dual=None):
        self.root = Path(root)
        if not self.root.is_dir():
            raise VaultError(f"no vault at {self.root} (set vault.path or ENGINE_VAULT)")
        self.writable = writable
        # {"Idea Bank/Sources": "Raw Content/Idea"} both ways: writing one side updates the other.
        self.dual = {**(dual or {}), **{v: k for k, v in (dual or {}).items()}}
        self._index = None   # id -> path
        self._blocks = {}    # nested block id -> child blocks (from the last parse)

    # -- files -----------------------------------------------------------------
    def _rel(self, path):
        return path.relative_to(self.root).with_suffix("").as_posix()

    def _read(self, path):
        """(frontmatter, body lines, line number where the body starts)."""
        lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")  # Windows checkouts may be CRLF
        if lines[0].strip() == "---" and "---" in lines[1:]:
            close = lines.index("---", 1)
            fm = yaml.safe_load("\n".join(lines[1:close])) or {}
            return (fm if isinstance(fm, dict) else {}), lines[close + 1:], close + 1
        return {}, lines, 0

    def _write(self, path, text):
        if not self.writable:
            raise ReadOnlyError(f"write {self._rel(path)} blocked: dry-run mode (pass --apply to write)")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".md.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)  # atomic: Obsidian never sees half a note
        self._blocks = {}

    def _save(self, path, fm, body_lines):
        dump = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=10_000)
        self._write(path, "---\n" + dump + "---\n" + "\n".join(body_lines).lstrip("\n"))

    def _ids(self):
        if self._index is None:
            self._index = {}
            for p in sorted(self.root.rglob("*.md")):
                if not any(part.startswith(".") for part in p.relative_to(self.root).parts):
                    self._index[str(self._read(p)[0].get("engine_id") or self._rel(p))] = p
        return self._index

    def _path(self, pid):
        path = self._ids().get(pid) or self.root / f"{pid}.md"
        if not path.is_file():
            raise VaultError(f"no note for {pid} in {self.root}")
        return path

    def _id_of(self, path):
        return next(k for k, p in self._ids().items() if p == path)

    # -- properties ------------------------------------------------------------
    def _link(self, pid):
        path = self._ids().get(pid)
        return f"[[{self._rel(path)}]]" if path else pid

    def _resolve(self, link):
        """[[Folder/Name]] or [[Name]] -> note id (the link text itself if no note matches)."""
        target = LINK.fullmatch(link).group(1).strip()
        by_rel = {self._rel(p): k for k, p in self._ids().items()}
        if target in by_rel:
            return by_rel[target]
        return next((k for r, k in by_rel.items() if r.rsplit("/", 1)[-1] == target), target)

    def _to_fm(self, prop):
        """A write payload ({"select": {...}}) or an API property -> a plain frontmatter value."""
        t = prop.get("type") or next(iter(prop))
        v = prop.get(t)
        if t == "relation":
            return [self._link(r["id"]) for r in v]
        if t == "people":
            return [p.get("name") or p["id"] for p in v]
        if t == "files":
            return [f.get("name") for f in v]
        return prop_value({"type": t, t: v})

    def _api(self, v):
        """A frontmatter value -> the API property shape services.notion.prop_value reads."""
        if isinstance(v, (datetime.date, datetime.datetime)):
            v = v.isoformat()
        if isinstance(v, bool):
            return {"type": "checkbox", "checkbox": v}
        if isinstance(v, (int, float)):
            return {"type": "number", "number": v}
        if isinstance(v, list):
            if v and all(isinstance(x, str) and LINK.fullmatch(x) for x in v):
                return {"type": "relation", "relation": [{"id": self._resolve(x)} for x in v]}
            return {"type": "multi_select", "multi_select": [{"name": str(x)} for x in v if x is not None]}
        if v is None:
            return {"type": "select", "select": None}
        if isinstance(v, str) and DATE.fullmatch(v):
            return {"type": "date", "date": {"start": v}}
        return {"type": "rich_text", "rich_text": _rt(str(v))}

    def _page(self, path):
        fm, lines, _ = self._read(path)
        folder = path.parent.relative_to(self.root).as_posix()
        # Edit marker for the ChangeSet conflict check: content minus mirrored links (a mirror is not your edit).
        mine = {k: v for k, v in fm.items() if f"{folder}/{k}" not in self.dual}
        edited = hashlib.sha1(repr((sorted(mine.items(), key=str), lines)).encode()).hexdigest()[:16]
        return {"id": self._id_of(path), "last_edited_time": edited,
                "properties": {k: self._api(v) for k, v in fm.items() if k != "engine_id"}}

    # -- reads -----------------------------------------------------------------
    def get_page(self, page_id):
        return self._page(self._path(page_id))

    def get_database(self, folder):
        if not (self.root / folder).is_dir():
            raise VaultError(f"no folder '{folder}' in {self.root}")
        return {"id": folder, "title": _rt(folder), "data_sources": [{"id": folder}]}

    def get_data_source(self, folder):
        props = {}
        for row in self.query(folder):
            props.update(row["properties"])
        return {"id": folder, "properties": props}

    def query(self, folder, filter=None, sorts=None, limit=None):
        self.get_database(folder)
        rows = [(p, self._page(p)) for p in self._ids().values() if p.parent == self.root / folder]
        rows = [(p, r) for p, r in rows if filter is None or match(filter, values(r))]
        for s in reversed(sorts or []):
            # {"timestamp": "last_edited_time"} sorts by file mtime; {"property": X} by the value
            key = (lambda pr: pr[0].stat().st_mtime_ns) if "timestamp" in s else \
                (lambda pr, prop=s["property"]: str(values(pr[1]).get(prop) or ""))
            rows.sort(key=key, reverse=s.get("direction") == "descending")
        rows = [r for _, r in rows]
        return iter(rows[:limit] if limit else rows)

    def children(self, block_id):
        if block_id in self._blocks:
            return iter(self._blocks[block_id])
        _, lines, start = self._read(self._path(block_id))
        return iter(self._parse(lines, block_id, start))

    def _parse(self, lines, pid, start):
        """Markdown lines -> blocks. Ids are "<note id>#<line>" so update_block can rewrite a table row in place."""
        out, i = [], 0
        while i < len(lines):
            s = lines[i].strip()
            bid = f"{pid}#{start + i}"
            if not s:
                i += 1
                continue
            if s.startswith("```"):
                j = i + 1
                while j < len(lines) and not lines[j].strip().startswith("```"):
                    j += 1
                out.append({"id": bid, "type": "code", "has_children": False,
                            "code": {"language": s[3:].strip() or "plain text", "rich_text": _rt("\n".join(lines[i + 1:j]))}})
                i = j + 1
                continue
            m = re.match(r">\s*\[!\w+\][-+]?\s*(.*)", s)
            if m:
                j = i + 1
                while j < len(lines) and lines[j].startswith(">"):
                    j += 1
                self._blocks[bid] = self._parse([line[1:].removeprefix(" ") for line in lines[i + 1:j]], pid, start + i + 1)
                out.append({"id": bid, "type": "toggle", "has_children": True, "toggle": {"rich_text": _rt(m.group(1))}})
                i = j
                continue
            if s.startswith("|"):
                j, rows = i, []
                while j < len(lines) and lines[j].strip().startswith("|"):
                    if not SEPARATOR.fullmatch(lines[j].strip()):
                        rows.append({"id": f"{pid}#{start + j}", "type": "table_row", "has_children": False,
                                     "table_row": {"cells": [_rt(c) for c in _cells(lines[j])]}})
                    j += 1
                self._blocks[bid] = rows
                out.append({"id": bid, "type": "table", "has_children": True, "table": {}})
                i = j
                continue
            h = re.match(r"(#{1,3})\s+(.*)", s)
            todo = re.match(r"[-*+] \[( |x|X)\] (.*)", s)
            if h:
                t, text = f"heading_{len(h.group(1))}", h.group(2)
            elif todo:
                t, text = "to_do", todo.group(2)
            elif re.match(r"[-*+] ", s):
                t, text = "bulleted_list_item", s[2:]
            elif re.match(r"\d+\. ", s):
                t, text = "numbered_list_item", s.split(". ", 1)[1]
            else:
                t, text = "paragraph", s
            out.append({"id": bid, "type": t, "has_children": False, t: {"rich_text": _rt(text)}})
            i += 1
        return out

    # -- writes (blocked unless writable) ---------------------------------------
    def create_page(self, folder, properties, children=None, page_id=None):
        """New note named after its title. A known page_id (export-notion re-run) overwrites that note instead."""
        path = self._ids().get(page_id) if page_id else None
        page_id = page_id or uuid.uuid4().hex
        if path is None:
            title = next((plain(v["title"]) for v in properties.values() if "title" in v), "") or page_id
            name = BAD_NAME.sub(" ", title).strip()[:100] or page_id
            path, n = self.root / folder / f"{name}.md", 2
            while path.exists():
                path, n = self.root / folder / f"{name} {n}.md", n + 1
        old = self._read(path)[0] if path.exists() else {}
        fm = {"engine_id": page_id, **{k: self._to_fm(v) for k, v in properties.items()}}
        self._save(path, fm, to_md(children).split("\n"))
        self._ids()[page_id] = path
        self._mirror(path, old, fm)
        return self._page(path)

    def update_page(self, page_id, properties):
        path = self._path(page_id)
        fm, lines, _ = self._read(path)
        old = dict(fm)
        fm.update({k: self._to_fm(v) for k, v in properties.items()})
        self._save(path, fm, lines)
        self._mirror(path, old, fm)
        return self._page(path)

    def _targets(self, links):
        return {self._resolve(x) for x in links or [] if isinstance(x, str) and LINK.fullmatch(x)}

    def _mirror(self, path, old, new):
        """Keep two-way relations in step: add/remove this note's link on the notes it gained/lost."""
        me, folder = self._id_of(path), path.parent.relative_to(self.root).as_posix()
        for prop in new:
            other = self.dual.get(f"{folder}/{prop}")
            if not other:
                continue
            other_prop = other.split("/", 1)[1]
            before, after = self._targets(old.get(prop)), self._targets(new.get(prop))
            for pid in before ^ after:
                target = self._ids().get(pid)
                if target is None:
                    continue
                fm, lines, _ = self._read(target)
                links = [x for x in fm.get(other_prop) or [] if not (isinstance(x, str) and LINK.fullmatch(x)
                                                                        and self._resolve(x) == me)]
                fm[other_prop] = links + ([self._link(me)] if pid in after else [])
                self._save(target, fm, lines)

    def append_children(self, block_id, children):
        path = self._path(block_id)
        fm, lines, _ = self._read(path)
        self._save(path, fm, ["\n".join(lines).rstrip("\n"), "", to_md(children)])
        return {}

    def update_block(self, block_id, body):
        """Only table rows are edited in place (settings-set); the row keeps its '> ' prefix inside a callout."""
        pid, line = block_id.rsplit("#", 1)
        path = self._path(pid)
        lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        old = lines[int(line)]
        if not old.strip().startswith(("|", ">")) or "table_row" not in body:
            raise NotImplementedError(f"update_block only edits table rows, not line {line} of {self._rel(path)}")
        lines[int(line)] = re.match(r"[> ]*", old).group(0) + _row(body["table_row"]["cells"])
        self._write(path, "\n".join(lines))
        return {}


# -- git sync ----------------------------------------------------------------------
def _git(root, *args):
    # Drop repo-pinning vars a parent git (e.g. a commit hook) exports, so we only ever touch the vault repo.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE")}
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=120, env=env)


def remote(root):
    """The vault's git remote URL, or "" when sync is off (not a repo, or no remote)."""
    if not (Path(root) / ".git").exists():
        return ""
    return _git(root, "remote", "get-url", "origin").stdout.strip()


def pull(root):
    """Pull before a run. Returns a warning ("" when fine). A conflict is aborted, never left half-done."""
    if not remote(root):
        return ""
    r = _git(root, "pull", "--rebase", "--autostash")
    if r.returncode:
        _git(root, "rebase", "--abort")
        return f"git pull failed, running on the local copy: {(r.stderr or r.stdout).strip()[:200]}"
    return ""


def push(root, message):
    """Commit everything changed in the vault and push. Returns a warning ("" when fine)."""
    if not (Path(root) / ".git").exists():
        return ""
    _git(root, "add", "-A")
    if _git(root, "diff", "--cached", "--quiet").returncode == 0:
        return ""
    r = _git(root, "-c", "user.name=Content Engine", "-c", "user.email=engine@content-engine.local", "commit", "-m", message)
    if r.returncode:
        return f"git commit failed: {(r.stderr or r.stdout).strip()[:200]}"
    if remote(root):
        r = _git(root, "push")
        if r.returncode:
            return f"git push failed (committed locally, push by hand): {r.stderr.strip()[:200]}"
    return ""
