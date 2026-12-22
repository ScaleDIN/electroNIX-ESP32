KB="/c/Program Files/KiCad/10.0/bin"; d=n$1; mkdir -p $d; cp -r k/electronix.pretty k/fp-lib-table $d/; [ "$3" = finish ] || cp k/electroNIX-USB.kicad_pro $d/b.kicad_pro
q(){ { timeout 150 "$KB/python.exe" "$@" 2>&1 || echo "!! step failed or timed out: $1"; } | grep -v 'handler\|memory leak'; }
[ "$3" = finish ] || { q layout.py $d/b; q exp.py $d/b
"$KB/kicad-cli.exe" pcb drc --severity-error --format json -o $d/d.json $d/b.kicad_pcb >/dev/null; q drcs.py $d/d.json | cut -c1-260
grep -c '(class Analog\|(class Clock\|(class USB' $d/b.dsn; [ "$2" = 1 ] && q clr.py $d/b.dsn 1
timeout 420 bash route.sh $d/b 12; grep 'stage completed' $d/b.log | cut -c48-190; grep "^  Net '" $d/b.log; }
[ -f $d/b.ses ] || exit; [ -f $d/b_f.kicad_pcb ] && mv $d/b_f.kicad_pcb $d/prev.kicad_pcb; cp $d/b.kicad_pro $d/b_f.kicad_pro; q ses2json.py $d/b; q fin.py $d/b $4
"$KB/kicad-cli.exe" pcb drc --severity-all --format json -o $d/df.json $d/b_f.kicad_pcb >/dev/null; q drcs.py $d/df.json | cut -c1-260 | head -40; q unc.py $d/df.json
