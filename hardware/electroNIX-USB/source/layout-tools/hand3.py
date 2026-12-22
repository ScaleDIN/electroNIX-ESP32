import pcbnew,json
from layout import *
import maze,hand_nets,patch
b=pcbnew.LoadBoard('hs/s1.kicad_pcb');maze.HVN|=hand_nets.H
rip=json.load(open('hs/rip.json'));rip.sort(key=lambda n:(n!='+170V',not n.startswith('Net-'),n))
print('leftovers',maze.danglers(b));print('all joined:',patch.join(b,rip));print('leftovers',maze.danglers(b))
pcbnew.SaveBoard('hs/s2.kicad_pcb',b);classes('hs/s2.kicad_pro',b)
