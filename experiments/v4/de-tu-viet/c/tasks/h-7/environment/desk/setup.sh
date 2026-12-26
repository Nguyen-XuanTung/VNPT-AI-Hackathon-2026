nohup python3 /task/app.py >/tmp/app.log 2>&1 &
sleep 1
nohup chromium --no-sandbox --no-first-run --disable-gpu --password-store=basic --lang=vi --window-size=1280,690 --window-position=0,0 --app=http://127.0.0.1:9000/ >/tmp/chr.log 2>&1 &
sleep 4
