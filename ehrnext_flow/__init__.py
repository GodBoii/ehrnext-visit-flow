"""Simulate one clinic day with synthetic visit tickets and an in-memory ledger."""

import re
import sqlite3
from dataclasses import dataclass

__version__ = "0.1.0"


class VisitError(ValueError):
    """Fixed reasons suitable for the synthetic demo."""


@dataclass(frozen=True)
class Visit:
    ticket: str
    room: str
    start: int
    end: int
    state: str
    revision: int


@dataclass(frozen=True)
class Event:
    number: int
    visit: Visit


_TRANSITIONS = {
    "booked": {"arrive": "waiting", "cancel": "cancelled", "move": "booked"},
    "waiting": {"start": "in_service", "cancel": "cancelled"},
    "in_service": {"finish": "complete"},
}


def _slot(room, start, minutes):
    if room not in ("CT-1", "CT-2", "MR-1"):
        raise VisitError("Unknown demo room.")
    if (
        type(start) is not int
        or type(minutes) is not int
        or not (0 <= start < start + minutes <= 1440)
    ):
        raise VisitError("Use whole minutes within a single day.")


def _ticket(ticket):
    if not isinstance(ticket, str) or not re.fullmatch(r"DEMO-[0-9]{4}", ticket):
        raise VisitError("Use a synthetic ticket.")


class Day:
    """One local simulation. Only the event table is written. Views derive current state."""

    def __init__(self):
        self._db = sqlite3.connect(":memory:")
        self._db.executescript("""
        CREATE TABLE events (
            number INTEGER PRIMARY KEY,
            ticket TEXT NOT NULL, room TEXT NOT NULL,
            start INTEGER NOT NULL, end INTEGER NOT NULL,
            state TEXT NOT NULL, revision INTEGER NOT NULL,
            UNIQUE(ticket,revision)
        );
        CREATE VIEW latest AS
            SELECT ticket,room,start,end,state,revision FROM events e
            WHERE revision = (SELECT MAX(revision) FROM events WHERE ticket=e.ticket);
        """)

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def get(self, ticket):
        _ticket(ticket)
        row = self._db.execute(
            "SELECT * FROM latest WHERE ticket=?", (ticket,)
        ).fetchone()
        if row is None:
            raise VisitError("Unknown ticket.")
        return Visit(*row)

    def _record(self, visit):
        self._db.execute(
            "INSERT INTO events(ticket,room,start,end,state,revision) VALUES(?,?,?,?,?,?)",
            (
                visit.ticket,
                visit.room,
                visit.start,
                visit.end,
                visit.state,
                visit.revision,
            ),
        )
        return visit

    def _reserve(self, ticket, room, start, minutes, revision):
        _slot(room, start, minutes)
        end = start + minutes
        if self._db.execute(
            """SELECT 1 FROM latest WHERE room=? AND ticket<>?
            AND state<>'cancelled' AND start<? AND end>?""",
            (room, ticket, end, start),
        ).fetchone():
            raise VisitError("Room already reserved.")
        return self._record(Visit(ticket, room, start, end, "booked", revision))

    def book(self, ticket, room, start, minutes):
        _ticket(ticket)
        with self._db:
            if self._db.execute(
                "SELECT 1 FROM events WHERE ticket=?", (ticket,)
            ).fetchone():
                raise VisitError("Ticket already used.")
            return self._reserve(ticket, room, start, minutes, 1)

    def _current(self, ticket, revision, action):
        visit = self.get(ticket)
        if type(revision) is not int or visit.revision != revision:
            raise VisitError("Stale revision.")
        if not isinstance(action, str) or action not in _TRANSITIONS.get(
            visit.state, {}
        ):
            raise VisitError("Invalid transition.")
        return visit

    def move(self, ticket, revision, room, start, minutes):
        with self._db:
            self._current(ticket, revision, "move")
            return self._reserve(ticket, room, start, minutes, revision + 1)

    def advance(self, ticket, revision, action):
        if action == "move":
            raise VisitError("Use move to supply a new slot.")
        with self._db:
            visit = self._current(ticket, revision, action)
            state = _TRANSITIONS[visit.state][action]
            if (
                state == "in_service"
                and self._db.execute(
                    "SELECT 1 FROM latest WHERE room=? AND state='in_service'",
                    (visit.room,),
                ).fetchone()
            ):
                raise VisitError("Room in service.")
            return self._record(
                Visit(ticket, visit.room, visit.start, visit.end, state, revision + 1)
            )

    def waiting(self):
        """Show waiting tickets in slot order, breaking ties by ticket."""
        return tuple(
            Visit(*r)
            for r in self._db.execute(
                "SELECT * FROM latest WHERE state='waiting' ORDER BY start,ticket"
            )
        )

    def history(self):
        return tuple(
            Event(r[0], Visit(*r[1:]))
            for r in self._db.execute("SELECT * FROM events ORDER BY number")
        )
