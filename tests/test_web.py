import pytest
from fastapi.testclient import TestClient

from src.framework import load_framework
from src.web import create_app


@pytest.fixture
def client():
    return TestClient(create_app())


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_index_renders_questions(client):
    r = client.get("/")
    assert r.status_code == 200
    fw = load_framework()
    # domain names may be HTML-escaped (e.g. "&" -> "&amp;"); check a safe fragment
    assert "Digital Systems" in r.text
    assert fw.question_ids()[0] in r.text


def test_api_framework(client):
    r = client.get("/api/framework")
    assert r.status_code == 200
    body = r.json()
    assert body["domains"]
    assert body["maturity_scale"]


def test_assess_form_happy_path(client):
    fw = load_framework()
    data = {qid: "2" for qid in fw.question_ids()}
    data["organisation"] = "Test Org"
    r = client.post("/assess", data=data)
    assert r.status_code == 200
    assert "roadmap" in r.text.lower()
    assert "Test Org" in r.text


def test_assess_form_missing_answer_shows_error(client):
    fw = load_framework()
    data = {qid: "2" for qid in fw.question_ids()}
    data.pop(fw.question_ids()[0])
    r = client.post("/assess", data=data)
    assert r.status_code == 400
    assert "Missing response" in r.text


def test_api_assess_validation_error(client):
    fw = load_framework()
    responses = {qid: 2 for qid in fw.question_ids()}
    responses[fw.question_ids()[0]] = 99
    r = client.post("/api/assess", json={"responses": responses})
    assert r.status_code == 400


def test_api_assess_happy_path(client):
    fw = load_framework()
    responses = {qid: 3 for qid in fw.question_ids()}
    r = client.post("/api/assess", json={"responses": responses, "organisation": "X"})
    assert r.status_code == 200
    assert r.json()["overall"]["percent"] > 0
