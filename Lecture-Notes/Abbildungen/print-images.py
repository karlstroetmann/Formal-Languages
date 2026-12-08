"""Create the 300 dpi copies of the raster images for the print version.

KDP asks for images of at least 300 dpi, while the images in Abbildungen/ are kept
small for the online PDF.  This script reads every \\includegraphics of a JPEG or PNG
image in the chapters of formal-languages.tex, computes the width at which the image is
printed, and writes a copy that has 300 dpi at this width to print/Abbildungen/.  The
copies are scaled up with Lanczos interpolation; images that already have 300 dpi are not
copied.  In the print version, \\includegraphics takes the copy in print/ if it exists.

Run it in the directory Lecture-Notes:  python Abbildungen/print-images.py
"""

import math
import re
from pathlib import Path

from PIL import Image

DPI        = 300
TEXT_WIDTH = 17.0                 # width of the text block in cm (\textwidth)
TARGET_DIR = Path('print')


def printed_width_inch(options: str, image: Image.Image) -> float | None:
    """Return the printed width of an image in inches, given the options of \\includegraphics.

    The options give either the width (in cm, or as \\textwidth) or a scale factor that
    refers to the natural size of the image, which pdfTeX computes from the resolution stored
    in the image (72 dpi if there is none).
    """
    if m := re.search(r'width\s*=\s*([\d.]+)\s*cm', options):
        return float(m.group(1)) / 2.54
    if re.search(r'width\s*=\s*\\textwidth', options):
        return TEXT_WIDTH / 2.54
    if m := re.search(r'scale\s*=\s*([\d.]+)', options):
        dpi = image.info.get('dpi', (72, 72))[0] or 72
        return image.width / dpi * float(m.group(1))
    return None


def main() -> None:
    main_file = Path('formal-languages.tex').read_text(encoding='utf-8')
    chapters: list[str] = re.findall(r'^\\include\{([\w-]+)\}', main_file, re.M)
    sources   = [Path(f'{c}.tex') for c in chapters]
    pattern   = re.compile(r'\\includegraphics\*?(?:\[([^\]]*)\])?\{(Abbildungen/[^}]+\.(?:jpg|jpeg|png))\}')
    for source in sources:
        for m in pattern.finditer(source.read_text(encoding='utf-8')):
            options, name = m.group(1) or '', m.group(2)
            image = Image.open(name)
            width = printed_width_inch(options, image)
            if width is None:
                print(f'{name}: size not recognized in [{options}], skipped')
                continue
            dpi = image.width / width
            if dpi >= DPI:
                print(f'{name}: {dpi:.0f} dpi, no copy needed')
                continue
            factor = DPI / dpi
            size   = (math.ceil(image.width * factor), math.ceil(image.height * factor))
            mode   = 'RGBA' if image.mode in ('RGBA', 'LA') or 'transparency' in image.info else 'RGB'
            copy   = image.convert(mode).resize(size, Image.Resampling.LANCZOS)
            target = TARGET_DIR / name
            target.parent.mkdir(parents=True, exist_ok=True)
            # The stored resolution grows by the same factor, so that the natural size,
            # which matters for the option scale, stays the same.
            old_dpi = image.info.get('dpi', (72, 72))[0] or 72
            if target.suffix.lower() in ('.jpg', '.jpeg'):
                copy.save(target, quality=92, dpi=(old_dpi * factor, old_dpi * factor))
            else:
                copy.save(target, dpi=(old_dpi * factor, old_dpi * factor))
            print(f'{name}: {dpi:.0f} dpi -> {target} with {size[0]} x {size[1]} pixels')


if __name__ == '__main__':
    main()
