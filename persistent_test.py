import multiprocessing


def worker(conn):

    namespace = {}

    while True:
        code = conn.recv()
        if code is None:
            break
        try:
            exec(code, namespace)
            conn.send("Done")
        except Exception as e:
            conn.send(f"{type(e).__name__}: {e}")

    

if __name__ == "__main__":
    parent_conn, child_conn = multiprocessing.Pipe()

    p = multiprocessing.Process(target=worker, args=(child_conn,))

    p.start()


    parent_conn.send("y = 5"); print(parent_conn.recv())
    parent_conn.send("z = y * 2"); print(parent_conn.recv())
    
    parent_conn.send("while True: pass")

    if parent_conn.poll(5):
        print(parent_conn.recv())
    else:
        print("timeout: killing the child")
        p.kill()
        p.join()

    parent_conn, child_conn = multiprocessing.Pipe()
    p = multiprocessing.Process(target=worker, args=(child_conn,))

    p.start()
    parent_conn.send("print(y)")
    print(parent_conn.recv())
    parent_conn.send(None)
    p.join()