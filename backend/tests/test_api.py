from fastapi.testclient import TestClient

from app.main import app

IDEA = {
    "title": "Release checklist bot",
    "description": "A bot that turns release checklists into automated pull request checks for small teams.",
    "rounds": 2,
}


def auth(token):
    return {"X-Debate-Token": token}


def create(client, **extra):
    resp = client.post("/api/v1/debates", json={**IDEA, **extra})
    assert resp.status_code == 202, resp.text
    body = resp.json()
    return body["id"], body["access_token"]


def test_create_and_complete_debate_in_mock_mode():
    with TestClient(app) as client:
        debate_id, token = create(client)
        status = client.get(f"/api/v1/debates/{debate_id}", headers=auth(token)).json()
        assert status["status"] == "completed"  # background task finished inside TestClient

        messages = client.get(f"/api/v1/debates/{debate_id}/messages", headers=auth(token)).json()
        assert [m["role"] for m in messages].count("voter") == 3

        report = client.get(f"/api/v1/debates/{debate_id}/report", headers=auth(token)).json()
        assert report["verdict"]["final"] in {"proceed", "validate_first", "dont_proceed"}
        assert "scoreboard" in report
        md = client.get(f"/api/v1/debates/{debate_id}/report.md", headers=auth(token)).text
        assert md.startswith("# Release checklist bot")


def test_validation_rejects_short_description():
    with TestClient(app) as client:
        assert client.post("/api/v1/debates", json={"title": "abc", "description": "too short"}).status_code == 422


def test_unknown_debate_is_404():
    with TestClient(app) as client:
        assert client.get("/api/v1/debates/doesnotexist", headers=auth("x")).status_code == 404


def test_wrong_or_missing_token_cannot_read_cancel_or_share():
    with TestClient(app) as client:
        debate_id, token = create(client, title="Another idea for tokens")
        for headers in ({}, auth("wrong")):
            assert client.get(f"/api/v1/debates/{debate_id}", headers=headers).status_code == 404
            assert client.get(f"/api/v1/debates/{debate_id}/report", headers=headers).status_code == 404
            assert client.post(f"/api/v1/debates/{debate_id}/cancel", headers=headers).status_code == 404
            assert client.post(f"/api/v1/debates/{debate_id}/share", headers=headers).status_code == 404
        assert client.get(f"/api/v1/debates/{debate_id}", headers=auth(token)).status_code == 200


def test_share_link_gives_read_only_access_and_can_be_revoked():
    with TestClient(app) as client:
        debate_id, token = create(client, title="Shareable idea title")
        share = client.post(f"/api/v1/debates/{debate_id}/share", headers=auth(token)).json()["share_token"]
        assert client.get(f"/api/v1/shared/{share}").json()["brief"]["title"] == "Shareable idea title"
        assert client.delete(f"/api/v1/debates/{debate_id}/share", headers=auth(token)).json()["revoked"] == 1
        assert client.get(f"/api/v1/shared/{share}").status_code == 404


def test_follow_up_creates_a_linked_debate_with_a_diff():
    with TestClient(app) as client:
        debate_id, token = create(client, title="Follow up idea title")
        resp = client.post(
            f"/api/v1/debates/{debate_id}/followup", headers=auth(token),
            json={"result_text": "Posted on Show HN, 3 of 30 replied asking for access.", "outcome": "inconclusive"},
        )
        assert resp.status_code == 202, resp.text
        child, child_token = resp.json()["id"], resp.json()["access_token"]
        assert client.get(f"/api/v1/debates/{child}", headers=auth(child_token)).json()["parent_session_id"] == debate_id
        diff = client.get(f"/api/v1/debates/{child}/diff", headers=auth(child_token)).json()
        assert "verdict_changed" in diff and "red_flags_cleared" in diff


def test_user_keys_are_validated_and_never_returned():
    with TestClient(app) as client:
        bad = client.post("/api/v1/debates", json={**IDEA, "models": {"judge": {"provider": "gemini", "model": "m"}}, "keys": {}})
        assert bad.status_code == 422
        models = {r: {"provider": "groq", "model": "llama-x"} for r in ("supporter", "opposer", "judge")}
        keys = {"groq": "gsk_TESTKEY1234567890"}
        resp = client.post("/api/v1/debates", json={**IDEA, "title": "Own key idea title", "models": models, "keys": keys})
        assert resp.status_code == 202
        debate_id, token = resp.json()["id"], resp.json()["access_token"]
        for path in ("", "/messages"):
            assert "gsk_TESTKEY" not in client.get(f"/api/v1/debates/{debate_id}{path}", headers=auth(token)).text


def test_feedback_dashboard_and_ops():
    with TestClient(app) as client:
        debate_id, token = create(client, title="Dashboard idea title")
        assert client.post(f"/api/v1/debates/{debate_id}/feedback", headers=auth(token), json={"useful": True, "changed_decision": True}).status_code == 201
        agg = client.post("/api/v1/dashboard", json={"debates": [{"id": debate_id, "token": token}, {"id": debate_id, "token": "wrong"}]}).json()
        assert agg["ideas"] == 1
        assert client.get("/api/v1/admin/ops").status_code == 404  # disabled until ADMIN_TOKEN is set
