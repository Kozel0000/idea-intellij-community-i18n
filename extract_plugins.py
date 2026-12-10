#!/usr/bin/env python3
"""Package the three bundled language plugins as installable ZIP archives."""

import argparse
import tarfile
import shutil
import zipfile
from pathlib import Path, PurePosixPath

LANGUAGES = ("ja", "ko", "zh")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="JetBrains Linux tar.gz")
    parser.add_argument("output", type=Path, help="output directory")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    # Write to temporary archives; incomplete or unexpected inputs must not produce releases.
    temporary = {lang: args.output / f"localization-{lang}.zip.tmp" for lang in LANGUAGES}
    writers = {}
    seen = {lang: False for lang in LANGUAGES}
    try:
        for lang in LANGUAGES:
            writers[lang] = zipfile.ZipFile(temporary[lang], "w", zipfile.ZIP_DEFLATED)
        with tarfile.open(args.archive, "r|gz") as archive:
            for member in archive:
                path = PurePosixPath(member.name)
                parts = path.parts
                if len(parts) < 4 or parts[1] != "plugins":
                    continue
                if parts[2] not in {f"localization-{lang}" for lang in LANGUAGES}:
                    continue
                if member.isdir():
                    continue
                if not member.isfile() or any(part in ("..", ".") for part in parts):
                    raise ValueError(f"Unexpected plugin archive entry: {member.name}")
                lang = parts[2].removeprefix("localization-")
                source = archive.extractfile(member)
                if source is None:
                    raise ValueError(f"Cannot read {member.name}")
                with source, writers[lang].open("/".join(parts[2:]), "w") as target:
                    shutil.copyfileobj(source, target)
                if parts[3:] == ("lib", f"localization-{lang}.jar"):
                    seen[lang] = True
        missing = [lang for lang, present in seen.items() if not present]
        if missing:
            raise ValueError(f"Missing plugin JARs: {', '.join(missing)}")
        for writer in writers.values():
            writer.close()
        writers.clear()
        for lang in LANGUAGES:
            temporary[lang].replace(args.output / f"localization-{lang}.zip")
    finally:
        for writer in writers.values():
            writer.close()
        for path in temporary.values():
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
