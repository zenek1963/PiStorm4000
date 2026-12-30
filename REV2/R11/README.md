# PISTORM4000 REV.2 · R11

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R11 domyka linię danych GPIO15 i rozprowadzenie zasilania za tranzystorem Q1 na karcie do Amigi 4000 Desktop Rev.B. Po wypełnieniu stref KiCad 10.0.8 raportuje **104 otwarte połączenia na 71 sieciach**. W R10 było ich 110 na 73 sieciach. [Projekt](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Pozostałe połączenia według sieci](Kontrola/Otwarte_sieci_R11.csv)

| Sieć | Sprawdzone pady | Przerwy R10 | Przerwy R11 |
| --- | --- | ---: | ---: |
| P32SRC_GPIO15 | JGPIO.10 i U1.79 | 3 | 0 |
| P32SRC_NetC19_1 | Q1.3, C19.1, C21.1, C328.1, C601.1, U12.9, U12.10, U13.7, U29.2, U29.3 | 3 | 0 |

## Dane między Raspberry Pi a FPGA

GPIO15 na pinie 10 złącza Raspberry Pi dochodzi do pinu 79 układu U1 (Trion T8). W manifeście FPGA jest to dwukierunkowy bit PI_D[7]. Trasa w R10 miała dwa odłączone fragmenty pomiędzy końcami połączonymi z padami. W R11 wszystkie segmenty i przelotki tej sieci mają ciągłość. Suma długości ścieżek na warstwach miedzi wynosi 100,297 mm. [Raport połączeń](Kontrola/GPIO15_zasilanie_R11.csv)

Test RTL zapisał i odczytał cztery słowa przez interfejs rejestrowy Pi–FPGA. Dwie pary wzorców różniły się wyłącznie bitem 7. Sprawdzono oba stany bitu w obu kierunkach, sterowanie wyjściem FPGA podczas odczytu oraz zwolnienie magistrali po odczycie i zapisie. [Wynik symulacji](Kontrola/GPIO15_RTL.txt)

## Zasilanie za Q1

Zasilanie +5 V od KEL dochodzi do Q1.2. Za tranzystorem, na Q1.3, osobna sieć P32SRC_NetC19_1 zasila wejścia IN układu U12 i VIN przetwornicy U29. Dochodzi również do wejść EN układów U13 i U29. C19 i C21 mają po 10 µF, a C328 i C601 po 22 µF. Sprawdzono dodatnie wyprowadzenia wszystkich czterech kondensatorów oraz ciągłość ich drugich padów do masy KEL.

| Nowy odcinek zasilania | Minimalna szerokość sprawdzanej trasy | Długość ścieżek | Zmiany warstwy |
| --- | ---: | ---: | ---: |
| Q1.3 → C19.1 | 0,90 mm | 29,464 mm | 2 |
| C19.1 → C601.1 | 0,90 mm | 6,541 mm | 0 |
| C21.1 → C601.1 | 0,75 mm | 27,116 mm | 2 |

Długości wyznaczono po środkach ścieżek na zapisanej PCB. Na **obu zmianach warstwy między Q1 a C19** zastosowano pary równoległych przelotek o średnicy miedzi 0,70 mm i otworze 0,32 mm. Trzecia para znajduje się na odgałęzieniu do C21. C19 i C601 łączy bezpośrednia ścieżka na górnej warstwie. [Pomiary odcinków zasilania](Kontrola/Tor_zasilania_Q1_R11.csv)

## Kontrole

| Sprawdzenie | Wynik R11 |
| --- | --- |
| DRC całej PCB | 104 otwarte połączenia, 0 innych błędów, 190 ostrzeżeń (197 w R10, 0 nowych) |
| Schemat i PCB | 0 rozbieżności |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń |
| Cztery główne szyny | GND 237/237 padów, +5 V 104/104, 3,3 V 86/86, 1,2 V 35/35 |
| Połączenia z poprzednich etapów | Pełna ciągłość 19 sieci sterowania, obu linii Kelvin oraz ADDR_LE i /BR |
| Grupy padów połączone w R10, które straciły ciągłość | 0 |
| KEL, EXT i JTAG | 32/32 adresy i 32/32 bity danych KEL, 5/5 sygnałów EXT, 12/12 pinów JTAG |
| Symulacje cyfrowe | GPIO15 4 zapisy i 4 odczyty, LE 8/8 cykli, CN651 96/96 prób, reset FPGA 45/45, sterowanie i reset CPLD 32/32 |
| Montaż SMT | 220 pozycji do obsadzenia na górze, 0 na spodzie |

Zmiany miedzi dotyczą wyłącznie dwóch sieci tego etapu. Pomiar spadku napięcia za Q1 pod obciążeniem oraz sprawdzenie sygnału GPIO15 przy współpracy z rzeczywistym Raspberry Pi pozostają do uruchomienia prototypu. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Wyniki R11](Kontrola/Wyniki_R11.json)

## Powtórzenie testów

Z katalogu R11, w środowisku z modułem Pythona `pcbnew` z KiCada 10, uruchom poniższe polecenia. Opcja `--baseline ../R10/Hardware/Pistorm4000.kicad_pcb --csv polaczenia.csv --paths zasilanie.csv` w pierwszym poleceniu zapisuje porównanie rewizji i pomiary tras zasilania.

```sh
python3 Verification/tools/check_gpio15_supply.py
python3 Verification/tools/check_board_power.py
python3 Verification/tools/check_kelvin.py
python3 Verification/tools/check_latch_br.py
python3 Verification/tools/check_bus_controls.py
python3 Verification/tools/check_connectors.py
python3 przygotuj.py sprawdz
```

Test sygnału GPIO15 w Icarus Verilog można uruchomić z tego samego katalogu.

```sh
iverilog -g2012 -s tb_gpio15 -o /tmp/pistorm4000-r11.vvp \
  Design/rtl/*.v Design/tools/v198/validation/tb_gpio15.sv
vvp /tmp/pistorm4000-r11.vvp
```

## English

R11 connects Raspberry Pi header pin 10 (GPIO15) to FPGA U1 pin 79 (PI_D[7]) and completes the ten-pad switched input supply after Q1. Copper changes are confined to those two nets. Four write/read test patterns passed at the digital Pi interface. KiCad reports 104 whole-board opens on 71 nets, down from 110 on 73 nets. Load testing of the switched supply and physical GPIO timing measurements remain pending. [Connectivity results](Kontrola/GPIO15_zasilanie_R11.csv) · [Open nets](Kontrola/Otwarte_sieci_R11.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R11 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
