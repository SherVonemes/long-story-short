"""Check cached images and restore missing screen copies from their cited originals."""
import argparse
import io
import json
import math
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def download(url):
    request = Request(url, headers={"User-Agent": "LongStoryShort-Chuvashia/1.0 (github.com/SherVonemes/long-story-short)"})
    with urlopen(request, timeout=100) as response:
        return response.read()


def zoom_image(url, metadata, level):
    from PIL import Image

    descriptor = ET.fromstring(metadata)
    size = descriptor.find("{*}Size")
    width, height = int(size.get("Width")), int(size.get("Height"))
    factor = 2 ** (math.ceil(math.log2(max(width, height))) - level)
    width, height = math.ceil(width / factor), math.ceil(height / factor)
    step, overlap = int(descriptor.get("TileSize")), int(descriptor.get("Overlap"))
    base = url.rsplit(".", 1)[0] + f"_files/{level}/"
    image = Image.new("RGB", (width, height))
    for y in range(0, height, step):
        for x in range(0, width, step):
            tile = Image.open(io.BytesIO(download(f"{base}{x//step}_{y//step}.{descriptor.get('Format')}")))
            left, top = overlap if x else 0, overlap if y else 0
            image.paste(tile.crop((left, top, left + min(step, width-x), top + min(step, height-y))), (x, y))
    return image


def restore(item, path):
    from PIL import Image, ImageOps

    original = download(item["original"])
    if "derivedMap" in item:
        from draw_maps import render
        image = render(item["derivedMap"], original)
    elif "tileLevel" in item:
        image = zoom_image(item["original"], original, item["tileLevel"])
    elif item["original"].lower().endswith(".svg"):
        import fitz
        with fitz.open(stream=original, filetype="svg") as doc:
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(1.4, 1.4), alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    elif "page" in item:
        import fitz
        with fitz.open(stream=original, filetype="pdf") as doc:
            page = doc[item["page"] - 1]
            area = page.rect
            if item.get("crop") == "masthead":
                area.y1 = area.y0 + area.height * 0.32
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=area, alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    else:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(original))).convert("RGB")
    if "cropBox" in item:
        image = image.crop(item["cropBox"])
    image.thumbnail((2600, 2600) if item["kind"] == "Карта" else (2200, 2200))
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    image.save(temporary, format="WEBP", quality=86, method=5)
    temporary.replace(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--refresh", action="store_true", help="Заново загрузить оригиналы")
    args = cli.parse_args()
    items = json.loads((ROOT / "media.json").read_text(encoding="utf-8"))
    for item in items.values():
        path = ROOT / item["local"]
        if not args.refresh and path.exists():
            with path.open("rb") as cached:
                head = cached.read(12)
            if head[:4] == b"RIFF" and head[8:] == b"WEBP":
                continue
        restore(item, path)
        time.sleep(1)
    print(f"Локальные иллюстрации готовы: {len(items)}.")


if __name__ == "__main__":
    main()
