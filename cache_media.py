"""Check cached images and restore missing screen copies from their cited originals."""
import argparse
import io
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def restore(item, path):
    from PIL import Image, ImageOps

    request = Request(item["original"], headers={"User-Agent": "LongStoryShort-Chuvashia/1.0 (github.com/SherVonemes/long-story-short)"})
    with urlopen(request, timeout=100) as response:
        original = response.read()
    if "page" in item:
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
    image.thumbnail((2200, 2200))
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
