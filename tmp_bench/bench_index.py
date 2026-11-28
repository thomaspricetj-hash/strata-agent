import time
from strata_agent.index import MultiLayeredIndex

idx = MultiLayeredIndex(layer_size=100)
t0 = time.perf_counter()
for i in range(1000):
    idx.index_document(f'id{i}', ' '.join(['word'+str(j) for j in range(100)]), {'type':'plan'})
t1 = time.perf_counter()
print('indexed 1000 docs in', t1-t0)

t0 = time.perf_counter()
res = idx.search('word50', max_results=10)
t1 = time.perf_counter()
print('search time', t1-t0, 'results', len(res))
