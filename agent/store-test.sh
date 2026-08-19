#!/usr/bin/env bash
# One command for the store visit, on macOS or Linux.
#
#   ./store-test.sh              full run
#   ./store-test.sh --aim 101    live aiming while a camera is being moved
#
# Creates the virtualenv, installs dependencies, checks the config, then runs
# storetest.py. Safe to run repeatedly.
set -u
cd "$(dirname "$0")"

BOLD=$'\033[1m'; RED=$'\033[31m'; YEL=$'\033[33m'; OFF=$'\033[0m'

if [ ! -d .venv ]; then
  echo "${BOLD}creating virtualenv...${OFF}"
  python3 -m venv .venv || { echo "${RED}python3 not found${OFF}"; exit 1; }
fi
PY=.venv/bin/python
echo "${BOLD}checking dependencies...${OFF}"
$PY -m pip install -q --upgrade pip >/dev/null 2>&1
$PY -m pip install -q -r requirements.txt || { echo "${RED}dependency install failed${OFF}"; exit 1; }

if [ ! -f .env ]; then
  cat <<EOF

${RED}No .env file.${OFF} Copy the template and fill in three things:

    cp .env.example .env

  ${YEL}RTSP_URL${OFF}   rtsp://USER:PASSWORD@192.168.68.105:554/Streaming/Channels/102
               USER/PASSWORD = the least-privilege NVR user from STORE_VISIT.md step 2.
               Not admin. The IP is the recorder's - confirm it has not moved, DHCP
               is still on (audit s3).
  ${YEL}CLOUD_URL${OFF}  https://bch-store-analytics-sigma.vercel.app
  ${YEL}API_KEY${OFF}    the store's device key, from Vercel env STORE_KEYS

Then run this script again.

EOF
  exit 1
fi

exec $PY storetest.py "$@"
