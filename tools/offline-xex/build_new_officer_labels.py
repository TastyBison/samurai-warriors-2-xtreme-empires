"""Build private menu artwork from the locally installed matching typeface.

Stock labels are Arial Rounded-style baked images, horizontally condensed to
about 80%, with 22-unit capitals, in 184x42 crops of a linear BC3 G1TG0040.
No font file or stock texture is embedded in the generated mod asset.
"""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import struct
import json
import unicodedata
import numpy as np
from inspect_ui_archive import OUT, ROOT, texture

NAMES = ['Keiji Maeda', 'Mitsuhide Akechi', 'Kenshin Uesugi', 'Oichi',
         'Shingen Takeda', 'Ieyasu Tokugawa', 'Yoshihiro Shimazu', 'Kotarō Fūma']
STYLES = [1, 3, 4, 5, 8, 16, 20, 24]
FONT_PATH = Path('C:/Windows/Fonts/ARLRDBD.TTF')

def caption(text):
    font = ImageFont.truetype(str(FONT_PATH), 120)
    plain = ''.join(c for c in unicodedata.normalize('NFD', text) if not unicodedata.combining(c))
    bounds = font.getbbox(plain)
    image = Image.new('L', (bounds[2] - bounds[0] + 4, bounds[3] - bounds[1]))
    draw = ImageDraw.Draw(image)
    draw.text((-bounds[0], -bounds[1]), plain, font=font, fill=255)
    # This Windows font lacks precomposed macrons. Add the short bar explicitly
    # rather than silently drawing its missing-character rectangle.
    for index, char in enumerate(text):
        if char in 'ōū':
            advance = font.getlength(plain[index])
            left = font.getlength(plain[:index]) - bounds[0] + advance * 0.2
            draw.rectangle((round(left), 30 - bounds[1], round(left + advance * 0.6),
                            33 - bounds[1]), fill=255)
    # Native short labels (Ina, Nene, Okuni) establish the horizontal factor;
    # long labels are compressed further to stay within the 184-unit crop.
    width = min(180, round(image.width * 0.2))
    image = image.resize((width, round(image.height * 0.25)), Image.Resampling.LANCZOS)
    result = Image.new('RGBA', (184, 42), (57, 48, 49, 0))
    glyphs = Image.new('RGBA', image.size, (57, 48, 49, 255))
    glyphs.putalpha(image)
    result.alpha_composite(glyphs, ((184 - width) // 2, 11))
    return result

def bc3(image):
    pixels = np.array(image)
    out = bytearray()
    for y in range(0, image.height, 4):
        for x in range(0, image.width, 4):
            alpha = [int(a) for a in pixels[y:y + 4, x:x + 4, 3].flatten()]
            a0, a1 = max(alpha), min(alpha)
            if a0 == a1:
                indices = 0
            else:
                palette = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
                indices = sum(min(range(8), key=lambda j: abs(a - palette[j])) << (i * 3)
                              for i, a in enumerate(alpha))
            out += bytes([a0, a1]) + indices.to_bytes(6, 'little')
            # Uniform stock text colour, quantized to the same RGB565 value.
            out += struct.pack('<HHI', 0x3986, 0x3986, 0)
    out[0::2], out[1::2] = out[1::2], out[0::2]
    return out

def build():
    OUT.mkdir(exist_ok=True)
    atlas = Image.new('RGBA', (256, 512), (57, 48, 49, 0))
    for slot, name in enumerate(NAMES):
        atlas.alpha_composite(caption(name), (0, slot * 42))
    data = bc3(atlas)
    g1t = (b'G1TG0040' + struct.pack('>4I', len(data) + 36, 24, 1, 2) +
           struct.pack('>I', 4) + bytes.fromhex('01 08 89 00 11 11 10 00') + data)
    tl = struct.pack('>6I', 0x33B59, 1, 16, 0, 2, len(g1t)) + bytes(8) + g1t
    destination = ROOT / 'empires-rex10/gpu-new-officer-weapons/mods/new-officer-labels.tl'
    # Write a staging copy only; deployment is done after checking the client.
    (OUT / 'new-officer-labels.tl').write_bytes(tl)
    decoded = texture(tl, 0)
    error = float(np.mean(np.abs(np.array(decoded.getchannel('A'), dtype=float) -
                                 np.array(atlas.getchannel('A'), dtype=float))))
    assert error < 3, error
    # Verify packaging and the exact payload through the independent BC3 reader.
    assert decoded.size == (256, 512)
    assert all(decoded.crop((0, i * 42, 184, (i + 1) * 42)).getbbox() for i in range(8))
    decoded.save(OUT / 'new-officer-labels-decoded.png')
    strip = texture((OUT / '128.bin').read_bytes(), 39)
    preview = Image.new('RGBA', (184 * 3, 42 * 11), '#deddd0')
    for column, rows in enumerate([
        [strip.crop((0, row * 42, 184, (row + 1) * 42)) for row in [3, 4, 5, 6, 7, 9, 11, 14]],
        [decoded.crop((0, row * 42, 184, (row + 1) * 42)) for row in range(8)],
        [caption(name) for name in ['Yukimura Sanada', 'Nobunaga Oda', 'Magoichi Saika', 'Masamune Date', 'Hanzō Hattori', 'Hideyoshi Toyotomi', 'Mitsunari Ishida', 'Kanetsugu Naoe']]
    ]):
        for row, image in enumerate(rows):
            preview.alpha_composite(image, (column * 184, row * 42))
    preview.resize((1104, 924)).save(OUT / 'label-art-comparison.png')
    (OUT / 'label-art-verification.json').write_text(json.dumps({
        'font': str(FONT_PATH), 'styles': STYLES, 'names': NAMES,
        'width': 256, 'height': 512, 'frame': [184, 42],
        'alpha_mean_absolute_error': error, 'bytes': len(tl),
        'stock_comparison': 'left=original, middle=added, right=font reconstruction',
        'runtime_validation': 'pending', 'deployment_target': str(destination)
    }, indent=2))
    print(f'Built {len(tl)} bytes; BC3 decode alpha MAE {error:.3f}/255')

if __name__ == '__main__':
    build()
