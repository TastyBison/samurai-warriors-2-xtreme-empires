"""Produce complete, paginated two-angle weapon sheets for visual identification."""
from pathlib import Path
from PIL import Image, ImageDraw
from sw4_archive import Archive, SOURCE
from g1m_geometry import meshes
from preview_models import preview


def main():
    archive = Archive(SOURCE/'LINKDATA_1ST.BIN')
    for page, begin in enumerate(range(2876, 3143, 48)):
        indices = list(range(begin, min(begin+48, 3143)))
        out = Image.new('RGB', (1200, ((len(indices)+3)//4)*190), 'white')
        draw = ImageDraw.Draw(out)
        for n, index in enumerate(indices):
            parts = meshes(archive.get(index))
            for view, axes in enumerate(([0,1,2], [0,2,1])):
                try:
                    posed = [dict(p, positions=p['positions'][:,axes]) for p in parts]
                    out.paste(preview(posed, 300, 85), (n%4*300, n//4*190+view*85))
                except ValueError:
                    pass
            draw.text((n%4*300+5, n//4*190+172), str(index), fill='black')
        path = Path(__file__).parent/f'weapon-review-{page}.png'
        out.save(path)
        print(path, flush=True)


if __name__ == '__main__':
    main()
