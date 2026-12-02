#!/usr/bin/env bash
# Copy the changed firmware files to an Enviro board safely. Dry run unless --apply.
#
#   ./update-device.sh            # show what would happen
#   ./update-device.sh --apply    # do it
#   ./update-device.sh --apply --no-reset   # copy and check, restart later yourself
#
# If the board already runs firmware with the watchdog, it is put into
# maintenance mode first (watchdog not started), because a soft reset by plain
# mpremote stops the watchdog's feeding timer and the board would reset ~8s
# later, possibly mid-copy. main.py is copied last, so an interrupted update
# never pairs the new main.py with old enviro modules. Every file is checked
# against its SHA-256 on the board before the board is restarted.
set -euo pipefail

PORT=${PORT:-/dev/ttyACM0}
FILES=(enviro/schedule.py enviro/watchdog.py enviro/constants.py enviro/destinations/http.py enviro/__init__.py main.py)
APPLY=no; RESET=yes
for arg in "$@"; do
  case $arg in
    --apply) APPLY=yes ;;
    --no-reset) RESET=no ;;
    *) echo "unknown option $arg" >&2; exit 2 ;;
  esac
done
cd "$(dirname "$0")"
MP=(uvx mpremote connect "$PORT")

run() { if [ $APPLY = yes ]; then "$@"; else echo "  would run: $*"; fi; }

wait_for_board() {  # after a reset, wait for the port to come back
  sleep 2
  for _ in $(seq 1 30); do [ -e "$PORT" ] && return 0; sleep 0.5; done
  echo "board did not come back on $PORT" >&2; exit 1
}

echo "board on $PORT; files: ${FILES[*]}"
if [ $APPLY = no ]; then
  # any mpremote access interrupts the station's program, so a dry run
  # doesn't touch the board at all
  echo "  would check whether the board already runs the watchdog firmware;"
  echo "  if it does: would run ${MP[*]} resume fs touch :maintenance.txt + resume reset"
elif "${MP[@]}" resume exec "import os; os.stat('enviro/watchdog.py')" >/dev/null 2>&1; then
  echo "board runs the watchdog firmware: entering maintenance mode first"
  "${MP[@]}" resume fs touch :maintenance.txt + resume reset
  wait_for_board
else
  echo "board runs firmware without the watchdog: copying directly"
fi

for f in "${FILES[@]}"; do
  run "${MP[@]}" resume fs cp "$f" ":$f"
done

check=$(mktemp)
{
  echo "import hashlib, binascii"
  echo "def h(p):"
  echo "    d = hashlib.sha256()"
  echo "    with open(p, 'rb') as f:"
  echo "        while True:"
  echo "            b = f.read(1024)"
  echo "            if not b: break"
  echo "            d.update(b)"
  echo "    return binascii.hexlify(d.digest()).decode()"
  for f in "${FILES[@]}"; do echo "print(h('$f'), '$f')"; done
} > "$check"
if [ $APPLY = yes ]; then
  mismatch=0
  while read -r sum path; do
    want=$(sha256sum "$path" | cut -d' ' -f1)
    if [ "$sum" = "$want" ]; then echo "  ok       $path"; else echo "  MISMATCH $path"; mismatch=1; fi
  done < <("${MP[@]}" resume run "$check" | tr -d '\r')
  rm -f "$check"
  [ $mismatch = 0 ] || { echo "not restarting: fix the mismatches first (the board is idle)"; exit 1; }
else
  rm -f "$check"; echo "  would check each file's SHA-256 on the board"
fi

if [ $RESET = yes ]; then
  run "${MP[@]}" resume reset
else
  echo "not restarting (--no-reset): the board is idle until you run: ${MP[*]} resume reset"
fi
echo "done"
