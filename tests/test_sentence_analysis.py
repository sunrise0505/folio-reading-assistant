from importlib.util import find_spec

import pytest
from fastapi.testclient import TestClient

from backend import sentence_analysis
from backend.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "reader.sqlite3")) as client:
        yield client


@pytest.mark.skipif(find_spec("en_core_web_sm") is None, reason="Install requirements-syntax.txt for parser integration tests")
def test_analysis_explains_main_clause_and_nested_dependencies(client):
    sentence = (
        "Although the report that the committee published last year was widely criticized, "
        "the council decided to adopt its recommendations because the evidence was convincing."
    )
    response = client.post("/api/sentence-analysis", json={"sentence": sentence})
    assert response.status_code == 200
    result = response.json()
    assert result["sentence"] == sentence
    main, concession, relative, complement, reason = result["clauses"]
    assert (main["label"], main["text"]) == ("主句", "the council decided")
    assert {(part["label"], part["text"]) for part in main["parts"]} >= {
        ("主语", "the council"), ("谓语", "decided")
    }
    assert concession["label"] == "让步状语从句"
    assert any("被动语态" in part["explanation"] for part in concession["parts"])
    assert relative["label"] == "定语从句" and "「report」" in relative["explanation"]
    assert complement["label"] == "非谓语补足语" and "「decided」" in complement["explanation"]
    assert reason["label"] == "原因状语从句"
    assert any(part["label"] == "表语" and part["text"] == "convincing" for part in reason["parts"])


@pytest.mark.skipif(find_spec("en_core_web_sm") is None, reason="Install requirements-syntax.txt for parser integration tests")
def test_analysis_distinguishes_time_and_relative_clauses_and_rejects_two_sentences(client):
    sentence = "When the temperature rises, trees can cool streets that otherwise become too hot to walk along."
    response = client.post("/api/sentence-analysis", json={"sentence": sentence})
    assert response.status_code == 200
    main, time, relative, *_ = response.json()["clauses"]
    assert main["text"] == "trees can cool streets"
    assert time["label"] == "时间状语从句"
    assert relative["label"] == "定语从句" and "「streets」" in relative["explanation"]
    multiple = client.post("/api/sentence-analysis", json={"sentence": "Trees can cool streets. The evidence confirms it."})
    assert multiple.status_code == 422


def test_analysis_is_optional_when_model_is_missing(client, monkeypatch):
    def unavailable():
        raise sentence_analysis.SentenceAnalysisUnavailable("请安装本地英文模型。")

    monkeypatch.setattr(sentence_analysis, "english_parser", unavailable)
    for invalid in ("", "单词", "a" * 1601):
        assert client.post("/api/sentence-analysis", json={"sentence": invalid}).status_code == 422
    response = client.post("/api/sentence-analysis", json={"sentence": "The trees cool the street."})
    assert response.status_code == 503
    assert response.json()["detail"] == "请安装本地英文模型。"
    assert client.get("/api/dictionary?word=trees").status_code == 200
