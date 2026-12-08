"""Scanner checkout line simulation (SCM 478 final project).

Compares one scanner checkout station with two (or more) for a shift of
employees. Each shift is built by drawing random arrival gaps and checkout
times from the 50 observations in data/observations.csv, then repeated many
times and averaged. Standard library only.

Usage:
    python simulation.py                  # 1 vs 2 stations, 40 employees, 1,000 shifts
    python simulation.py --stations 3 --reps 5000 --seed 7
"""
import argparse
import csv
import random
from pathlib import Path

WAGE = 24.0          # $/hour, order selectors and attendants
LIMIT = 120          # acceptable wait, seconds
MIN_ATTENDANT_HR = 0.5
PERIODS_PER_YEAR = 624


def load(path):
    gaps, checks = [], []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            gaps.append(float(row["seconds_between_arrivals"]))
            checks.append(float(row["checkout_seconds"]))
    return gaps, checks


def one_shift(rng, gaps, checks, employees, stations):
    """Simulate one shift. Returns (total wait sec, number over limit, finish time sec)."""
    t = 0.0
    free = [0.0] * stations          # time each station becomes free
    total_wait, over, finish = 0.0, 0, 0.0
    for _ in range(employees):
        t += rng.choice(gaps)        # next person arrives
        k = min(range(stations), key=free.__getitem__)   # first station to free up
        start = max(t, free[k])
        wait = start - t
        free[k] = start + rng.choice(checks)
        total_wait += wait
        over += wait > LIMIT
        finish = max(finish, free[k])
    return total_wait, over, finish


def average(rng, gaps, checks, employees, stations, reps):
    tw = ov = fin = 0.0
    for _ in range(reps):
        a, b, c = one_shift(rng, gaps, checks, employees, stations)
        tw += a; ov += b; fin += c
    tw /= reps; ov /= reps; fin /= reps
    lost = tw / 3600 * WAGE
    extra = (stations - 1) * WAGE * max(MIN_ATTENDANT_HR, fin / 3600)
    return {"avg_wait_sec": tw / employees, "pct_over_limit": ov / employees,
            "finish_min": fin / 60, "lost_labor": lost, "attendant": extra, "cost": lost + extra}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stations", type=int, default=2, help="proposed number of stations (default 2)")
    p.add_argument("--employees", type=int, default=40)
    p.add_argument("--reps", type=int, default=1000, help="number of simulated shifts")
    p.add_argument("--seed", type=int, default=478)
    p.add_argument("--data", default=str(Path(__file__).parent / "data" / "observations.csv"))
    a = p.parse_args()

    gaps, checks = load(a.data)
    rng = random.Random(a.seed)
    cur = average(rng, gaps, checks, a.employees, 1, a.reps)
    new = average(rng, gaps, checks, a.employees, a.stations, a.reps)

    print(f"{a.reps:,} simulated shifts of {a.employees} employees "
          f"(mean gap {sum(gaps)/len(gaps):.1f}s, mean checkout {sum(checks)/len(checks):.1f}s)\n")
    print(f"{'':32}{'1 station':>12}{str(a.stations)+' stations':>12}")
    rows = [("Average wait (sec)", "avg_wait_sec", "{:.0f}"), ("Waiting over %ds" % LIMIT, "pct_over_limit", "{:.0%}"),
            ("Time to finish (min)", "finish_min", "{:.1f}"), ("Lost labor ($/shift)", "lost_labor", "{:.2f}"),
            ("Extra attendant ($/shift)", "attendant", "{:.2f}"), ("Total cost ($/shift)", "cost", "{:.2f}")]
    for label, key, fmt in rows:
        print(f"{label:32}{fmt.format(cur[key]):>12}{fmt.format(new[key]):>12}")
    net = (cur["cost"] - new["cost"]) * PERIODS_PER_YEAR
    print(f"\nPotential net benefit: ${net:,.0f} per year ({PERIODS_PER_YEAR} shifts). "
          "Estimate of recovered work time, not payroll savings.")


if __name__ == "__main__":
    main()
