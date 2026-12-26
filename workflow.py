"""Replay regional outages and recoveries, measure service availability and route changes, and record a deterministic failover timeline."""
from app import choose

def run(data):
    regions = {r['name']: dict(r) for r in data['regions']}
    active = choose(regions.values())
    timeline = []
    for e in data['events']:
        r = regions[e['region']]
        r.update({k: v for k, v in e.items() if k in ('healthy', 'latency')})
        previous = active
        active = choose(regions.values())
        timeline.append({'time': e['time'], 'previous': previous, 'active': active, 'failover': active != previous})
    return {'timeline': timeline, 'availability_percent': round(100 * sum((t['active'] is not None for t in timeline)) / max(1, len(timeline)), 2), 'route_changes': sum((t['failover'] for t in timeline)), 'current': active}
