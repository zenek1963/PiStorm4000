# PISTORM4000 REV.2 · R12

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R12 domyka cztery ostatnie linie magistrali danych Raspberry Pi 3 Model A+ – FPGA Trion T8. Na zapisanej płytce wszystkie **16 bitów PI_D[15:0]** ma ciągłość między złączem JGPIO a U1. Po wypełnieniu stref KiCad naliczył na całej płytce **100 otwartych połączeń na 67 sieciach**. W R11 było 104 na 71 sieciach. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Pozostałe połączenia według sieci](Kontrola/Otwarte_sieci_R12.csv)

| Sieć | Bit portu FPGA | Pin złącza Pi | Pad FPGA | Przerwy R11 | Przerwy R12 |
| --- | --- | --- | --- | ---: | ---: |
| P32SRC_GPIO9 | PI_D[1] | JGPIO.21 | U1.20 | 1 | 0 |
| P32SRC_GPIO12 | PI_D[4] | JGPIO.32 | U1.15 | 1 | 0 |
| P32SRC_GPIO14 | PI_D[6] | JGPIO.8 | U1.78 | 1 | 0 |
| P32SRC_GPIO18 | PI_D[10] | JGPIO.12 | U1.80 | 1 | 0 |

Sprawdzono rozmieszczenie fizycznych pinów złącza, przypisania wejścia, wyjścia i sterowania wyjściem każdego bitu w manifeście FPGA oraz spójność padów, ścieżek i przelotek w pliku PCB. Dla PI_D[9] kontrola obejmuje również odgałęzienie R3.1. Zmiany w trasowaniu dotyczą tylko czterech sieci wymienionych w tabeli. Pozostałe 12 linii danych zachowało ciągłość. [Mapa wszystkich 16 bitów](Kontrola/Magistrala_PI_D_R12.csv)

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| Test interfejsu Pi w Icarus Verilog | 32 zapisy i 32 poprawne odczyty z dwóch banków rejestru adresowego. Wzorce z pojedynczą jedynką i pojedynczym zerem przeszły przez każdy bit. |
| Kierunek magistrali | Podczas zapisu wyjścia FPGA wyłączone. Podczas odczytu FPGA wystawia pełne słowo. Po zwolnieniu magistrali wszystkie 16 linii wraca do wysokiej impedancji. |
| KiCad 10.0.8 | 100 otwartych połączeń, 0 innych błędów DRC. Ostrzeżenia spadły ze 190 do 185. 0 nowych ostrzeżeń i 0 rozbieżności PCB ze schematem. |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń. |
| Zasilanie i złącza | Potwierdzono ciągłość 462 padów GND, +5 V, 3,3 V i 1,2 V, toru zasilania za Q1, 137 sieci KEL, 5 sygnałów EXT oraz 12 pinów JTAG. |
| Pozostałe testy logiki | CN651 96/96, zatrzask adresu 8/8, reset FPGA 45/45, CPLD 32/32. |
| Montaż | 220 obsadzanych elementów SMT na górze, 0 na dole. |

Pomiar czasów na rzeczywistym połączeniu Pi–FPGA i start z Emu68 wymagają zmontowanego prototypu. [Test PI_D](Kontrola/Magistrala_PI_D_RTL.txt) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Wyniki R12](Kontrola/Wyniki_R12.json)

## Powtórzenie testów

Z katalogu R12, w środowisku z modułem Pythona pcbnew z KiCada 10 i Icarus Verilog, uruchom:

```sh
python3 Verification/tools/check_pi_data.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_gpio15 -Ptb_gpio15.FULL_BUS=1 -o /tmp/pistorm4000-r12.vvp \
  Design/rtl/*.v Design/tools/v198/validation/tb_gpio15.sv
vvp /tmp/pistorm4000-r12.vvp
```

Porównanie z wcześniejszą płytką i eksport tabeli weryfikacyjnej są dostępne przez opcje `--baseline ../R11/Hardware/Pistorm4000.kicad_pcb --csv pi_data.csv` w pierwszym poleceniu.

## English

R12 routes the four remaining Raspberry Pi data lines to U1 and verifies all 16 bidirectional data bits against the FPGA pin manifest. The walking-one and walking-zero simulations passed 32 writes and 32 readbacks. KiCad reports 100 opens on 67 nets, down from 104 on 71 nets, with no new DRC warnings. Physical timing and startup with Emu68 await a prototype. [Pin map and continuity](Kontrola/Magistrala_PI_D_R12.csv) · [Open nets](Kontrola/Otwarte_sieci_R12.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R12 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
