import pcbnew,sys,collections
b=pcbnew.LoadBoard(sys.argv[1]);L=collections.defaultdict(lambda:[0,0,0])
for t in b.GetTracks():
    q=L[t.GetNetname().split('/')[-1]]
    if t.GetClass()=='PCB_VIA':q[2]+=1
    else:q[0 if t.GetLayer()==0 else 1]+=t.GetLength()/1e6
print(sys.argv[1],'total mm F/B',*[round(sum(q[i] for q in L.values())) for i in(0,1)],'vias',sum(q[2] for q in L.values()))
for n in 'HV_SW +5V VBUS +3V3 +170V KBIAS KOMP_170V JASNOSC PWM USB_DP USB_DN EN IO0 A_1 A_2 A_3 A_4 K_1 K_9 C_9 C_3'.split():print(f'  {n}: F {L[n][0]:.0f} B {L[n][1]:.0f} vias {L[n][2]}',end=';')
print();print(sorted((c.GetName(),round(c.GetClearance()/1e6,2)) for c in {n.GetNetClassName():n.GetNetClassSlow() for n in b.GetNetsByName().values()}.values()) if hasattr(pcbnew.NETINFO_ITEM,'GetNetClassSlow') else '')
