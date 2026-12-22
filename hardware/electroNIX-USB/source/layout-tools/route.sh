java -jar "$HOME/Documents/KiCad/10.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-2.4.1.jar" -de $1.dsn -do $1.ses -mp $2 -inc GND --gui.enabled=false > $1.log 2>&1
