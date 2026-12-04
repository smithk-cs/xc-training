"""Season wrap-up page (wrap_up.py): which school year comes next, each step's done mark, and the steps it does
(graduating seniors, emailing links, setting up the summer challenge). Names are made up."""
import datetime as dt
import re

from fastapi.testclient import TestClient

from xcapp import analysis as A
from xcapp import reminders as RM
from xcapp import seasons as SE
from xcapp import wrap_up as WU
from xcapp.db import SessionLocal
from xcapp.models import Athlete, MileageChallenge, SeasonPeriod, StaffUser
from xcapp.security import hash_password

JUNE = dt.date(2027, 6, 10)     # after the 2026-27 track season (ends Sat Jun 5, 2027)


def test_next_school_year():
    assert WU.next_year(dt.date(2026, 12, 4)) == 2027        # winter: next fall's season
    assert WU.next_year(JUNE) == 2027
    assert WU.next_year(dt.date(2027, 8, 20)) == 2028        # cross country 2027 has started: the following one


def login(app, name):
    c = TestClient(app, follow_redirects=False)
    csrf = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text).group(1)
    c.post("/login", data={"csrf": csrf, "username": name, "password": "correct-horse-1"})
    return c


def setup(today, monkeypatch):
    monkeypatch.setattr(A, "team_today", lambda: today)
    db = SessionLocal()
    for name, role in (("boss", "admin"), ("coach1", "coach")):
        db.add(StaffUser(username=name, role=role, password_hash=hash_password("correct-horse-1")))
    db.add_all([
        Athlete(first_name="Sam", last_name="Lowry", gender="Boys", grade=12, group="Varsity", link_token="t1", grad_year=2027,
                email="sam@example.test", link_sent_at=dt.datetime(2026, 8, 1)),
        Athlete(first_name="Pat", last_name="Reed", gender="Boys", grade=10, group="JV", link_token="t2", grad_year=2029,
                email="pat@example.test"),
        Athlete(first_name="Ava", last_name="Quinn", gender="Girls", grade=9, group="JV", link_token="t3", grad_year=2030),
    ])
    db.commit()
    db.close()
    from xcapp.web import create_app
    return create_app()


def csrf_of(page):
    return re.search(r'name="csrf" value="([^"]+)"', page).group(1)


def test_admins_only_and_in_the_admin_menu(monkeypatch):
    app = setup(JUNE, monkeypatch)
    assert login(app, "coach1").get("/season-wrap-up").status_code == 403
    admin = login(app, "boss")
    assert 'href="/season-wrap-up"' in admin.get("/staff").text
    assert 'href="/season-wrap-up"' not in login(app, "coach1").get("/athletes").text


def test_the_checklist(monkeypatch):
    app = setup(JUNE, monkeypatch)
    sent = []
    monkeypatch.setattr(RM, "send_email", lambda to, *a, **k: sent.append(to))
    admin = login(app, "boss")
    page = admin.get("/season-wrap-up").text
    assert "2027–28" in page and page.count("✓ Done") == 0
    assert "Sam Lowry" in page and "Graduate them now" in page              # 1: the class of 2027
    assert "Pat Reed" in page and "Email 1 link" in page                    # 3: Pat has an email, no link yet
    assert "no email yet" in page and "Ava Quinn" in page
    csrf = csrf_of(page)

    r = admin.post("/season-wrap-up/graduate", data={"csrf": csrf})
    assert r.headers["location"] == "/season-wrap-up#graduate"
    db = SessionLocal()
    sam = db.query(Athlete).filter_by(first_name="Sam").one()
    assert (sam.alumni, sam.active) == (True, False)
    db.close()

    r = admin.post("/athletes/email-links", data={"csrf": csrf, "which": "new", "from": "wrap-up"})
    assert r.headers["location"] == "/season-wrap-up#links" and sent == ["pat@example.test"]

    r = admin.post("/season-wrap-up/challenge", data={"csrf": csrf})
    db = SessionLocal()
    c = db.query(MileageChallenge).one()
    summer = SE.period(2027, "summer")
    assert (c.start_date, c.end_date) == (summer["start"], summer["end"]) and r.headers["location"] == f"/challenge?id={c.id}#setup"
    for k in SE.KINDS:                                                       # 2: the dates, saved on the Calendar page
        p = SE.period(2027, k)
        db.add(SeasonPeriod(school_year=2027, kind=k, name=p["name"], start_date=p["start"], end_date=p["end"]))
    db.commit()
    db.close()
    SE.forget()
    admin.post("/season-wrap-up/challenge", data={"csrf": csrf})            # a second press adds no second challenge
    db = SessionLocal()
    assert db.query(MileageChallenge).count() == 1
    db.close()
    page = admin.get("/season-wrap-up").text
    assert page.count("✓ Done") == 4 and "Summer mileage challenge 2027" in page


def test_graduating_waits_for_track_to_end(monkeypatch):
    app = setup(dt.date(2026, 12, 4), monkeypatch)
    admin = login(app, "boss")
    page = admin.get("/season-wrap-up").text
    assert "Sam Lowry" in page and "Graduate them now" not in page and "once track ends" in page
    admin.post("/season-wrap-up/graduate", data={"csrf": csrf_of(page)})
    db = SessionLocal()
    assert db.query(Athlete).filter_by(first_name="Sam").one().alumni is False
    db.close()
