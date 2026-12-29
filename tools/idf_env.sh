# Load ESP-IDF into the current shell (zsh or bash):
#
#     source tools/idf_env.sh
#
# Needed once per terminal window before idf.py or esptool.py work.

export IDF_PATH="$HOME/esp/esp-idf-v5.5.6"

# ESP-IDF's Python environment was built with Homebrew Python 3.14. This Mac's
# default python3 is 3.15, which is newer than ESP-IDF v5.5 supports, and
# export.sh picks the Python environment that matches the first python3 on PATH.
export PATH="/opt/homebrew/opt/python@3.14/libexec/bin:$PATH"

. "$IDF_PATH/export.sh"
