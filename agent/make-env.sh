#!/usr/bin/env bash
# Write agent/.env without a password ever appearing on screen, in shell history,
# or in a chat transcript. Run it, type the password, press Enter.
#
#   ./make-env.sh                     recorder at the default host below
#   ./make-env.sh 192.168.68.5 admin  a camera directly, different user
set -eu
cd "$(dirname "$0")"

HOST="${1:-192.168.68.107}"
USER="${2:-admin}"

echo
echo "  Writing .env for  ${USER}@${HOST}"
echo "  The password is not echoed and is not stored anywhere else."
echo
printf "  password for %s: " "$USER"
stty -echo; read -r PW; stty echo; echo

# A password containing @ : / ? # must be percent-encoded or the RTSP URL parser
# splits in the wrong place. A password with an @ in it produced a 401 on every
# channel at the store on 14 Aug and looked exactly like a wrong password - the
# credential was correct and proved correct over ISAPI HTTP a minute later.
PW_ENC=$(printf '%s' "$PW" | python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.stdin.read(),safe=""))')

# Reuse the device key already in .env if there is one, so the key lives in
# exactly one place and rotating it does not mean editing this script.
KEY=""
[ -f .env ] && KEY=$(grep -E '^API_KEY=' .env | cut -d= -f2- || true)
if [ -z "$KEY" ]; then
  printf "  device API_KEY (see STORE_VISIT.md): "
  read -r KEY
fi
echo

cat > .env <<EOF
# written by make-env.sh - contains a live password, never commit this file
RTSP_URL=rtsp://${USER}:${PW_ENC}@${HOST}:554/Streaming/Channels/102
CLOUD_URL=https://bch-store-analytics-sigma.vercel.app
API_KEY=${KEY}
STORE_ID=store-1
AGENT_ID=edge-1
LINE_Y=0.5
IN_DIR=down
CROSS_BAND=0.04
CROSS_COOLDOWN_S=2.0
TRACK_EVICT_S=30
BUFFER_PURGE_DAYS=3
EOF
chmod 600 .env

echo "  .env written (permissions 600)."
grep -c . .env >/dev/null
echo "  Say 'done' and the store test runs."
echo
