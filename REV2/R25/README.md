# PISTORM4000 REV.2 · R25

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R25 domyka BGACK i HLT. Po ponownym wypełnieniu stref KiCad wykazał **9 otwartych połączeń na 9 sieciach**. W R24 było ich 11. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista pozostałych połączeń](Kontrola/Otwarte_sieci_R25.csv)

## Droga sygnału od KEL

| Sieć | Styk KEL | Wejście → wyjście bufora | Odbiornik | Długość od wyjścia bufora |
| --- | --- | --- | --- | ---: |
| `P32SRC_BGACK` | J400.8 | U22.15 → U22.5 | U20.7, wejście CPLD `kel_bgack_n` | 129,597 mm |
| `P32SRC_BGACK` | J400.8 | U22.15 → U22.5 | U1.106, rezerwowe wejście FPGA | 88,072 mm |
| `P32SRC_HLT` | J400.4 | U21.4 → U21.16 | U1.131, wejście FPGA `BUS_HALT_N` | 74,630 mm |

BGACK dochodził już w R24 do wejścia arbitrażu w CPLD. W R25 połączono z tą siecią pad FPGA U1.106 i usunięto poprzednią ślepą końcówkę. Druga nowa trasa łączy wyjście bufora HALT z wejściem FPGA. Pomiary w tabeli obejmują całą drogę po osi ścieżek od bufora do odbiornika, z pominięciem pionowej części przelotek. Na zapisanym PCB sprawdzono również połączenia od KEL do wejść buforów i sygnał zezwolenia na U22.19 oraz U21.1. [Mapa padów i pomiary](Kontrola/BGACK_HLT_R25.csv) · [Przypisania logiki](Design/evidence/v198/firmware/PIN_MANIFEST.json)

## Zachowanie w symulacji

**BGACK.** Model urządzenia DMA zgłosił żądanie /BR i po otrzymaniu przydziału wystawił /BGACK. Po wycofaniu /BR test przez 24 takty sprawdzał, że przy aktywnym /BGACK banki procesora pozostają odłączone, a CPLD blokuje rozpoczęcie nowego cyklu. Po zwolnieniu /BGACK procesor odzyskał magistralę. Sprawdzono także wycofanie /BR bez potwierdzenia przydziału. [Log BGACK](Kontrola/BGACK_RTL.txt) · [Kod testu CPLD](Design/tools/v198/validation/tb_cpld_reset_acceptance.sv)

**HLT.** Dla odczytu i zapisu wykonano po cztery próby. Z nieaktywnym /HALT transfer zakończył się poprawnie. Przy aktywnym /HALT cykl czekał na DSACK, po czym host otrzymał status błędu silnika magistrali (kod 4). Sprawdzono również /HALT z /BERR oraz impuls /HALT o długości 2 ns w cyfrowym modelu RTL. W każdym przypadku zliczono jeden strob /AS i jeden wynik dla hosta. Minimalny czas impulsu na sprzęcie wymaga pomiaru na prototypie. [Log HALT](Kontrola/HLT_RTL.txt) · [Kod testu FPGA](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 9 przerw i 0 innych błędów DRC. Pozostało 165 ostrzeżeń, w tym 0 nowych. Usunięcie ślepej końcówki BGACK usunęło jedno wcześniejsze ostrzeżenie. PCB i schemat mają 0 rozbieżności. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Zachowano wszystkie grupy padów połączone w R24. Sprawdzono ciągłość 32/32 linii DA oraz 16/16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. [Testy PCB](Kontrola/Testy_PCB_R25.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Ciągłość 237 padów GND, 104 padów +5 V, 86 padów 3,3 V i 35 padów 1,2 V. Obsada SMT to 220 pozycji na górze i 0 od spodu. [Wyniki i zmiany miedzi](Kontrola/Wyniki_R25.json) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |

## Powtórzenie testów

Z katalogu R25, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R24/Hardware/Pistorm4000.kicad_pcb` dodaje porównanie połączeń z R24.

```sh
python3 Verification/tools/check_bgack_halt.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r25-drc.json Hardware/Pistorm4000.kicad_pcb
iverilog -g2012 -s tb_cpld_reset_acceptance -Ptb_cpld_reset_acceptance.CHECK_BGACK=1 -o /tmp/r25-bgack.vvp $(find Design/rtl -name '*.v') Design/tools/v198/validation/tb_cpld_reset_acceptance.sv
vvp /tmp/r25-bgack.vvp
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_HALT=1 -o /tmp/r25-halt.vvp $(find Design/rtl -name '*.v') Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/r25-halt.vvp
```

## English

R25 completes the BGACK branch to FPGA pin 106 and connects buffered HALT to FPGA pin 131. CPLD pin 7 remains the active BGACK arbitration input. KiCad confirms nine open connections on nine nets, down from eleven. The RTL tests covered acknowledged and withdrawn DMA requests and eight host read/write cases with HALT, BERR and DSACK. Hardware timing remains to be measured. [Pin map](Kontrola/BGACK_HLT_R25.csv) · [Open nets](Kontrola/Otwarte_sieci_R25.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R25 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
