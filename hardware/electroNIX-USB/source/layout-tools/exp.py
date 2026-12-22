import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]+'.kicad_pcb');print(pcbnew.ExportSpecctraDSN(b,sys.argv[1]+'.dsn'))
