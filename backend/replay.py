"""
replay the scheduling loop in pure python, without simgrid: a fast way to exercise the shared loop and the policies
- each kernel runs for exactly its table compute_ns
- the loop records dram bytes, but dram sharing and the loss curve aren't modeled
- policies see peak_bw = PEAK_GBPS x channels => the channel count can still change their decisions
- returns the finished loop, with the schedule in loop.ran
"""

from backend.loop import Loop
from dram.loss_curve import PEAK_GBPS
from backend.view import View


#workload, a policy object, the kernel table, channels -> the finished Loop (loop.ran has the schedule)
def replay(workload, policy, table, channels=1):
    view = View(workload.kernels, table, peak_bw=PEAK_GBPS * channels)
    loop = Loop(workload, policy, view)
    end = {} #running kernel id -> end ns

    while not loop.all_done():
        loop.arrive()
        for kid, running in view.running.items():
            compute_ns = loop.cost[kid][0]
            if compute_ns:
                running.left = (end[kid] - view.now) / compute_ns
            else:
                running.left = 0.0

        for kid in loop.pick():
            end[kid] = view.now + loop.cost[kid][0]
        loop.check_stuck()
        event_times = list(end.values())

        nxt_arrival = loop.next_arrival_ns()
        if nxt_arrival is not None:
            event_times.append(nxt_arrival)
        view.now = min(event_times)

        ended = [kid for kid, t in end.items() if t <= view.now]
        for kid in ended:
            del end[kid]
        loop.finish(ended)
    return loop