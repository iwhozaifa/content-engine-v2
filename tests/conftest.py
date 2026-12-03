import pytest


@pytest.fixture(autouse=True)
def notion_backend(monkeypatch):
    """The command tests were written against the Notion fake; vault tests opt in with ENGINE_BACKEND=obsidian."""
    monkeypatch.setenv("ENGINE_BACKEND", "notion")
