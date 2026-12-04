"""The Obsidian vault backend: notes round-trip, and real commands run against a tmp copy of vault-template."""
import json
import shutil
import subprocess
from datetime import date
from types import SimpleNamespace

import pytest

from commands import export_notion
from services import cards, slots
from services import props as P
from services import settings as st
from services.notion import ReadOnlyError
from services.props import values
from services.vault import VaultStore, pull, push
from tests.fakes import FakeClaude, FakeNotion
from tests.helpers import ids as notion_ids
from tests.helpers import run_cli
from tests.test_add_url import URL, extract, fetched, fit, ok_record  # noqa: F401 - fetched is a fixture

IDS = st.load_ids(st.CONFIG / "vault.toml")


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "vault"
    shutil.copytree(st.ROOT / "vault-template", r)
    return r


def store(root, writable=True):
    return VaultStore(root, writable, dual=IDS["dual"])


def snapshot(root):
    return {p: p.read_text() for p in root.rglob("*.md")}


def test_note_round_trip_with_mirrored_relation_and_card_body(root):
    s = store(root)
    raw = s.create_page("Raw Content", {"Title": P.title("Src: a/b"), "Status": P.select("New")})
    data_toggle = {"type": "toggle", "toggle": {"rich_text": P._chunks(cards.DATA_TOGGLE, 1), "children": [
        {"type": "code", "code": {"language": "json", "rich_text": P._chunks(json.dumps({"variations": []}))}}]}}
    idea = s.create_page("Idea Bank", {
        "Idea": P.title("Ship one workflow"), "Fit score": P.number(7.5), "Brand fit pass": P.checkbox(True),
        "Topic tags": P.multi(["AI", "n8n"]), "Added": P.date("2026-12-03"), "Sources": P.relation([raw["id"]]),
        "Engine notes": P.text("line1\nline2: colon"), "Status": P.select("On")},
        children=[P.heading("Outline"), *P.bullets(["a", "b"]),
                  cards.table(["#", "Line"], [["A1", "Hello | world"]]), data_toggle])

    fresh = store(root, writable=False)
    v = values(fresh.get_page(idea["id"]))
    assert v["Fit score"] == 7.5 and v["Brand fit pass"] is True and v["Topic tags"] == ["AI", "n8n"]
    assert v["Added"] == "2026-12-03" and v["Sources"] == [raw["id"]] and v["Engine notes"] == "line1\nline2: colon"
    assert v["Status"] == "On"  # YAML 1.1 would read a bare On as True; safe_dump quotes it
    assert values(fresh.get_page(raw["id"]))["Idea"] == [idea["id"]]  # two-way relation mirrored
    assert cards.read_data(fresh, idea["id"]) == {"variations": []}
    assert ["A1", "Hello | world"] in fresh.page_table_rows(idea["id"])
    assert "## Outline\n- a\n- b" in fresh.page_text(idea["id"])
    flt = {"property": "Sources", "relation": {"contains": raw["id"]}}
    assert [p["id"] for p in fresh.query("Idea Bank", filter=flt)] == [idea["id"]]
    assert (root / "Raw Content" / "Src  a b.md").exists()

    s.update_page(idea["id"], {"Sources": P.relation([])})  # unlinking removes the mirror too
    assert values(store(root).get_page(raw["id"]))["Idea"] == []


def test_dry_run_writes_nothing(root):
    with pytest.raises(ReadOnlyError):
        store(root, writable=False).create_page("Idea Bank", {"Idea": P.title("x")})
    assert not list((root / "Idea Bank").glob("*.md"))


def test_hand_written_notes_are_read_like_rows(root):
    (root / "Content Creators" / "Jane.md").write_text(
        "---\nName: Jane\nState: Active\nPlatforms:\n  - YouTube\nLast scanned: 2026-11-01\n---\nNotes here\n")
    (root / "Raw Content" / "Clip.md").write_text('---\nTitle: Clip\nCreator:\n  - "[[Jane]]"\n---\n')
    s = store(root, writable=False)
    [c] = s.query("Content Creators", filter={"property": "State", "select": {"equals": "Active"}})
    assert c["id"] == "Content Creators/Jane"
    assert values(c)["Platforms"] == ["YouTube"] and values(c)["Last scanned"] == "2026-11-01"
    [r] = s.query("Raw Content")
    assert values(r)["Creator"] == [c["id"]]


def test_settings_set_edits_the_cell_and_settings_read_it(root, tmp_path, monkeypatch):
    code, out, _ = run_cli(["settings-set", "Production extras", "Off", "--apply"], monkeypatch, tmp_path, store(root), IDS)
    assert code == 0, out
    assert "thumbnails) | Off |" in (root / "Engine" / "Engine Settings.md").read_text()
    settings, errors = st.load_with_notion(store(root, writable=False), IDS)
    assert settings["production.extras"] is False and errors == []


def test_add_url_on_the_vault_then_rerun_changes_nothing(root, tmp_path, monkeypatch, fetched):  # noqa: F811
    fetched[URL] = ok_record()
    code, out, _ = run_cli(["add-url", URL, "--must-do", "--apply"], monkeypatch, tmp_path, store(root), IDS,
                           runner=FakeClaude(extract(), fit()))
    assert code == 0, out
    s = store(root, writable=False)
    [idea], [raw] = list(s.query("Idea Bank")), list(s.query("Raw Content"))
    assert values(idea)["Sources"] == [raw["id"]] and values(raw)["Idea"] == [idea["id"]]
    assert values(idea)["Priority"] == "Must-Do" and values(raw)["Creator"]
    before = snapshot(root)
    code, out, _ = run_cli(["add-url", URL, "--apply"], monkeypatch, tmp_path, store(root), IDS, runner=FakeClaude())
    assert code == 0 and "Already in" in out, out
    assert snapshot(root) == before


def test_reschedule_on_the_vault(root, tmp_path, monkeypatch):
    monkeypatch.setattr(slots, "today", lambda s: date(2026, 10, 28))
    s = store(root)

    def row(title, d, approval):
        return s.create_page("Content Plan", {
            "Video": P.title(title), "Date": P.date(d), "Approval": P.select(approval), "Status": P.select("Card Ready"),
            "Slot key": P.text(f"slot:{d}#1"), "Topic locked": P.checkbox(True)})
    p = row("Postponed one", "2026-11-04", "Postponed")
    row("Busy Monday", "2026-11-09", "Pending")
    code, out, _ = run_cli(["reschedule", "--apply"], monkeypatch, tmp_path, s, IDS)
    assert code == 0, out
    v = values(store(root).get_page(p["id"]))
    assert v["Date"] == "2026-11-10" and v["Original date"] == "2026-11-04" and v["Approval"] == "Pending"


def test_sync_commits_and_pushes_only_with_changes(tmp_path, monkeypatch):
    import os
    for k in [k for k in os.environ if k.startswith("GIT_")]:  # a commit hook exports GIT_INDEX_FILE, GIT_AUTHOR_*…
        monkeypatch.delenv(k)
    remote, vault = tmp_path / "remote.git", tmp_path / "vault"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(vault)], check=True, capture_output=True)
    (vault / "Home.md").write_text("hi\n")
    subprocess.run(["git", "-C", str(vault), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(vault), "-c", "user.name=engine-test", "-c", "user.email=t@t", "commit", "-qm", "init"],
                   check=True)
    subprocess.run(["git", "-C", str(vault), "push", "-qu", "origin", "HEAD"], check=True, capture_output=True)

    assert pull(vault) == "" and push(vault, "engine: nothing") == ""
    (vault / "Idea.md").write_text("new\n")
    assert push(vault, "engine: add-url abc") == ""
    log = subprocess.run(["git", "-C", str(remote), "log", "--format=%s|%an"], capture_output=True, text=True).stdout
    assert log.split("\n")[:2] == ["engine: add-url abc|Content Engine", "init|engine-test"]
    plain_dir = tmp_path / "plain"
    plain_dir.mkdir()
    assert pull(plain_dir) == "" and push(plain_dir, "m") == ""  # not a repo: sync is off


def test_export_notion_copies_rows_links_and_bodies_once(root, tmp_path, monkeypatch):
    n = FakeNotion(writable=False)
    raw = n.add("ds-raw_content", {"Title": P.title("A source")})
    idea = n.add("ds-idea_bank", {"Idea": P.title("An idea"), "Sources": P.relation([raw["id"]]),
                                  "Review rank": {"formula": {"type": "number", "number": 5}}})
    n.add("ds-raw_content", {"Title": P.title("A source")}, pid=raw["id"])["properties"]["Idea"] = \
        {"type": "relation", "relation": [{"id": idea["id"]}]}
    n._register(idea["id"], [P.heading("Outline"), P.para("keep me")])
    monkeypatch.setattr(export_notion, "Notion", SimpleNamespace(from_settings=lambda s: n))
    monkeypatch.setattr(export_notion, "settings_mod", SimpleNamespace(load_ids=lambda p: notion_ids(), CONFIG=st.CONFIG))

    code, out, _ = run_cli(["export-notion"], monkeypatch, tmp_path, store(root), IDS)
    assert code == 0 and "1 rows -> Idea Bank/" in out and not list((root / "Idea Bank").glob("*.md")), out
    for _ in range(2):  # the second run overwrites, never duplicates
        code, out, _ = run_cli(["export-notion", "--apply"], monkeypatch, tmp_path, store(root), IDS)
        assert code == 0, out
    s = store(root, writable=False)
    [i], [r] = list(s.query("Idea Bank")), list(s.query("Raw Content"))
    assert i["id"] == idea["id"] and values(i)["Sources"] == [raw["id"]] and values(r)["Idea"] == [idea["id"]]
    assert "Review rank" not in values(i) and "## Outline\nkeep me" in s.page_text(idea["id"])


def test_notification_names_the_vault_folder():
    from services.notify import db_link
    assert db_link(IDS, "content_plan") == "vault folder 'Content Plan/'"


def test_hand_written_link_note_becomes_an_idea(root, tmp_path, monkeypatch, fetched):  # noqa: F811
    fetched[URL] = ok_record()
    (root / "Raw Content" / "Link.md").write_text(f"---\nTitle: Link\nVideo URL: {URL}\nStatus: New\nPriority: Must-Do\n---\n")
    code, out, _ = run_cli(["add-url", "--from-notion", "--apply"], monkeypatch, tmp_path, store(root), IDS,
                           runner=FakeClaude(extract(), fit()))
    assert code == 0, out
    s = store(root, writable=False)
    [idea], [raw] = list(s.query("Idea Bank")), list(s.query("Raw Content"))
    assert raw["id"] == "Raw Content/Link" and values(raw)["Status"] == "Processed"
    assert values(idea)["Sources"] == [raw["id"]] and values(idea)["Priority"] == "Must-Do"
    assert values(raw)["Idea"] == [idea["id"]]


def test_crlf_note_from_a_windows_checkout_is_read(root):
    (root / "Content Creators" / "Win.md").write_bytes(b"---\r\nName: Win\r\nState: Active\r\n---\r\nBody\r\n")
    [c] = store(root, writable=False).query("Content Creators")
    assert values(c)["State"] == "Active"


def test_append_children_adds_a_section_and_keeps_properties(root):
    s = store(root)
    page = s.create_page("Weekly Plans", {"Week": P.title("Week 50"), "Status": P.select("Planned")}, [P.heading("Slots")])
    s.append_children(page["id"], [P.heading("Added later", 3), *P.bullets(["one more slot"])])
    fresh = store(root, writable=False)
    assert values(fresh.get_page(page["id"]))["Status"] == "Planned"
    assert fresh.page_text(page["id"]) == "## Slots\n### Added later\n- one more slot"
