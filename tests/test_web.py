from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_users_route_source_has_acme_label() -> None:
    source = (ROOT / "web" / "src" / "pages" / "UsersPage.tsx").read_text()
    app = (ROOT / "web" / "src" / "App.tsx").read_text()
    assert "Acme" in source
    assert "#/users" in app
