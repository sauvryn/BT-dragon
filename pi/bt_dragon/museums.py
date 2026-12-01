"""
Museums: halls of wonder. "NEW MUSEUM! SCIENCE MUSEUM!"  /  "HALL OF WONDER! SCIENCE MUSEUM!"

The same rules as libraries (libraries.py), with their own Developer Tools knobs:

Where they come from: OpenStreetMap. The first time Harald enters a realm (a ~1 km square), he
asks Overpass for the museums in it (plus a margin): everything tagged tourism=museum with a
name, as a point (its middle, if it's drawn as a building). Each realm is asked about once (and
again after half a year).

Which count: named ones, not marked private. Commercial art galleries (tourism=gallery, shops
that sell art) aren't included; an art museum is tagged a museum and is.

Being there: within 60 m of its point (Developer Tools → Detection: "Museums: count a visit
within"). The first time ever: "NEW MUSEUM!", Conquest points and XP. Each later day you pass:
"HALL OF WONDER!" (once a day). Every visit, once per museum per day, earns a scroll, like a
library.

Museums that are also famous places (the Science Museum, say) are announced once, in the
museum's words: both are recorded as seen, and both earn their Conquest points. Matched by
Wikidata ID, or failing that by the same name within 200 m.

Privacy: each request tells Overpass roughly which square kilometer you're in. Nothing else is
sent. Switch it off with  museums = false  under [sky] in bt-dragon.toml.
"""
from .libraries import Spots

TAG = '["tourism"="museum"]'


class Museums(Spots):
    table, tag, reach_key, noun = "museums", TAG, "museum_m", "museum"
    words = r"the|museum|museums|gallery|galleries|of|and"
    hint = r"museum|galler"
