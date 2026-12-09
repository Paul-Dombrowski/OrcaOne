# Modul: wifi5 — 5-GHz-WLAN über ESP32-C5-Co-Prozessor

## Vor dem Start lesen
docs/ARBEITSWEISE.md · diese README · core/Module.h · firmware-c5/README.md (C5-Firmware)

## Was ändere ich wo / Was speichere ich wie
- Eigene Dateien:   firmware/src/modules/wifi5/   (nur hier Code dieses Moduls)
- Einstellungen:    firmware/src/config.h          (UART-Pins + Timings, Block „WiFi5")
- Speicher-Namensraum: — (speichert nichts)

---

**Hardware:** ESP32-C5 (Dual-Band, macht das eigentliche 5 GHz) am WROOM per
**UART** (RX = GPIO33, TX = GPIO32, 115200 8N1). **Bibliothek:** keine extra —
nur `HardwareSerial` (Core) + `ArduinoJson` (schon Abhängigkeit).
**Rolle:** Sensor. `name()` = `"wifi5"`.

> **Warum ein zweiter Chip?** Der ESP32-WROOM kann physikalisch **kein 5 GHz**.
> Deshalb sitzt das 5-GHz-Funkteil auf einem ESP32-C5, der als Co-Prozessor am
> WROOM hängt. Dieses Modul ist nur der **UART-Treiber** dorthin; die Funk-Logik
> liegt in [`../../../../firmware-c5/`](../../../../firmware-c5/).

## Was es können soll

- **Scan:** einmalig 5-GHz-Netze in der Umgebung auflisten (SSID, Kanal, RSSI).
- **Sniff (Monitormode):** auf einem 5-GHz-Kanal passiv mitzählen/mithören.
- Ergebnisse/Status an Handy, Display und Serial-Konsole melden.

## Befehle (`handleCommand`)

| Befehl (Konsole / Handy) | Wirkung |
|---|---|
| `wifi5 scan` | 5-GHz-Scan anstoßen (C5 bekommt `SCAN`) |
| `wifi5 sniff ch=36` | Monitormode auf Kanal 36 starten (`ch` optional, Default aus `config.h`) |
| `wifi5 stop` | Sniff beenden (C5 bekommt `STOP`) |

## Status (`statusJson`, immer mit `ok`)

```json
{ "ok": true, "sniffing": false, "channel": 36, "nets": 5, "pkts": 0, "mode": "idle" }
```

- `ok`: **false**, solange der C5 noch nie geantwortet hat (Handy graut das
  Modul dann aus — genau wie bei einem fehlenden Bauteil).

## Protokoll WROOM ↔ C5 (verbindlich, auch in `firmware-c5/README.md`)

- **Leitung:** UART, 115200 8N1, zeilenweise (`\n`-terminiert).
- **WROOM → C5** (Text): `PING` · `SCAN` · `SNIFF <kanal>` · `STOP`
- **C5 → WROOM** (JSON je Zeile):
  - `{"t":"pong"}` — Lebenszeichen
  - `{"t":"net","ssid":"...","ch":36,"rssi":-60}` — ein gefundenes Netz
  - `{"t":"scan_done","n":5}` — Scan fertig, `n` Netze
  - `{"t":"sniff","on":1,"ch":36}` — Sniff an/aus + Kanal
  - `{"t":"stat","ch":36,"pkts":1234}` — periodischer Paketzähler

## Ohne Hardware (ARBEITSWEISE.md §6 Regel 5)

- **C5 fehlt / nicht verdrahtet:** Der UART lässt sich trotzdem öffnen (on-chip),
  aber es kommt nie eine Antwort. Nach `WIFI5_HELLO_TIMEOUT_MS` meldet das Modul
  **einmal** `[wifi5] C5 antwortet nicht - Modul inaktiv`, `ok` bleibt `false`,
  `handleCommand()` gibt `false` zurück. **Kein `while(1)`, kein Warten ohne Limit.**
- `update()` liest nur bereits vorhandene UART-Bytes (nicht blockierend).
- **Testen ohne Display/Handy:** im Serial Monitor `wifi5 scan`, `status`,
  `wifi5 sniff ch=36`, `wifi5 stop`.

## Rechtlicher Hinweis (wichtig für die Präsentation)

- Passives **Mithören im eigenen Netz** ist unkritisch; fremde Netze oder
  aktives Stören auf 5 GHz sind es **nicht**.
- 5 GHz enthält **DFS-/Wetterradar-Kanäle**. Zum reinen Mithören auf **UNII-1
  (Kanäle 36/40/44/48)** beschränken — darum ist der Default-Kanal 36.

## Umsetzungshinweise

- Pins/Timings ausschließlich aus `config.h` (Block „WiFi5"), nichts fest eintippen.
- UART ist `Serial2`, in `begin()` per GPIO-Matrix auf 33/32 umgeroutet (die
  Standard-Pins 16/17 sind durch SD-CS/NRF24-CE belegt). `Serial0` (Konsole)
  bleibt frei.
- Nach dem Anlegen neuer `.cpp` **einmal `idf.py reconfigure`**, dann `idf.py build`.

## To-do

- [ ] C5-Firmware in `firmware-c5/` fertig umsetzen (Scan + Promiscuous-Sniff).
- [ ] 5-GHz-Sniffer-Bug des C5 prüfen: Frame-Typ im Promiscuous-Callback kann auf
      5-GHz-Kanälen falsch gemeldet werden → `WIFI_PROMIS_FILTER_MASK_ALL` + Frame
      selbst parsen (siehe `firmware-c5/README.md`).
- [ ] Reichweite/Stabilität der UART-Leitung zum C5 testen (ggf. Baudrate senken).
- [ ] Menüpunkt im Display-Modul für `wifi5` ergänzen (optional).
