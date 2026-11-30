---
name: |
  docts
description: |
  Load this skill whenever the user writes "DocT&S" or asks for colors, color schemes, diagrams, drawings, schematics, or documents for mathematics, electrical engineering (E-Technik), IT, or AV media technology documentation. Sets the DocT&S palette from the Hugging Face logo SVG plus
---

# DocT&S — Palette für mathematische, zeichnerische und technische Dokumentation

Gilt für mathematische, zeichnerische und technische Dokumentation, speziell Elektrotechnik, IT und AV-Medientechnik. Ergänzt die globalen Settings; ersetzt sie nicht.

## Grundfarben
Quelle: `huggingface_logo-noborder.svg` (Kopie des Nutzer-Uploads), ergänzt um Blau #0000FF:

- Blau #0000FF (ergänzt): Primärfarbe für Kopf- und Überschriftenelemente, Akzente, aktive Elemente, IT-/Datenpfade, hervorgehobene mathematische Ergebnisse. Weiße Schrift darauf.
- Orange #FF9D0B: Sekundärakzente, Betriebsmittel, AV-Signalflüsse (Audio/Video), Betriebszustände. Weiße Schrift darauf.
- Gelb #FFD21E: Warnungen, sicherheitsrelevante Kennzeichnungen, Messpunkte, Hinweisboxen. Dunkle Schrift darauf (#1F2937/#334155), nie weiße.
- Rot #FF323D: Fehler, Störungen, Gefahr, Minuspol, kritische Werte, Korrekturen/Redlining. Weiße Schrift darauf.
- Dunkelgrau #3A3B45: Umrandungen, Leitungen und Achsen technischer Zeichnungen, Symbol- und Diagrammflächen.

## Globale Schrift- und Gitterfarben (unverändert gültig)
- Fließtext und dunkle Schrift auf hellen Flächen: #1F2937 beziehungsweise #334155.
- Gitter, Linien, Achsen neutral: #D6DBE3; nur wenn dunkler technischer Kontrast nötig ist, #3A3B45 für Umrandungen.
- Text auf Vollton Blau, Orange und Rot weiß; auf Gelb und allen hellen Abstufungen dunkel.

## Farbcodes (bewährte Abstufungen)
Systematisch aus den Vollfarben abgeleitet (dunklere Stufe 75 % Helligkeit, helle Stufen Weißmischungen 20–85 %). Verbindlich; keine anderen Töne verwenden.

| Basis | Volle Farbe | Dunkler | Ebene 2 (Fläche/Rand) | Ebene 3 (Fläche/Rand) | Hellste Fläche |
| --- | --- | --- | --- | --- | --- |
| Blau | #0000FF (weiße Schrift) | #0000BF (weiß) | #6666FF / #3333FF (dunkel) | #B3B3FF / #7373FF (dunkel) | #D9D9FF (dunkel) |
| Orange | #FF9D0B (weiß) | #BF7608 (weiß) | #FFC46D / #FFB13C (dunkel) | #FFE2B6 / #FFC979 (dunkel) | #FFF0DA (dunkel) |
| Gelb | #FFD21E (dunkel) | #BF9E17 (dunkel oder weiß) | #FFE478 / #FFDB4B (dunkel) | #FFF2BC / #FFE683 (dunkel) | #FFF8DD (dunkel) |
| Rot | #FF323D (weiß) | #BF262E (weiß) | #FF848B / #FF5B64 (dunkel) | #FFC2C5 / #FF8E94 (dunkel) | #FFE0E2 (dunkel) |
| Dunkelgrau | #3A3B45 (weiß) | #2C2C34 (weiß) | #89898F / #61626A (weiß) | #C4C4C7 / #939399 (dunkel) | #E1E2E3 (dunkel) |

## Semantik nach Dokumenttyp
- Elektrotechnik: Blau für Steuer-/IT-Pfade und Kopfzeilen, Orange für Betriebsmittel und Signalwege, Gelb für Warn- und Schutzmaßnahmen-Hinweise, Rot für Fehler und Gefahr. Normative Leiterfarben nach DIN EN 60445/IEC 60445 (PE grün-gelb, N blau) haben in Schaltplänen Vorrang; die Palette gilt für Layout-, Dokumentations- und Präsentationsgrafiken, nicht für normativ festgelegte Leiterfarben.
- IT/Netzwerk: Blau für logische und Datenpfade, Orange für physische/AV-Verbindungen, Rot für Fehlerpfade und Ausfälle, Gelb für sicherheitsrelevante Konfigurationen.
- AV-Medientechnik: Orange für Videosignale, Blau für Steuer- und Netzdaten, Gelb für Audio beziehungsweise Warnungen, Rot für Störungen; Signaltypen zusätzlich beschriften.
- Mathematische Dokus: Fließtext dunkel, Formelrahmen und hervorgehobene Ergebnisse in Blau, Nebenrechnungen und Hinweise auf Gelb-Abstufungen (Ebene 3/hellste Fläche), Korrekturen und Minuswerte in Rot.

## Grenzen
- Paletten nicht mischen: kein Qrange-Orange (#F05012) und keine ReposR&D-Farben (#0096D6/#83BB26) in DocT&S-Dokumenten; die Paletten bleiben getrennt.
- Helle Abstufungen für Flächen und Hintergründe, Vollfarben sparsam für Kopf- und Akzentflächen; Gitter und Fließtext neutral lassen.
- Hugging-Face-Logo ist Eigentum von Hugging Face; nur die Farbwerte verwenden, das Logo nicht in Dokumente übernehmen.
