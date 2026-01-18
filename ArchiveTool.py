#!/usr/bin/env python3
import argparse
import bz2
import tarfile
import os
import sys
import time
import subprocess
from pathlib import Path

def progress_bar(current, total, width=40):
    """Простой текстовый прогресс-бар."""
    progress = int(width * current / total)
    bar = "█" * progress + "-" * (width - progress)
    print(f"\r[{bar}] {current * 100 // total}%", end="", flush=True)

def create_tar(source_path, temp_tar):
    """Создание временного tar-архива из директории или файла."""
    with tarfile.open(temp_tar, "w") as tar:
        tar.add(source_path, arcname=os.path.basename(source_path))

def extract_tar(temp_tar, output_dir):
    """Распаковка tar-архива."""
    with tarfile.open(temp_tar, "r") as tar:
        tar.extractall(path=output_dir)

def compress_bz2(input_file, output_file):
    """Сжатие с помощью bz2."""
    file_size = os.path.getsize(input_file)
    with open(input_file, "rb") as f_in, bz2.open(output_file, "wb") as f_out:
        chunk_size = 1024 * 1024
        read_bytes = 0
        while chunk := f_in.read(chunk_size):
            f_out.write(chunk)
            read_bytes += len(chunk)
            progress_bar(read_bytes, file_size)
    print()

def decompress_bz2(input_file, output_file):
    """Распаковка bz2."""
    with bz2.open(input_file, "rb") as f_in, open(output_file, "wb") as f_out:
        chunk_size = 1024 * 1024
        while chunk := f_in.read(chunk_size):
            f_out.write(chunk)

def compress_zstd(input_file, output_file):
    """Сжатие через системную утилиту zstd."""
    zstd_path = Path(__file__).parent / "zstd.exe"
    subprocess.run([str(zstd_path), "-q", "-f", input_file, "-o", output_file], check=True)

def decompress_zstd(input_file, output_file):
    """Распаковка через zstd."""
    subprocess.run(["zstd", "-d", "-q", "-f", input_file, "-o", output_file], check=True)

def archive(source, dest, benchmark=False):
    start = time.time()
    temp_tar = None

    # Если это директория — сначала создаем tar
    src_path = Path(source)
    if src_path.is_dir():
        temp_tar = src_path.with_suffix(".tar")
        create_tar(src_path, temp_tar)
        input_file = str(temp_tar)
    else:
        input_file = source

    if dest.endswith(".bz2"):
        compress_bz2(input_file, dest)
    elif dest.endswith(".zst"):
        compress_zstd(input_file, dest)
    else:
        print("Ошибка: расширение должно быть .bz2 или .zst")
        sys.exit(1)

    if temp_tar and temp_tar.exists():
        temp_tar.unlink()  # удаляем временный .tar

    if benchmark:
        print(f"Время архивации: {time.time() - start:.2f} сек")

def extract(archive_file, output_dir, benchmark=False):
    start = time.time()
    archive_path = Path(archive_file)
    output_dir = Path(output_dir)
    # Автоматически создаём директорию, если её нет
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_tar = output_dir / "temp_extract.tar"

    if archive_file.endswith(".bz2"):
        decompress_bz2(archive_file, temp_tar)
    elif archive_file.endswith(".zst"):
        decompress_zstd(archive_file, temp_tar)
    else:
        print("Ошибка: расширение должно быть .bz2 или .zst")
        sys.exit(1)

    # Если внутри tar — распаковываем
    if tarfile.is_tarfile(temp_tar):
        extract_tar(temp_tar, output_dir)
        temp_tar.unlink()

    if benchmark:
        print(f"Время распаковки: {time.time() - start:.2f} сек")

def main():
    parser = argparse.ArgumentParser(
        description="Архиватор/распаковщик (bz2, zstd). Только стандартная библиотека."
    )
    parser.add_argument("source", help="Источник (файл или директория при архивации / архив при распаковке)")
    parser.add_argument("destination", help="Целевой файл (для архивации) или директория (для распаковки)")
    parser.add_argument(
        "--extract", "-x", action="store_true", help="Режим распаковки (по умолчанию — архивация)"
    )
    parser.add_argument(
        "--benchmark", "-b", action="store_true", help="Вывод времени выполнения"
    )

    args = parser.parse_args()

    if args.extract:
        extract(args.source, args.destination, benchmark=args.benchmark)
    else:
        archive(args.source, args.destination, benchmark=args.benchmark)

if __name__ == "__main__":
    main()
