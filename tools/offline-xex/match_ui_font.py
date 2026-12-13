"""Compare installed fonts with actual baked UI labels, offline."""
from inspect_ui_archive import OUT, texture
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import numpy as np
import json

archive = (OUT / '128.bin').read_bytes()
strip = texture(archive, 39)
samples = [('Yukimura Sanada', 3), ('Nobunaga Oda', 4), ('Kanetsugu Naoe', 14)]
targets = []
for text, row in samples:
    alpha = strip.crop((0, row * 42, 184, (row + 1) * 42)).getchannel('A')
    alpha = alpha.crop(alpha.point(lambda x: 255 if x > 32 else 0).getbbox())
    targets.append((text, alpha.size, np.array(alpha, dtype=float) / 255))
scores = []
for path in Path('C:/Windows/Fonts').glob('*.ttf'):
    try:
        font = ImageFont.truetype(str(path), 96)
        errors = []
        for text, size, target in targets:
            bounds = font.getbbox(text)
            image = Image.new('L', (bounds[2] - bounds[0], bounds[3] - bounds[1]))
            ImageDraw.Draw(image).text((-bounds[0], -bounds[1]), text, font=font, fill=255)
            image = image.crop(image.getbbox()).resize(size, Image.Resampling.LANCZOS)
            errors.append(float(np.mean((np.array(image, dtype=float) / 255 - target) ** 2)))
        scores.append((sum(errors) / len(errors), path.name, font.getname()))
    except OSError:
        continue
scores.sort()
(OUT / 'font-comparison.json').write_text(json.dumps(scores, indent=2))
print(json.dumps(scores[:15], indent=2))
