from pathlib import Path
import base64
root=Path(__file__).resolve().parents[1]
html=(root/'src/index.html').read_bytes().replace(b'___VIDEO___',base64.b64encode((root/'work/preview.mp4').read_bytes()))
(root/'deliver/Flight_Review.html').write_bytes(html)
