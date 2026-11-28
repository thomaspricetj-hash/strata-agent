import time
import sys
from strata_agent.layered_token_cache import LayeredTokenCache

def bench():
    c = LayeredTokenCache(layer_size=1000)
    texts = ['x'*200 + f' item {i}' for i in range(5000)]
    t0 = time.perf_counter()
    for t in texts:
        c.store(t)
    t1 = time.perf_counter()
    store_time = t1 - t0
    # Approximate memory usage
    total_bytes = sum(len(v) for v in c._store.values())
    # Count unique
    unique = len(c._store)
    # Retrieve sample
    t0 = time.perf_counter()
    for i in range(0, 5000, 10):
        h = list(c._store.keys())[i]
        _ = c.retrieve(h)
    t1 = time.perf_counter()
    retrieve_time = t1 - t0
    print(f'stored {unique} unique items')
    print(f'store time {store_time:.3f}s')
    print(f'retrieve sample time {retrieve_time:.3f}s')
    print(f'approx stored bytes {total_bytes/1024/1024:.2f} MB')
    print(f'avg bytes per item {total_bytes/unique:.1f}')

if __name__ == '__main__':
    bench()
