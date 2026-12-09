// ============================================================================
//  main.cpp - 5-GHz-Firmware fuer den ESP32-C5 (Co-Prozessor von OrcaOne)
// ----------------------------------------------------------------------------
//  Laeuft auf dem ESP32-C5 (NICHT auf dem WROOM). Einstiegspunkt dieses eigenen
//  ESP-IDF-Projekts (firmware-c5/). Macht die 5-GHz-Aufgaben und spricht per
//  UART mit dem WROOM-Modul "wifi5". Protokoll + Verkabelung: ../README.md.
//  Dies ist ein GERUEST - die mit TODO markierten Stellen gehoeren von der
//  Gruppe fertig umgesetzt/verifiziert.
//
//  WROOM -> C5 (Text):  PING | SCAN | SNIFF <kanal> | STOP
//  C5 -> WROOM (JSON):  {"t":"pong"} / {"t":"net",...} / {"t":"scan_done",...}
//                       {"t":"sniff",...} / {"t":"stat",...}
// ============================================================================
#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoJson.h>
#include "esp_wifi.h"

// ---- UART zum WROOM ----
// Pins auf dem C5-BOARD waehlen (je nach C5-DevKit/XIAO anpassen!). Serial1 ist
// die Leitung zum WROOM; die USB-Konsole (Serial) bleibt fuer Debug frei.
#define C5_LINK_RX   4     // C5 empfaengt  <- WROOM TX (GPIO32)   // TODO: C5-Board pruefen
#define C5_LINK_TX   5     // C5 sendet     -> WROOM RX (GPIO33)   // TODO: C5-Board pruefen
#define LINK_BAUD    115200

#define STAT_INTERVAL_MS  500   // wie oft {"t":"stat"} im Sniff gesendet wird

static HardwareSerial& Link = Serial1;   // Leitung zum WROOM

static bool     g_sniffing = false;
static uint16_t g_channel  = 0;
static volatile uint32_t g_pkts = 0;     // vom Promiscuous-Callback hochgezaehlt
static uint32_t g_lastStat = 0;
static String   g_rx;                    // Zeilenpuffer der UART-Eingaben

// Eine JSON-Nachricht als Zeile an den WROOM senden (ArduinoJson escaped z. B.
// Sonderzeichen in SSIDs korrekt).
static void emit(JsonDocument& doc) {
  serializeJson(doc, Link);
  Link.println();
}

// ---- Promiscuous-Callback: zaehlt Pakete ----
static void snifferCb(void* buf, wifi_promiscuous_pkt_type_t type) {
  // TODO BUG (C5, 5 GHz): 'type' aus dem Callback ist auf 5-GHz-Kanaelen
  // unzuverlaessig. Zum Filtern NICHT darauf verlassen, sondern das
  // Frame-Control-Feld selbst parsen:
  //   auto* p = (wifi_promiscuous_pkt_t*)buf;
  //   uint8_t fc = p->payload[0];
  //   uint8_t ftype = (fc >> 2) & 0x03;   // 0=Mgmt 1=Ctrl 2=Data
  // Fuer das Geruest zaehlen wir einfach alle Frames.
  (void)buf; (void)type;
  g_pkts++;
}

static void startSniff(int ch) {
  // Scan und Promiscuous vertragen sich nicht gleichzeitig -> hier sauber
  // in den Promiscuous-Modus schalten. WiFi.mode() startet den WLAN-Treiber.
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_promiscuous(true);
  wifi_promiscuous_filter_t filter = { .filter_mask = WIFI_PROMIS_FILTER_MASK_ALL };
  esp_wifi_set_promiscuous_filter(&filter);
  esp_wifi_set_promiscuous_rx_cb(&snifferCb);
  // TODO: 5-GHz-Kanal setzen und verifizieren (Kanal 36 = UNII-1). Auf dem C5
  // muss der Treiber im 5-GHz-Band sein; ggf. Band/Secondary-Channel setzen.
  esp_wifi_set_channel((uint8_t)ch, WIFI_SECOND_CHAN_NONE);

  g_channel = ch;
  g_pkts = 0;
  g_sniffing = true;

  JsonDocument d;
  d["t"] = "sniff";
  d["on"] = 1;
  d["ch"] = ch;
  emit(d);
}

static void stopSniff() {
  esp_wifi_set_promiscuous(false);
  g_sniffing = false;

  JsonDocument d;
  d["t"] = "sniff";
  d["on"] = 0;
  emit(d);
}

static void doScan() {
  if (g_sniffing) stopSniff();          // Promiscuous vorher aus
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  // Synchroner Scan - blockiert kurz. Auf diesem dedizierten Chip ok (der WROOM
  // laeuft unterdessen normal weiter). TODO: pruefen, dass die 5-GHz-Netze
  // enthalten sind (C5 ist Dual-Band).
  int n = WiFi.scanNetworks();
  for (int i = 0; i < n; i++) {
    JsonDocument d;
    d["t"] = "net";
    d["ssid"] = WiFi.SSID(i);   // ArduinoJson escaped Sonderzeichen korrekt
    d["ch"] = WiFi.channel(i);
    d["rssi"] = WiFi.RSSI(i);
    emit(d);
  }
  JsonDocument done;
  done["t"] = "scan_done";
  done["n"] = n;
  emit(done);
  WiFi.scanDelete();
}

static void handleCommand(const String& cmd) {
  if (cmd == "PING") {
    JsonDocument d;
    d["t"] = "pong";
    emit(d);
  } else if (cmd == "SCAN") {
    doScan();
  } else if (cmd.startsWith("SNIFF")) {
    int sp = cmd.indexOf(' ');
    int ch = (sp > 0) ? cmd.substring(sp + 1).toInt() : 36;
    if (ch <= 0) ch = 36;
    startSniff(ch);
  } else if (cmd == "STOP") {
    stopSniff();
  }
  // Unbekannte Befehle still ignorieren.
}

void setup() {
  Serial.begin(115200);                                  // USB-Debug (optional)
  Link.begin(LINK_BAUD, SERIAL_8N1, C5_LINK_RX, C5_LINK_TX);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  // Direkt ein Lebenszeichen schicken, damit der WROOM das Modul schnell als
  // "aktiv" erkennt (er wartet in begin() auf die erste gueltige Zeile).
  JsonDocument d;
  d["t"] = "pong";
  emit(d);
}

void loop() {
  // UART-Zeilen vom WROOM nicht-blockierend einlesen.
  while (Link.available()) {
    char c = (char)Link.read();
    if (c == '\n' || c == '\r') {
      if (g_rx.length() > 0) {
        g_rx.trim();
        handleCommand(g_rx);
        g_rx = "";
      }
    } else if (g_rx.length() < 64) {
      g_rx += c;
    } else {
      g_rx = "";   // ueberlange Zeile verwerfen
    }
  }

  // Im Sniff-Modus regelmaessig den Paketzaehler melden.
  if (g_sniffing && (millis() - g_lastStat) >= STAT_INTERVAL_MS) {
    g_lastStat = millis();
    JsonDocument d;
    d["t"] = "stat";
    d["ch"] = g_channel;
    d["pkts"] = g_pkts;
    emit(d);
  }
}
