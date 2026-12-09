# firmware-c5/ — Die 5-GHz-Firmware für den ESP32-C5 (Co-Prozessor)

> **Zweite, eigenständige Firmware** für einen **zweiten Chip** (ESP32-C5). Sie
> läuft **nicht** auf dem WROOM. Es ist ein **eigenes ESP-IDF-Projekt** mit
> **genau demselben Aufbau wie [`../firmware/`](../firmware/)** (Arduino-Core als
> Komponente, `idf.py`-Build), nur für einen anderen Ziel-Chip und ohne
> Display/SD/NFC/IR — getrennt vom WROOM-Build. Der WROOM spricht die C5-Firmware
> nur über UART an (Modul
> [`../firmware/src/modules/wifi5/`](../firmware/src/modules/wifi5/)).

> ⚠️ **Platzierung noch zu bestätigen (ARBEITSWEISE.md §2-Fallback).** Eine
> „zweite Firmware" ist eine **neue Kategorie**, die die Platzierungstabelle
> nicht kennt. Dieser Ort (`firmware-c5/` neben `firmware/`) ist ein
> **Vorschlag**. Wenn ihr ihn anders wollt (z. B. `firmware/c5/` oder
> `hardware/c5-firmware/`), sagt Bescheid — verschieben ist trivial.

---

## Warum überhaupt ein zweiter Chip?

Der ESP32-WROOM kann **kein 5 GHz** (Hardware-Grenze). Der **ESP32-C5** ist
Dual-Band (2,4 + 5 GHz). Er übernimmt ausschließlich die 5-GHz-Aufgaben (Scan,
Monitormode/Sniffen) und meldet die Ergebnisse per UART an den WROOM. Der WROOM
bleibt das „Gehirn" (Menü, Display, Weboberfläche, alle anderen Module).

```
   WROOM (2,4 GHz, Gehirn)                 ESP32-C5 (5 GHz)
   Modul wifi5  ── TX GPIO32 ───────────── RX  ─┐
                ── RX GPIO33 ───────────── TX  ─┤  diese Firmware
                ── GND ─────────────────── GND ─┘
```

**Wichtig:** gemeinsame **GND** zwischen beiden Boards, sonst funktioniert UART
nicht. Beide mit 3,3-V-Logik — direkt verbindbar, kein Pegelwandler nötig.

## Protokoll (verbindlich — identisch in `modules/wifi5/README.md`)

- **Leitung:** UART, **115200 8N1**, zeilenweise (`\n`-terminiert).
- **WROOM → C5** (Text-Befehle): `PING` · `SCAN` · `SNIFF <kanal>` · `STOP`
- **C5 → WROOM** (eine JSON-Zeile je Nachricht):

| JSON | Bedeutung |
|---|---|
| `{"t":"pong"}` | Antwort auf `PING` (Lebenszeichen) |
| `{"t":"net","ssid":"...","ch":36,"rssi":-60}` | ein gefundenes 5-GHz-Netz (je Netz eine Zeile) |
| `{"t":"scan_done","n":5}` | Scan fertig, `n` Netze gesamt |
| `{"t":"sniff","on":1,"ch":36}` | Sniff gestartet/gestoppt + Kanal |
| `{"t":"stat","ch":36,"pkts":1234}` | periodischer Paketzähler im Sniff |

## Aufbau

Gleiches Muster wie [`../firmware/`](../firmware/):

```
firmware-c5/
├─ CMakeLists.txt       → ESP-IDF-Projektdefinition (project(orcaone_c5))
├─ sdkconfig.defaults   → Grundeinstellungen (Arduino-Autostart, Partition …)
├─ main/
│  ├─ CMakeLists.txt    → bindet den Code aus ../src automatisch ein
│  └─ idf_component.yml → Abhängigkeiten (arduino-esp32, ArduinoJson)
└─ src/
   └─ main.cpp          → setup()/loop() + UART-Protokoll zum WROOM
```

## Bauen & Flashen

**Dieselbe Toolchain wie beim WROOM** (ESP-IDF 5.5+, `idf.py`) — nur ein anderer
Ziel-Chip. Alle Befehle im `firmware-c5/`-Ordner, in der aktivierten
ESP-IDF-Umgebung:

```
idf.py set-target esp32c5    # einmalig: Ziel-Chip = ESP32-C5 (Dual-Band)
idf.py build                 # kompilieren (lädt beim 1. Mal den Arduino-Core)
idf.py -p <PORT> flash       # auf den C5 flashen
idf.py -p <PORT> monitor     # Serial Monitor (beenden mit Strg+])
```

Kurzform: `idf.py -p <PORT> flash monitor`. Neue `.cpp` erst nach
`idf.py reconfigure` sichtbar (wie bei `firmware/`).

> **Zu verifizieren vor dem ersten Build:**
> - **ESP32-C5-Support** der gepinnten Versionen (`main/idf_component.yml`):
>   ESP-IDF 5.5+ **und** eine `arduino-esp32`-Version, die den C5 kennt (der C5
>   ist erst frisch dabei) — sonst neuere Version eintragen.
> - **Flash-Größe** in `sdkconfig.defaults` ans konkrete C5-Board anpassen.

## Bekannter Stolperstein: 5-GHz-Sniffer-Frame-Typ

Auf dem C5 wurde gemeldet (Mai 2026), dass im Promiscuous-Callback der
**gemeldete Frame-Typ auf 5-GHz-Kanälen nicht stimmt**. Workaround im Code:
mit `WIFI_PROMIS_FILTER_MASK_ALL` alles durchlassen und den Frame-Typ **selbst**
aus dem 802.11-Frame-Control-Feld parsen (nicht auf `type` aus dem Callback
verlassen). Siehe `// TODO BUG` in `src/main.cpp`.

## Recht

Nur **passiv** mithören, möglichst auf **UNII-1 (36/40/44/48, DFS-frei)**. 5 GHz
enthält Wetterradar-Kanäle (DFS) — dort nicht aktiv senden. Fremde Netze nicht
angreifen. Das ist ein Schul-/Demonstrationsprojekt.

## To-do

- [ ] arduino-esp32-C5-Support verifizieren und einmal erfolgreich flashen.
- [ ] `SCAN`: prüfen, dass `WiFi.scanNetworks()` die 5-GHz-Netze liefert.
- [ ] `SNIFF`: 5-GHz-Kanal (36) per `esp_wifi_set_channel` setzen und Frame-Typ
      selbst parsen (Bug oben).
- [ ] Paketzähler-Intervall (`stat`) sinnvoll takten (z. B. alle 500 ms).
