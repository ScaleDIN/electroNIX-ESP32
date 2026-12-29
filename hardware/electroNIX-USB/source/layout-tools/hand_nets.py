import json
H={p['pattern'] for p in json.load(open('k/electroNIX-USB.kicad_pro',encoding='utf8'))['net_settings']['netclass_patterns'] if p['netclass']=='HV'}
