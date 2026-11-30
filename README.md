# SELECTED – Pakete

Versionierte Pakete für einzelne **SELECTED**-Geschichten von SUPERSUB.

- Jede Geschichte mit eigener Inszenierung bringt ihr eigenes Paket mit: Kern, Module, Konfiguration, Daten und Medien-Manifest in **einer** JS-Datei, dazu **eine** CSS-Datei.
- Text, Bilder, Bildunterschriften und Alt-Texte stehen ausschließlich im Webflow-CMS. Ohne Paket ist jeder Artikel ein vollständig lesbares, klassisches SELECTED.

Dieses Repository ist von OFF SCRIPT (`offscript-packages`) vollständig getrennt: kein gemeinsamer Code, keine gemeinsamen Klassen, keine gemeinsamen Tags.

## Aufbau

```
packages/<paket>/<version>/selected.min.css   Paket-CSS (wirkt nur unter html.ss-pkg-on)
packages/<paket>/<version>/selected.min.js    Paket-JS
releases/<paket>/<version>.md                 Release-Protokoll der Version
releases.json                                 Verzeichnis aller Versionen: SRI, Größe, Commit, Tag, Status
loader/<version>/loader.html                  Referenzkopie des Lader-Embeds im Webflow-Template
tools/verify.py                               Prüfung: Vollständigkeit, SRI, Unveränderlichkeit, Commit-Bindung
```

Es gibt bewusst keine gemeinsamen Bausteine auf Vorrat. Ein Baustein wird erst geteilt, wenn ein zweites Paket ihn braucht.

## Einbindung (Webflow)

Drei CMS-Felder am Artikel; leer bedeutet normales SELECTED:

| Feld | Inhalt | Beispiel |
|---|---|---|
| Selected Paket | `<paket>@<version>+<commit>` | `n10@1.0.0+0123456789abcdef0123456789abcdef01234567` |
| Selected SRI CSS | SRI von `selected.min.css` | `sha384-…` |
| Selected SRI JS | SRI von `selected.min.js` | `sha384-…` |

Der Lader (`loader/1.0`) baut daraus eine **commit-gebundene** Adresse:

```
https://cdn.jsdelivr.net/gh/SUPERSUBMAG/selected-packages@<commit>/packages/<paket>/<version>/selected.min.css
https://cdn.jsdelivr.net/gh/SUPERSUBMAG/selected-packages@<commit>/packages/<paket>/<version>/selected.min.js
```

Der Browser prüft jede Datei per SRI. Weicht eine Datei ab, wird sie nicht ausgeführt, und der Artikel bleibt klassisches SELECTED.

## Vertrag Website ↔ Paket, Version 1

Ein Paket nutzt nur, was der Vertrag zusichert. Die verbindliche Fassung steht im Konzept der Redaktion (Abschnitte 10 und 14).

Kurzfassung:
- `html[data-ss-contract="1"]`
- `html[data-ss-pkg]`: angefordert, gesetzt vom Lader
- `html.ss-pkg-on`: aktiv, gesetzt nur vom Kern nach Prüfung
- `html.ss-pkg-failed` und `data-ss-pkg-error`: Rückfall
- Inhaltswurzel `.layout-selected .story-body-selected`
- `--nav-h`
- Farbschnittstelle `--ss-nav-bg` mit `ss-color-sections` und `ss-nav-light`/`ss-nav-dark`
- `<html lang>`

Jedes Paket stellt `window.SSPKG.status()` bereit. Es liefert Paket, Version, Kernversion, Vertragsversion, Zustand und pro Szene `active` oder `skipped` mit Grund.

## Regeln

1. **Freigegebene Versionen sind unveränderlich.** Jede Änderung ergibt eine neue Version mit neuem Ordner, neuem Eintrag in `releases.json` und neuem Release-Protokoll.
2. **Adressen sind an einen Commit gebunden, nie an einen Branch.** Tags (`sel-<paket>-<version>`) sind nur Lesezeichen. Sie werden genau einmal gesetzt und nie verschoben oder gelöscht.
3. **Änderungen nur per Pull Request.** `verify` muss grün sein. Es lehnt geänderte oder entfernte Versionen ab und prüft die Commit-Bindung.
4. **Keine Zugangsdaten, keine Rohdaten, keine unveröffentlichten Artikeltexte.** Das Repository ist öffentlich, weil jsDelivr nur öffentliche Repositories ausliefert. Grafiktexte stehen erst nach der Textfreigabe der Redaktion in einem Paket.
5. **Veröffentlichung entscheidet allein die Redaktion.** Ein Eintrag in `releases.json` macht nichts live; wirksam wird ein Paket erst über die CMS-Felder.

## Neue Version freigeben

1. Pull Request A: Dateien nach `packages/<paket>/<version>/`, dazu ein Eintrag in `releases.json` mit `"commit": null` und `"status": "entwurf"` und das Release-Protokoll. Lokal `python3 tools/verify.py` ausführen, dann mergen.
2. Den Merge-Commit von A notieren. Ab diesem Commit liefert jsDelivr die Dateien.
3. Pull Request B: in `releases.json` `commit` (40 Stellen) und `tag` eintragen, Release-Protokoll ergänzen. `verify` prüft, dass die Dateien in genau diesem Commit dieselbe SRI haben.
4. Tag `sel-<paket>-<version>` auf den Commit aus Schritt 2 setzen.
5. Feldwerte für Webflow aus dem Protokoll übernehmen. Das geschieht nur nach Freigabe der Redaktion und gehört nicht zu diesem Repository.

Statuswerte: `entwurf` → `staging-test` → `freigegeben` (live) → `zurueckgezogen`. Ein Statuswechsel ändert keine Dateien.

## Schutz auf GitHub

- **Ruleset `protect-main`:** Pull Request erforderlich, Status-Check `verify` erforderlich, kein Force-Push, kein Löschen.
- **Ruleset `release-tags`** für `refs/tags/sel-*`: kein Verschieben, kein Löschen.
