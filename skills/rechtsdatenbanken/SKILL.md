---
name: |
  rechtsdatenbanken
description: |
  Lade diesen Skill, wann immer Rechtsquellen geprüft oder abgefragt werden sollen: deutsche Gesetzestexte, Urteile und Rechtsprechung, Verwaltungsvorschriften, Landesrecht, EU-Recht oder Gesetzgebungsmaterialien. Definiert die Recherche-Routen über amtliche Portale und verbundene Connectors, Suchstrategien, Zitier- und Verifikationsregeln, damit keine Paragrafen, Aktenzeichen oder Urteile erfunden oder veraltet wiedergegeben werden.
---

# Rechtsdatenbanken

Verbindliche Regeln für die Recherche und Wiedergabe deutscher und europäischer Rechtsquellen.

## Grundsatz

Normtexte und Urteile werden niemals aus dem Modellwissen zitiert, sondern immer aus einer Quelle der aktuellen Sitzung verifiziert. Paragrafen, Aktenzeichen, Daten und Tenore ohne Fundstelle sind erfunden, bis belegt.

## Quellen-Rangfolge

In dieser Reihenfolge abfragen; erst wenn eine Stufe nichts Belastbares liefert, die nächste:

1. Verbundener Rechtsdatenbank-Connector: Vor der Recherche mit `search_tool_functions` (best_match, z. B. "Gesetze Urteile Rechtsprechung suchen") prüfen, ob ein Rechts-MCP-Connector (z. B. PRIMAMCP/Lawbster) oder ein lizenzierter Datenbank-Connector (Beck-Online, juris) verfügbar und authentifiziert ist. Falls ja, dessen Tools zuerst nutzen.
2. Amtliche Portale des Bundes (via `tools.web_search.web_search` mit `site:`-Filter und `tools.web_search.open_url` für den Volltext):
   - `gesetze-im-internet.de` — Bundesgesetze, konsolidierter Normtext mit Änderungsstand.
   - `rechtsinformationen.bund.de` — amtliche Metasuche des Bundesjustizamts (NeuRIS) über Gesetze und Rechtsprechung.
   - `rechtsprechung-im-internet.de` — Entscheidungen von BVerfG, BGH, BVerwG, BAG, BFH, BSG und BPatG (ab 2010 vollständig).
   - `verwaltungsvorschriften-im-internet.de` — bundesweite Verwaltungsvorschriften.
   - `dip.bundestag.de` — Drucksachen, Plenarprotokolle, Gesetzentwürfe (Gesetzgebungsmaterialien).
3. Landesrecht: Landesportale bzw. `rechtsinformationen.bund.de`; bei unterinstanzlicher Rechtsprechung die Justizportale der Länder. Portale wie `openjur.de` nur als Hinweis, nie als alleinige Quelle für Tenor-Zitate.
4. EU-Recht: `eur-lex.europa.eu` für Verträge, Richtlinien, Verordnungen und EuGH-Urteile.

## Suchworkflow

1. Klären, welche Quellart gefragt ist: Normtext, Urteil, Verwaltungsvorschrift, Gesetzgebungsmaterial oder Kombination.
2. Suchquery gezielt bauen: Normkürzel plus Paragraf plus Stichwort, z. B. `§ 823 BGB site:gesetze-im-internet.de`. Bei Urteilen: Gericht plus Aktenzeichen in Anführungszeichen, z. B. `"VI ZR 175/22" BGH site:rechtsprechung-im-internet.de`.
3. Treffer mit `open_url` öffnen und den Volltext lesen; Snippets aus Suchergebnissen sind keine Fundstelle.
4. Bei Normen den Änderungsstand prüfen (Stand-Angabe bzw. verweisendes Änderungsgesetz auf der amtlichen Seite); bei Urteilen per Zweitabfrage prüfen, ob neuere Entscheidungen oder Revisionsverfahren existieren.
5. Wörtliche Zitate nur aus dem geöffneten Volltext, nie aus dem Gedächtnis.

## Ausgabeformat

- Fundstelle vollständig angeben: Norm (§, Abs., Satz, Normkürzel, Stand) bzw. Urteil (Gericht, Aktenzeichen, Datum, Entscheidungssatz). Beides mit Direktlink zur amtlichen Quelle.
- Normtext wörtlich zitieren oder eindeutig paraphrasieren und als Paraphrase kennzeichnen; Auslegung und Normtext strikt trennen.
- Recherchestand mit heutigem Datum nennen, wenn Aktualität relevant ist (z. B. kürzliche Gesetzesänderungen).
- Nicht gefundene Quellen offen benennen ("im amtlichen Portal nicht auffindbar") statt zu raten.

## Grenzen

- Keine Rechtsberatung im Einzelfall formulieren; Ergebnisse sind Fundstellen-Recherche.
- Kommerzielle Datenbanken (Beck-Online, juris) nur mit vorhandenem, authentifiziertem Connector nutzen; keine Zugangsdaten erfragen oder umgehen.
- Zu Datensatzlücken: `rechtsinformationen.bund.de` ist laut Betreiber nicht vollständig gegenüber `gesetze-im-internet.de`; bei Fehltreffern dort weitersuchen.
