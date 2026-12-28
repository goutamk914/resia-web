#!/bin/bash
# Packs the 3D models, app.js and page.html into one index.html that works offline.
# Run "npm install" once first, then "bash build.sh".
set -euo pipefail
cd "$(dirname "$0")"
work="$(mktemp -d)"
pack() { printf 'export default "%s";\n' "$(base64 -i "$1" | tr -d '\n')" > "$2"; }
pack models/resia-wallet-small.glb "$work/wallet.js"
pack models/phone-small.glb "$work/phone.js"
cp app.js "$work/app.js"
modules="${NODE_MODULES:-$PWD/node_modules}"
NODE_PATH="$modules" "$modules/.bin/esbuild" "$work/app.js" --bundle --minify --format=iife --legal-comments=none --outfile="$work/bundle.js" --log-level=warning
python3 - "$work/bundle.js" <<'P'
import sys
page = open("page.html", encoding="utf-8").read()
code = open(sys.argv[1], encoding="utf-8").read().replace("</script", "<\\/script")
before, after = page.split('<script type="module" src="app.js"></script>')
open("../index.html", "w", encoding="utf-8").write(before + "<script>" + code + "</script>" + after)
P
ls -la ../index.html
