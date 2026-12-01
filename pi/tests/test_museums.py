"""Museums (halls of wonder): the same rules as libraries. Parsed from OpenStreetMap
(tourism=museum); "NEW MUSEUM!" the first time, "HALL OF WONDER!" another day, once a day each;
a scroll every visit; a museum that's also a famous place is announced once, in the museum's
words; Conquest points, achievements (ᛗ), the Den list, the map, the recap, Forget my map."""
import asyncio
import os
import tempfile
import time

from bt_dragon import achievements as ach, config, conquest, libraries, museums, tuning
from bt_dragon.app import Dragon

LAT, LON = 51.4967, -0.1764          # (London)
OSM = {"elements": [
    {"type": "node", "id": 1, "lat": LAT, "lon": LON, "tags": {"tourism": "museum", "name": "Town Museum"}},
    {"type": "way", "id": 2, "center": {"lat": LAT + 0.01, "lon": LON}, "tags": {"tourism": "museum",
     "name": "Natural History Museum", "wikidata": "Q309388"}},
    {"type": "way", "id": 3, "center": {"lat": LAT, "lon": LON + 0.01}, "tags": {"tourism": "museum",
     "name": "Private Collection", "access": "private"}},
    {"type": "relation", "id": 5, "center": {"lat": LAT - 0.01, "lon": LON}, "tags": {"tourism": "museum",
     "name": "Canal Museum"}}]}
mus = libraries.parse(OSM)
assert [b["name"] for b in mus] == ["Town Museum", "Natural History Museum", "Canal Museum"]
assert libraries.query(1, 2, 3, 4, museums.TAG).count('["tourism"="museum"]["name"]') == 1
# matching a landmark by name: a gallery too, but not a library or a church
M = museums.Museums
assert libraries.same_place({"name": "National Gallery", "lat": LAT, "lon": LON, "qid": ""},
                            {"qid": "Q9", "title": "The National Gallery", "lat": LAT, "lon": LON}, M.words, M.hint)
assert libraries.same_place({"name": "Museum of the Moon", "lat": LAT, "lon": LON, "qid": ""},
                            {"qid": "Q9", "title": "Moon Museum", "lat": LAT, "lon": LON}, M.words, M.hint)
assert not libraries.same_place({"name": "Canal Museum", "lat": LAT, "lon": LON, "qid": ""},
                                {"qid": "Q9", "title": "Canal Church", "lat": LAT, "lon": LON}, M.words, M.hint)

cfg = config.load(None)
cfg["data_dir"] = tempfile.mkdtemp()
app = Dragon(cfg, simulate=True, out_dir=tempfile.mkdtemp())
app.store.put("explore_unlocked", True)
app.store.save_museums("r", mus, time.time())
app.libraries.wanted = lambda fix: None          # (no internet here)
app.museums.wanted = lambda fix: None
app.landmarks.wanted = lambda fix: None
app.store.save_landmarks("r", [{"qid": "Q309388", "title": "Natural History Museum, London", "lat": LAT + 0.01,
                                "lon": LON, "langs": 40}], time.time())
said, adv = [], []
app.pet.say = lambda text, mood=None, seconds=20, speak=True: said.append(text if isinstance(text, str) else text[0])
app.dot.adventure = lambda kind, **k: adv.append((kind, k))


def at(lat, lon):
    said.clear()
    app._look_around({"lat": lat, "lon": lon, "ts": time.time(), "acc": 8})
    return list(said)


# the first time: NEW MUSEUM, points, XP, a scroll
xp0, sc0 = app.pet.xp, app.pet.scrolls
s0 = conquest.score(app.store, tuning.get("landmark_langs"))
assert at(LAT, LON + 30 / 69300) == ["NEW MUSEUM! TOWN MUSEUM!"]
assert app.pet.xp - xp0 == tuning.get("museum_xp") == 10
assert app.pet.scrolls - sc0 == 1
assert conquest.score(app.store, tuning.get("landmark_langs")) - s0 == tuning.get("conquest_museum") == 75
assert adv[-1] == ("museum", {"name": "Town Museum", "first": True})
assert at(LAT, LON) == [] and app.pet.scrolls - sc0 == 1                 # once a day: no second scroll
assert tuning.get("museum_m") == 60
assert at(LAT, LON + 120 / 69300) == []
# another day: HALL OF WONDER, and another scroll
app.museums.today = set()
app.museums._day = "2000-01-01"
assert at(LAT, LON) == ["HALL OF WONDER! TOWN MUSEUM!"]
assert app.pet.scrolls - sc0 == 2

# the famous museum: once, from the landmark's distance, in the museum's words, counting for both
s1 = conquest.score(app.store, tuning.get("landmark_langs"))
got = at(LAT + 0.01 - 200 / 111320, LON)
assert got[0] == "NEW MUSEUM! NATURAL HISTORY MUSEUM!" and not any(g.startswith("LOOK!") for g in got), got
assert conquest.score(app.store, tuning.get("landmark_langs")) - s1 == 75 + tuning.get("conquest_landmark")
assert at(LAT + 0.01, LON) == []

# the command, the map, achievements, the recap, places seen today
lines = asyncio.run(app.command("MUSEUMS"))
assert any(l.split("|")[1] == "Town Museum" and int(l.split("|")[2]) > 0 for l in lines if "|" in l)
assert any(l.split("|")[1] == "Canal Museum" and l.split("|")[2] == "0" for l in lines if "|" in l)
m = app.map_data()
assert {b["name"]: b["seen"] for b in m["museums"]} == {"Town Museum": True, "Natural History Museum": True,
                                                        "Canal Museum": False}
achs = {a["id"]: a for a in app.achievement_list(fresh=True)}
assert achs["m-all"]["n"] == 2 and achs["m-all"]["section"] == "museums" and achs["m-again"]["n"] == 1
assert dict((s[0], s[2]) for s in ach.SECTIONS)["museums"] == "ᛗ"
assert app.store.places_seen_since(0) >= 2
from bt_dragon import dot as dotmod
events = [{"kind": "museum", "text": f"{app.pet.name} found a new hall of wonder: Town Museum! +75 Conquest points.", "ts": 0},
          {"kind": "museum", "text": f"{app.pet.name} visited a hall of wonder: Canal Museum", "ts": 0}]
rec = dotmod.build_recap(app.pet.name, events, 0, 0, 3600)
assert "We explored halls of wonder: Town Museum and Canal Museum!" in rec, rec
# a library is still a library alongside
assert app.libraries.table == "libraries" and app.museums.table == "museums"
# forgetting the map forgets them too
asyncio.run(app.command("FORGETMAP"))
assert not any(b["first_seen"] for b in app.store.museums_list())
here = os.path.dirname(__file__)
den = open(os.path.join(here, "..", "bt_dragon", "den.html"), encoding="utf-8").read()
assert "cmd('MUSEUMS')" in den and 'id="muList"' in den
mp = open(os.path.join(here, "..", "bt_dragon", "map.html"), encoding="utf-8").read()
assert "data.museums" in mp
print("museums ok")
