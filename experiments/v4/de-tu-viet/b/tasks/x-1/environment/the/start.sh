#!/bin/bash
export DISPLAY=:99
Xvfb :99 -screen 0 1280x720x24 >/dev/null 2>&1 &
sleep 1
openbox >/dev/null 2>&1 &
for i in $(seq 50); do xdotool get_desktop >/dev/null 2>&1 && break; sleep 0.2; done; sleep 1      # cho trinh quan ly cua so san sang roi moi mo phan mem
python3 /opt/the/app.py >/tmp/the.log 2>&1 &
exec "$@"
