"""The bus a person's engine is given (decision D-87): it stamps what is published and filters what
is heard, so one person's engine can neither speak as nor listen to somebody else."""

from __future__ import annotations

import pytest

from app.domain.enums import AccountType
from app.events.bus import EventBus
from app.events.types import AccountChanged, ConnectionChanged
from tests.factories import NOW


def account() -> AccountChanged:
    return AccountChanged(occurred_at=NOW, account_type=AccountType.DEMO)


def test_what_a_person_publishes_is_stamped_with_their_number() -> None:
    bus = EventBus()
    everything = bus.subscribe(name="writer")
    bus.scoped(7).publish(account())
    event = everything.get_nowait()
    assert event is not None and event.user_id == 7


def test_a_person_cannot_publish_as_somebody_else() -> None:
    bus = EventBus()
    everything = bus.subscribe(name="writer")
    forged = AccountChanged(occurred_at=NOW, account_type=AccountType.REAL, user_id=2)
    bus.scoped(1).publish(forged)
    event = everything.get_nowait()
    assert event is not None and event.user_id == 1


def test_a_person_hears_only_their_own_events() -> None:
    bus = EventBus()
    mine = bus.scoped(1).subscribe(AccountChanged, name="mine")
    theirs = bus.scoped(2).subscribe(AccountChanged, name="theirs")
    bus.scoped(1).publish(account())
    bus.publish(account())  # the real bus's own, with nobody's number
    assert mine.depth == 1 and theirs.depth == 0


def test_the_real_bus_and_its_subscribers_hear_everybody() -> None:
    bus = EventBus()
    everything = bus.subscribe(name="writer")
    bus.scoped(1).publish(account())
    bus.scoped(2).publish(account())
    assert everything.depth == 2


def test_a_person_cannot_listen_as_somebody_else() -> None:
    bus = EventBus()
    with pytest.raises(ValueError, match="someone else"):
        bus.scoped(1).subscribe(user_id=2)


def test_the_event_types_still_filter_inside_a_persons_bus() -> None:
    bus = EventBus()
    sub = bus.scoped(1).subscribe(ConnectionChanged, name="connections")
    bus.scoped(1).publish(account())
    assert sub.depth == 0
    bus.scoped(1).publish(ConnectionChanged(occurred_at=NOW, component="x", connected=True))
    assert sub.depth == 1


def test_an_unsubscribe_through_a_persons_bus_ends_the_subscription() -> None:
    bus = EventBus()
    scoped = bus.scoped(1)
    sub = scoped.subscribe(name="mine")
    scoped.unsubscribe(sub)
    scoped.publish(account())
    assert sub.closed and sub.depth == 0
