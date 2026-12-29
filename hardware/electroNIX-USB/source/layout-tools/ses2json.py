import pcbnew,sys,json
o=sys.argv[1];r=pcbnew.LoadBoard(o+'.kicad_pcb');pcbnew.ImportSpecctraSES(r,o+'.ses')
q=[]
for t in r.GetTracks():
    v=t.GetClass()=='PCB_VIA';a,c=t.GetStart(),t.GetEnd()
    q.append([v,str(t.GetNetname()),a.x,a.y,c.x,c.y,t.GetLayer(),t.GetWidth(0) if v else t.GetWidth(),t.GetDrill() if v else 0])
json.dump(q,open(o+'.json','w'))
