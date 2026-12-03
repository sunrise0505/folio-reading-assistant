from importlib.util import find_spec

import pytest
from fastapi.testclient import TestClient

from backend import offline_translation, quality_translation
from backend.main import create_app


@pytest.fixture(autouse=True)
def run_argos_by_default(monkeypatch):
    monkeypatch.setenv("FOLIO_TRANSLATION_ENGINE", "argos")


def test_translation_chunks_keep_all_tokens_and_prefer_punctuation():
    tokens = ["▁word"] * 500
    tokens[210] = "."
    chunks = list(offline_translation.source_chunks(tokens))
    assert len(chunks[0]) == 211
    assert all(len(chunk) <= offline_translation.MAX_SOURCE_TOKENS for chunk in chunks)
    assert [token for chunk in chunks for token in chunk] == tokens


def test_normalize_translation_simplifies_chinese_and_preserves_decimal_points_and_urls():
    raw = "該銀行下調價格至5.50美元, 利潤率升至8%. 詳情見 https://example.org/價格?日期=1.5。 謝謝!"
    assert offline_translation.normalize_translation(raw) == (
        "该银行下调价格至5.50美元，利润率升至8%。详情见 https://example.org/價格?日期=1.5。谢谢！"
    )


def test_article_shows_saved_traditional_translation_as_simplified(tmp_path):
    with TestClient(create_app(tmp_path / "reader.sqlite3")) as client:
        created = client.post("/api/articles", json={"title": "City", "body": "The city is quiet."})
        url = f"/api/articles/{created.json()['id']}"
        saved = client.patch(url + "/translation", json={"body": "這座城市很安靜。"})
        assert saved.status_code == 200
        assert client.get(url).json()["translation"] == ["这座城市很安静。"]


def test_quality_translation_keeps_sentence_boundaries_and_all_source_text():
    sentence = "The company reported its latest revenue figures."
    paragraph = " ".join([sentence] * 50)
    segments = list(quality_translation.segments(paragraph))
    assert all(segment.endswith(sentence) for segment in segments)
    assert all(len(segment) <= quality_translation.MAX_SEGMENT_LENGTH for segment in segments)
    assert " ".join(segments) == paragraph


@pytest.mark.skipif(not quality_translation.installed(), reason="Install the optional HY-MT model and llama.cpp")
def test_quality_model_corrects_literal_idiom_and_keeps_negation(monkeypatch):
    monkeypatch.delenv("FOLIO_TRANSLATION_ENGINE")
    drafts = offline_translation.translate_paragraphs([
        "The program helped people stay afloat, but it did little to address the underlying problem.",
        "It also ensured that the ticket would not cost more: the price would fall from $5.50 to $4.75.",
    ])
    assert "维持" in drafts[0] and "漂浮" not in drafts[0]
    assert "5.50" in drafts[1] and "4.75" in drafts[1] and "不" in drafts[1]
    assert "维持" not in drafts[1] and "生计" not in drafts[1]


@pytest.mark.skipif(
    find_spec("ctranslate2") is None
    or find_spec("sentencepiece") is None
    or not all((offline_translation.MODEL_DIR / name).is_file() for name in offline_translation.MODEL_FILES),
    reason="Install the optional local translation runtime and weights",
)
def test_translation_preview_uses_real_model_and_saves_only_after_confirmation(tmp_path):
    database = tmp_path / "reader.sqlite3"
    with TestClient(create_app(database)) as client:
        created = client.post("/api/articles", json={
            "title": "Library and train",
            "body": "Public libraries give people a quiet place to read.\n\nThe train arrived at the station late.",
        })
        assert created.status_code == 201
        url = f"/api/articles/{created.json()['id']}"
        preview = client.post(url + "/translation/preview")
        assert preview.status_code == 200
        first, second = preview.json()["translation"]
        assert "图书馆" in first and ("火车" in second or "列车" in second)
        assert "▁" not in first + second
        assert client.get(url).json()["translation"] == []

        edited = "这是一段校对后的译文。"
        saved = client.patch(url + "/translation", json={"body": edited + "\n\n" + second})
        assert saved.status_code == 200
        assert saved.json()["translation"] == [edited, second]
        assert client.post(url + "/translation/preview").status_code == 200
        assert client.get(url).json()["translation"] == [edited, second]

    with TestClient(create_app(database)) as restarted:
        assert restarted.get(url).json()["translation"] == [edited, second]


def test_translation_preview_explains_missing_model_and_manual_entry_still_works(tmp_path, monkeypatch):
    def missing_engine():
        raise offline_translation.TranslationUnavailable(offline_translation.INSTALL_MESSAGE)

    monkeypatch.setattr(offline_translation, "engine", missing_engine)
    with TestClient(create_app(tmp_path / "reader.sqlite3")) as client:
        created = client.post("/api/articles", json={"title": "City", "body": "The city is quiet."})
        url = f"/api/articles/{created.json()['id']}"
        response = client.post(url + "/translation/preview")
        assert response.status_code == 503
        assert "README" in response.json()["detail"]
        assert client.patch(url + "/translation", json={"body": "这座城市很安静。"}).status_code == 200
        assert client.get(url).json()["translation"] == ["这座城市很安静。"]
