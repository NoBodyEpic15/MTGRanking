"""Experimental two-turn land sequencing from visible cards only."""

from .land_entry import LandEntry, tapped
from .triggers import EMPTY, TriggerPilot

UNKNOWN = LandEntry(frozenset(), "default")


class HorizonPilot(TriggerPilot):
    def __init__(self, deck, rng, rules, *, lookahead, opponents=3):
        super().__init__(deck, rng, rules, plan=True)
        self.lookahead = lookahead
        self.land_plays = []
        self.opponents = opponents
        self.lands = []
        self.changed_lands = 0
        self.before_land = 0

    def entry(self, card):
        return self.rules.get(card.name, EMPTY).land or UNKNOWN

    def land_tapped(self, card):
        remaining = [c for c in self.hand if c.land]
        remaining.remove(card)
        return tapped(
            card, self.entry(card), self.lands, [self.entry(c) for c in remaining], self.opponents
        )

    def usable(self, land):
        return [] if self.land_tapped(land) else [land.source or "?"]

    def forecast(self, t, baseline):
        # Keep distinct subtypes and conditions even for identical mana colors.
        lands = [c for c in self.hand if c.land]
        options = {}
        for land in [baseline, *lands]:
            options.setdefault((land.source, land.tapped, self.entry(land)), land)
        if len(options) == 1:
            return baseline
        bosses = [c for c in self.commanders if c not in self.board]
        plays = [(10, c) for c in bosses]
        for c in self.hand:
            if not c.land and c.cmc <= len(self.pool) + 2:
                priority = self.priority(c, t)
                if priority:
                    plays.append((priority, c))
        plays.sort(key=lambda pair: (-pair[0], pair[1].cmc))

        def first(pool, exclude=None):
            for rank, card in plays:
                if card is not exclude and self.payment(card, pool) is not None:
                    return rank, card
            return 0, None

        def value(land):
            rank, now = first(self.pool + self.usable(land))
            future = self.pool + [land.source or "?"]
            if now and now.ramp:
                future.extend([now.source or "C"] * now.ramp)
            # Index exclusion matters because several basics can share one Card instance.
            others = lands.copy()
            others.remove(land)
            choices = set()
            future_lands = [*self.lands, self.entry(land)]
            for i, c in enumerate(others):
                holding = [self.entry(x) for j, x in enumerate(others) if j != i]
                if not tapped(c, self.entry(c), future_lands, holding, self.opponents):
                    choices.add(c.source or "?")
            later = max((first(future + [s], now)[0] for s in choices), default=0)
            if not choices:
                later = first(future, now)[0]
            return rank == 10, later == 10, rank, later

        return max(options.values(), key=value)

    def choose_land(self, t):
        baseline = super().choose_land(t)
        if not baseline:
            return None
        land = self.forecast(t, baseline) if self.lookahead else baseline
        self.changed_lands += land != baseline
        # Both policies may play a listener before the land if it is already payable.
        bosses = [c for c in self.commanders if c not in self.board]
        current = self.pool + self.usable(land)
        boss = next((c for c in bosses if self.payment(c, current) is not None), None)
        for card in [*bosses, *self.hand]:
            if card.land or not any(
                e.event == "landfall" for e in self.rules.get(card.name, EMPTY).effects
            ):
                continue
            rest = self.payment(card, self.pool)
            if rest is None:
                continue
            if boss and card is not boss and self.payment(boss, rest + self.usable(land)) is None:
                continue
            self.cast((card, rest), t)
            self.before_land += 1
            break
        return land

    def after_land(self, land, t):
        self.lands.append(self.entry(land))
        self.land_plays.append((t, land.name))
        self.dispatch(land, t)
