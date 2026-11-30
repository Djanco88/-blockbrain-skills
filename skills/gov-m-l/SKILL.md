---
name: |
  gov-m-l
description: |
  Lade diesen Skill, wann immer der Nutzer „GovM&L“ schreibt oder ein Standschreiben, einen Statusbericht, GovM&L-Farben oder Farbschemata für Grafiken, Diagramme, Canvases oder Dokumente anfordert. Setzt die GovM&L-Palette, die Abstufungen und die Standschreiben-Struktur.
---

# GovM&L — Palette und Standschreiben

## Grundfarben (verbindlich)
- Quelle: Nutzer-Upload grafik.png (grüner Hintergrund, goldene Linie), Farbwerte vom Nutzer am 2026-11-12 bestätigt; Blau und Dunkelgrau sind Nutzer-Vorgaben vom selben Tag.
- Grün #008000: Primärfarbe. Kopf-, Überschriften- und Akzentflächen, aktive Elemente, Status „im Plan“. Weiße Schrift auf Vollton.
- Gold #FFD700: Akzentfarbe. Dünne Trennlinien (Markenzeichen, analog zur Linie im Upload), Hervorhebungen, Status „Abweichung/Risiko“. Dunkle Schrift auf Gold-Flächen; nie Gold-Schrift auf Weiß (Kontrast zu gering).
- Blau #036FC0: Informationsfarbe. Links, Infoboxen, Diagrammserien, Status „Abstimmung/Information“. Weiße Schrift auf Vollton.
- Dunkelgrau #3D3C3C: dunkle Titel- und Fußleisten, Metadaten, Status „ruht/nicht begonnen“. Weiße Schrift auf Vollton.

## Farbcodes (Abstufungen)
Empfohlene Abstufungen, hergeleitet analog zum bewährten Qrange-Muster (Weißmischungen und dunklere Töne); nach erster praktischer Nutzung prüfen und hier festigen.

### Grün #008000 (Primär)
| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Kopf, Überschriften, Akzente, aktive Elemente) | #008000 | — | weiß |
| Dunklere Abstufung (Hervorhebungen, z. B. Kernaufgaben) | #006600 | — | weiß |
| Ebene 2 | #C7E3C7 | #3D8B3D | dunkel |
| Ebene 3 | #E6F2E6 | #76C276 | dunkel |
| Dokumentationsflächen | #94CA94 | — | dunkel |
| Hellste Flächen (Hintergründe) | #E6F2E6, #F2F9F2 | — | dunkel |
| Summenzeilen | #F9FCF9 | — | dunkel |

### Blau #036FC0 (Information)
| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Infoboxen, Links, Diagrammserien) | #036FC0 | — | weiß |
| Dunklere Abstufung (betonte Informationselemente) | #02599A | — | weiß |
| Ebene 2 | #C8DFF1 | #2E7CB8 | dunkel |
| Ebene 3 | #E6F1F9 | #7FAFD6 | dunkel |
| Dokumentationsflächen | #95C3E5 | — | dunkel |
| Hellste Flächen (Hintergründe) | #F2F8FC | — | dunkel |
| Summenzeilen | #F9FBFD | — | dunkel |

### Gold #FFD700 (Akzent)
| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Trennlinien, Statusmarker) | #FFD700 | — | dunkel |
| Dunklere Abstufung (Linien auf Hellflächen) | #CCAC00 | — | dunkel |
| Ebene 2 | #FFF6C7 | #CCAC00 | dunkel |
| Ebene 3 | #FFFBE6 | #E0C400 | dunkel |
| Dokumentationsflächen | #FFEE94 | — | dunkel |
| Hellste Flächen (Hintergründe) | #FFFDF2 | — | dunkel |
| Summenzeilen | #FFFEF9 | — | dunkel |

### Dunkelgrau #3D3C3C (Struktur)
| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Vollton (Titel- und Fußleisten, Metadaten) | #3D3C3C | — | weiß |
| Mittlere Abstufung (inaktive Elemente) | #AEADAD | — | dunkel |
| Helle Flächen (ruhende Bereiche) | #ECECEC | — | dunkel |
| Summenzeilen neutral | #FAFAFA | — | dunkel |

## Kontrastregeln
- Schrift auf Volltönen Grün, Blau und Dunkelgrau: weiß. Schrift auf Gold-Vollton und allen Abstufungen: dunkel (#3D3C3C, #1F2937 beziehungsweise #334155).
- Gitter, Linien und Fließtext bleiben global: #D6DBE3 beziehungsweise #334155.

## Standschreiben (Struktur)
1. Kopf: Vollgrün #008000, weiße Schrift: Titel „Standschreiben“, Projekt, Stichtag, Version, Autor.
2. Gold-Trennlinie (#FFD700, dünn) direkt unter dem Kopf; Markenzeichen analog zum Upload.
3. Kernstand: 2–3 Sätze Fließtext (#334155): Gesamtzustand und wichtigste Änderung seit dem letzten Stand.
4. Statustabelle je Thema/Arbeitspaket: Spalten Thema, Status, Fortschritt, Bemerkung. Ampel-Semantik:
   - Grün #008000: im Plan oder abgeschlossen.
   - Gold #FFD700: Abweichung, Risiko, Termin gefährdet.
   - Blau #036FC0: Information oder Abstimmung läuft.
   - Dunkelgrau #3D3C3C: nicht begonnen oder ruhend.
   Ampel als farbiger Punkt oder Hintergrund der Status-Spalte; übrige Tabellenflächen weiß oder hell (#E6F2E6/#F2F9F2); Gitter #D6DBE3.
5. Abweichungen und Risiken: eigene Abschnitte mit Gold-Akzent (zum Beispiel Fläche #FFF6C7, Umrandung #CCAC00).
6. Nächste Schritte: nummeriert, mit Verantwortlichem und Termin.
7. Entscheidungsbedarf: Blau-Box (Fläche #C8DFF1, Umrandung #2E7CB8).
8. Fuß: Vollgrau #3D3C3C, weiße Schrift: Erstellt am, Verteiler, Vertraulichkeitsvermerk.

## Grenzen
- Gilt für alle GovM&L-Ausgaben: Standschreiben, Statusberichte, Dashboards, Diagramme, Canvases sowie DOCX-, PDF-, HTML-, Marp- und Mermaid-Ausgaben.
- Kein Qrange-Orange, keine ReposR&D- und keine DocT&S-Farben; Paletten nicht mischen.
- Globale Schrift- und Gitterfarben (#1F2937/#334155, #D6DBE3) gelten unverändert.
