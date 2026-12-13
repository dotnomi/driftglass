#!/usr/bin/env python3
"""Builds the add-on files: one that follows the system, one always light, one always dark."""
import json
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
THEME = ROOT / "theme"


def load_manifest():
    return json.loads((THEME / "manifest.json").read_text())


def fixed_manifest(mode):
    manifest = load_manifest()
    dark_theme = manifest.pop("dark_theme")
    if mode == "dark":
        manifest["theme"] = dark_theme

    manifest["theme"]["properties"] = {"color_scheme": mode, "content_color_scheme": mode}
    manifest["name"] += f" {mode.capitalize()}"
    manifest["description"] = f"__MSG_description_{mode}__"
    manifest["browser_specific_settings"]["gecko"]["id"] = f"driftglass-{mode}@dotnomi.github.io"
    return manifest


def build(name, manifest):
    path = ROOT / f"{name}-{manifest['version']}.xpi"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as xpi:
        xpi.writestr("manifest.json", json.dumps(manifest, indent=2))
        for file in sorted(THEME.rglob("*")):
            if file.is_file() and file.name != "manifest.json":
                xpi.write(file, file.relative_to(THEME))
    print(path.name)


build("driftglass", load_manifest())
build("driftglass-light", fixed_manifest("light"))
build("driftglass-dark", fixed_manifest("dark"))
