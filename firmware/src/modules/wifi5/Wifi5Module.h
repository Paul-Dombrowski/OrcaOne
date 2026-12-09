#pragma once

#include "../../core/Module.h"

// ============================================================================
//  Modul: wifi5 - 5-GHz-WLAN ueber ESP32-C5-Co-Prozessor (UART)
// ----------------------------------------------------------------------------
//  Der klassische ESP32-WROOM kann KEIN 5 GHz. Das 5-GHz-Funkteil sitzt daher
//  auf einem zweiten Chip (ESP32-C5), der per UART am WROOM haengt. Dieses
//  Modul ist aus Sicht des Geraets ein ganz normales Modul (core/Module.h),
//  intern aber ein UART-TREIBER: es schickt Text-Befehle an den C5 und liest
//  dessen JSON-Antwortzeilen ein. Die eigentliche 5-GHz-Logik (Scan, Sniffen)
//  laeuft auf dem C5 - siehe firmware-c5/.
//
//  Rolle: Sensor (liest/scant). name() = "wifi5".
//
//  "Fehlende Hardware" (ARBEITSWEISE.md §6 Regel 5) = der C5 antwortet nicht:
//  Der UART laesst sich immer oeffnen (on-chip), aber wenn der C5 fehlt, kommt
//  nie eine Antwort. Dann bleibt _ok=false (Handy graut das Modul aus),
//  handleCommand() gibt false zurueck - KEIN while(1), kein Warten ohne Limit.
//
//  Protokoll (identisch in firmware-c5/README.md dokumentiert):
//    WROOM -> C5 (Text-Zeilen):  "PING" | "SCAN" | "SNIFF <kanal>" | "STOP"
//    C5 -> WROOM (JSON-Zeilen):  {"t":"pong"}
//                                {"t":"net","ssid":"...","ch":36,"rssi":-60}
//                                {"t":"scan_done","n":5}
//                                {"t":"sniff","on":1,"ch":36}
//                                {"t":"stat","ch":36,"pkts":1234}
// ============================================================================
class Wifi5Module : public Module {
public:
  const char* name() const override { return "wifi5"; }
  void begin() override;
  void update() override;
  void statusJson(JsonObject obj) override;
  bool handleCommand(const String& action, JsonObjectConst params) override;

private:
  // Eine komplette JSON-Zeile vom C5 verarbeiten (setzt _ok, _sniffing, ...).
  void handleLineFromC5(const String& line);

  bool _ok = false;        // true, sobald der C5 je geantwortet hat (= "da")
  bool _warned = false;    // "C5 antwortet nicht" nur EINMAL ausgeben
  uint32_t _bootMs = 0;    // Zeitpunkt von begin() (fuer Hello-Timeout)

  bool _sniffing = false;  // laeuft gerade ein Sniff-Durchlauf? (vom C5 gemeldet)
  uint16_t _channel = 0;   // aktueller 5-GHz-Kanal (vom C5 gemeldet)
  uint32_t _pkts = 0;      // mitgezaehlte Pakete im Sniff-Modus (vom C5)
  uint16_t _nets = 0;      // Netze aus dem letzten Scan (vom C5)

  String _rx;              // Zeilenpuffer fuer eingehende UART-Daten
};
