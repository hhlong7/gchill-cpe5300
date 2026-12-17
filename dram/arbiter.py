"""
the dram arbiter (final_plan 3.6): how much dram bandwidth each running kernel gets, in priority order
- demands: {kernel id: GB/s it could use} = dram_bytes / compute_ns. more than that doesn't make it faster
- order: kernel ids, most important first (policy.bw_order)
- deliver(n): the fraction of peak that n kernels get together, e.g. dram.loss_curve.delivered_fraction
- the first kernel takes what it wants (at most peak), the next one takes from what is left, and so on
- a kernel that wants nothing is skipped: it gets 0 and does not count toward n
- every extra kernel lowers the total (the loss curve). a kernel that would push the total below what the ones
  before it already have is not let in: it gets 0 and waits, and so does everyone after it

e.g. peak 20 GB/s, where 1 kernel alone gets 90% of it (18) and 2 kernels get 80% together (16).
demands {1: 10, 2: 100}, order [1, 2]: kernel 1 gets the 10 it wants. with 2 kernels the total drops to 16,
so 16 - 10 = 6 is left and kernel 2 gets 6. that is less than it wants, so the dram is full -> {1: 10, 2: 6.0}
"""


# structure: kernel id: GB/s wanted
# ids are in priority order
def allocate_priority(demands, order, peak, deliver=lambda n: 1.0):
    got = {kid: 0.0 for kid in demands}
    used, n = 0.0, 0 #GB/s given out so far, kernels that got some
    for kid in order:
        want = min(demands[kid], peak)
        if want <= 0:
            continue
        left = peak * deliver(n + 1) - used
        if left <= 0:
            break
        got[kid] = min(want, left)
        used += got[kid]
        n += 1
        if got[kid] < want: #dram is full
            break
    return got