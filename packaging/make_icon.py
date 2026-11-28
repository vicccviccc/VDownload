"""Ícone original do VDownload em diferentes resoluções."""
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parent.parent
out = root / 'build'
out.mkdir(exist_ok=True)
image = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((8, 8, 248, 248), radius=55, fill='#DDA5F5')
draw.polygon([(48, 60), (92, 60), (128, 152), (164, 60), (208, 60),
              (148, 196), (108, 196)], fill='#11131B')
image.save(out / 'vdownload.ico', sizes=[(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)])
