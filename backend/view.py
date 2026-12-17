"""
the interface a scheduling policy uses to look at the backend: everything the policy may know
- the engine keeps the view up to date => policies read the current state to decide which kernels to start
- time in ns, bandwidth in GB/s; the resources are the cpu cores and the accelerator
- by_id: kernel id -> kernel. children: kernel id -> the ids that depend on it, in kernel order
- running: kernel id -> Running, in start order
- peak_bw is the peak dram bandwidth. the dram loss curve isn't here: a scheduler doesn't know about it
"""
from dataclasses import dataclass, field
from workloads.format import Kernel


#one kernel in progress. gchill uses left to estimate when a running kernel will finish
@dataclass
class Running:
    kernel: Kernel
    resource: str
    cores: int
    start: float
    left: float = 1.0 #fraction remaining, 1.0 when just started
    bw: float = 0.0 #the dram bw it gets now. nothing in the repo sets it yet


@dataclass
class View:
    kernels: tuple #for the entire dag
    table: dict
    n_cores: int = 4
    peak_bw: float = 19.2 #single-channel default matches dram.loss_curve.PEAK_GBPS
    now: float = 0.0
    running: dict = field(default_factory=dict) #start order => oldest first when building dram demands

    #index the kernels: by_id, and children (the ids that depend on each kernel, in kernel order)
    def __post_init__(self):
        self.by_id = {k.id: k for k in self.kernels}
        self.children = {k.id: [] for k in self.kernels}
        for k in self.kernels:
            for d in k.deps:
                self.children[d].append(k.id)

    #cores not held by a running cpu kernel
    @property
    def free_cores(self):
        return self.n_cores - sum(r.cores for r in self.running.values() if r.resource == "cpu")

    #no running kernel is on the accelerator
    @property
    def accel_free(self):
        return all(r.resource != "accel" for r in self.running.values())

    #check the kernel isn't running yet and enough of the resource is free, then add it to running
    def start(self, kernel, resource, cores):
        free = {"cpu": self.free_cores, "accel": int(self.accel_free)}[resource]
        if kernel.id in self.running:
            raise ValueError(f"kernel {kernel.id} is already running")
        if not 1 <= cores <= free:
            raise ValueError(f"kernel {kernel.id} wants {cores} of {resource}, {free} free")
        self.running[kernel.id] = Running(kernel, resource, cores, self.now)

    #kernel id -> take it out of running
    def finish(self, kid):
        del self.running[kid]