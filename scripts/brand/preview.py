"""Render PNG icons and a preview board from the SVGs written by build_logo.py.

Usage (from this folder, after build_logo.py):  python3 preview.py OUT_DIR
"""
import sys, os
os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")
import cairosvg, io
from PIL import Image, ImageDraw
png = lambda f, w, h=None: Image.open(io.BytesIO(cairosvg.svg2png(url=f'{f}', output_width=w, output_height=h or w))).convert('RGBA')
for name, size in (('apple-touch-icon.png',180),('icon-192.png',192),('icon-512.png',512)):
    png('homepick-app-icon.svg', size).save(f'{name}')
png('favicon.svg', 64).save('favicon.ico', sizes=[(16,16),(32,32),(48,48),(64,64)])
W,H = 1600, 900
b = Image.new('RGBA',(W,H),'#fcfbf6'); d = ImageDraw.Draw(b)
d.rectangle([0,450,W,H], fill='#1c3326')
lg = Image.open(io.BytesIO(cairosvg.svg2png(url='homepick-logo.svg', output_width=900))).convert('RGBA'); b.alpha_composite(lg,(110,(450-lg.height)//2))
rv = Image.open(io.BytesIO(cairosvg.svg2png(url='homepick-logo-reverse.svg', output_width=900))).convert('RGBA'); b.alpha_composite(rv,(110,450+(450-rv.height)//2))
b.alpha_composite(png('homepick-mark.svg', 280),(1200,85))
x = 1150
for s in (16, 32, 64, 128):
    b.alpha_composite(png('favicon.svg', s),(x, 450+(450-s)//2)); x += s + 30
b.convert('RGB').save('homepick-logo-preview.png')
