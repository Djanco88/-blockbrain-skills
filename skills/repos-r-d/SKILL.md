---
name: |
  repos-r-d
description: |
  Load this skill whenever the user asks for scientific or technical documentation (wissenschaftliche Doku, Fachbericht, Forschungsbericht, Whitepaper, Laborbericht, Abschlussarbeit, ReposR&D) or wants documents, diagrams, canvases, slides, tables or graphics in the ReposR&D color scheme. Palette extracted from the Malerkasse logo (Blau #0096D6, Gruen #83BB26) with proven gradations; complements the global settings.
---

# ReposR&D — Wissenschaftliche Dokumentation

## Quelle und Geltung

- Farbquelle: Logo-SVG „die Malerkasse" (Nutzer-Upload 2026-11-11; dauerhafte Referenzkopie im Wissensthema Corporate Design: `malerkasse-logo.svg`).
- Extrahierte Werte (belegt aus der SVG): Blau #0096D6 (Klasse .cls-4, Primärfüllung), Grün #83BB26 (.cls-6), Hellblau #E4F4FE (.cls-5), Strichfarbe #6A652E (.cls-1).
- #E4F4FE und #6A652E sind in der vorliegenden SVG nur auf Leerpfaden deklariert und im sichtbaren Logo nicht enthalten. #E4F4FE wird als Hellblau-Abstufung übernommen; #6A652E nicht verwenden (kein sichtbarer Markenbestandteil).
- Marke: Logo und Wortmarke „die Malerkasse" sind Eigentum der Gemeinnützigen Urlaubskasse für das Maler- und Lackiererhandwerk e. V. und der Zusatzversorgungskasse des Maler- und Lackiererhandwerks VVaG. In fremdbestimmten oder veröffentlichten Dokumenten nur mit Freigabe verwenden; interne Dokumente des Nutzers kennzeichnen, dass es sich um eine Arbeitsgrundlage handelt.
- Dieser Skill ergänzt die globalen Settings (Wissensthema Corporate Design): Dunkle Schrift #1F2937 beziehungsweise #334155 und Gittergrau #D6DBE3 bleiben ausnahmslos verbindlich, auch für ReposR&D-Dokumente.
- Abgrenzung zu Qrange: Qvest-Orange #F05012 gilt nur bei aktiviertem Qrange-Skill. In ReposR&D-Dokumenten kein Orange verwenden und Paletten nicht mischen.

## Farbschema (Basis)

- Primärfarbe Blau #0096D6: Überschriften, Kopf- und Akzentflächen, aktive Elemente, Primärdaten in Diagrammen.
- Sekundärfarbe Grün #83BB26: Hervorhebungen, positive Werte und Status, Sekundärdaten.
- Hellblau #E4F4FE: Dokumentations- und Hintergrundflächen.

## Farbcodes (bewährte Abstufungen)

### Blau #0096D6 (Primär)

| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Kopf, Überschriften, Akzente, aktive Elemente) | #0096D6 | — | weiß |
| Dunklere Abstufung (Hervorhebungen, z. B. Kernaufgaben, kleine Akzentflächen) | #0070A0 | — | weiß |
| Ebene 2 | #66C0E6 | #0096D6 | dunkel |
| Ebene 3 | #99D5EF | #66C0E6 | dunkel |
| Dokumentationsflächen | #E4F4FE (Original-Hellblau aus dem Logo) | — | dunkel |
| Hellste Flächen (Hintergründe, Merkkästen) | #E6F4FB, #F2FAFD | — | dunkel |
| Summenzeilen | #F2FAFD | — | dunkel |

### Grün #83BB26 (Sekundär)

| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Akzente, positive Werte, Sekundärdaten) | #83BB26 | — | dunkel |
| Dunklere Abstufung (Hervorhebungen mit weißer Schrift) | #4F7017 | — | weiß |
| Ebene 2 | #B5D67D | #83BB26 | dunkel |
| Ebene 3 | #CDE4A8 | #B5D67D | dunkel |
| Dokumentationsflächen | #E6F1D4 | — | dunkel |
| Hellste Flächen (Hintergründe) | #F3F8E9 | — | dunkel |

- Kontrastwerte geprüft (WCAG 2.1): Weiß auf #0070A0 = 5,4:1 und auf #4F7017 = 5,7:1 (Normalschrift zulässig); Weiß auf #0096D6 = 3,3:1 und auf #83BB26 = 2,3:1 (deshalb #0096D6 nur für große Schrift/Flächen, auf Grün dunkle Schrift). Dunkle Schrift #1F2937 auf allen Abstufungen ab Ebene 2 jeweils über 7:1.
- Auf Volltonfarben Blau: weiße Schrift. Auf Grün: dunkle Schrift. Auf allen Abstufungen: dunkle Schrift (#1F2937 beziehungsweise #334155).

## Diagramme und Abbildungen

- Serienfarben in dieser Reihenfolge: #0096D6, #83BB26, #0070A0, #B5D67D, #66C0E6, #4F7017; bei mehr Reihen Hellblau- und Hellgrün-Abstufungen ergänzen.
- Achsen, Gitter und Hilfslinien: #D6DBE3. Beschriftungen, Achsentitel, Legende: #334155; Titel und Kernaussagen: #1F2937.
- Negative oder kritische Werte nicht rot einfärben, sondern über die dunkelblaue Abstufung #0070A0 kennzeichnen; die Palette bleibt auf Blau- und Grüntöne beschränkt.
- Legende mit dunkler Schrift auf weißem oder #F2FAFD-Hintergrund; keine Farbverläufe, keine Transparenzen.

## Tabellen

- Kopfzeile: #0096D6 mit weißer Schrift; alternativ #0070A0 bei kleinen Schriftgrößen.
- Zeilen abwechselnd weiß und #E4F4FE (Zebra); Ergebnisspalten über Ebene 2 (#66C0E6) hervorheben.
- Summen- und Ergebniszeilen: #F2FAFD mit dunkler Schrift; Rahmen #D6DBE3.

## Code- und Konfigurationsblöcke

- Hintergrund #E4F4FE, Code dunkel (#1F2937), Kommentarfunktionen in #334155; keine Syntaxhervorhebung in Fremdfarben.

## Deckblatt und Kopfelemente

- Titelleiste und Überschriften in #0096D6; Untertitel und Metadaten (Version, Datum, Autor) in #334155.
- Logo oben links oder rechts, Füllfarben nicht verändern; neben dem Logo nur Weißraum, keine Farbflächen.

## Grenzen

- Gitter, Linien und Fließtext neutral grau (#D6DBE3 beziehungsweise #1F2937/#334155) halten, damit die Flächenfarben hervortreten.
- Keine anderen Blau- und Grüntöne verwenden; hellere oder dunklere Varianten aus #0096D6 und #83BB26 mischen.
- Qrange-Orange und Qvest-Corporate-Design in ReposR&D-Dokumenten nicht anwenden; umgekehrt gilt ReposR&D nicht für Qrange-Aufträge.
