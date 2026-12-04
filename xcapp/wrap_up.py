"""Season wrap-up: the yearly changeover as a checklist (graduate the seniors, set next year's season dates, send new
athletes their page links, set up the summer mileage challenge), each step showing whether it's done.

"Next year" is the school year of the next cross country season to start: in December 2026 or June 2027, that's
2027-28 (summer 2027 onward), so the seniors are the class of 2027.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import analysis as A
from . import seasons as SE
from .ingest import log
from .models import Athlete, MileageChallenge, SeasonPeriod


def next_year(today: dt.date) -> int:
    """The school year (by its starting year) of the next cross country season to start."""
    y = today.year
    return y if today < SE.period(y, "xc")["start"] else y + 1


def seniors(db: Session, year: int) -> list[Athlete]:
    """Athletes not yet alumni whose class graduates before `year`'s school year (class of `year` or earlier)."""
    return db.scalars(select(Athlete).where(Athlete.alumni.is_(False), Athlete.is_test.is_(False), Athlete.grad_year.is_not(None),
                                            Athlete.grad_year <= year).order_by(Athlete.last_name, Athlete.first_name)).all()


def graduate(db: Session, year: int, who: str) -> int:
    """Move the class of `year` (and any older class left over) to alumni now, rather than waiting for July 1.
    Their Garmin connections end overnight, like on July 1."""
    people = seniors(db, year)
    for a in people:
        a.alumni, a.active, a.left_on = True, False, None
        log(db, "roster", f"{who} graduated {a.name} (class of {a.grad_year}) to alumni on the season wrap-up page.")
    db.flush()
    return len(people)


def summer_challenge(db: Session, year: int) -> MileageChallenge | None:
    """A mileage challenge overlapping `year`'s summer base, if one is set up."""
    s = SE.period(year, "summer")
    return db.scalars(select(MileageChallenge).where(MileageChallenge.start_date <= s["end"], MileageChallenge.end_date >= s["start"])
                      .order_by(MileageChallenge.start_date)).first()


def add_summer_challenge(db: Session, year: int) -> MileageChallenge:
    s = SE.period(year, "summer")
    c = MileageChallenge(name=f"Summer mileage challenge {year}", start_date=s["start"], end_date=s["end"], team="All")
    db.add(c)
    db.flush()
    return c


def status(db: Session, today: dt.date) -> dict:
    year = next_year(today)
    track = SE.period(year - 1, "track")      # this school year's track season: graduating early waits until it ends
    saved = {k for (k,) in db.execute(select(SeasonPeriod.kind).where(SeasonPeriod.school_year == year)).all()}
    team = db.scalars(select(Athlete).where(A.on_team())).all()
    to_send = [a for a in team if a.email and a.link_sent_at is None]
    no_email = [a for a in team if not a.email]
    grads = seniors(db, year)
    challenge = summer_challenge(db, year)
    return {
        "year": year, "label": f"{year}–{(year + 1) % 100:02d}", "today": today,
        "seniors": grads, "graduated": not grads, "track_end": track["end"], "can_graduate": today > track["end"],
        "periods": SE.year_periods(year), "dates_saved": set(SE.KINDS) <= saved, "saved_kinds": saved,
        "to_send": to_send, "no_email": no_email, "links_done": not to_send,
        "summer": SE.period(year, "summer"), "challenge": challenge, "challenge_done": challenge is not None,
    }
