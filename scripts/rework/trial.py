"""Next trial of the fixed-base scheme: the previous assignment plus overrides. Usage: py rework/trial.py <prev> <new> M51=W18X71 2790=W18X40 2460=W24X84:col ...
(a member name of groups_F.json or an element id)"""
import json, sys
G=json.load(open("rework/groups_F.json")); A=json.load(open(f"rework/{sys.argv[1]}_assign.json"))
for a in sys.argv[3:]:
    k,v=a.split("=")
    for e in (G[k] if k in G else [k]):
        assert str(e) in A,e; A[str(e)]=v
json.dump(A,open(f"rework/{sys.argv[2]}_assign.json","w")); import collections; print(sys.argv[2],collections.Counter(A.values()))
