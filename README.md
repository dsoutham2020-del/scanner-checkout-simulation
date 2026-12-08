# Scanner Checkout Line Simulation

Does a second scanner attendant pay for itself? This project simulates the start-of-shift line for handheld scanners at a food distribution center and compares one checkout station with two.

Built for SCM 478 (Operations Analysis and Modeling), BYU-Idaho, Fall 2026, by Dallin Southam.

> **Disclaimer:** The 50 time observations are illustrative inputs created for a class project. This is not an official study, uses no company data, and has not been reviewed or endorsed by any company.

## Try it

- **Interactive simulator:** open `index.html` in a browser (no install needed). Move the sliders for stations, employees, arrival gap and checkout time, and it re-runs 1,000 simulated shifts.
- **Command line:** `python simulation.py` (Python 3, standard library only).

To host the simulator on GitHub Pages: repository **Settings > Pages**, choose the `main` branch and the root folder, and save.

## The question

Forty order selectors check out scanners at the start of a shift. One attendant handles the line today. Adding a second attendant for the first 30 minutes costs $12 per shift. Is that cheaper than the waiting time it removes?

## Results (average of 1,000 simulated 40-person shifts)

| | 1 station | 2 stations |
|---|---|---|
| Average wait per employee | ~488 sec | ~56 sec |
| Employees waiting over 120 sec | ~86% | ~13% |
| Time to finish | ~32 min | ~17 min |
| Total cost per shift | ~$130 | ~$27 |

Potential net benefit: about **$64,000 per year** (624 shifts x about $103). This is an estimate of recovered work time, not guaranteed payroll savings. Results vary slightly with the random seed.

## How the model works

1. **Data:** 50 observations each of time between arrivals (average 22.9 sec) and checkout time (average 47.7 sec) in `data/observations.csv`.
2. **One shift:** for each of 40 employees, draw a random arrival gap and a random checkout time from the observations. Each person takes the first station that becomes free. Their wait is the time between arriving and starting checkout.
3. **Repeat** 1,000 times and average.
4. **Cost per shift:** lost labor = total wait in seconds / 3,600 x $24, plus the extra attendant at $24 per hour for the longer of 0.5 hours or the time to finish.
5. **Annual benefit** = (cost with 1 station - cost with 2 stations) x 624 shifts per year.

**Objective:** minimize cost per shift. **Constraints:** 40 employees, 30-minute attendant assignment, 120-second wait goal. **Engine:** simulation (no Solver).

## Why one station falls behind

Checkout takes 47.7 sec but a new person arrives every 22.9 sec. 47.7 / 22.9 = 2.08 (utilization). Above 1.0 the line keeps growing; with two stations it is 1.04, still just over. This is also why steady-state queueing formulas do not apply to a short, overloaded shift, and why the model simulates the shift directly.

## Assumptions and limits

- Inputs are illustrative, not measured. Wages ($24/hr), 624 shifts per year, the 120-sec wait goal and the 30-minute assignment come from the project brief.
- Both attendants are equally fast. First-come, first-served. Arrivals and checkout times are independent draws from the observations.
- Next step for real use: time real arrivals and checkouts, replace `data/observations.csv`, and rerun.

## Files

| File | What it is |
|---|---|
| `index.html` | Interactive simulator (open in a browser) |
| `simulation.py` | The 1,000-shift model, command line |
| `data/observations.csv` | The 50 illustrative observations |
| `LICENSE` | MIT |

The class Excel workbook and presentation are submitted separately and are not part of this repository.

## License

MIT. See `LICENSE`.
