---
name: |
  it-av-vergleich
description: |
  Lade diesen Skill, wann immer ein Vergleich, eine Auswahlmatrix oder eine System-/Komponenten-Gegenüberstellung im IT- oder AV-Sektor als Tabelle erstellt, erweitert oder umgebaut werden soll. Enthält den Bezugsabfrage-, Basisspalten- und Spalten-Nachfrage-Workflow mit vier Optionen.
---

# IT/AV-Vergleich

Vorlage für wiederkehrende Vergleiche im IT- und AV-Sektor, abgeleitet aus dem
Distributionsvergleich (20 Systeme, 13 Spalten, Stand November 2026).

## Ablauf

### Schritt 1: Bezug abfragen

Vor dem Spaltenbau klären, welcher Bezug verglichen wird. Mindestens:
- Welche Vergleichsobjekte (Systeme, Komponenten, Dienstleister, Räume)?
- Welcher Sektorbezug (IT, AV-Medientechnik, E-Technik, Kanten-/KI-Infrastruktur)?
- Welcher Einsatzzweck der Entscheidung (Beschaffung, Standardisierung, Ausschreibung)?

Bei Unklarheit genau eine Frage über ask_user_question stellen.

### Schritt 2: Basisspalten erstellen

Aus dem Bezug die ersten Basisspalten bauen. Fester Kern aus sechs Spalten:

1. System
2. Typ/Basis (bei Desktop-Vergleichen stattdessen Desktop und Basis getrennt)
3. Profil
4. Zielgruppe
5. Support
6. Besonderheiten

Je Bezug austauschen oder erweitern: bei AV-Matrixen zum Beispiel System,
Kategorie, Signalweg beziehungsweise Protokoll, Bandbreite, Steuerintegration,
Zielgruppe; bei IT-Infrastruktur zum Beispiel Hierarchie, Protokoll, Lizenzmodell.
Nach dem Bau auffzählen: wie viele Basisspalten erstellt wurden und mit
welchen Titeln.

### Schritt 3: Spalten-Nachfrage

Direkt nach dem Aufführen der Basisspalten genau eine ask_user_question
mit diesen vier Optionen:

1. weiter automatisch
2. fehlende Spalten selbst benennen
3. Anzahl automatisch plus Anzahl manuell
4. Spalten vollständig selbst definieren

Je Antwort ausbauen. Bei Option 3 zuerst die Anzahl abfragen, dann bei den
manuellen Spalten die Titel.

### Schritt 4: Tabelle bauen und absichern

- Canvas vom Typ table verwenden, maximal 50 Datenzeilen, jede Zeile rechteckig.
- Eine Zeile pro Vergleichsobjekt; Reihenfolge nach zusätzlich gegebener Priorität.
- Kurznotation "wie X" nur, wenn die Basis des Systems mit der genannten Zeile
  technisch identisch ist.
- Jede tragende Zelle im Chat mit Quellenstatus begleiten: belegt (Quelle),
  Annahme (gekennzeichnet) oder unbelegt (gekennzeichnet). Ohne Grundlage kein Fakt.
- Grafische Auswertungen in der DocT&S-Palette (Blau #0000FF für IT-/Steuerpfade,
  Orange #FF9D0B für AV-Signalflüsse, Gelb #FFD21E für Warnungen/Hinweise,
  Rot #FF323D für Fehler, Dunkelgrau #3A3B45 für Umrandungen).

Die Spaltenreferenz des Ursprungsvergleichs steht in vorlage.md.
