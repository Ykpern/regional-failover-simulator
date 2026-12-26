from region_router import choose, simulate
r = [{'name': 'a', 'healthy': True, 'latency': 1}, {'name': 'b', 'healthy': True, 'latency': 2}]
assert choose(r) == 'a'
assert simulate(r, [('a', False), ('b', False)]) == ['b', None]
print('Failover tests passed')
