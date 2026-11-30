---
name: |
  project-chats
description: |
  Excerpts from past chats in the current project, available as read-only markdown files. Read these when the user's question may relate to past chats they had in this project — e.g. they reference a prior discussion ('as we discussed', 'continuing from'), expect continuity across chats, or ask about a topic likely covered before. The skill body lists the available excerpt paths.
---

# Past project chat excerpts

These read-only markdown files contain excerpts retrieved from past chats in the **same project** as the current conversation. They are recomputed every turn and are **not** the full chats — only the excerpts judged relevant to the current message.

## Available excerpts

- `/home/user/projects/av-rack-deniz-ihk-2026/chats/das-dokument-beschreibt-ein-mobiles-av-proxmox-rack-mit-sr-iov-virtualisierung-d-extract.md` — Das Dokument beschreibt ein mobiles AV-Proxmox-Rack mit SR-IOV-Virtualisierung der Intel Arc Pro B60 (24 GB VRAM), das zwei VMs gleichzeitig nutzt: VM1 (AlmaLinux) für Crestron VC-4 und KI-Inferenz (vLLM/OpenVINO), VM2 (Windows) für OBS Studio (8K-Streaming) und Crestron Tools. Die Architektur umfasst Hardware (Intel Core Ultra 7, 2x NVMe, 10 GbE), Hypervisor (Proxmox VE), Netzwerk (VLANs), Monitoring und Fallback-Strategien. Die Kosten betragen ca. 3.815 €. Das Projekt wird als IHK-Abschlussprojekt mit 33,5 Std. Bearbeitungszeit (45,5 Std. Gesamtaufwand) umgesetzt.
- `/home/user/projects/av-rack-deniz-ihk-2026/chats/das-projekt-beschreibt-die-finale-hardware-architektur-eines-av-proxmox-racks-mi-extract.md` — Das Projekt beschreibt die finale Hardware-Architektur eines AV-Proxmox-Racks mit SR-IOV-Unterstützung für eine Intel Arc Pro B60 GPU. Die Architektur trennt klar die Aufgaben: AlmaLinux 10 (VM1) übernimmt Raumsteuerung (Crestron VC-4) und KI-Inferenz (vLLM), während Windows 11 Pro (VM2) für 8K-Streaming (OBS Studio) und Crestron-Tools zuständig ist. Die GPU wird über SR-IOV aufgeteilt – VF1 (6-7 GB VRAM) für Windows OBS, PF (17-18 GB VRAM) für AlmaLinux vLLM. Die Netzwerkstruktur nutzt VLANs für AV-Streaming, Steuerung und Management. Vorteile sind klare Rollentrennung, optimale Ressourcenverteilung, native Tool-Unterstützung und hohe Stabilität. Die Implementierung umfasst Proxmox VE, Docker-Containerisierung, ZFS-Speicher und automatisierte Fallback-Strategien.

## How to use

- Use `read_file` to load any entry whose description looks relevant. Do **not** assume contents from the description alone — descriptions are short summaries.
- Read only what you need. If none of the entries look relevant to the user's current question, do not read any.
- When you use information from one of these files, refer to it as a previous chat in the same project (e.g. "in a previous chat in this project, you discussed…").
- These files are read-only and cannot be modified or persisted. They live outside the user/project/chat scopes and disappear at the end of the turn.