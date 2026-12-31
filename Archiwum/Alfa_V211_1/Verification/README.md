# Jak powtórzyć kontrolę V211

Uruchom polecenia z katalogu głównego projektu. Do DRC i ERC użyto KiCad 10.0.8 z lokalnymi bibliotekami. Skrypty pomiarowe korzystają z Pythona 3 z modułami KiCada, GDAL i biblioteką GEOS.

```sh
kicad-cli pcb drc --schematic-parity --format json -o /tmp/PiStorm4000-DRC.json Hardware/Pistorm4000.kicad_pcb
kicad-cli sch erc --format json -o /tmp/PiStorm4000-ERC.json Hardware/Pistorm4000.kicad_sch
/usr/bin/python3 Verification/tools/check_gpio_mating.py Hardware/Pistorm4000.kicad_pcb /tmp/PiStorm4000-JGPIO
python3 Verification/tools/check_gpio_gerber.py Fabrication/PCB_CAM_REVIEW/Gerber/Pistorm4000-F_Cu.gbr /tmp/PiStorm4000-JGPIO/JGPIO_40.csv /tmp/PiStorm4000-JGPIO/Gerber.json
/usr/bin/python3 Verification/tools/check_routes.py Hardware/Pistorm4000.kicad_pcb /tmp/PiStorm4000-trasy
/usr/bin/python3 Verification/tools/check_planes_V211.py Hardware/Pistorm4000.kicad_pcb /tmp/PiStorm4000-planes.json
```

Porównanie położenia 40 padów uwzględnia orientację J8 po zamontowaniu Pi na czterech dystansach. W tabeli rozróżniono współrzędną Y styku J8 od Y pola lutowniczego gniazda SMT. [Mapa każdego pinu](JGPIO/JGPIO_40.csv) · [Metoda kontroli orientacji](../Docs/JGPIO/README.md)

W tabeli długości kolumny `mm` i `vias` odnoszą się do V210. Dodatnia wartość `shorter_by_mm` oznacza skrócenie drogi w V211. Tabela zawiera 570 wierszy i 334 różne pary padów. Do porównania włączono gałęzie JGPIO. [Długości V210/V211](routes_V210_V211.csv) · [Przejścia między płaszczyznami](return_vias.json)

SHA-256 źródłowej PCB V211 wynosi `dfca7842219a2431d3f76076677feba39528cccf43f88523a05a3ac2910f1637`. Warunki analizy zasilania znajdują się w raportach [GND](KEL_ground_DC.json) i [+5 V](KEL_positive_DC.json). Testy sprzętowe i kwalifikacja czasowa obu układów programowalnych pozostają otwarte.
