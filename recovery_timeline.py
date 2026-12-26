"""Regional availability state machine and outage interval tracking."""

def analyze(data):
    regions={r["name"]:dict(r) for r in data["regions"]}
    previous=None; since=None; outage=[]; timeline=[]
    for event in sorted(data["events"],key=lambda e:e["time"]):
        regions[event["region"]]["healthy"]=event["healthy"]
        candidates=[r for r in regions.values() if r["healthy"]]
        selected=min(candidates,key=lambda r:r["latency"])["name"] if candidates else None
        if selected is None and since is None: since=event["time"]
        elif selected is not None and since is not None:
            outage.append({"start":since,"end":event["time"],"duration":event["time"]-since}); since=None
        timeline.append({"time":event["time"],"region":selected,"changed":selected!=previous})
        previous=selected
    return {"timeline":timeline,"outages":outage,"open_outage":since,
            "total_downtime":sum(r["duration"] for r in outage)}
