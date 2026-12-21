#!/bin/bash
# Screenshot every dashboard page with headless Chrome (installed locally; nothing downloaded).
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
mkdir -p docs/screenshots
for pg in overview geography churn footfall method; do
  "$CH" --headless=new --disable-gpu --hide-scrollbars --window-size=1440,${H:-1500} --virtual-time-budget=6000 \
    --screenshot=docs/screenshots/$pg.png "file://$PWD/dist/index.html#$pg" >/dev/null 2>&1
done
ls docs/screenshots
