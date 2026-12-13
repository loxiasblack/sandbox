import resource

limit = 512 * 1024 * 1024

resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

try:
    x = [8] * 10 ** 6
except MemoryError:
    print("blocked: MemoryError")
