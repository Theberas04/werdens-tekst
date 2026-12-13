#!/usr/bin/env bash
# Stage the Werdens Tekst Nightly-only handoff for the Arch packager.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
source_tree="$1"
work="$2"
destination="$3"
basename="$4"
stage="$work/$basename"

mkdir -p "$work"
cp -R "$source_tree" "$stage"
mkdir "$stage/bin/.werdenstekst-nightly"
mv "$stage/bin/werdenstekst" "$stage/bin/.werdenstekst-nightly/werdenstekst"
cp "$here/nightly-launcher.sh" "$stage/bin/werdenstekst"
chmod 755 "$stage/bin/werdenstekst"
tar -C "$work" -czf "$destination/$basename.tar.gz" "$basename"
echo "wrote $destination/$basename.tar.gz"
