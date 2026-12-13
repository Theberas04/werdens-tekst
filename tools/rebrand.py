#!/usr/bin/env python3
"""Rebrand WordCraft into Werdens Tekst (Werdens Media).

Run from the repository root:  python3 tools/rebrand.py

The machine id is hyphen-free (`werdenstekst`), not `werdens-tekst`: the hyphen
breaks Rust crate paths and the i18n word-id syntax (`module.camelCase`). The
GitHub repo keeps the hyphen.

What it does, in order:
 1. protects the third-party names that must stay: the git dependencies under
    storytold/ (craft-libs, craft-ai-integrations, the egui / winit / cpal
    forks, the sibling Craft app repos). WordCraft's `wordcraft-proof` is a
    *local alias* for the external `craft-proof` (`package = "craft-proof"`),
    so renaming it is correct and needs no protection;
 2. points every upstream-owned URL at the fork's own repository;
 3. renames the brand: WordCraft -> Werdens Tekst, wordcraft -> werdenstekst,
    ArtCraft -> Werdens Media, ai.storyteller.<id> -> nl.werdensmedia.<id>,
    storytold -> Theberas04;
 4. restores the protected names;
 5. renames every file and directory whose name carries the brand;
 6. deletes the upstream ArtCraft artwork;
 7. applies the post-patches: code that borrowed the upstream app identity out
    of craft-libs (`craft::update::suite::WORDCRAFT`) gets Werdens Media's own.

Idempotent: a second run reports 0 rewritten files and fails loud if any
upstream word survives outside a protected dependency.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()

OUR_REPO = "https://github.com/Theberas04/werdens-tekst"
KANTOOR_REPO = "https://github.com/Theberas04/werdens-kantoor"

TEXT_SUFFIXES = {
    ".rs", ".toml", ".json", ".yml", ".yaml", ".md", ".html", ".css", ".rc",
    ".xml", ".ps1", ".sh", ".py", ".plist", ".entitlements", ".txt", ".in",
    ".gitattributes", ".gitignore", ".svg", ".mjs", ".js", ".ts", ".cfg",
    ".wxs", ".wxi", ".desktop", ".rev", ".nix",
}

SKIP_DIRS = {".git", "target", "node_modules", ".cargo"}

# These files name upstream on purpose and must NOT go through the replacement:
# the provenance and licence note has to keep the original author and repo.
# Hand-maintained.
SKIP_FILES = {
    SELF,
    ROOT / "ATTRIBUTION.md",
    ROOT / "NOTICE",
    ROOT / "LICENSE-MIT",
    ROOT / "LICENSE-APACHE",
    ROOT / "README.md",
}

# Third-party names that belong to somebody else and must survive untouched.
# Matches only the `storytold/` prefix when the repo behind it is NOT ours.
PROTECT_RE = re.compile(r"storytold/(?!wordcraft\b|craft-launcher\b)")
PROTECT_TOKEN = "\x01ST\x01"

# External package names that carry the brand but live in somebody else's repo.
# (None for WordCraft; kept for the shared shape with the other forks.)
PROTECT_EXACT: list[tuple[str, str]] = []

# Upstream's own addresses -> ours. Longest first.
URLS = [
    ("https://github.com/storytold/wordcraft", OUR_REPO),
    ("https://github.com/storytold/craft-launcher", KANTOOR_REPO),
    ("https://getartcraft.com/apps/wordcraft", OUR_REPO),
    ("https://getartcraft.com", OUR_REPO),
    ("https://discord.gg/artcraft", OUR_REPO),
    ("https://x.com/get_artcraft", OUR_REPO),
    ("https://www.instagram.com/officialartcraftstudios", OUR_REPO),
    ("https://www.linkedin.com/company/artcraft-ai", OUR_REPO),
    ("https://www.youtube.com/@OfficialArtcraftStudios", OUR_REPO),
    ("https://www.tiktok.com/@artcraft.studios", OUR_REPO),
]

RENAME = [
    ("WORDCRAFT", "WERDENSTEKST"),
    ("WordCraft", "Werdens Tekst"),
    # Identifier-shaped uses (`WordcraftExe`, a WiX id) carry no spaces.
    ("Wordcraft", "WerdensTekst"),
    ("wordcraft", "werdenstekst"),
    ("ARTCRAFT", "WERDENS_MEDIA"),
    ("ArtCraft", "Werdens Media"),
    ("artcraft", "werdensmedia"),
    # Escaped form (`ai\.storyteller\.`) first, then the plain one.
    (r"ai\.storyteller\.", r"nl\.werdensmedia\."),
    ("ai.storyteller.", "nl.werdensmedia."),
    ("storyteller.ai", "werdens.nl"),
    ("storyteller", "werdensmedia"),
    # Upstream's company name and its signing identity (a different brand from
    # ArtCraft, so the rules above missed it). The full X.509 subject first.
    ("CN=Learning Machines Inc, O=Learning Machines Inc, L=Atlanta, S=Georgia, C=US",
     "CN=Werdens Media, O=Werdens Media, C=NL"),
    ("L=Atlanta, S=Georgia, C=US", "C=NL"),
    ("Learning Machines LLC", "Werdens Media"),
    ("Learning Machines Inc", "Werdens Media"),
    ("Learning Machines", "Werdens Media"),
    ("LearningMachinesInc", "WerdensMedia"),
    ("learningmachines", "werdensmedia"),
    ("storytold", "Theberas04"),
]

# Upstream's own artwork and screenshots: gone from the fork.
DELETE = [
    "docs/brand",
    "docs/images",
    ".github/FUNDING.yml",
]

# Code that reaches into craft-libs for the upstream app identity cannot be
# renamed: Werdens Media declares its own. Applied after the rename, so the
# "old" text is the already-renamed form.
POST_PATCHES = [
    (
        """/// Werdens Tekst as craft-update knows it, with its 128 px icon and accent colour: the update
/// prompt shows both, and an AppImage's menu entry gets the icon.
#[cfg(not(target_arch = "wasm32"))]
pub const UPDATE_APP: craft::update::app::App = craft::update::app::App {
    icon_png: Some(include_bytes!("../../../assets/app-icon/hicolor/128x128/apps/nl.werdensmedia.werdenstekst.png")),
    accent: Some([0x3f, 0x5f, 0xe0]),
    ..craft::update::suite::WERDENSTEKST
};""",
        """/// Werdens Tekst as the updater knows it, with its 128 px icon and accent colour: the update
/// prompt shows both, and an AppImage's menu entry gets the icon. Werdens Media declares its
/// own app here instead of borrowing a suite constant from the external craft-libs, which
/// only knows the upstream apps.
#[cfg(not(target_arch = "wasm32"))]
pub const UPDATE_APP: craft::update::app::App = craft::update::app::App {
    id: "werdenstekst",
    name: "Werdens Tekst",
    tagline: "Tekstverwerking en documenten",
    repo: "Theberas04/werdens-tekst",
    former_ids: &[],
    former_names: &[],
    icon_png: Some(include_bytes!("../../../assets/app-icon/hicolor/128x128/apps/nl.werdensmedia.werdenstekst.png")),
    accent: Some([0x41, 0xdb, 0xe9]),
    developer: "Werdens Media",
    bundle_id_override: Some("nl.werdensmedia.werdenstekst"),
};""",
    ),
]


def text_files() -> list[Path]:
    out = []
    for p in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if not p.is_file() or p in SKIP_FILES:
            continue
        if p.suffix.lower() in TEXT_SUFFIXES or p.name in {".gitattributes", ".gitignore"}:
            out.append(p)
    return out


def rewrite(text: str) -> str:
    text = PROTECT_RE.sub(PROTECT_TOKEN, text)
    for old, token in PROTECT_EXACT:
        text = text.replace(old, token)
    for old, new in URLS:
        text = text.replace(old, new)
    for old, new in RENAME:
        text = text.replace(old, new)
    for old, token in PROTECT_EXACT:
        text = text.replace(token, old)
    text = text.replace(PROTECT_TOKEN, "storytold/")
    for old, new in POST_PATCHES:
        text = text.replace(old, new)
    return text


def rename_paths() -> int:
    renamed = 0
    paths = sorted((p for p in ROOT.rglob("*") if not any(x in SKIP_DIRS for x in p.parts)),
                   key=lambda p: len(p.parts), reverse=True)
    for p in paths:
        new = rewrite(p.name)
        if new == p.name:
            continue
        target = p.with_name(new)
        if target.exists():
            continue
        p.rename(target)
        renamed += 1
    return renamed


def main() -> None:
    changed = 0
    for path in text_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raw = path.read_bytes()
            new = rewrite(raw.decode("latin-1")).encode("latin-1")
            if new != raw:
                path.write_bytes(new)
                changed += 1
            continue
        except OSError:
            continue
        new = rewrite(text)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1

    renamed = rename_paths()

    removed = 0
    for rel in DELETE:
        p = ROOT / rel
        if not p.exists():
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()
        removed += 1

    print(f"{changed} bestanden herschreven, {renamed} paden hernoemd, {removed} paden verwijderd")
    check()


UPSTREAM_WORDS = ("wordcraft", "artcraft", "storyteller")
SOURCE_SUFFIXES = (".rs", ".toml", ".json", ".rc", ".md", ".yml", ".wxs", ".desktop", ".xml", ".py", ".sh")


def check() -> None:
    """Meldt wat de rebrand heeft laten liggen. Faalt met een melding, niet stil."""
    leftovers: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        posix = path.as_posix()
        if "/.git/" in posix or "/target/" in posix or path in SKIP_FILES:
            continue
        if path.name == "rebrand.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        # Protected dependency names (`storytold/craft-libs`, …) are allowed.
        cleaned = PROTECT_RE.sub("storytold/", text)
        for old, _ in PROTECT_EXACT:
            cleaned = cleaned.replace(old, "craft-x")
        low = cleaned.lower()
        for word in UPSTREAM_WORDS:
            if word in low:
                leftovers.append(f"{path.relative_to(ROOT)}: {word}")

    print(f"controle — nog upstream-woorden: {len(leftovers)}")
    for hit in leftovers[:25]:
        print(f"  {hit}")
    if leftovers:
        raise SystemExit("rebrand: upstream-woorden blijven staan; los ze op en draai opnieuw")


if __name__ == "__main__":
    main()
