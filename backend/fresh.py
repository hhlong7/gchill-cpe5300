"""
since simgrid only allows one sim per process, need a fresh one
so every simulation runs in a new process
- we opt for a spawn, not fork bc spawns create new
interpreter. forks just copy parent

"""

import multiprocessing
from concurrent.futures import ProcessPoolExecutor


#fn, jobs, workers -> fn(*args) for every args in jobs, each in a new process, workers at a time; results in job order
def run_many(fn, jobs, workers=1):
    ctx = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(workers, mp_context=ctx, max_tasks_per_child=1) as pool:
        futures = [pool.submit(fn, *args) for args in jobs]
        return [f.result() for f in futures]


#fn, args -> fn(*args) once, in a new process
def fresh(fn, *args):
    return run_many(fn, [args])[0]