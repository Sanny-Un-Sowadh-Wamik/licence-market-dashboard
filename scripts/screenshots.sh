#!/bin/bash
# Screenshot every dashboard page with headless Chrome (installed locally; nothing downloaded), light and dark (Chrome's preferredColorScheme: 1 = light, 0 = dark).
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
mkdir -p docs/screenshots
for pg in overview geography churn footfall method; do
  "$CH" --headless=new --disable-gpu --hide-scrollbars --window-size=1440,${H:-1500} --virtual-time-budget=6000 \
    --blink-settings=preferredColorScheme=1 --screenshot=docs/screenshots/$pg.png "file://$PWD/dist/index.html#$pg" >/dev/null 2>&1
done
for pg in overview geography; do
  "$CH" --headless=new --disable-gpu --hide-scrollbars --window-size=1440,${H:-1500} --virtual-time-budget=6000 \
    --blink-settings=preferredColorScheme=0 --screenshot=docs/screenshots/dark-$pg.png "file://$PWD/dist/index.html#$pg" >/dev/null 2>&1
done
ls docs/screenshots
