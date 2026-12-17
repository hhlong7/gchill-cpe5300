"""
we run the 5 polciies on every workload * 1,2,4 dram channels * accels

table functions 1,2,3 are for the slides 

func 1. in how many setups gchill beats every baseline, was a tie
2. how much longer each baseline takes than gchill
3. the heldout workloads were never used to pick any setting, so they are the fair test

"""
import csv
import os
from runs.common import ACCELS, BASELINES, MAIN, geomean, run, workloads

CHANNELS = (1, 2, 4)
TIE = 1e-3
OUT = "results/experiments.csv"
TARGET = "gchill"
DETAIL_CHANNELS = 1 
DETAIL_ACCEL = "small"


def setups(ws, channels):
    return ((w, ch, a) for w in ws for ch in channels for a in ACCELS)



def sweep(sets):
    entries = [(s, a, (w, p, "loss", ch, a))
               for s, ws in sets.items() for w, ch, a in setups(ws, CHANNELS) for p in MAIN]
    results = run([job for _, _, job in entries])
    return [{"set": s, "accel": a, **row} for (s, a, _), row in zip(entries, results)]


def write_csv(rows):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def ratios(ms, ws, p, channels):
    return [ms[(w.name, ch, a, p)] / ms[(w.name, ch, a, TARGET)] for w, ch, a in setups(ws, channels)]


#1. in how many setups the target beats every baseline
def table1(sets, ms):
    print(f"1. {TARGET} against the best baseline in each setup (workload x channels x accelerator)")
    for s, ws in sets.items():
        win, tie, lose = 0, 0, []
        for w, ch, a in setups(ws, CHANNELS):
            g = ms[(w.name, ch, a, TARGET)]
            best = min(BASELINES, key=lambda p: ms[(w.name, ch, a, p)])
            b = ms[(w.name, ch, a, best)]
            if g < b * (1 - TIE):
                win += 1
            elif g <= b * (1 + TIE):
                tie += 1
            else:
                lose.append(f"{w.name}, {ch} channel(s), {a} accelerator: "
                            f"{TARGET} takes {g / b - 1:.1%} longer than {best}")
        print(f"   {s}: {len(ws) * len(CHANNELS) * len(ACCELS)} setups, "
              f"{TARGET} wins {win}, ties {tie}, loses {len(lose)}")
        for line in lose:
            print(f"      {line}")


#2. how much longer each baseline takes than the target, per channel count
def table2(sets, ms):
    print(f"\n2. how much longer each baseline takes than {TARGET} "
          f"(geometric mean, both accelerators; +20% = 1.2x {TARGET})")
    for s, ws in sets.items():
        print(f"   {s:10s}" + "".join(f"{ch} channel".rjust(12) for ch in CHANNELS)
              + f"{'all':>10s}{'min':>10s}{'max':>10s}")
        for p in BASELINES:
            every = ratios(ms, ws, p, CHANNELS)
            print(f"   {p:10s}" + "".join(f"{geomean(ratios(ms, ws, p, [ch])) - 1:+12.1%}" for ch in CHANNELS)
                  + f"{geomean(every) - 1:+10.1%}{min(every) - 1:+10.1%}{max(every) - 1:+10.1%}")


#3. every workload's makespan in the detail setup, plus the target's gap to the lower bound if the rows have one
def table3(sets, ms, rows):
    gap = {r["workload"]: r["gap"] for r in rows if "gap" in r and r["policy"] == TARGET
           and r["channels"] == DETAIL_CHANNELS and r["accel"] == DETAIL_ACCEL}
    print(f"\n3. makespan in ms, {DETAIL_CHANNELS} channel, {DETAIL_ACCEL} accelerator (* = fastest)"
          + (f", and {TARGET}'s gap to the lower bound" if gap else ""))
    print(f"   {'':8s}{'workload':24s}" + "".join(f"{p:>10s}" for p in MAIN) + ("       gap" if gap else ""))
    for s, ws in sets.items():
        for w in ws:
            vals = [ms[(w.name, DETAIL_CHANNELS, DETAIL_ACCEL, p)] for p in MAIN]
            print(f"   {s:8s}{w.name:24s}" + "".join(f"{v / 1e6:9.2f}{'*' if v == min(vals) else ' '}" for v in vals)
                  + (f"{gap[w.name]:+10.1%}" if gap else ""))


def main():
    sets = {s: workloads(s) for s in ("dev", "heldout")}
    rows = sweep(sets)
    write_csv(rows)
    print(f"{len(rows)} runs -> {OUT}\n")
    ms = {(r["workload"], r["channels"], r["accel"], r["policy"]): r["makespan_ns"] for r in rows}
    table1(sets, ms)
    table2(sets, ms)
    table3(sets, ms, rows)


if __name__ == "__main__":
    main()