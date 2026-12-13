import multiprocessing
import resource


def worker(code, limit_mmb, queue):
    limit = limit_mmb * 1024 * 1024

    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    try:
        y = 5
        exec(code, {})
        queue.put("ok")
    except:
        queue.put("blocked MemoryError")



if __name__ == "__main__":
    queue = multiprocessing.Queue()
    p = multiprocessing.Process(target=worker, args=("x = [0] * 10**10", 512, queue))
    p.start()
    print("child said:", queue.get())
    p.join()
    big = [0] * 10 ** 8
    print("parent still free:", len(big))
