#!/bin/bash
# Packs the 3D models, the code, page.css and page.html into one index.html that works offline.
# Run "npm install" once first, then "bash build.sh".
set -euo pipefail
cd "$(dirname "$0")"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
pack() { printf 'export default "%s";\n' "$(base64 -i "$1" | tr -d '\n')" > "$2"; }
pack models/resia-wallet-small.glb "$work/wallet.js"
pack models/phone-small.glb "$work/phone.js"
cp app.js look.js stops.js pointers.js play.js drag.js call.js "$work/"
modules="${NODE_MODULES:-$PWD/node_modules}"
NODE_PATH="$modules" "$modules/.bin/esbuild" "$work/app.js" --bundle --minify --format=iife --legal-comments=none --outfile="$work/bundle.js" --log-level=warning
python3 - "$work/bundle.js" <<'P'
import re, sys, urllib.parse
read = lambda name: open(name, encoding="utf-8").read()
logo = re.search(r"<svg.*?</svg>", read("logo.svg"), re.S).group()
plain_logo = re.sub(r'<title>.*?</title>| fill="#\w+"', "", logo)
page = read("page.html").replace("LOGO_ICON", urllib.parse.quote(logo)).replace("LOGO_SVG", plain_logo)
page = page.replace('<link rel="stylesheet" href="page.css">', "<style>\n" + read("page.css") + "</style>")
code = read(sys.argv[1]).replace("</script", "<\\/script")
before, after = page.split('<script type="module" src="app.js"></script>')
open("../index.html", "w", encoding="utf-8").write(before + "<script>" + code + "</script>" + after)
P
ls -la ../index.html
