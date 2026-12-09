#!/usr/bin/env python3
"""Generator: LochCAD-Projekt mit OrcaOne-Custom-Bauteilen (componentLibrary).

Schema abgeleitet aus LochCAD v0.3.8 (Built-in-Definitionen):
- Symbol-Koordinaten: Pixel, y nach unten, Pin-Raster 20.
- Pin direction: 0 = Pin zeigt nach rechts zum Body (linke Seite), 180 = linke Richtung (rechte Seite).
- Footprint: gridPosition col/row in Lochraster-Einheiten (2,54 mm).
Anpassen: Abstände/Pinreihenfolgen unten in COMPONENTS.
"""
import json, math, sys, uuid
from datetime import datetime, timezone

PITCH = 20      # Pin-Abstand im Symbol
PIN_LEN = 30
BLUE = "#2176B7"


def sym(left, right, title):
    """left/right: Listen von (nummer, name, typ). Physische Reihenfolge von oben nach unten."""
    n = max(len(left), len(right), 1)
    top = -((n - 1) * PITCH) // 2
    top = int(math.floor(top / 10.0) * 10)
    lmax = max([len(p[1]) for p in left] + [0])
    rmax = max([len(p[1]) for p in right] + [0])
    w = max(40, int(math.ceil(((lmax + rmax) * 6.5 + 30) / 2 / 10.0) * 10))
    w = max(w, int(math.ceil((len(title) * 6.5 + 20) / 2 / 10.0) * 10))
    pins = []
    for i, (num, name, et) in enumerate(left):
        pins.append({"number": str(num), "name": name, "position": {"x": -(w + PIN_LEN), "y": top + i * PITCH},
                     "length": PIN_LEN, "direction": 0, "electricalType": et})
    for i, (num, name, et) in enumerate(right):
        pins.append({"number": str(num), "name": name, "position": {"x": w + PIN_LEN, "y": top + i * PITCH},
                     "length": PIN_LEN, "direction": 180, "electricalType": et})
    # Oben Platz fuer Referenz (U1/M1), unten fuer Wert - beides zeichnet LochCAD selbst.
    y0, y1 = top - 30, top + (n - 1) * PITCH + 30
    graphics = [
        {"type": "rectangle", "start": {"x": -w, "y": y0}, "end": {"x": w, "y": y1}, "stroke": BLUE, "strokeWidth": 2},
    ]
    return {"graphics": graphics, "pins": pins}


def pad(num, col, row):
    return {"number": str(num), "gridPosition": {"col": col, "row": row}, "shape": "square" if str(num) == "1" else "circle"}


def fp_single(n):
    pads = [pad(i + 1, 0, i) for i in range(n)]
    return pads, {"col": 1, "row": n}


def fp_dual_devkit(n_per_side, col_right):
    """Zwei Stiftleisten, beide von oben (Antennenseite) nach unten nummeriert.
    Links Pads 1..n, rechts n+1..2n."""
    pads = [pad(i + 1, 0, i) for i in range(n_per_side)]
    pads += [pad(n_per_side + i + 1, col_right, i) for i in range(n_per_side)]
    return pads, {"col": col_right + 1, "row": n_per_side}


def fp_2xN_odd_even(n_total):
    """2xN-Stiftleiste: ungerade Pins Spalte 0, gerade Spalte 1 (NRF24/CC1101-Stil)."""
    pads = [pad(k, (k - 1) % 2, (k - 1) // 2) for k in range(1, n_total + 1)]
    return pads, {"col": 2, "row": n_total // 2}


SHORT = {'orca_esp32c5_zero': 'Waveshare 2x9, Reihenabstand 15,24 mm (6 Raster); GP23-28 nur Rueckseitenpads', 'orca_esp32_devkitc_38': 'DevKitC V4 2x19, Reihenabstand 25,4 mm (10 Raster)', 'orca_esp32_38_narrow': '38-Pin-Klon 2x19, Reihenabstand 22,86 mm (9 Raster)', 'orca_esp32_doit_30': 'DOIT V1 2x15, Abstand 25,4 mm angenommen - nachmessen', 'orca_esp32c5_devkitc1': 'ESP32-C5-DevKitC-1 v1.2, 2x16, 25,4 mm', 'orca_oled_sh1106_gvcd': 'I2C, Pins GND VCC SCL SDA', 'orca_oled_sh1106_vgcd': 'I2C, Pins VCC GND SCL SDA', 'orca_pn532_i2c': '4-Pin-Leiste GND VCC SDA SCL', 'orca_pn532_spi': '8-Pin-Leiste SCK MISO MOSI SS VCC GND IRQ RSTO', 'orca_ky040': 'CLK DT SW + GND', 'orca_ky022': 'S + -', 'orca_ky005': 'S (+) -', 'orca_nrf24l01': '2x4: GND VCC CE CSN SCK MOSI MISO IRQ', 'orca_microsd_spi': 'GND VCC MISO MOSI SCK CS', 'orca_cc1101_2x4': '2x4: GND VCC GDO0 CSN SCK MOSI MISO GDO2'}


def make(cid, name, prefix, desc, value, symbol, pads, span, model3d, keywords):
    return {
        "id": cid, "name": name, "prefix": prefix, "category": "OrcaOne",
        "description": SHORT.get(cid, desc),  # Langtext steht im Generator "keywords": keywords + ["orcaone", "modul"],
        "symbol": symbol,
        "footprint": {"type": "through_hole", "pads": pads,
                      "silkscreen": [{"type": "rectangle", "start": {"col": 0, "row": 0},
                                      "end": {"col": span["col"] - 1, "row": span["row"] - 1}}],
                      "spanHoles": span},
        "model3d": model3d,
        "pinMapping": {p["number"]: p["number"] for p in symbol["pins"]},
        "defaultProperties": {"value": value},
        "isBuiltIn": False,
    }


def m3d_header(n):
    return {"type": "parametric", "shape": "pin_header", "params": {"pins": n, "rows": 1}}


def m3d_dual(n_total, rows, col_span):
    rs = round(col_span * 2.54, 2)
    return {"type": "parametric", "shape": "ic_dip",
            "params": {"pinCount": n_total, "bodyWidth": rs, "bodyLength": round(rows * 2.54, 2),
                       "pinSpacing": 2.54, "rowSpacing": rs}}


P, I, O, B, PI, PO = "passive", "input", "output", "bidirectional", "power_in", "power_out"

# ---------- ESP32 DevKitC V4 (38 Pin), Belegung laut Espressif J2/J3 ----------
J2_38 = [("3V3", PO), ("EN", I), ("IO36/VP", I), ("IO39/VN", I), ("IO34", I), ("IO35", I), ("IO32", B),
         ("IO33", B), ("IO25", B), ("IO26", B), ("IO27", B), ("IO14", B), ("IO12", B), ("GND", PI), ("IO13", B),
         ("SD2", P), ("SD3", P), ("CMD", P), ("5V", PI)]
J3_38 = [("GND", PI), ("IO23", B), ("IO22", B), ("TX/IO1", B), ("RX/IO3", B), ("IO21", B), ("GND", PI),
         ("IO19", B), ("IO18", B), ("IO5", B), ("IO17", B), ("IO16", B), ("IO4", B), ("IO0", B), ("IO2", B),
         ("IO15", B), ("SD1", P), ("SD0", P), ("CLK", P)]

# ---------- DOIT ESP32 DevKit V1 (30 Pin) ----------
L_30 = [("EN", I), ("VP/IO36", I), ("VN/IO39", I), ("IO34", I), ("IO35", I), ("IO32", B), ("IO33", B),
        ("IO25", B), ("IO26", B), ("IO27", B), ("IO14", B), ("IO12", B), ("IO13", B), ("GND", PI), ("VIN", PI)]
R_30 = [("IO23", B), ("IO22", B), ("TX0/IO1", B), ("RX0/IO3", B), ("IO21", B), ("IO19", B), ("IO18", B),
        ("IO5", B), ("IO17", B), ("IO16", B), ("IO4", B), ("IO2", B), ("IO15", B), ("GND", PI), ("3V3", PO)]

# ---------- ESP32-C5-DevKitC-1 v1.2 (J1/J3, je 16) ----------
J1_C5 = [("3V3", PO), ("RST", I), ("IO2", B), ("IO3", B), ("IO0", B), ("IO1", B), ("IO6", B), ("IO7", B),
         ("IO8", B), ("IO9", B), ("IO10", B), ("IO26", B), ("IO25", B), ("5V", PI), ("GND", PI), ("NC", P)]
J3_C5 = [("GND", PI), ("TX", B), ("RX", B), ("IO24", B), ("IO23", B), ("NC/IO15", B), ("IO27", B), ("IO4", B),
         ("IO5", B), ("NC", P), ("IO28", B), ("GND", PI), ("IO14", B), ("IO13", B), ("GND", PI), ("NC", P)]

# ---------- Waveshare ESP32-C5-Zero (2x9, Draufsicht, USB-C oben) ----------
L_C5Z = [("5V", PI), ("GND", PI), ("3V3", PO), ("GP0", B), ("GP1", B), ("GP2", B), ("GP3", B), ("GP4", B), ("GP5", B)]
R_C5Z = [("GP11/TX", B), ("GP12/RX", B), ("GP13/D-", B), ("GP14/D+", B), ("GP10", B), ("GP9", B), ("GP8", B),
         ("GP7", B), ("GP6", B)]


def numbered(lst, start=1):
    return [(start + i, n, t) for i, (n, t) in enumerate(lst)]


def devkit(cid, name, value, desc, left, right, col_right, kw):
    n = len(left)
    L = numbered(left, 1)
    R = numbered(right, n + 1)
    pads, span = fp_dual_devkit(n, col_right)
    return make(cid, name, "U", desc, value, sym(L, R, value), pads, span, m3d_dual(2 * n, n, col_right), kw)


def single(cid, name, value, desc, pinlist, kw, prefix="M"):
    """Einreihige Stiftleiste. Symbol-Pins links in Leistenreihenfolge."""
    L = numbered(pinlist)
    pads, span = fp_single(len(L))
    return make(cid, name, prefix, desc, value, sym(L, [], value), pads, span, m3d_header(len(L)), kw)


def twobyfour(cid, name, value, desc, pinlist, kw):
    """2x4: Symbol links ungerade, rechts gerade Pins (entspricht Leistenbild)."""
    allp = numbered(pinlist)
    L = [p for p in allp if p[0] % 2 == 1]
    R = [p for p in allp if p[0] % 2 == 0]
    pads, span = fp_2xN_odd_even(len(allp))
    return make(cid, name, "M", desc, value, sym(L, R, value), pads, span, m3d_dual(len(allp), len(allp) // 2, 1), kw)


CHECK = " PRUEFEN: Pinreihenfolge/Abstand am eigenen Modul nachmessen."
COMPONENTS = [
    devkit("orca_esp32_devkitc_38", "ESP32 DevKitC 38-Pin (25,4 mm)", "ESP32-DevKitC",
           "ESP32-WROOM-32 DevKitC V4, 2x19, Reihenabstand 25,4 mm (10 Raster). Pin 1 = Antennenseite. "
           "SD0-3/CMD/CLK = interner Flash, nicht benutzen. Board ca. 54x28 mm." + CHECK,
           J2_38, J3_38, 10, ["esp32", "wroom", "devkitc"]),
    devkit("orca_esp32_38_narrow", "ESP32 38-Pin Klon (22,86 mm)", "ESP32-38pin",
           "ESP32-WROOM-32 38-Pin-Klon (NodeMCU-32S-Stil), Belegung wie DevKitC, Reihenabstand 22,86 mm (9 Raster)." + CHECK,
           J2_38, J3_38, 9, ["esp32", "wroom", "nodemcu"]),
    devkit("orca_esp32_doit_30", "ESP32 DOIT DevKit V1 30-Pin", "ESP32-DOIT-30",
           "DOIT ESP32 DevKit V1, 2x15. Reihenabstand hier 25,4 mm (10 Raster) angenommen - unbedingt nachmessen "
           "(es gibt 22,86-mm-Varianten)." + CHECK,
           L_30, R_30, 10, ["esp32", "wroom", "doit"]),
    devkit("orca_esp32c5_devkitc1", "ESP32-C5-DevKitC-1 v1.2 (5 GHz)", "ESP32-C5",
           "ESP32-C5-DevKitC-1 v1.2, J1/J3 je 16 Pins, Reihenabstand 25,4 mm laut Espressif-PCB-Zeichnung. "
           "v1.1 hat andere Belegung! NC/IO15 nur ohne PSRAM nutzbar.",
           J1_C5, J3_C5, 10, ["esp32-c5", "5ghz", "wifi6"]),
    devkit("orca_esp32c5_zero", "ESP32-C5-Zero (Waveshare, 5 GHz)", "ESP32-C5-Zero",
           "Waveshare ESP32-C5-Zero, 2x9, Reihenabstand 15,24 mm (6 Raster). GP23/24/25/28 nur als Pads auf der "
           "Rueckseite, GP29 = WS2812-LED.",
           L_C5Z, R_C5Z, 6, ["esp32-c5", "5ghz", "wifi6", "waveshare", "zero"]),
    single("orca_oled_sh1106_gvcd", "OLED 1.3\" SH1106 I2C (GND-VCC-SCL-SDA)", "SH1106 1.3\"",
           "1,3\" OLED 128x64, SH1106, I2C (Adr. meist 0x3C). Reihenfolge GND,VCC,SCL,SDA. "
           "Viele 1,3\"-Module haben VCC/GND vertauscht -> passende Variante waehlen! Modul ca. 35x34 mm." + CHECK,
           [("GND", PI), ("VCC", PI), ("SCL", I), ("SDA", B)], ["oled", "sh1106", "display", "i2c"]),
    single("orca_oled_sh1106_vgcd", "OLED 1.3\" SH1106 I2C (VCC-GND-SCL-SDA)", "SH1106 1.3\"",
           "1,3\" OLED 128x64, SH1106, I2C. Reihenfolge VCC,GND,SCL,SDA." + CHECK,
           [("VCC", PI), ("GND", PI), ("SCL", I), ("SDA", B)], ["oled", "sh1106", "display", "i2c"]),
    single("orca_pn532_i2c", "PN532 NFC (I2C/HSU-Leiste, 4-Pin)", "PN532",
           "PN532 NFC V3 (Elechouse-Stil), 4-Pin-Leiste GND,VCC,SDA/TX,SCL/RX. DIP-Schalter fuer I2C setzen. "
           "IRQ/RSTO liegen auf der 8-Pin-Leiste (Bauteil PN532 SPI). Modul ca. 43x41 mm." + CHECK,
           [("GND", PI), ("VCC", PI), ("SDA/TX", B), ("SCL/RX", B)], ["pn532", "nfc", "rfid", "i2c"]),
    single("orca_pn532_spi", "PN532 NFC (SPI-Leiste, 8-Pin)", "PN532",
           "PN532 NFC V3, 8-Pin-Leiste SCK,MISO,MOSI,SS,VCC,GND,IRQ,RSTO. Abstand zur 4-Pin-Leiste ist hier nicht "
           "modelliert." + CHECK,
           [("SCK", I), ("MISO", O), ("MOSI", I), ("SS", I), ("VCC", PI), ("GND", PI), ("IRQ", O), ("RSTO", O)],
           ["pn532", "nfc", "rfid", "spi"]),
    single("orca_ky040", "KY-040 Drehencoder", "KY-040",
           "Rotary Encoder KY-040: CLK, DT, SW, +, GND. Pull-ups auf Modul, bei 3,3 V an + betreiben. "
           "Modul ca. 32x19 mm." + CHECK,
           [("CLK", O), ("DT", O), ("SW", O), ("+", PI), ("GND", PI)], ["ky-040", "encoder", "drehgeber"]),
    single("orca_ky022", "KY-022 IR-Empfaenger", "KY-022",
           "IR-Receiver-Modul (VS1838B/TSOP), S, +, -." + CHECK,
           [("S", O), ("+", PI), ("-", PI)], ["ky-022", "ir", "receiver", "empfaenger"]),
    single("orca_ky005", "KY-005 IR-Sender", "KY-005",
           "IR-LED-Modul 940 nm: S, (+), -. Mittlerer Pin ist bei vielen Modulen nicht belegt; LED haengt direkt "
           "zwischen S und -, Vorwiderstand/Transistor pruefen (ESP32-GPIO max. ca. 20-40 mA)." + CHECK,
           [("S", I), ("+", P), ("-", PI)], ["ky-005", "ir", "sender", "led"]),
    twobyfour("orca_nrf24l01", "NRF24L01+ (2x4)", "NRF24L01+",
              "2,4-GHz-Transceiver, 2x4 Raster 2,54 mm: 1 GND, 2 VCC, 3 CE, 4 CSN, 5 SCK, 6 MOSI, 7 MISO, 8 IRQ. "
              "Nur 3,3 V! 10-100 uF direkt an VCC/GND (v. a. PA+LNA-Version). Pin 1 = eckiges Pad am Modul; "
              "Spiegelung je nach Einbaurichtung pruefen.",
              [("GND", PI), ("VCC", PI), ("CE", I), ("CSN", I), ("SCK", I), ("MOSI", I), ("MISO", O), ("IRQ", O)],
              ["nrf24", "nrf24l01", "2.4ghz", "spi"]),
    single("orca_microsd_spi", "Micro-SD-Modul (SPI, 6-Pin)", "MicroSD",
           "Micro-SD-Modul: GND, VCC, MISO, MOSI, SCK, CS. ACHTUNG: Module mit 74LVC125 treiben MISO dauerhaft -> "
           "stoert geteilten SPI-Bus (NRF24/CC1101); eigenen SPI-Bus oder 3,3-V-Modul ohne Pegelwandler nutzen. "
           "Modul ca. 42x24 mm." + CHECK,
           [("GND", PI), ("VCC", PI), ("MISO", O), ("MOSI", I), ("SCK", I), ("CS", I)], ["sd", "microsd", "spi"]),
    twobyfour("orca_cc1101_2x4", "CC1101 433 MHz (2x4)", "CC1101",
              "CC1101-Modul 433 MHz, 2x4-Variante: 1 GND, 2 VCC, 3 GDO0, 4 CSN, 5 SCK, 6 MOSI, 7 MISO/GDO1, 8 GDO2. "
              "Es gibt 1x8- und 2x5-Varianten mit anderer Belegung! Nur 3,3 V." + CHECK,
              [("GND", PI), ("VCC", PI), ("GDO0", O), ("CSN", I), ("SCK", I), ("MOSI", I), ("MISO", O), ("GDO2", O)],
              ["cc1101", "433mhz", "sub-ghz", "spi"]),
]


# ---------- Modulumrisse (Platzbedarf auf dem Lochraster) ----------
# LochCAD zeichnet/reserviert spanHoles als Rechteck ab Ursprung (0,0).
# Daher: Pads innerhalb des Modulumrisses verschieben, spanHoles = belegte Loecher unter dem Modul.
# BODY[id] = (Breite x in mm [weg von der Leiste], Hoehe y in mm, Pin1-Abstand x, Pin1-Abstand y, Bauhoehe mm, Hinweis)
P = 2.54
def _centered(total_mm, n_pins):
    return round((total_mm - (n_pins - 1) * P) / 2, 2)

BODY = {
    # DevKitC V4: Reihen 25,4 mm mittig auf 27,9 mm; Pin 1 ca. 6 mm von der Antennenkante (geschaetzt)
    "orca_esp32_devkitc_38": (27.9, 54.4, 1.25, 6.0, 13, "Antenne oben ueber Pin 1, USB unten"),
    "orca_esp32c5_zero":     (18.0, 28.0, 1.38, 1.59, None, "USB-C an der Pin-1-Kante, Antenne/IPEX an der Gegenseite"),
    "orca_oled_sh1106_gvcd": (33.5, 35.4, 1.27, _centered(35.4, 4), 3, "Leiste mittig an einer Kante"),
    "orca_oled_sh1106_vgcd": (33.5, 35.4, 1.27, _centered(35.4, 4), 3, "Leiste mittig an einer Kante"),
    "orca_pn532_i2c":        (42.7, 40.4, 1.27, _centered(40.4, 4), 4, "Leistenposition geschaetzt"),
    "orca_ky040":            (32.0, 19.0, 1.27, _centered(19.0, 5), 30, "Hoehe inkl. Achse, Gewinde M7"),
    "orca_ky022":            (19.0, 15.0, 1.27, _centered(15.0, 3), 10, ""),
    "orca_ky005":            (19.0, 15.0, 1.27, _centered(15.0, 3), 10, "Masse wie KY-022 angenommen"),
    "orca_nrf24l01":         (40.7, 15.5, 1.27, _centered(15.5, 4), 12.2, "PA+LNA; SMA + Antenne ragen ueber die 40,7 mm hinaus"),
    "orca_microsd_spi":      (42.0, 24.0, 1.27, _centered(24.0, 6), 8, "Leiste abgewinkelt, Steckerplatz einplanen"),
    "orca_cc1101_2x4":       (28.0, 15.0, 1.27, _centered(15.0, 4), 5, "mit SMA-Buchse ca. 39 mm lang"),
}


def apply_body(c):
    c = json.loads(json.dumps(c))  # Kopie, Original bleibt unveraendert
    b = BODY.get(c["id"])
    if not b:
        return c
    W, H, px, py, h, note = b
    eps = 1e-6
    cmin = math.ceil((0 - px) / P - eps); cmax = math.floor((W - px) / P + eps)
    rmin = math.ceil((0 - py) / P - eps); rmax = math.floor((H - py) / P + eps)
    for p in c["footprint"]["pads"]:
        g = p["gridPosition"]
        assert cmin <= g["col"] <= cmax and rmin <= g["row"] <= rmax, (c["id"], g)
        g["col"] -= cmin; g["row"] -= rmin
    span = {"col": cmax - cmin + 1, "row": rmax - rmin + 1}
    # LochCAD zentriert spanHoles um die Pad-Bounding-Box (Funktion Nr im Bundle).
    # Damit der Umriss asymmetrisch sitzt, markieren Hilfspads (X1, X2 ...) die fehlenden Kanten.
    pads = c["footprint"]["pads"]
    cols = [p["gridPosition"]["col"] for p in pads]; rows = [p["gridPosition"]["row"] for p in pads]
    C1, R1 = span["col"] - 1, span["row"] - 1
    miss = {"L": min(cols) > 0, "R": max(cols) < C1, "T": min(rows) > 0, "B": max(rows) < R1}
    marks = []
    for side, x in (("L", 0), ("R", C1)):
        if miss[side]:
            ys = [y for k, y in (("T", 0), ("B", R1)) if miss[k]] or [R1 // 2]
            marks += [(x, y) for y in ys]
    for side, y in (("T", 0), ("B", R1)):
        if miss[side] and not (miss["L"] or miss["R"]):
            marks.append((C1 // 2, y))
    occupied = {(a, b) for a, b in zip(cols, rows)}
    for i, (x, y) in enumerate(m for m in dict.fromkeys(marks) if m not in occupied):
        pads.append({"number": f"X{i + 1}", "gridPosition": {"col": x, "row": y}, "shape": "circle"})
    c["footprint"]["spanHoles"] = span
    c["footprint"]["silkscreen"] = [{"type": "rectangle", "start": {"col": 0, "row": 0},
                                      "end": {"col": span["col"] - 1, "row": span["row"] - 1}}]
    de = lambda v: f"{v:g}".replace(".", ",")
    txt = f"Modul {de(W)} x {de(H)} mm" + (f", H ca. {de(h)} mm" if h else "")
    c["description"] = txt + (f"; {note}" if note else "") + "; X-Pads = nur Umrissmarken, nicht anschliessen | " + c["description"]
    return c


DROP = {"orca_esp32_38_narrow", "orca_esp32_doit_30", "orca_esp32c5_devkitc1"}

def project():
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "id": "46c2423c-93fc-4007-8789-c3e2c8771c16", "name": "OrcaOne Platinen", "description": "OrcaOne - Custom-Bauteile (Vorlage)",
        "version": "1.0.0", "author": "", "tags": ["orcaone"], "notes": [], "createdAt": now, "updatedAt": now,
        "schematic": {"sheets": [{"id": "main-sheet", "name": "Main", "parentSheetId": None}], "components": [],
                      "wires": [], "junctions": [], "labels": [], "busses": [], "busEntries": [], "sheetPins": [],
                      "hierarchicalSheetInstances": []},
        "perfboard": {"boardType": "perfboard", "width": 64, "height": 39, "components": [], "connections": [],
                      "trackCuts": []},
        "sheets": [], "componentLibrary": [apply_body(c) for c in COMPONENTS if c["id"] not in DROP], "netlist": {"nets": []}, "netColors": {},
    }


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "OrcaOne_Platinen.lochcad"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(project(), f, ensure_ascii=False, indent=1)
    # Plausibilitaet
    for c in project()["componentLibrary"]:
        pins = {p["number"] for p in c["symbol"]["pins"]}
        pads = {p["number"] for p in c["footprint"]["pads"] if not p["number"].startswith("X")}
        assert pins == pads, c["id"]
        assert len({(p["gridPosition"]["col"], p["gridPosition"]["row"]) for p in c["footprint"]["pads"]}) == len(c["footprint"]["pads"]), c["id"]
        print(f'{c["id"]:28s} pins={len(pins):2d} span={c["footprint"]["spanHoles"]}')
    print("->", out)
