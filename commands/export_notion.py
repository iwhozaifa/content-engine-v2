"""Copy every Notion row and page into the Obsidian vault, once (dry-run lists counts; --apply writes).

Reads Notion only. Notes keep the Notion id as engine_id, so a re-run overwrites them instead of duplicating.
"""
from services import settings as settings_mod
from services.notion import Notion
from services.vault import to_md

WRITES = True


def add_arguments(p):
    pass


def tree(notion, block_id):
    """A page body with nested children attached, the shape services.vault.to_md writes."""
    blocks = list(notion.children(block_id))
    for b in blocks:
        if b.get("has_children") and b["type"] not in ("child_page", "child_database"):
            b[b["type"]]["children"] = tree(notion, b["id"])
    return blocks


def run(ctx):
    vault, dst = ctx.notion, ctx.ids
    if not hasattr(vault, "root"):
        raise ValueError('export-notion needs [storage] backend = "obsidian" (or ENGINE_BACKEND=obsidian)')
    src = settings_mod.load_ids(settings_mod.CONFIG / "notion_ids.toml")
    src["pages"].pop("content_engine", None)  # the Notion parent page only listed databases; Home.md replaces it
    notion = Notion.from_settings(ctx.settings)  # read-only: no --apply on this client
    rows = []
    for key, db in src["databases"].items():
        folder = dst["databases"][key]["data_source"]
        found = list(notion.query(db["data_source"]))
        rows += [(folder, page) for page in found]
        ctx.out(f"{key:<18} {len(found):>4} rows -> {folder}/")
    for key in src["pages"]:
        ctx.out(f"{key:<18}    1 page -> {dst['pages'][key]}.md")
    if not ctx.apply:
        ctx.out("dry-run: pass --apply to write the notes")
        return None
    # Pass 1 writes every note without relations; pass 2 adds them, once every link target exists.
    relations = {}
    for folder, page in rows:
        try:
            props = page["properties"]
            # shortcut: formulas/rollups (Review rank, Trend score, Hit rate…) are not copied; they would go stale in
            # plain notes, so weekly-plan ranks vault ideas by Fit score + Brand fit. Compute them in the engine if missed.
            vault.create_page(folder, {k: v for k, v in props.items() if v["type"] not in ("relation", "formula", "rollup")},
                              tree(notion, page["id"]), page_id=page["id"])
            relations[page["id"]] = {k: v for k, v in props.items() if v["type"] == "relation"}
        except Exception as e:  # noqa: BLE001 - one bad row never stops the export (CLAUDE.md rule 8)
            ctx.log.error(f"{folder} {page['id']}: {e}")
    for page_id, rel in relations.items():
        if rel:
            vault.update_page(page_id, rel)
    for key, page_id in src["pages"].items():
        try:
            vault._save(vault.root / f"{dst['pages'][key]}.md", {"engine_id": page_id},
                        to_md(tree(notion, page_id)).split("\n"))
        except Exception as e:  # noqa: BLE001
            ctx.log.error(f"page {key}: {e}")
    ctx.out(f"wrote {len(relations)} rows and {len(src['pages'])} pages into {vault.root}")
    return None
