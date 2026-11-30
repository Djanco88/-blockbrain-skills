---
name: qrange
description: Lade diesen Skill, wann immer der Nutzer „Qrange“ oder „Qvest CD“ schreibt oder Farben oder Farbschemata für Grafiken, Diagramme, Canvases, Präsentationen oder Dokumente anfordert, oder Qvest-Designelemente (Typografie, Foliengliederung, Markenstil) benötigt. Definiert Qrange 1 (Orange 1 Klassisch, orange Flächen mit globaler Blaugrau-Schrift und grauen Linien), Qrange 2 (Orange 2 Schwarz, gleiche orange Flächen mit schwarzer Schrift und Linien) und Qvest-CD (Varianten 3 und 4, CD 2025 Vollpalette und CD 2025 dunkel); die Variante wird bei jedem Einsatz abgefragt, wenn der Nutzer sie nicht selbst nennt, plus Schrift-Abfrage je Variante (Qrange 1 mit Crestron Sans Pro oder Sonstige nennen, Qrange 2 mit Crestron Sans Pro, Funnel, Inter oder Sonstige nennen).
---

# Qrange — Farb- und Designelemente (Qrange 1 Klassisch, Qrange 2 Schwarz, Qvest-CD Varianten 3/4)

## Variantenabfrage (Pflicht bei jedem Einsatz)
- Ruft der Nutzer „Qrange“ auf, ohne eine Variante zu nennen, vorher mit ask_user_question abfragen, welche Variante gelten soll:
  1. Qrange 1 — Orange 1 Klassisch (orange Flächen, globale Blaugrau-Schrift, graue Linien; Referenz PDF-Projektantrag)
  2. Qrange 2 — Orange 2 Schwarz (gleiche orange Flächen, schwarze Schrift und Linien)
  3. Qvest CD 2025 Vollpalette (Variante 3)
  4. Qvest CD 2025 dunkel (Variante 4)
- Erst nach der Antwort produzieren. Keine Abfrage nötig, wenn der Nutzer die Variante selbst nennt (z. B. „Qrange 1“, „Qrange 2“, „Variante 3“ oder „Qvest CD 2025“) oder wenn innerhalb desselben Auftrags bereits eine Variante für die laufende Unterhaltung festgelegt wurde.
- Der Aufruf „Qrange 1“ oder „Qrange klassisch“ bezeichnet Orange 1 Klassisch (geführt bis 22.11.2026 als „Qrange 0 – Orange 0 Original“, davor bis 19.11.2026 als „Variante 1 — Qrange klassisch“).
- „Qrange“ allein ist kein Farb-Codewort; es löst die Variantenabfrage aus.
- Fordert der Nutzer innerhalb von Qrange 1 oder Qrange 2 Orange ohne Farbwert, ist #F05012 (Qvest-Orange, Standard-Orange des Nutzers) gemeint.
- Schrift-Abfrage bei qrange1: Liegt die Wahl auf Qrange 1, zusätzlich die Schrift abfragen mit den Optionen „Crestron Sans Pro“ und „Sonstige nennen“. Keine Abfrage nötig, wenn der Nutzer die Schrift selbst nennt oder sie im laufenden Auftrag bereits festgelegt ist.
- Schrift-Abfrage bei qrange2: Liegt die Wahl auf Qrange 2, zusätzlich die Schrift abfragen mit den Optionen „Crestron Sans Pro“, „Funnel“, „Inter“ und „Sonstige nennen“. Keine Abfrage nötig, wenn der Nutzer die Schrift selbst nennt oder sie im laufenden Auftrag bereits festgelegt ist.

## Qrange 1 — Orange 1 Klassisch (orange Flächen, globale Blaugrau-Schrift, graue Linien)
### Anwendung
- Volle Farbe #F05012 mit weißer Schrift für Kopf-, Überschriften-, Tabellenkopfzeilen- und Akzentflächen sowie aktive Elemente.
- Untergeordnete Ebenen als Weißmischungen (Abstufungen) von #F05012 ausführen; Farbcodes siehe unten. Diese Abstufungen sind verbindlich; das Wissensthema Corporate Design bleibt Referenz für Ergänzungen.
- Dunkle Schrift auf Abstufungen und als Fließtext: das globale Blaugrau #1F2937 beziehungsweise #334155; Hinweistexte #4D4D4D; Querverweise #334155.
- Gitter, Linien und Tabellenränder neutral grau; bewährtes Gittergrau: #D6DBE3; feine Hilfslinien in Diagrammen Hellgrau #CCCCCC.
- Referenz: PDF-Projektantrag vom 23.11.2026 (Nutzer-Upload); darin ist das globale Blaugrau enthalten.
- Keine anderen Farbtöne; hellere oder dunklere Werte aus #F05012 mischen. Alias: „Orange 1“, „Qrange klassisch“ oder „orange/blaungrau/grau“.
### Farbcodes (bewährte Abstufungen)
| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Kopf, Überschriften, Tabellenkopfzeilen, Akzente, aktive Elemente) | #F05012 | — | weiß |
| Dunklere Abstufung (Hervorhebungen, z. B. Kernaufgaben) | #C2410C | — | weiß |
| Ebene 2 | #FFD6C9 | #E3571F | dunkel |
| Ebene 3 | #FFE6DE | #FF9C7D | dunkel |
| Dokumentationsflächen | #FFB59D | — | dunkel |
| Hellste Flächen (Hintergründe, z. B. freie Tage) | #FFE6DE, #FFF1EB | — | dunkel |
| Summenzeilen | #FFF7F4 | — | dunkel |

- Dunkle Schrift auf Abstufungen: #1F2937 beziehungsweise #334155 (globales Blaugrau).
- Gitter, Linien und Fließtext neutral grau; bewährtes Gittergrau: #D6DBE3.

## Qrange 2 — Orange 2 Schwarz (gleiche orange Flächen, schwarze Schrift und Linien)
### Anwendung
- Aufbau, Vollton und Abstufungen identisch zu Qrange 1 (orange Welt, gleiche Tabelle); Weiß #FFFFFF als Standardfläche.
- Schriftfarbe Schwarz statt Blaugrau: Fließtext und dunkle Schrift #000000; Hinweistexte #4D4D4D.
- Gitter, Linien und Tabellenränder Schwarz #000000 statt grau; feine Hilfslinien in Diagrammen Hellgrau #CCCCCC.
- Nur diese beiden Wechsel gegenüber Qrange 1; alle übrigen Regeln von Qrange 1 gelten unverändert. Alias: „Orange 2“ oder „Qrange 2“.
### Farbcodes (Schrift- und Linienwerte)
| Zweck | Fläche | Umrandung | Schrift |
| --- | --- | --- | --- |
| Volle Farbe (Kopf, Überschriften, Tabellenkopfzeilen, Akzente, aktive Elemente) | #F05012 | — | weiß |
| Dunklere Abstufung (Hervorhebungen, z. B. Kernaufgaben) | #C2410C | — | weiß |
| Ebene 2 | #FFD6C9 | #E3571F | schwarz |
| Ebene 3 | #FFE6DE | #FF9C7D | schwarz |
| Dokumentationsflächen | #FFB59D | — | schwarz |
| Hellste Flächen (Hintergründe) | #FFE6DE, #FFF1EB | — | schwarz |
| Summenzeilen | #FFF7F4 | — | schwarz |
| Gitter, Linien, Tabellenränder | — | #000000 | — |

## Qvest-CD (Varianten 3 und 4)
- Umfasst die Qvest-Varianten 3 und 4 dieses Skills. Querverweise anderer Skills auf „Varianten 3/4“ (z. B. qvest-tone, qvest-docs) bleiben gültig.

## Variante 3 — Qvest CD 2025 (Vollpalette; belegt aus den CD-Uploads 2025)
### Primärfarben
| Farbe | HEX | RGB | CMYK | PMS | RAL | Einsatz |
| --- | --- | --- | --- | --- | --- | --- |
| Qvest-Orange | #F05012 | 240|80|18 | 0|80|100|0 | 021 C / 021 U | Leuchtorange 2005 | Leitfarbe: Kopf-, Überschriften- und Akzentflächen, aktive Elemente; weiße Schrift darauf |
| Lime | #C7F169 | 199|241|105 | 30|0|80|0 | 2298 C / 2297 U | Cocktailgrün | Akzent: Hervorhebungen, Positiv-Markierungen, Sekundärelemente; dunkle Schrift darauf |
| Teal | #004643 | 0|70|67 | 100|5|45|60 | 7722 C / 7715 U | Zollgrün | Struktur: Kapitel-, Kopf- und Navigationsflächen; weiße oder Lime-Schrift darauf |

### Sekundärfarben
| Farbe | HEX | RGB | CMYK | PMS | RAL | Einsatz |
| --- | --- | --- | --- | --- | --- | --- |
| Weiß | #FFFFFF | 255|255|255 | 0|0|0|0 | — | Signalweiß 9003 | Standardfläche, Schrift auf Volltonfarben |
| Graugrün | #E2E8E5 | 226|232|229 | 3|0|3|5 | 649 C / 649 U | Winterweiß 000 90 00 | Karten, Tabellen- und Detailflächen, Hintergründe komplexer Touchpoints |
| Off-Black | #121111 | 18|17|17 | 0|0|0|100 | — | Schiefer schwarz 000 20 00 | Fließtext und dunkle Strukturflächen |

### Regeln für Variante 3
- Orange bleibt Leitfarbe. Lime und Teal nur strukturierend und akzentuierend einsetzen; die Palettenfarben nicht untereinander überblenden.
- Fließtext und dunkle Schrift: Off-Black #121111 (ersetzt innerhalb dieser Variante die globalen Grautöne #1F2937/#334155).
- Gitter und Linien: Graugrün #E2E8E5.
- Auf Orange und Teal weiße Schrift, auf Lime und Graugrün Off-Black-Schrift.
- Keine anderen Farbtöne; hellere/dunklere Werte aus der CD-Palette ableiten, nicht aus fremden Tönen mischen.

## Variante 4 — Qvest CD 2025 dunkel (Präsentationen und Folien)
- Hintergrundflächen Off-Black #121111 oder Teal #004643; Titel weiß; Akzente Orange #F05012; Markierungen und Zahlenakzente Lime #C7F169; untergeordnete Karten und Kacheln Graugrün #E2E8E5 mit Off-Black-Schrift.
- Foliengrundstruktur (belegt aus PowerPoint-Template 06-2026): Titel-, Agenda-, Kapitel-, Inhalts-, Use-Case-, Team-, Kontakt- und Impressumfolien. Pro Präsentation nur ein Kapitelfolien-Design; Qvest-Logo und Seitenzahl im Fuß; Klassifizierung (Public, Internal, Confidential, Secret) im Titel-/Fußbereich angeben; Claim „Experience the Next.“ mit URL qvest.com auf Abschluss- und Kontaktfolien. Logo-Quellen: die sechs Original-SVGs im Wissensthema Corporate Design (Qvest_Logo/Qvest_Q in positive/negative/black); Füllfarben nicht ändern.
- Helle Dokumentvarianten auf Weiß-Basis mit Orange-Kopf und Graugrün-Flächen sind zulässig, solange Textfarbe Off-Black bleibt.

## Typografie (gilt für Variante 3 und 4)
- Schriftwahl bei Qrange 1 und Qrange 2 wird je Einsatz abgefragt (siehe Variantenabfrage): Qrange 1 mit „Crestron Sans Pro“ oder „Sonstige nennen“; Qrange 2 mit „Crestron Sans Pro“, „Funnel“, „Inter“ oder „Sonstige nennen“. Fällt die Wahl auf Funnel oder Inter, gelten die Gewichtszuordnungen entsprechend; Inter ist ebenfalls die Ersatzschrift, wenn Crestron Sans Pro oder Funnel Sans in der Ausgabeumgebung nicht verfügbar sind.
- Markenschrift: Funnel Sans (belegt durch die hochgeladenen Schriftschnitte, Version 1.000). Verfügbare Schnitte: Light, Regular, Medium, Semibold, Bold, Extrabold.
- Gewichtszuordnung: Titel und Hauptüberschriften Bold oder Extrabold; Untertitel und Navigationselemente Medium; Hervorhebungen Semibold; Fließtext Regular, auf großflächigen oder dunklen Hintergründen Light.
- Steht Funnel Sans in der Ausgabeumgebung nicht zur Verfügung (Web-Fonts, Canvas-Runtime), Inter als Ersatzschrift verwenden und im Ergebnis als Ersatz kennzeichnen.
- Größenhierarchie (Empfehlung, orientiert am PowerPoint-Template 06-2026; keine belegten Punktwerte): Folien: Titel ca. 28–36 pt fett, Untertitel ca. 18–24 pt, Fließtext ca. 14–18 pt, Fußzeile ca. 10–12 pt. Dokumente: H1 ca. 18–20 pt, H2 ca. 14–16 pt, H3 ca. 12–13 pt, Fließtext 11–12 pt.
- Belegte Textregeln (Brand-Language-Guideline, Stand 10/2025): Englische Überschriften in Sentence case; kein Satzschlusszeichen in Überschriften; Halbgeviertstrich (–) mit Leerzeichen, sparsam; Oxford-Komma immer. Deutsch: extern „Sie“, im Employer Branding und auf Social Media „du“ (klein); inklusive Sprache aus Genderstern plus Neutralisierung; dritte Geschlechtsoption divers mit they/them.

## Grenzen
- Neutrale Grautöne (Gittergrau #D6DBE3, Blaugrau #1F2937/#334155) nur in Qrange 1; in Qrange 2 treten schwarze Werte (#000000) an ihre Stelle; in den Varianten 3 und 4 treten Off-Black und Graugrün an ihre Stelle.
- Paletten der anderen Skills (ReposR&D, DocT&S, GovM&L) nicht mit den Qvest-Varianten mischen.
- Die Regeln gelten für alle künftigen Grafiken, Diagramme, Canvases und Dokumente des Nutzers.
