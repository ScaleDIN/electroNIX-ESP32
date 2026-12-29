import json,collections,sys
d=json.load(open(sys.argv[1],encoding='utf8'));print({k:len(v) for k,v in d.items() if isinstance(v,list)},collections.Counter((v['severity'],v['type']) for v in d['violations']),collections.Counter(v['type'] for v in d.get('schematic_parity',[])))
for v in d['violations']+d['unconnected_items']:print(v['type'],v['description'][-60:],[(i['description'][:55],round(i['pos']['x']-100,1),round(i['pos']['y']-100,1)) for i in v['items']])
