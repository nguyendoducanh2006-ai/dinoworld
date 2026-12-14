"""Summarize open-world client surveys. Pass one or more survey_*.csv files."""
import csv
import sys
from collections import Counter
from pathlib import Path

def inside(row):
    return int(row["x"])**2 + int(row["z"])**2 <= 96**2

def census(path):
    with path.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for zone, name in enumerate(("cycad_lowlands", "mammoth_steppe")):
        seen, current, departed, events = {}, {}, set(), Counter()
        for row in rows:
            if row["world"] != str(zone) or row["kind"] == "V":
                continue
            uid, event = row["uuid"], row["event"]
            if event == "count":
                active = [r for key, r in current.items()
                          if int(r["age"]) > int(seen.get(key, {}).get("age", 0))]
                diets = Counter(r["diet"] for r in active)
                yield [path.stem, name, row["t"], len(current), len(active),
                       diets["carnivore"], diets["herbivore"], diets["piscivore"],
                       len(seen.keys()-current.keys()-departed),
                       *[events[k] for k in EVENT_KEYS]]
                seen, current, departed, events = current, {}, set(), Counter()
                continue
            if event in ("death", "leave"):
                departed.add(uid)
            if not inside(row):
                continue
            if event == "sample":
                current[uid] = row
            elif event == "join":
                events[row["extra"]] += 1
            elif event == "leave" and row["extra"] != "KILLED":
                events["discarded" if row["extra"] == "DISCARDED" else "other_leave"] += 1
            elif event == "death":
                cause = row["extra"].split("|")[0]
                if cause == "starve":
                    events["needs"] += 1
                    if int(row["water"]) == 0:
                        events["zero_water"] += 1
                else:
                    events["mob" if cause == "mob" else "other_death"] += 1
            elif event == "reload":
                events["reload"] += 1

EVENT_KEYS = ["CHUNK_GENERATION", "NATURAL", "reload", "discarded", "other_leave",
              "mob", "needs", "zero_water", "other_death"]

def deaths(path):
    with path.open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["event"] != "death" or row["kind"] == "V" or not inside(row):
                continue
            site = ("cycad_lowlands", "mammoth_steppe")[int(row["world"])]
            cause, _, killer = row["extra"].partition("|")
            yield [path.stem, site, row["t"], row["species"], row["diet"],
                   cause, killer, row["hunger"], row["water"]]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    args = sys.argv[1:]
    if args[:1] == ["--deaths"]:
        writer.writerow(["survey", "site", "tick", "species", "diet", "cause", "killer", "hunger", "water"])
        for filename in args[1:]:
            writer.writerows(deaths(Path(filename)))
    else:
        writer.writerow(["survey", "site", "tick", "present", "active", "carnivore",
                         "herbivore", "piscivore", "left_radius", *EVENT_KEYS])
        for filename in args:
            writer.writerows(census(Path(filename)))
