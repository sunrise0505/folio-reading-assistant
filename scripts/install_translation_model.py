"""Download and install the exact Argos model used by Folio."""

import argparse
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj, which
from subprocess import CalledProcessError, run
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from backend.offline_translation import MODEL_DIR, MODEL_FILES


MODEL_PACKAGE = "translate-en_zh-1_9"
MODEL_URLS = (
    f"https://argos-net.com/v1/{MODEL_PACKAGE}.argosmodel",
    f"https://data.argosopentech.com/argospm/v1/{MODEL_PACKAGE}.argosmodel",
)
MODEL_SHA256 = "433e7c4f034d87fbe2353161e05f18646d7999452f801a4e1f0378522b9850ab"
MODEL_ARCHIVE_SIZE = 70_743_021


def download_from(url: str, path: Path) -> None:
    size = 0
    try:
        with urlopen(url, timeout=30) as response, path.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > MODEL_ARCHIVE_SIZE:
                    raise ValueError("模型包超过预期大小。")
                output.write(chunk)
    except URLError:
        curl = which("curl")
        if not curl:
            raise
        run([
            curl, "--fail", "--silent", "--show-error", "--location",
            "--proto", "=https", "--proto-redir", "=https", "--retry", "2", "--retry-all-errors",
            "--max-time", "120", "--max-filesize", str(MODEL_ARCHIVE_SIZE),
            "--output", str(path), url,
        ], check=True)


def download(path: Path) -> None:
    print("正在下载本地英译中模型（约 71 MB）…", flush=True)
    failure = None
    for url in MODEL_URLS:
        try:
            download_from(url, path)
            if path.stat().st_size == MODEL_ARCHIVE_SIZE:
                return
        except (OSError, CalledProcessError) as error:
            failure = error
    raise OSError("下载未完成，请重试，或下载官方模型包后使用 --archive 安装。") from failure


def install(archive_path: Path | None) -> None:
    if all((MODEL_DIR / name).is_file() for name in MODEL_FILES):
        print(f"英译中模型已安装。{MODEL_DIR}")
        return

    MODEL_DIR.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="translation-", dir=MODEL_DIR.parent) as directory:
        temporary = Path(directory)
        if archive_path is None:
            archive_path = temporary / "model.argosmodel"
            download(archive_path)
        with archive_path.open("rb") as archive:
            if file_digest(archive, "sha256").hexdigest() != MODEL_SHA256:
                raise ValueError("模型校验失败，请重新下载官方模型。")
        staging = temporary / "model"
        with ZipFile(archive_path) as package:
            for name in (*MODEL_FILES, "README.md", "metadata.json"):
                output = staging / name
                output.parent.mkdir(parents=True, exist_ok=True)
                with package.open(f"{MODEL_PACKAGE}/{name}") as source, output.open("wb") as target:
                    copyfileobj(source, target)
        staging.replace(MODEL_DIR)

    print(f"英译中模型已安装。{MODEL_DIR}")


def main() -> None:
    parser = argparse.ArgumentParser(description="安装拾页的本地英译中模型")
    parser.add_argument("--archive", type=Path, help="使用已下载的官方 .argosmodel 文件")
    args = parser.parse_args()
    try:
        install(args.archive)
    except (OSError, ValueError, BadZipFile, KeyError, CalledProcessError) as error:
        parser.exit(1, f"模型安装失败。{error}\n")


if __name__ == "__main__":
    main()
