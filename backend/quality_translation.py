"""Translate with an optional local HY-MT model through llama.cpp."""

import json
import re
import socket
from collections.abc import Iterator
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from subprocess import DEVNULL, Popen, TimeoutExpired
from tempfile import TemporaryDirectory
from time import monotonic, sleep


MODEL_DIR = Path(__file__).resolve().parents[1] / "data" / "models" / "hy-mt-1.8b"
MAX_SEGMENT_LENGTH = 1200
SENTENCE_BREAK = re.compile(r'(?<=[.!?])\s+(?=["“A-Z])')
INSTRUCTION = "将以下英文译为自然、准确的简体中文。忠实保留原意、否定、指代、比较关系和数字，不补充原文没有的信息。只输出译文。"


class QualityTranslationError(RuntimeError):
    pass


class LocalConnection(HTTPConnection):
    def __init__(self, address: Path, timeout: float):
        super().__init__("localhost", timeout=timeout)
        self.address = str(address)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.address)


def installed() -> bool:
    return (MODEL_DIR / "runtime" / "llama-server").is_file() and (MODEL_DIR / "model.gguf").is_file()


def segments(paragraph: str) -> Iterator[str]:
    paragraph = paragraph.strip()
    while len(paragraph) > MAX_SEGMENT_LENGTH:
        window = paragraph[:MAX_SEGMENT_LENGTH]
        boundary = list(SENTENCE_BREAK.finditer(window))
        end = boundary[-1].start() if boundary else -1
        if end < MAX_SEGMENT_LENGTH // 2:
            end = window.rfind(" ") if " " in window else MAX_SEGMENT_LENGTH
        yield paragraph[:end]
        paragraph = paragraph[end:].lstrip()
    if paragraph:
        yield paragraph


def wait_until_ready(address: Path, process: Popen) -> None:
    deadline = monotonic() + 25
    while process.poll() is None and monotonic() < deadline:
        try:
            with closing(LocalConnection(address, 0.5)) as connection:
                connection.request("GET", "/health")
                if connection.getresponse().status == 200:
                    return
        except (OSError, HTTPException):
            pass
        sleep(0.15)
    raise QualityTranslationError("高质量离线翻译模型未能启动，请核对 README 中的安装步骤。")


def translate_segment(address: Path, segment: str) -> str:
    prompt = INSTRUCTION + "\n\n" + segment
    payload = json.dumps({
        "messages": [{"role": "user", "content": prompt}],
        "model": "folio-translation",
        "max_tokens": 768,
        "temperature": 0.2,
        "top_k": 20,
        "top_p": 0.6,
        "repeat_penalty": 1.05,
        "seed": 27,
    })
    with closing(LocalConnection(address, 60)) as connection:
        connection.request("POST", "/v1/chat/completions", payload, {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise QualityTranslationError("高质量离线翻译未能处理这一段。")
        choice = json.loads(response.read())["choices"][0]
    text = choice["message"]["content"]
    if choice["finish_reason"] != "stop" or not isinstance(text, str) or not text.strip():
        raise QualityTranslationError("模型未生成完整译文。")
    return text


def translate(paragraphs: list[str]) -> list[str]:
    # A private socket and one process per request keep the model local and release its memory after use.
    with TemporaryDirectory(prefix="folio-mt-", dir="/tmp") as directory:
        address = Path(directory) / "model.sock"
        try:
            process = Popen([
                str(MODEL_DIR / "runtime" / "llama-server"),
                "--model", str(MODEL_DIR / "model.gguf"),
                "--alias", "folio-translation", "--host", str(address),
                "--ctx-size", "3072", "--parallel", "1", "--no-webui", "--no-context-shift",
            ], stdout=DEVNULL, stderr=DEVNULL)
        except OSError as error:
            raise QualityTranslationError("无法运行本地翻译程序，请核对 README 中的安装步骤。") from error
        with process:
            try:
                wait_until_ready(address, process)
                translations: list[str] = []
                for index, paragraph in enumerate(paragraphs, 1):
                    rendered = []
                    try:
                        for segment in segments(paragraph):
                            rendered.append(translate_segment(address, segment))
                    except (OSError, HTTPException, ValueError, KeyError, IndexError, TypeError, QualityTranslationError) as error:
                        raise QualityTranslationError(f"第 {index} 段未能生成完整译文，请重试或手动填写。") from error
                    translations.append(" ".join(rendered))
                return translations
            finally:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except TimeoutExpired:
                    process.kill()
