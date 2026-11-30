# Spaltenreferenz: Distributionsvergleich (Ursprungsvorlage)

Vollständige Spaltenstruktur des Ursprungsvergleichs vom November 2026
(20 Systeme). Dient als Muster, welche Spaltentiefe ein IT/AV-Vergleich
haben kann, und welche Zellen als Annahme zu kennzeichnen sind.

## Basiskern (Schritt 2, immer vorhanden)

| Spalte | Zweck |
| --- | --- |
| System | Name des Vergleichsobjekts |
| Typ/Basis (Desktop-Vergleiche: Desktop und Basis getrennt) | Technische Herkunft beziehungsweise Oberfläche |
| Profil | Charakter und Selbstverständnis in einem Satz |
| Zielgruppe | Für wen das Objekt gebaut ist |
| Support | Update- und Wartungssituation mit Zeitspannen |
| Besonderheiten | Alleinstellungsmerkmale ohne Bewertung |

## Fachspalten (Schritt 2 und 3, je Bezug)

Spalten des Ursprungsvergleichs:

- GPU-Treibersupport
- Gaming-Eignung
- LM Studio
- OpenVINO
- ROCm
- CUDA

Ersatzbeispiele für andere Bezüge:

- AV-Matrix: Signaltyp, Bandbreite, Kontrastleistung, Steuerprotokoll
  (Kategorien wie Crestron, Dante, NDI), Signalweg, Zielgruppe
- IT-Infrastruktur: Hierarchieebene, Protokoll, Lizenzmodell,
  Virtualisierungsunterstützung, Monitoring-Integration
- Beschaffung: Preisrahmen, Lieferzeit, Gewährleistung, Ersatzteil-Verfügbarkeit

## Regeln für Zellinhalte

- Support-Zeiträume stammen aus EOL-Quellen; Herleitungen (zum Beispiel
  RHEL-Lifecycle für Rebuilds) im Chat als Annahme kennzeichnen.
- "wie X" verwenden, wenn die Basis identisch ist; beim Sortieren und
  Exportieren verlieren diese Zellen Kontext; Verweise vor der Übergabe auflösen.
- Vermischte Produktlinien (openSUSE Leap/Tumbleweed) in Zeilen trennen, sobald
  das Ergebnis danach verlangt.
- KI-Suiten-Zellen nach offiziellen Support-Matrizen der Hersteller
  (NVIDIA CUDA-Guide, AMD ROCm-Matrix, Intel/OpenVINO-Repo-Unterstützung)
  und eigener Projekterfahrung bewerten; abgeleitete Bewertungen als Annahme
  kennzeichnen, nicht als Messergebnis ausgeben.
