#!/usr/bin/env python3
"""Generate a custom plugin repository index from release archives."""

import argparse
import io
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.parse import quote


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("release_url")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = ET.Element("plugins")
    ids = set()
    for lang in ("ja", "ko", "zh"):
        filename = f"localization-{lang}.zip"
        with zipfile.ZipFile(args.directory / filename) as archive:
            jar_path = f"localization-{lang}/lib/localization-{lang}.jar"
            with zipfile.ZipFile(io.BytesIO(archive.read(jar_path))) as jar:
                descriptor = ET.fromstring(jar.read("META-INF/plugin.xml"))
        plugin_id = descriptor.findtext("id")
        version = descriptor.findtext("version")
        idea_version = descriptor.find("idea-version")
        if not plugin_id or not version or idea_version is None or not idea_version.get("since-build"):
            raise ValueError(f"Missing repository metadata in {filename}")
        if plugin_id in ids:
            raise ValueError(f"Duplicate plugin ID: {plugin_id}")
        ids.add(plugin_id)
        plugin = ET.SubElement(root, "plugin", id=plugin_id, version=version,
                               url=f"{args.release_url.rstrip('/')}/{quote(filename)}")
        ET.SubElement(plugin, "idea-version", dict(idea_version.attrib))
        name = descriptor.findtext("name")
        if name:
            ET.SubElement(plugin, "name").text = name
    ET.indent(root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(args.output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    main()
