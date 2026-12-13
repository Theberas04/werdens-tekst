# Werdens Tekst

> Tekstverwerking en documenten — het Word-alternatief van Werdens OS.

**Werdens Tekst** is het tekstverwerkingsprogramma van **Werdens Media**, onderdeel van
**Werdens OS**. Het opent en bewaart Word-documenten (`.docx`), werkt met stijlen, tabellen,
afbeeldingen en voetnoten, en exporteert naar PDF. De interface is Nederlandstalig.

## Wat het is

Een native desktop-app (Rust + egui) met een Word-achtig venster: titelbalk met werkbalk, lint,
linialen, paginadoek, deelvensters, statusbalk en een Backstage. Alles wat de app kan, is ook via
de opdrachtregel en via een AI-agent aan te sturen.

Het is een fork van [WordCraft](https://github.com/storytold/wordcraft) (Apache-2.0, © de
WordCraft-bijdragers), afgetakt van commit `7374341f4754ab27e21ed29d8810944c40e3990b`. De engine
en het bestandsformaat zijn **ongewijzigd**; alleen naam, huisstijl, koppelingen en packaging zijn
van Werdens Media. Zie [ATTRIBUTION.md](ATTRIBUTION.md) voor de volledige herkomst en licenties.

## Status

De app is nog **alpha** — upstream meldt zelf dat de tekstverwerkingsfuncties nog niet klaar zijn
voor dagelijks werk. Daarom staat **LibreOffice** standaard naast de Werdens-apps op Werdens OS,
tot de forks stabiel zijn.

## Bouwen

```bash
cargo build -p werdenstekst --release
```

Op Debian/Ubuntu zijn `pkg-config`, `libasound2-dev` en een C/C++-compiler nodig.

## Huisstijl

Het icoon en het woordmerk zijn eigen werk van Werdens Media, getraceerd uit het Werdens
Media-logo, en worden gegenereerd met `tools/make_brand.py`. De rebrand zelf is reproduceerbaar
met `tools/rebrand.py` (idempotent).

## Licentie

MIT OR Apache-2.0. De eigen huisstijl is van Werdens Media; de rest van de code en assets komt van
WordCraft — zie [ATTRIBUTION.md](ATTRIBUTION.md).
