# PISTORM4000 REV.2 · R05

**Użytek prywatny i niekomercyjny / Private, non-commercial use only.** Warunki sprzętu RetroZen, podziękowania i licencje pozostałych składników są w [LICENSES.md](LICENSES.md).

W R05 domknięto 49 połączeń zasilania i masy FPGA U1 oraz CPLD U20. Wszystkie 55 pinów ma teraz ciągłość przez miedź do właściwego wyjścia stabilizatora lub do masy KEL. Na całej płytce pozostało **389 brakujących połączeń** wobec 438 w R04. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb)

| Układ | Szyna | Punkt odniesienia | Połączone w R04 | Połączone w R05 |
| --- | --- | --- | ---: | ---: |
| FPGA U1 · Trion T8Q144 | 1,2 V · VCC i VCCA | U13.1 i U13.2 | 1/12 | 12/12 |
| FPGA U1 | 3,3 V · VCCIO | U12.1 i U12.2 | 1/12 | 12/12 |
| FPGA U1 | GND | J400.2 | 2/16 | 16/16 |
| CPLD U20 · XC95144XL TQ100 | 3,3 V · VCCINT i VCCIO | U12.1 i U12.2 | 1/7 | 7/7 |
| CPLD U20 | GND | J400.2 | 1/8 | 8/8 |

Każdy z 49 wcześniej odłączonych pinów dostał lokalną przelotkę. Przy kondensatorze C504 dodano pięćdziesiątą przelotkę. Od padu masy C504.2 do jej środka prowadzi odcinek o długości 0,525 mm i szerokości 0,30 mm. Wszystkie nowe przelotki są przelotowe i leżą poza padami SMT. Przy U1.107 i U1.108 skorygowano dojście do C509. Montaż pozostaje jednostronny dla wszystkich 220 obsadzanych pozycji SMT. Złącze KEL jest montowane ręcznie od spodu. [Wynik dla każdego pinu](Kontrola/Zasilanie_FPGA_CPLD_R05.csv) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv)

Numerację U1 sprawdzono w arkuszu T8Q144. Zasilanie 1,2 V obejmuje dziewięć pinów VCC i trzy analogowe VCCA. Dla U20 zastosowano tabelę wyprowadzeń TQ100 z DS056. [Efinix T8 Pinout](https://www.efinixinc.com/support/docsdl.php?pn=T8-PINOUT&s=ef) · [AMD/Xilinx DS056, str. 9](https://docs.amd.com/api/khub/documents/Apq5_VuQYO8FdMl_kxwWPA/content#page=9)

## Wyniki kontroli

| Sprawdzenie | Wynik R05 |
| --- | --- |
| KiCad 10.0.8 po wypełnieniu stref i ponownym otwarciu PCB | 389 brakujących połączeń |
| Pozostałe wskazania DRC | 0 błędów, 218 ostrzeżeń odziedziczonych z R04 |
| Schemat i PCB | 0 rozbieżności |
| ERC | 0 błędów, 17 ostrzeżeń etykiet przy pojedynczych pinach, jak w R04 |
| Grup wcześniej połączonych padów rozdzielonych w R05 | 0 |
| Złącza | 32/32 adresy KEL, 32/32 dane KEL, 5/5 sygnałów EXT, 12/12 pinów JTAG |
| Symulacja RTL | CN651 96/96 prób, reset FPGA 45/45, reset CPLD 24/24 |
| Przypisania logiki w manifeście | 92 piny U1 i 24 piny U20 zgodne z PCB |

Poza sprawdzonymi pinami U1 i U20 licznik DRC wskazuje jeszcze 118 przerw na GND, 72 na +5 V, 39 na +3,3 V i 10 na +1,2 V. Pozostałe 150 przypada na inne sieci. Są to wskazania połączeń w całym projekcie, w tym odłączonych fragmentów miedzi. Eksport netlisty wypisuje ostrzeżenie o anotacji w obu rewizjach. Porównanie eksportów R04 i R05 potwierdziło jednakowy zbiór przypisań sieć–element–pin. Pomiary napięć pod obciążeniem oraz rozruch sprzętu pozostają do wykonania. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Wyniki R05](Kontrola/Wyniki_R05.json)

## Powtórzenie testów

Z katalogu R05 w środowisku KiCada 10 z modułem Pythona `pcbnew` uruchom:

```sh
python3 Verification/tools/check_logic_power.py
python3 Verification/tools/check_kel_pcb.py
python3 Verification/tools/check_connectors.py
python3 przygotuj.py sprawdz
```

Porównanie z wcześniejszą płytką i raport dla każdego pinu można otrzymać poleceniem `python3 Verification/tools/check_logic_power.py --baseline ../R04/Hardware/Pistorm4000.kicad_pcb --csv porownanie.csv` przy układzie katalogów takim jak w repozytorium. [Kontrola KEL](Kontrola/Ciaglosc_KEL_R05.csv) · [Kontrola EXT](Kontrola/Ciaglosc_EXT_R05.csv) · [Kontrola JTAG](Kontrola/Ciaglosc_JTAG.csv)

## English

R05 connects all 40 FPGA and 15 CPLD power and ground pins to the corresponding regulator outputs or KEL ground. The whole-board open count falls from 438 to 389. KiCad reports no new DRC violations and no schematic-to-board differences. All previously connected pad groups remain intact. Power measurements under load and prototype bring-up are pending. [Per-pin continuity](Kontrola/Zasilanie_FPGA_CPLD_R05.csv) · [Terms and licences](LICENSES.md)

## Programowanie

Obie pionowe listwy THT mają raster 2,54 mm i odpowiadają SV1/SV2 z BFG9000 Rev.1.1. Patrząc od góry, pin 1 wyróżnia kwadratowy pad. Sygnały oznaczono na F.SilkS.

| Pin | Sygnał | JTAG1 · U20 XC95144XL | JTAG2 · U1 Trion T8Q144C4 |
| --- | --- | --- | --- |
| 1 | VTref 3,3 V | pad 57 | pad 23 |
| 2 | TDI | pad 45 | pad 27 |
| 3 | GND | pad 62 | pad 37 |
| 4 | TMS | pad 47 | pad 25 |
| 5 | TDO | pad 83 | pad 24 |
| 6 | TCK | pad 48 | pad 26 |

Pin 1 służy programatorowi jako odniesienie napięcia. Zasilanie karty przychodzi przez KEL. Na wszystkich 12 pinach sprawdzono ciągłość przez segmenty i przelotki w zapisanym pliku PCB. Sprawdzono cztery odgałęzienia FPGA do RN9. Dostęp do obu listew sprawdzono względem obrysu 65 × 56 mm Raspberry Pi. Przymiarka wtyku i próba elektryczna należą do uruchomienia prototypu. Przy programowaniu FPGA przez JTAG rozruch SPI z Pi powinien pozostawać nieaktywny. [Dokumentacja konfiguracji Trion, AN 006](https://www.efinixinc.com/docs/an006-configuring-trion-fpgas-v6.6.pdf)

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R05 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
