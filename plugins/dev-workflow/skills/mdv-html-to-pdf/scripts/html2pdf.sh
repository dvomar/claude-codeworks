#!/usr/bin/env bash
# html2pdf — render an HTML file to PDF via headless Chrome (macOS).
#
# Usage: html2pdf [--divide] [--width N] <input.html> [output.pdf]
#
#   (default)   ONE long single page that mirrors the HTML — no A4 pagination,
#               no page-break white gaps. Drives Chrome via the DevTools
#               Protocol: renders at a fixed width, measures the exact print
#               content height, and emits a single page of that height.
#   --divide    Classic A4 multi-page pagination. The document's own print CSS
#               decides the breaks; one safe rule (never split a table row) is
#               injected. Use for documents meant to be printed on paper.
#   --width N   Layout width in CSS px for long mode (default 920).
#
# Keeps page styling (the HTML should set `print-color-adjust:exact`) and strips
# Chrome's default header/footer. The original file is never modified.
#
# Long mode needs Node.js (for the DevTools-Protocol driver). If Node or its
# WebSocket support is unavailable, it falls back to --divide with a warning.

set -euo pipefail

# --- parse args (bash 3.2 safe: no arrays) ---
MODE="long"
WIDTH="920"
IN=""
OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --divide) MODE="divide" ;;
    --long)   MODE="long" ;;
    --width)  shift; WIDTH="${1:?--width needs a value}" ;;
    --width=*) WIDTH="${1#*=}" ;;
    -*) echo "html2pdf: unknown option: $1" >&2; exit 2 ;;
    *) if [ -z "$IN" ]; then IN="$1"; elif [ -z "$OUT" ]; then OUT="$1"; fi ;;
  esac
  shift
done

# --- locate a Chromium-based browser ---
CHROME=""
for p in \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary" \
  "/Applications/Chromium.app/Contents/MacOS/Chromium" \
  "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" \
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"; do
  if [ -x "$p" ]; then CHROME="$p"; break; fi
done
if [ -z "$CHROME" ]; then
  echo "Error: no Chrome/Chromium found in /Applications. Install Google Chrome." >&2
  exit 1
fi

# --- resolve input / output ---
if [ -z "$IN" ]; then
  echo "Usage: html2pdf [--divide] [--width N] <input.html> [output.pdf]" >&2
  exit 2
fi
if [ ! -f "$IN" ]; then
  echo "Error: input HTML not found: $IN" >&2
  exit 1
fi
IN="$(cd "$(dirname "$IN")" && pwd)/$(basename "$IN")"   # absolute
[ -z "$OUT" ] && OUT="${IN%.html}.pdf"

# ---------------------------------------------------------------------------
render_divide() {
  # Classic A4 pagination. Inject one universally-safe rule (never split a
  # table row); the document's own print CSS decides everything else.
  local TMP
  TMP="$(dirname "$IN")/.$(basename "$IN").h2p-tmp.html"
  trap 'rm -f "${TMP:-}"' RETURN
  local INJECT='<style>@media print{tr{break-inside:avoid!important;page-break-inside:avoid!important}}</style>'
  if grep -q '</head>' "$IN"; then
    awk -v ins="$INJECT" '{ if (index($0,"</head>") && !d){ print ins; d=1 } print }' "$IN" > "$TMP"
  else
    cp "$IN" "$TMP"
    printf '%s\n' "$INJECT" >> "$TMP"
  fi
  "$CHROME" \
    --headless=new --disable-gpu --no-pdf-header-footer \
    --virtual-time-budget=3000 \
    --print-to-pdf="$OUT" \
    "file://$TMP" 2>/dev/null
  echo "PDF written: $OUT  (A4 paginated)"
}

# ---------------------------------------------------------------------------
render_long() {
  # Detect Node + WebSocket support (Node 21+ has it global; Node 20 needs the flag).
  local NODE_WS=""
  if ! command -v node >/dev/null 2>&1; then
    echo "html2pdf: Node.js not found — falling back to --divide." >&2
    render_divide; return
  fi
  if node -e 'process.exit(typeof WebSocket==="function"?0:1)' 2>/dev/null; then
    NODE_WS=""
  elif node --experimental-websocket -e 'process.exit(typeof WebSocket==="function"?0:1)' 2>/dev/null; then
    NODE_WS="--experimental-websocket"
  else
    echo "html2pdf: Node lacks WebSocket support — falling back to --divide." >&2
    render_divide; return
  fi

  local PROFILE NODESCRIPT PORT CPID
  PROFILE="$(mktemp -d "${TMPDIR:-/tmp}/h2p-profile.XXXXXX")"
  NODESCRIPT="$(mktemp "${TMPDIR:-/tmp}/h2p-cdp.XXXXXX").mjs"
  trap 'rm -rf "${PROFILE:-}" "${NODESCRIPT:-}"; [ -n "${CPID:-}" ] && kill "$CPID" 2>/dev/null || true' RETURN

  cat > "$NODESCRIPT" <<'NODEEOF'
// Render an HTML file to a SINGLE long PDF page via the Chrome DevTools Protocol.
import fs from 'node:fs';
const [,, inPath, outPath, widthArg, portArg] = process.argv;
const WIDTH = parseInt(widthArg || '920', 10);
const PORT = parseInt(portArg || '9333', 10);
const fileUrl = 'file://' + inPath;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

function rpc(ws, idRef, method, params, sessionId) {
  return new Promise((resolve, reject) => {
    const id = ++idRef.n;
    const onMsg = (ev) => {
      let m; try { m = JSON.parse(ev.data); } catch { return; }
      if (m.id === id) {
        ws.removeEventListener('message', onMsg);
        if (m.error) reject(new Error(method + ': ' + JSON.stringify(m.error)));
        else resolve(m.result);
      }
    };
    ws.addEventListener('message', onMsg);
    ws.send(JSON.stringify(sessionId ? { id, method, params, sessionId } : { id, method, params }));
  });
}
function waitEvent(ws, method, sessionId) {
  return new Promise((resolve) => {
    const onMsg = (ev) => {
      let m; try { m = JSON.parse(ev.data); } catch { return; }
      if (m.method === method && (!sessionId || m.sessionId === sessionId)) {
        ws.removeEventListener('message', onMsg); resolve(m.params);
      }
    };
    ws.addEventListener('message', onMsg);
  });
}

const { webSocketDebuggerUrl } = await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json();
const ws = new WebSocket(webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.addEventListener('open', res); ws.addEventListener('error', rej); });
const idRef = { n: 0 };

const { targetId } = await rpc(ws, idRef, 'Target.createTarget', { url: 'about:blank' });
const { sessionId } = await rpc(ws, idRef, 'Target.attachToTarget', { targetId, flatten: true });
await rpc(ws, idRef, 'Page.enable', {}, sessionId);
await rpc(ws, idRef, 'Emulation.setDeviceMetricsOverride',
  { width: WIDTH, height: 1200, deviceScaleFactor: 1, mobile: false, screenWidth: WIDTH, screenHeight: 1200 }, sessionId);
await rpc(ws, idRef, 'Emulation.setEmulatedMedia', { media: 'print' }, sessionId);

const loaded = waitEvent(ws, 'Page.loadEventFired', sessionId);
await rpc(ws, idRef, 'Page.navigate', { url: fileUrl }, sessionId);
await loaded;
// Neutralize forced page breaks so the document stays one continuous page.
await rpc(ws, idRef, 'Runtime.evaluate', {
  expression: "(function(){var s=document.createElement('style');s.textContent='@media print{*{break-before:auto!important;break-after:auto!important;page-break-before:auto!important;page-break-after:auto!important}}';document.head.appendChild(s);})()"
}, sessionId);
await sleep(700); // let fonts/layout settle

const metrics = await rpc(ws, idRef, 'Page.getLayoutMetrics', {}, sessionId);
const cs = metrics.cssContentSize || metrics.contentSize;
const cssW = Math.ceil(cs.width);
const cssH = Math.ceil(cs.height) + 2; // safety against rounding overflow

const pdf = await rpc(ws, idRef, 'Page.printToPDF', {
  printBackground: true,
  paperWidth: cssW / 96, paperHeight: cssH / 96,
  marginTop: 0, marginBottom: 0, marginLeft: 0, marginRight: 0,
  preferCSSPageSize: false, scale: 1,
}, sessionId);

fs.writeFileSync(outPath, Buffer.from(pdf.data, 'base64'));
console.log(cssW + 'x' + cssH);
await rpc(ws, idRef, 'Target.closeTarget', { targetId });
ws.close();
process.exit(0);
NODEEOF

  # Pick a free-ish port and launch a throwaway headless Chrome with debugging.
  PORT=$(( 9300 + (RANDOM % 600) ))
  "$CHROME" --headless=new --disable-gpu --no-first-run --no-default-browser-check \
    --remote-debugging-port="$PORT" --user-data-dir="$PROFILE" about:blank >/dev/null 2>&1 &
  CPID=$!

  local up="" i=0
  while [ $i -lt 40 ]; do
    if curl -s "http://127.0.0.1:$PORT/json/version" >/dev/null 2>&1; then up=1; break; fi
    sleep 0.25; i=$((i+1))
  done
  if [ -z "$up" ]; then
    echo "html2pdf: Chrome debug endpoint did not come up — falling back to --divide." >&2
    kill "$CPID" 2>/dev/null || true; CPID=""
    render_divide; return
  fi

  local DIMS
  if DIMS="$(node $NODE_WS "$NODESCRIPT" "$IN" "$OUT" "$WIDTH" "$PORT" 2>/dev/null)"; then
    echo "PDF written: $OUT  (single long page ${DIMS}px)"
  else
    echo "html2pdf: long render failed — falling back to --divide." >&2
    render_divide; return
  fi
}

# ---------------------------------------------------------------------------
if [ "$MODE" = "divide" ]; then
  render_divide
else
  render_long
fi
