"""One budget service for every paid action (audit R6): checked before the call, charged after it.

Three layers: per run, per user per day, and site-wide per day. The monthly spend limit set in the
Claude Console is the last backstop and lives outside this code.
"""

from dataclasses import dataclass, field, asdict


class BudgetExceeded(Exception):
    def __init__(self, scope, detail):
        super().__init__(f"{scope} budget reached: {detail}")
        self.scope, self.detail = scope, detail


@dataclass(frozen=True)
class RunLimits:
    max_searches: int = 12
    max_fetches: int = 15
    max_model_calls: int = 20
    max_cost_usd: float = 0.50


@dataclass(frozen=True)
class DailyLimits:
    user_live_runs: int = 3
    site_cost_usd: float = 2.00


@dataclass
class RunUsage:
    searches: int = 0
    fetches: int = 0
    model_calls: int = 0
    cost_usd: float = 0.0
    by_step: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**d) if d else cls()


class Ledger:
    """Daily totals. In-memory here; the hosted version stores the same numbers in Postgres."""

    def __init__(self, limits=DailyLimits()):
        self.limits = limits
        self.site_cost = {}
        self.user_runs = {}

    def start_live_run(self, user_id, day):
        n = self.user_runs.get((user_id, day), 0)
        if n >= self.limits.user_live_runs:
            raise BudgetExceeded("daily", f"{n} of {self.limits.user_live_runs} live runs used today")
        self.user_runs[(user_id, day)] = n + 1

    def check_site(self, day, est_cost):
        spent = self.site_cost.get(day, 0.0)
        if spent + est_cost > self.limits.site_cost_usd:
            raise BudgetExceeded("site", f"${spent:.2f} of ${self.limits.site_cost_usd:.2f} spent today")

    def add_site(self, day, cost):
        self.site_cost[day] = self.site_cost.get(day, 0.0) + cost


class Budget:
    """Wraps one run's usage. `reserve` before a paid action; `charge` with the actual usage after it."""

    KIND_FIELD = {"search": ("searches", "max_searches"), "fetch": ("fetches", "max_fetches"),
                  "model": ("model_calls", "max_model_calls")}

    def __init__(self, usage, limits=RunLimits(), ledger=None, day=None):
        self.usage, self.limits, self.ledger, self.day = usage, limits, ledger, day

    def reserve(self, kind, est_cost=0.0, count=1):
        used_f, limit_f = self.KIND_FIELD[kind]
        used, limit = getattr(self.usage, used_f), getattr(self.limits, limit_f)
        if used + count > limit:
            raise BudgetExceeded("run", f"{used_f} {used} of {limit}")
        if self.usage.cost_usd + est_cost > self.limits.max_cost_usd:
            raise BudgetExceeded("run", f"cost ${self.usage.cost_usd:.4f} of ${self.limits.max_cost_usd:.2f}")
        if self.ledger is not None:
            self.ledger.check_site(self.day, est_cost)

    def charge(self, kind, step, cost=0.0, count=1):
        used_f, _ = self.KIND_FIELD[kind]
        setattr(self.usage, used_f, getattr(self.usage, used_f) + count)
        self.usage.cost_usd = round(self.usage.cost_usd + cost, 6)
        self.usage.by_step[step] = round(self.usage.by_step.get(step, 0.0) + cost, 6)
        if self.ledger is not None:
            self.ledger.add_site(self.day, cost)
