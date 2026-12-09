# ============================================================================
#  main/ - die ESP-IDF-Einstiegskomponente der C5-Firmware
# ----------------------------------------------------------------------------
#  Enthaelt selbst KEINEN Code, sondern bindet den Firmware-Code aus ../src/
#  ein (gleiches Muster wie firmware/main/CMakeLists.txt).
#
#  WICHTIG: Neue .cpp-Dateien werden erst nach "idf.py reconfigure" erkannt.
#  (CONFIGURE_DEPENDS geht hier nicht: ESP-IDF liest diese Datei auch im
#  CMake-Skript-Modus, in dem CONFIGURE_DEPENDS verboten ist.)
# ============================================================================

# Pfad relativ zu DIESER Datei (CMAKE_SOURCE_DIR stimmt im Skript-Modus nicht).
set(APP_SRC_DIR "${CMAKE_CURRENT_LIST_DIR}/../src")
file(GLOB_RECURSE APP_SOURCES "${APP_SRC_DIR}/*.cpp")

# "main" haengt automatisch von allen anderen Komponenten ab (u. a. arduino),
# daher ist hier kein explizites REQUIRES noetig.
idf_component_register(
  SRCS ${APP_SOURCES}
  INCLUDE_DIRS "${APP_SRC_DIR}"
)
