# Jak powtórzyć kontrolę V210

Polecenia uruchom w katalogu głównym projektu. Do DRC i ERC użyto KiCad 10.0.8 oraz lokalnych bibliotek projektu.

```sh
kicad-cli pcb drc --schematic-parity --format json -o /tmp/PiStorm4000-DRC.json Hardware/Pistorm4000.kicad_pcb
kicad-cli sch erc --format json -o /tmp/PiStorm4000-ERC.json Hardware/Pistorm4000.kicad_sch
```

Skrypt poniżej mierzy długości fizycznych dróg po miedzi dla tych samych końców co w V209. Sprawdza również odległość przejścia sygnałowego od najbliższego styku masy połączonego z obiema płaszczyznami. Wymaga Pythona 3 z modułami KiCada `pcbnew`, GDAL `osgeo` i biblioteką GEOS.

```sh
/usr/bin/python3 Verification/tools/check_routes.py Hardware/Pistorm4000.kicad_pcb /tmp/PiStorm4000-trasy
```

W [tabeli wynikowej](routes_V209_V210.csv) kolumny `mm` i `vias` odnoszą się do V209. Wartość dodatnia w `shorter_by_mm` oznacza skrócenie drogi w V210. Różne funkcje magistrali mogą korzystać z tej samej fizycznej pary padów. Tabela zawiera 536 wierszy i 302 różne pary.

Natywna płytka V210 ma SHA-256 `b14c461b286232e243e56e56783ee3065c9f4ba42e237094ea45fd6ec52d6d6f`. Ten identyfikator wiąże pomiary z płytką w wydaniu. Warunki analizy zasilania znajdują się w raportach [GND](KEL_ground_DC.json) oraz [+5 V](KEL_positive_DC.json).
