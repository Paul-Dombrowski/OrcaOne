#include "Wifi5Module.h"

#include <Arduino.h>
#include <ArduinoJson.h>

#include "../../config.h"

// Dedizierte UART-Schnittstelle zum C5. Serial2 wird in begin() per GPIO-Matrix
// auf die freien Pins PIN_WIFI5_RX/TX umgeroutet (die Standard-UART2-Pins 16/17
// sind bei uns durch SD-CS/NRF24-CE belegt - siehe config.h). Serial0 bleibt
// unangetastet, damit der Serial Monitor (Konsole) weiter funktioniert.
static HardwareSerial& C5 = Serial2;

void Wifi5Module::begin() {
  _ok = false;
  _warned = false;
  _sniffing = false;
  _channel = 0;
  _pkts = 0;
  _nets = 0;
  _rx = "";
  _bootMs = millis();

  // UART oeffnen (on-chip, kann nicht "fehlen") und einmal anklopfen. Antwortet
  // kein C5, bleibt _ok=false - das meldet update() nach dem Hello-Timeout.
  C5.begin(WIFI5_UART_BAUD, SERIAL_8N1, PIN_WIFI5_RX, PIN_WIFI5_TX);
  C5.println("PING");

  Serial.printf("[wifi5] UART zum C5 geoeffnet (RX=%d TX=%d) - warte auf Antwort\n",
                PIN_WIFI5_RX, PIN_WIFI5_TX);
}

void Wifi5Module::update() {
  // Eingehende Zeichen abholen - NUR die schon vorhandenen, kein Warten
  // (ARBEITSWEISE.md §6 Regel 1: kein delay/Blockieren in update()).
  while (C5.available()) {
    char c = (char)C5.read();
    if (c == '\n' || c == '\r') {
      if (_rx.length() > 0) {
        handleLineFromC5(_rx);
        _rx = "";
      }
      continue;
    }
    if (_rx.length() >= WIFI5_RX_MAX) {
      _rx = "";  // ueberlange/verstuemmelte Zeile verwerfen, nicht wachsen lassen
      continue;
    }
    _rx += c;
  }

  // C5 nie geantwortet? Einmalig melden (dann wie "Bauteil fehlt" behandeln).
  if (!_ok && !_warned && (millis() - _bootMs) > WIFI5_HELLO_TIMEOUT_MS) {
    Serial.println("[wifi5] C5 antwortet nicht - Modul inaktiv");
    _warned = true;
  }
}

void Wifi5Module::handleLineFromC5(const String& line) {
  // Jede Zeile vom C5 ist eine JSON-Nachricht. Nur gueltige Zeilen zaehlen als
  // Lebenszeichen (Rauschen auf der Leitung soll das Modul nicht "aktiv" machen).
  JsonDocument doc;
  if (deserializeJson(doc, line) != DeserializationError::Ok) return;

  const char* t = doc["t"] | "";

  if (!_ok) {
    _ok = true;  // erstes gueltiges Lebenszeichen -> Modul aktiv
    Serial.println("[wifi5] C5 antwortet - Modul aktiv");
  }

  if (strcmp(t, "net") == 0) {
    _nets++;
  } else if (strcmp(t, "scan_done") == 0) {
    _nets = doc["n"] | _nets;
    Serial.printf("[wifi5] Scan fertig: %u Netz(e)\n", (unsigned)_nets);
  } else if (strcmp(t, "sniff") == 0) {
    _sniffing = (doc["on"] | 0) != 0;
    _channel = doc["ch"] | _channel;
    Serial.printf("[wifi5] Sniff %s (Kanal %u)\n",
                  _sniffing ? "an" : "aus", (unsigned)_channel);
  } else if (strcmp(t, "stat") == 0) {
    _channel = doc["ch"] | _channel;
    _pkts = doc["pkts"] | _pkts;
  }
  // "pong" u. a.: dienen nur als Lebenszeichen (oben bereits _ok gesetzt).
}

void Wifi5Module::statusJson(JsonObject obj) {
  obj["ok"] = _ok;             // Pflichtfeld: false = C5 nicht da -> Handy graut aus
  obj["sniffing"] = _sniffing;
  obj["channel"] = _channel;
  obj["nets"] = _nets;         // Netze aus dem letzten Scan
  obj["pkts"] = _pkts;         // Pakete im laufenden Sniff
  obj["mode"] = _sniffing ? "sniffing" : "idle";
}

bool Wifi5Module::handleCommand(const String& action, JsonObjectConst params) {
  if (!_ok) return false;  // C5 nicht da -> Befehl ablehnen, nicht haengen

  if (action == "scan") {
    _nets = 0;             // Zaehler fuer den neuen Scan zuruecksetzen
    C5.println("SCAN");
    return true;
  }

  if (action == "sniff") {
    // Kanal aus den Parametern (z. B. "wifi5 sniff ch=36"); sonst Default.
    // Rechtlicher Hinweis: moeglichst auf UNII-1 (36/40/44/48) bleiben, siehe
    // modules/wifi5/README.md (DFS/Wetterradar-Kanaele meiden).
    int ch = params["ch"] | WIFI5_DEFAULT_CHANNEL;
    C5.printf("SNIFF %d\n", ch);
    return true;          // _sniffing/_channel setzt update() aus der C5-Antwort
  }

  if (action == "stop") {
    C5.println("STOP");
    return true;
  }

  return false;  // unbekannter Befehl
}
