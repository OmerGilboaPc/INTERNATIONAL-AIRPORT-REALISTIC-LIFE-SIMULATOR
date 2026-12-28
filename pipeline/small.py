"""Half size copies of every texture for phones and the Low preset.  python small.py"""
import glob, os
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/public/assets/'
def one(f):
    o = A + 'small/' + f[len(A):]; os.makedirs(os.path.dirname(o), exist_ok=True); im = Image.open(f); w, h = im.size
    if max(w, h) > 256: im = im.resize((max(1, w // 2), max(1, h // 2)), Image.LANCZOS)
    im.save(o, quality=84, method=6, exact=True); return os.path.getsize(o)
if __name__ == '__main__':
    F = [f for d in ('tex', 'ph', 'people') for f in glob.glob(A + d + '/**/*.webp', recursive=True)]
    with ProcessPoolExecutor(3) as ex: print(len(F), 'textures', round(sum(ex.map(one, F)) / 1e6, 1), 'MB')
