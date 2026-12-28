"""Assemble the single-file offline export page."""
from pathlib import Path
import base64
tools = Path(__file__).resolve().parent
html = (tools/'export.html.in').read_text()
html = html.replace('@@IMAGE@@',base64.b64encode((tools/'thumb.jpg').read_bytes()).decode())
for token, file in [('READER','vpk.js'),('ROSTER','../source/roster.json'),('PATHS','roster.js')]:
    html = html.replace('@@'+token+'@@',(tools/file).read_text())
(tools.parent/'exporters'/'Export Deadlock Heroes v2.html').write_text(html)
