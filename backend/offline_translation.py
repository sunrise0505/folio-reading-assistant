"""Generate editable English-to-Chinese drafts with local models."""

import os
import re
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from threading import Lock

from opencc import OpenCC

from . import quality_translation


MODEL_DIR = Path(__file__).resolve().parents[1] / "data" / "models" / "argos-en-zh-1.9"
MODEL_FILES = ("sentencepiece.model", "model/config.json", "model/model.bin", "model/shared_vocabulary.json")
MAX_SOURCE_TOKENS = 240
MAX_TARGET_TOKENS = 512
BATCH_SIZE = 8
_TRANSLATION_LOCK = Lock()
INSTALL_MESSAGE = "本机未启用离线英译中。请按 README 安装翻译依赖和模型后重试。"
HAN = "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
CHINESE_MARKS = str.maketrans(",.;:!?", "，。；：！？")
LATIN_MARK_IN_CHINESE = re.compile(rf"(?<=[{HAN}%])\s*([,.;:!?])\s*(?=[{HAN}”’）]|$)")
SPACE_AFTER_CHINESE_MARK = re.compile(rf"([，。；：！？]) +(?=[{HAN}])")
URL = re.compile(r"(https?://[^\s，。；：！？“”‘’（）]+)")
_TO_SIMPLIFIED = OpenCC("t2s.json")


class TranslationUnavailable(RuntimeError):
    pass


class TranslationBusy(RuntimeError):
    pass


class TranslationFailed(RuntimeError):
    pass


@lru_cache(maxsize=1)
def engine():
    if not all((MODEL_DIR / name).is_file() for name in MODEL_FILES):
        raise TranslationUnavailable(INSTALL_MESSAGE)
    try:
        from ctranslate2 import Translator
        from sentencepiece import SentencePieceProcessor

        tokenizer = SentencePieceProcessor(model_file=str(MODEL_DIR / "sentencepiece.model"))
        translator = Translator(str(MODEL_DIR / "model"), device="cpu", compute_type="int8", intra_threads=4)
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        raise TranslationUnavailable(
            "本地翻译模型无法加载。请核对 README 中的依赖和模型安装步骤。"
        ) from error
    return tokenizer, translator


def source_chunks(tokens: list[str]) -> Iterator[list[str]]:
    """Keep each segment bounded, using sentences or whole words as break points."""
    start = 0
    while start < len(tokens):
        end = min(start + MAX_SOURCE_TOKENS, len(tokens))
        if end < len(tokens):
            lower = start + MAX_SOURCE_TOKENS // 2
            punctuation = next((i for i in range(end, lower, -1) if tokens[i - 1].endswith((".", "!", "?", ";"))), None)
            word = next((i for i in range(end, lower, -1) if tokens[i].startswith("▁")), end)
            end = punctuation or word
        yield tokens[start:end]
        start = end


def simplify_chinese(text: str) -> str:
    parts = URL.split(text)
    for index in range(0, len(parts), 2):
        parts[index] = _TO_SIMPLIFIED.convert(parts[index])
    return "".join(parts)


def normalize_translation(text: str) -> str:
    text = " ".join(text.replace("▁", " ").split())
    parts = URL.split(text)
    for index in range(0, len(parts), 2):
        simplified = _TO_SIMPLIFIED.convert(parts[index])
        punctuated = LATIN_MARK_IN_CHINESE.sub(lambda match: match[1].translate(CHINESE_MARKS), simplified)
        parts[index] = SPACE_AFTER_CHINESE_MARK.sub(r"\1", punctuated)
    return "".join(parts)


def translate_paragraphs(paragraphs: list[str]) -> list[str]:
    if not _TRANSLATION_LOCK.acquire(blocking=False):
        raise TranslationBusy("本机正在生成译文，请稍后重试。")
    try:
        if os.getenv("FOLIO_TRANSLATION_ENGINE") != "argos" and quality_translation.installed():
            return [normalize_translation(text) for text in quality_translation.translate(paragraphs)]
        tokenizer, translator = engine()
        chunks = [
            (index, tokens)
            for index, text in enumerate(paragraphs)
            for tokens in source_chunks(tokenizer.encode(text, out_type=str))
        ]
        translated: list[list[str]] = [[] for _ in paragraphs]
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            results = translator.translate_batch(
                [tokens for _, tokens in batch],
                beam_size=3, max_decoding_length=MAX_TARGET_TOKENS, replace_unknowns=True,
            )
            for (index, _), result in zip(batch, results, strict=True):
                tokens = result.hypotheses[0]
                if len(tokens) >= MAX_TARGET_TOKENS:
                    raise TranslationFailed(f"第 {index + 1} 段的译文超出生成长度，请手动核对。")
                text = normalize_translation(tokenizer.decode(tokens))
                if not text:
                    raise TranslationFailed(f"第 {index + 1} 段未生成译文，请重试或手动填写。")
                translated[index].append(text)
        if any(not parts for parts in translated):
            raise TranslationFailed("有段落无法生成译文，请核对原文。")
        return ["".join(parts) for parts in translated]
    except (TranslationUnavailable, TranslationFailed):
        raise
    except quality_translation.QualityTranslationError as error:
        raise TranslationFailed(str(error)) from error
    except (OSError, RuntimeError, ValueError) as error:
        raise TranslationFailed("本地翻译失败，请重试或手动填写。") from error
    finally:
        _TRANSLATION_LOCK.release()
