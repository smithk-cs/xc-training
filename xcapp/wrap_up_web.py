"""The season wrap-up page (wrap_up.py): admins only, in the Admin menu."""
from __future__ import annotations

from types import SimpleNamespace

from fastapi import Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from . import analysis as A
from . import wrap_up as WU
from .ingest import log


def register(app, h: SimpleNamespace) -> None:
    render, flash, back, get_db, form_checked, admin = h.render, h.flash, h.back, h.get_db, h.form_checked, h.admin

    @app.get("/season-wrap-up", response_class=HTMLResponse)
    def wrap_up_page(request: Request, user=Depends(admin, scope="function"), db: Session = Depends(get_db, scope="function")):
        return render(request, "wrap_up.html", user, w=WU.status(db, A.team_today()))

    @app.post("/season-wrap-up/graduate")
    async def wrap_up_graduate(request: Request, user=Depends(admin, scope="function"), db: Session = Depends(get_db, scope="function")):
        await form_checked(request)
        today = A.team_today()
        w = WU.status(db, today)
        if not w["can_graduate"]:
            flash(request, f"Seniors can move to alumni once track ends ({w['track_end']:%b %-d}). On July 1 it happens on its own.", "error")
        else:
            n = WU.graduate(db, w["year"], user.username)
            flash(request, f"Moved {n} senior{'s' if n != 1 else ''} to alumni." if n else "No seniors left to graduate.")
        return back("/season-wrap-up#graduate")

    @app.post("/season-wrap-up/challenge")
    async def wrap_up_challenge(request: Request, user=Depends(admin, scope="function"), db: Session = Depends(get_db, scope="function")):
        await form_checked(request)
        year = WU.next_year(A.team_today())
        c = WU.summer_challenge(db, year)
        if c is None:
            c = WU.add_summer_challenge(db, year)
            log(db, "app", f"{user.username} set up the mileage challenge {c.name} on the season wrap-up page.")
            flash(request, f"Set up {c.name}, {c.start_date:%b %-d} to {c.end_date:%b %-d}. Add a goal or squads here if you like.")
        return back(f"/challenge?id={c.id}#setup")
