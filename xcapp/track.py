"""Track bests: each athlete's best 800 m, 1600 m and 3200 m, from meets and time trials alike, for the latest track
season they ran one in ("2027 Track", analysis.season_for) and all-time. A result counts at a distance within 0.5%
(so a full mile is not a 1600)."""
from __future__ import annotations

import datetime as dt

from . import analysis as A
from .models import RaceResult

EVENTS = {"800 m": 800.0, "1600 m": 1600.0, "3200 m": 3200.0}


def event_for(meters: float) -> str | None:
    return next((e for e, d in EVENTS.items() if abs(meters - d) <= d * 0.005), None)


def bests(races: list[RaceResult], trials: list[dict]) -> dict | None:
    """From an athlete's meet results and time trials (time_trials.for_athlete), which their pages load anyway:
    {"season": "2027 Track", "rows": [{"event", "sb", "pr"}]} where sb and pr are {"time", "date", "where"} or None;
    None when they have no result at these distances in any track season."""
    found: list[tuple[str, float, dt.date, str]] = []          # (event, time, date, where)
    for r in races:
        e = event_for(r.distance_m)
        if e and r.time_s:
            found.append((e, r.time_s, r.date, r.meet))
    for x in trials:
        t, r = x["trial"], x["r"]
        e = event_for(t.distance_m)
        if e and r.time_s:
            found.append((e, r.time_s, t.date, t.name or "Time trial"))
    found = [x for x in found if A.season_for(x[2]).endswith(" Track")]
    if not found:
        return None
    season = A.season_for(max(x[2] for x in found))

    def best(rows):
        b = min(rows, key=lambda x: (x[1], x[2]), default=None)
        return {"time": b[1], "date": b[2], "where": b[3]} if b else None

    rows = []
    for e in EVENTS:
        mine = [x for x in found if x[0] == e]
        if mine:
            rows.append({"event": e, "sb": best([x for x in mine if A.season_for(x[2]) == season]), "pr": best(mine)})
    return {"season": season, "rows": rows}
