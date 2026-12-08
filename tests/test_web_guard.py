"""The web UI runs the bot on this PC: other web sites must not drive it with the user's login cookie."""
import importlib
import os
import shutil
import sys

import pytest

pytest.importorskip("flask")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def client(tmp_path, monkeypatch):
    # a copy of web/ so the test never writes config.json or chats.json into the checkout
    shutil.copytree(os.path.join(ROOT, "web"), tmp_path / "web")
    shutil.copy(os.path.join(ROOT, "bot.py"), tmp_path / "bot.py")
    monkeypatch.setenv("MYBOT_PASSWORD", "correct horse battery")
    monkeypatch.syspath_prepend(str(tmp_path))
    for name in ("bot", "server"):
        sys.modules.pop(name, None)
    monkeypatch.syspath_prepend(str(tmp_path / "web"))
    server = importlib.import_module("server")
    server.app.config["TESTING"] = True
    c = server.app.test_client()
    assert c.post("/login", data={"password": "correct horse battery"}).status_code == 302
    yield server, c
    for name in ("bot", "server"):
        sys.modules.pop(name, None)


def test_session_cookie_is_samesite_lax(client):
    server, _ = client
    assert server.app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_own_page_and_plain_navigation_work(client):
    _, c = client
    assert c.get("/api/chats", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert c.get("/api/chats").status_code == 200                                  # no browser headers
    assert c.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200  # a link from another site


@pytest.mark.parametrize("site", ["cross-site", "same-site"])
def test_other_sites_cannot_use_the_login(client, site):
    _, c = client
    h = {"Sec-Fetch-Site": site}
    assert c.post("/api/chat", json={"text": "open notepad"}, headers=h).status_code == 403
    assert c.post("/api/chats/new", headers=h).status_code == 403
    assert c.get("/api/screen", headers=h).status_code == 403
    assert c.post("/login", data={"password": "x"}, headers=h).status_code == 403
