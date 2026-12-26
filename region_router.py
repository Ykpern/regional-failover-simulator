def choose(regions):
    healthy = [r for r in regions if r['healthy']]
    return min(healthy, key=lambda r: (r['latency'], r['name']))['name'] if healthy else None

def simulate(regions, events):
    state = {r['name']: dict(r) for r in regions}
    out = []
    for name, health in events:
        state[name]['healthy'] = health
        out.append(choose(state.values()))
    return out
if __name__ == '__main__':
    print(simulate([{'name': 'a', 'healthy': True, 'latency': 20}, {'name': 'b', 'healthy': True, 'latency': 30}], [('a', False), ('a', True)]))
