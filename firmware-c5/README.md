# firmware-c5/ — Die 5-GHz-Firmware für den ESP32-C5 (Co-Prozessor)

> **Zweite, eigenständige Firmware** für einen **zweiten Chip** (ESP32-C5). Sie
> läuft **nicht** auf dem WROOM und ist nicht Teil des `idf.py`-Builds unter
> `firmware/`. Der WROOM spricht sie nur über UART an (Modul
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

## Bauen & Flashen

Die C5-Firmware ist bewusst klein und als **Arduino-Sketch** gehalten — am
einfachsten über die **Arduino IDE** oder `arduino-cli` auf den C5 flashen
(getrennt vom WROOM-Build):

```
arduino-cli compile --fqbn esp32:esp32:esp32c5 orca_c5_sniffer
arduino-cli upload  --fqbn esp32:esp32:esp32c5 -p <PORT> orca_c5_sniffer
```

> **Zu verifizieren vor dem ersten Build:**
> - **arduino-esp32-Version mit ESP32-C5-Support** (C5 ist erst frisch dabei);
>   ggf. die Boards-URL/Version in der Arduino IDE aktualisieren.
> - Alternativ ESP-IDF 5.5+ mit `idf.py set-target esp32c5` — dann müsste der
>   Sketch in ein IDF-Projekt gewrappt werden (wie unter `firmware/`).

## Bekannter Stolperstein: 5-GHz-Sniffer-Frame-Typ

Auf dem C5 wurde gemeldet (Mai 2026), dass im Promiscuous-Callback der
**gemeldete Frame-Typ auf 5-GHz-Kanälen nicht stimmt**. Workaround im Code:
mit `WIFI_PROMIS_FILTER_MASK_ALL` alles durchlassen und den Frame-Typ **selbst**
aus dem 802.11-Frame-Control-Feld parsen (nicht auf `type` aus dem Callback
verlassen). Siehe `// TODO BUG` im Sketch.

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
