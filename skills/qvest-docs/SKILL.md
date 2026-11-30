---
name: |
  qvest-docs
description: |
  Lade diesen Skill, wann immer der Nutzer Qvest-Geschäftsdokumente, Angebote, Ausschreibungen (Tender), Briefe, Briefbögen, Stempel, Visitenkarten oder Präsentations-Stammdaten braucht oder Qvest-Vorlagenstruktur, Dokumentklassifizierung oder Qvest-Geschäftsdaten (Adressen, Telefon, URLs, Claim) fordert. Struktur- und Stammdatenskill; Farben und Typografie kommen aus dem Qrange-Skill (Varianten 3/4, Qvest CD 2025 und dunkel), Textsprache aus dem Qvest-Tone-Skill.
---

# Qvest-Docs — Vorlagen und Geschäftsdaten

## Grundsatz
- Farb- und Typografie-Vorgaben aus dem Qrange-Skill (Varianten 3/4, Qvest CD 2025 und dunkel), Sprachregeln aus dem Qvest-Tone-Skill; beide bei Bedarf mitnutzen.
- Vollständige Footer-, Bank- und Registerangaben immer aus den Original-PDF-Vorlagen des Nutzers entnehmen; nie aus dem Gedächtnis rekonstruieren. Bank- und Registerdaten sind hier bewusst nicht hinterlegt.

## Papier-Abfrage (Pflicht bei jedem Skill-Einsatz)
- Wurde die Gesellschaft bzw. das Geschäftspapier nicht ausdrücklich vom Nutzer genannt, per ask_user_question abfragen, welches Papier gilt: 1. Qvest Group GmbH, 2. Qvest GmbH, 3. Qvest Digital AG, 4. Qspaces GmbH. Keine Abfrage, wenn der Nutzer das Papier oder die Gesellschaft selbst nennt oder aus dem Kontext eindeutig hervorgeht (z. B. Qspaces-Stempel im Auftrag).
- Die Auswahl bestimmt Briefbogen-Stammdaten, Stempel, Copyright-Zeile und Footer; Layout folgt weiterhin Qrange (Farbvariante separat abfragen).

## Klassifizierung
- Jedes Dokument und jeder Foliensatz trägt genau ein Label: Public, Internal, Confidential oder Secret (belegt aus PowerPoint-Template 06-2026).

## Ausschreibung/Tender (Vorlage 2026, Word „QV-TPL-Tender-2026-DE“)
- Aufbau: Titelseite (Titel, Untertitel, Auftraggeber); Dokumenteigenschaften-Tabelle (Status, Version, Datum, Autor, Kunde, Projekt, Typ, Titel, Datei, Project-Nr., Copyright © Qvest GmbH); Änderungstabelle (Version, Datum, Änderung, Autor); Offene-Themen-Tabelle (Thema, Referenz); Kapitelhierarchie QV-Kapitel-1 bis Ebene 6; Tabellen- und Abbildungsverzeichnisse mit Präfixen Tab. und Abb.
- Original nutzt Formatvorlagen QM-…/QV-…; in generierten Dokumenten die Struktur und Benennung nachbilden, Inhalte unformatiert übernehmen.
- Standardtexte „Über Qvest“ (weltweit führender Systemintegrator für Broadcast, Streaming, Medien und AV; Standorte Köln und Dubai sowie Europa, USA, Naher Osten, Südostasien, Australien) und „Qvest Practices & Services“ mit 15 Practices aus der Vorlage übernehmen: Foresight & Innovation, Change Management, Cloud (Qspaces), Data & Analytics, Applied AI, Digital Media Supply Chain, IP & Rights Management, OTT, Broadcast Transformation, Systemintegration, Leitstellen und Kommunikation, Custom Software Solutions, Customer Experience, Salesforce, Projektmanagement & PMO. Texte nicht frei erfinden; bei Kürzung Kernaussagen bewahren.

## Briefbögen und Stammdaten (belegt aus Letterhead-Uploads)
- Qvest Group GmbH: Mathias-Brüggen-Str. 65a, 50829 Köln; T +49 221 9156-0, F +49 221 9156-200; info@qvest.com, www.qvest.com.
- Qvest Digital AG: Am Dickobskreuz 10, 53121 Bonn; T +49 228 54881-0, F +49 228 54881-235; info@qvest-digital.com; Zweigniederlassung Berlin (Coworking Mindspace Münzstraße, Münzstraße 12, D-10178 Berlin).
- Qspaces GmbH: eigener Briefbogen und Stempel vorhanden (Uploads).
- Stempel-Vorlagen vorhanden: Qvest Group GmbH, Qvest GmbH Köln (Stempel-Uploads 2025, Qspaces-Stempel 09/2026).
- Visitenkarten: 85 x 55 mm, CMYK-Vorlage „QV-Visitenkarten-CMYK-85x55mm-260311-QvestGmbH-RZ“.
- Logo-Varianten: Briefbogen mit Logo only, mit Qspaces-Darstellung. Verbindliche Logo-Quellen sind die sechs Original-SVGs im Wissensthema Corporate Design (Qvest_Logo und Qvest_Q, je positive #F05012 / negative #FFFFFF / black #121111); die frühere qvest-logo.svg ist abgelöst. Weltkarte aus der Tender-Vorlage: Weltkarte_Tender_2026_03.svg, gleiche Quelle.

## Weitere Standorte (belegt: qvest.com, Seite „Standorte weltweit“, Stand 15.11.2026)
- Qvest GmbH Mainz: Isaac-Fulda-Allee 5, 55124 Mainz; T +49 221 9156 562.
- Qvest GmbH München: Schellingstraße 45, 80799 München; T +49 89 200 94 996-0, F +49 89 200 94 996-99.
- HYVE Innovate GmbH (a Qvest Company): Schellingstraße 45, 80799 München.
- Weitere weltweite Standorte lt. Tender 2026: Hauptsitz Köln, Dubai sowie Europa, USA, Naher Osten, Südostasien, Australien.
- Für Brief- und Footer-Angaben an diesen Standorten gelten dieselben Regeln wie bei den Briefbögen: vollständige Angaben aus Original-Vorlagen bzw. qvest.com entnehmen, nichts rekonstruieren.

## Präsentationen
- Foliengrundstruktur und dunkle Variante siehe Qrange-Skill Variante 4 (Qvest CD 2025 dunkel). Claim „Experience the Next.“ mit URL qvest.com nur auf Abschluss- und Kontaktfolien.
- Bildbibliothek: SharePoint (Zugang Qvest intern); Icons und Infografik-Bausteine im Template-Anhang.

## Verwandte Dokumente (Kontext, keine Vorlagen)
- Dry-Hire-Katalog 2025: Rental Equipment für Produktionsserver, Media-Storage, Display-, AV-Technik und Studioproduktion (Länder u. a. DE, AT, CH, BE, DK, FR, UK, US, AE, SG, AU).
- Spreadly-How-To 2026: Recruiting-Tool-Anleitung, keine CD-Relevanz.
