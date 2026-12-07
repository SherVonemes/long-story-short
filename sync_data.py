"""Validate the editorial catalog and build the offline bundle and CSV."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


def index(records):
    result = {row["id"]: row for row in records}
    if len(result) != len(records):
        raise ValueError("Повторяющийся идентификатор")
    return result


def main():
    series, sources, stories, media = map(read, ("data", "sources", "stories", "media"))
    refs, indicators = index(sources), index(series)
    index(stories)
    for story in stories:
        for key in [story["cover"], *story["media"]]:
            if key not in media:
                raise ValueError(key)
        if story["chart"] not in indicators or set(story["sources"]) - refs.keys():
            raise ValueError(story["id"])
    for item in media.values():
        if not (ROOT / item["local"]).is_file():
            raise FileNotFoundError(item["local"])
    rows = []
    for metric in series:
        for point in metric["points"]:
            source = refs[point["source"]]
            rows.append([metric["id"], metric["group"], point["period"], point.get("label", ""),
                         metric["title"], str(point["value"]).replace(".", ","), metric["unit"],
                         metric["territory"], source["title"], source["url"], metric["method"]])
    with (ROOT / "data.csv").open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output, delimiter=";")
        writer.writerow(["ID", "Раздел", "Период", "Категория", "Показатель", "Значение",
                         "Единица", "Территория", "Источник", "URL", "Методика"])
        writer.writerows(rows)
    catalog = dict(series=series, stories=stories, sources=sources, media=media)
    (ROOT / "assets/catalog.js").write_text(
        "window.CHUVASHIA=" + json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    print(f"{len(stories)} историй, {len(series)} показателей, {len(rows)} наблюдений, "
          f"{len(sources)} публикаций, {len(media)} иллюстрации.")


if __name__ == "__main__":
    main()
