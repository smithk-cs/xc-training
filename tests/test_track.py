"""Track: 800 m, 1600 m and 3200 m bests from meets and time trials (track.py) on both athlete pages, and track results
(800 m included) counting toward VDOT like cross country races. Names are made up."""
import datetime as dt
import re

from fastapi.testclient import TestClient

from xcapp import analysis as A
from xcapp import time_trials as TT
from xcapp import track as TK
from xcapp.db import SessionLocal
from xcapp.models import Athlete, RaceResult, StaffUser, TimeTrial, TimeTrialResult
from xcapp.security import hash_password


def race(db, a, day, meters, secs, meet="Spring Invite"):
    db.add(RaceResult(athlete_id=a.id, meet=meet, date=day, race="Boys 1600", distance_m=meters, distance_label=f"{meters:g}m", time_s=secs))


def trial(db, a, day, meters, secs):
    t = TimeTrial(date=day, distance_value=meters, distance_unit="m", distance_m=meters)
    db.add(t)
    db.flush()
    db.add(TimeTrialResult(trial_id=t.id, athlete_id=a.id, time_s=secs))


def setup(db):
    a = Athlete(first_name="Sam", last_name="Lowry", gender="Boys", grade=11, group="Varsity", link_token="tok-sam")
    db.add(a)
    db.flush()
    race(db, a, dt.date(2026, 4, 18), 1600, 280.0)                     # 2026 Track
    race(db, a, dt.date(2027, 3, 14), 1600, 284.5)                     # 2027 Track: slower than last spring
    race(db, a, dt.date(2027, 4, 2), 800, 131.2)
    trial(db, a, dt.date(2027, 3, 1), 3200, 620.0)                     # a time trial counts too
    race(db, a, dt.date(2026, 10, 10), 3218.7, 600.0, meet="XC Invite")  # 2 miles in the fall: not a 3200, not track
    race(db, a, dt.date(2027, 4, 9), 1609.3, 270.0, meet="Mile Night")   # a full mile is not a 1600
    db.commit()
    return a


def test_bests(session):
    a = setup(session)
    assert TK.event_for(1600) == "1600 m" and TK.event_for(1609.3) is None and TK.event_for(805) is None
    b = TK.bests(session.query(RaceResult).filter_by(athlete_id=a.id).all(), TT.for_athlete(session, a.id))
    assert b["season"] == "2027 Track"
    rows = {r["event"]: r for r in b["rows"]}
    assert rows["1600 m"]["sb"]["time"] == 284.5 and rows["1600 m"]["pr"]["time"] == 280.0
    assert rows["800 m"]["sb"]["time"] == 131.2 and rows["3200 m"]["sb"]["where"] == "Time trial"
    other = Athlete(first_name="Ava", last_name="Quinn", gender="Girls", grade=9, group="JV", link_token="tok-ava")
    session.add(other)
    session.flush()
    assert TK.bests([], []) is None


def test_track_results_count_toward_vdot(session):
    a = setup(session)
    best = A.latest_races(session, dt.date(2027, 4, 1), dt.date(2027, 4, 5))[a.id]        # only the 800 in the window
    assert best[0] == A.vdot(800, 131.2) and "800" in best[1]


def test_pages(session):
    setup(session)
    session.add(StaffUser(username="coach1", role="coach", password_hash=hash_password("correct-horse-1")))
    session.commit()
    aid = session.query(Athlete).filter_by(first_name="Sam").one().id
    from xcapp.web import create_app
    app = create_app()
    mine = TestClient(app).get("/a/tok-sam").text
    assert "Track bests" in mine and "2027 Track" in mine and "4:44.5" in mine and "PR 4:40.0" in mine and "2:11.2" in mine
    c = TestClient(app, follow_redirects=False)
    csrf = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text).group(1)
    c.post("/login", data={"csrf": csrf, "username": "coach1", "password": "correct-horse-1"})
    page = c.get(f"/athletes/{aid}").text
    assert "Track bests" in page and "10:20.0" in page
    assert 'data-meters="800"' in c.get("/time-trials").text                                # quick distance buttons
