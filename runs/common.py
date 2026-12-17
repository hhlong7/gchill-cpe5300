"""
runs folder include: the workload sets, the two accelerators, the policies, running batch of simulations
"""
import glob
import math
import os
from backend.fresh import run_many
from backend.run import simulate
from workloads.format import load

SETS = {"dev": "data/workloads", "heldout": "data/heldout"}
ACCELS = {"small": "data/kernel_table.csv", "big": "data/kernel_table_bigsram.csv"}
BASELINES = ("fifo", "heft", "eshcs", "multiheft")
MAIN = BASELINES + ("gchill",)
VARIANTS = {"gchill_norank": "rank (kernels go in the order they became ready)",
    "gchill_noswitch": "switch (always wait for the fastest resource)",
    "gchill_nobytes": "byte check (may switch even if it moves more bytes)",
    "gchill_onecore": "extra cores (every cpu kernel gets 1 core)",
    "gchill_fairdram": "dram order (dram shared fairly)",
}


# we have dev, heldout, or all for workloads
def workloads(which="dev"):
    folders = SETS.values() if which == "all" else [SETS[which]]
    return [load(p) for f in folders for p in sorted(glob.glob(f + "/*.json"))]


# find workload
def find(name):
    for folder in SETS.values():
        path = os.path.join(folder, name + ".json")
        if os.path.exists(path):
            return load(path)
    raise SystemExit(f"no workload called {name} in {' or '.join(SETS.values())}")



def quiet():
    fd = os.open(os.devnull, os.O_WRONLY)
    if fd == 2:
        return
    try:
        os.dup2(fd, 2)
    finally:
        os.close(fd)


def quiet_simulate(*args):
    quiet()
    return simulate(*args)


# runs with all cores at once
def run_full(jobs):
    return run_many(quiet_simulate, [(w, p, m, ch, ACCELS[a]) for w, p, m, ch, a in jobs], workers=os.cpu_count())


# runs the same but with rows only
def run(jobs):
    return [row for row, _ in run_full(jobs)]


def geomean(xs):
    xs = list(xs)
    return math.exp(sum(math.log(x) for x in xs) / len(xs))