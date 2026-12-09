# ============================================================================
#  CMakeLists.txt - ESP-IDF-Projektdefinition fuer die OrcaOne-C5-Firmware
# ----------------------------------------------------------------------------
#  Macht firmware-c5/ zu einem EIGENEN ESP-IDF-Projekt fuer den ESP32-C5
#  (5-GHz-Co-Prozessor). Gleiches Muster wie firmware/ (Arduino-Core als
#  Komponente), aber ANDERER Ziel-Chip und ohne Display/SD/NFC/IR.
#
#  Benutzung (im firmware-c5/-Ordner, IDF 5.5+ aktiviert):
#    idf.py set-target esp32c5    # einmalig: Ziel-Chip = ESP32-C5 (Dual-Band)
#    idf.py build                 # kompilieren (laedt beim 1. Mal den Arduino-Core)
#    idf.py -p <PORT> flash       # auf den C5 flashen
#    idf.py -p <PORT> monitor     # Serial Monitor (beenden mit Strg+])
#
#  Der WROOM-Build bleibt davon getrennt (eigener firmware/-Ordner).
# ============================================================================
cmake_minimum_required(VERSION 3.16)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(orcaone_c5)
