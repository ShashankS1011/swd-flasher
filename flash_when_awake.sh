#!/bin/bash
# Flash an nRF54L15 that spends most of its time in System OFF (debug port off).
# Retries the flash back-to-back; it lands in the first window the chip is awake
# (USER button press, motion wake, power-up). Stops at the first verified flash.
# Usage: ./flash_when_awake.sh FILE.hex [timeout_s]
HEX=${1:?usage: ./flash_when_awake.sh FILE.hex [timeout_s]}
LIMIT=${2:-300}
cd "$(dirname "$0")"
[ -f "$HEX" ] || { echo "no such file: $HEX"; exit 2; }
echo "waiting for target to wake (up to ${LIMIT}s), hex=$HEX sha256=$(sha256sum "$HEX" | cut -c1-12)"
end=$((SECONDS + LIMIT)); n=0
while [ $SECONDS -lt $end ]; do
  n=$((n + 1))
  out=$(timeout 90 python3 swd_flasher.py flash "$HEX" --gpio-swd --yes 2>&1)
  if echo "$out" | grep -q "Verified OK"; then
    echo "$out" | grep -E "DPIDR|Programming|Verif|Resetting|exit code|flash:"
    echo "FLASH OK after $n attempts, ${SECONDS}s"
    exit 0
  fi
  last=$(ls -t logs/flash_*.log 2>/dev/null | head -1)
  if [ -n "$last" ] && ! grep -q DPIDR "$last"; then rm -f "$last"; fi
  if echo "$out" | grep -q "DPIDR"; then
    echo "attempt $n: target answered but flash did not verify:"; echo "$out" | tail -8
  fi
done
echo "TIMEOUT: target never woke in ${LIMIT}s ($n attempts)"; exit 1
