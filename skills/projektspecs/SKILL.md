---
name: |
  projektspecs
description: |
  Stickpunkte über Hardware und Config
---

#nutze dies Infos, als eckpfeiler für das AVrackprojekt  
  
**Intel Core Ultra 7 265K @ PL1/2 max.125W**  
**Intel Arc Pro B60 24GB-Vram (SR-IOV – PF, VF1, VF2)**  
**ASUS PRIME B860M-A-CSM**  
**2×32GB DDR5-6400**  
**2x 2TB NVMe PCIe 4.0**

**** 

**Host:**  
**ProxmoxVE 9.2**  
**VM1**  
**Windows 11 Pro, VF1 4GB, Workstation mit OBS-Studio – Qsys Designer – Audinate Dante Apps – Crestron Apps etc.**  
**VM2**  
**Alma 10.2 + KDE + Kernel 7.x [++https://elrepo.org/linux/kernel/el10/x86\_64/++](https://elrepo.org/linux/kernel/el10/x86_64/) , Crestron VC-4 Host, **  
**VF2 19GB für OVMS+WebUI (beides Quadlet),**  
**OVMS mit CelesteImperia/Mistral-Nemo-12B-Instruct-OpenVINO-INT4**  
**[++https://huggingface.co/CelesteImperia/Mistral-Nemo-12B-Instruct-OpenVINO-INT4++](https://huggingface.co/CelesteImperia/Mistral-Nemo-12B-Instruct-OpenVINO-INT4)**  
  
**Vlan nur Proxmox intern:**


|        |                                                                |                                                                                     |                                                                        |                                                                                         |
| ------ | -------------------------------------------------------------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| **10** | **AV-Streaming**                                               | **Kameras → OBS; OBS → Streaming-Server**                                           |                                                                        |                                                                                         |
| **20** | **Steuerung**                                                  | **VC-4 → Touchpanels; VC-4 → OBS-WebSocket (Port 4455, Szenenwechsel &lt; 500 ms)** |                                                                        |                                                                                         |
| **30** | **Management**                                                 | **Proxmox-GUI, SSH**                                                                |                                                                        |                                                                                         |
| **Nr** | **Quelle**                                                     | **Ziel**                                                                            | **Ports / Protokolle**                                                 | **Aktion**                                                                              |
| **1**  | **Kameras (10.10.10.50–99)**                                   | **OBS-VM (10.10.10.10)**                                                            | **Streaming-Ingest, Protokoll je Setup (RTMP 1935/tcp, SRT/UDP, NDI)** | **Erlauben (gleiches VLAN, kein Routing)**                                              |
| **2**  | **VC-4-VM (10.10.20.10)**                                      | **OBS-VM (10.10.10.10)**                                                            | **OBS-WebSocket 4455/tcp**                                             | **Erlauben (Integration VC-4/OBS)**                                                     |
| **3**  | **VC-4-VM (10.10.20.10)**                                      | **Crestron-Geräte (192.168.60.47/.50/.53/.65/.77)**                                 | **41794/tcp, 41796/tcp u. a. CTP/CIP**                                 | **Erlauben (outbound via NAT; Touchpanel-Anbindung)**                                   |
| **4**  | **Rack-VMs (10.10.10.10, 10.10.20.10, 10.10.30.10)**           | **Internet**                                                                        | **80/tcp, 443/tcp, 53/udp+tcp (Updates, Modell-Downloads)**            | **Erlauben (masquerade am PVE-Uplink)**                                                 |
| **5**  | **Firmennetz (192.168.60.0/24)**                               | **VC-4-VM via DNAT auf 192.168.60.10**                                              | **80, 443, 843, 41794, 41796, 49200/tcp; 161, 163/udp**                | **Erlauben**                                                                            |
| **6**  | **Firmennetz (192.168.60.0/24)**                               | **KI-VM via DNAT auf 192.168.60.10**                                                | **3000/tcp (Open WebUI), 8000/tcp (OVMS-API)**                         | **Erlauben**                                                                            |
| **7**  | **Firmennetz (192.168.60.0/24)**                               | **PVE-Host (192.168.60.10)**                                                        | **8006/tcp (Web-GUI), 22/tcp (SSH)**                                   | **Erlauben**                                                                            |
| **8**  | **Firmennetz (192.168.60.0/24)**                               | **OBS-VM via DNAT auf 192.168.60.10**                                               | **22/tcp, 9090/tcp (Cockpit, Administration)**                         | **Erlauben (optional, nur bei Bedarf öffnen)**                                          |
| **9**  | **KI-VM (10.10.30.10)**                                        | **OBS-VM / VC-4-VM (VLAN 10/20)**                                                   | **alle**                                                               | **Blockieren (KI-Netz von Streaming/Steuerung isoliert)**                               |
| **10** | **OBS-VM (VLAN 10)**                                           | **VC-4-VM / KI-VM (VLAN 20/30)**                                                    | **alle**                                                               | **Blockieren (nur Zeile 2 ausgenommen)**                                                |
| **11** | **Quelle außerhalb 192.168.60.0/24 und Rack-VLANs (Internet)** | **Rack (alle VLANs, PVE-Host)**                                                     | **alle**                                                               | **Blockieren (Default-Drop inbound; kein DNAT ins Rack)**                               |
| **12** | **Rack-VMs**                                                   | **Firmennetz (außer Zeile 3)**                                                      | **alle**                                                               | **Blockieren (Default-Drop; Rack ruft nur Internet und definierte Crestron-Ziele auf)** |


**** 