# PISTORM4000 REV.2 · R24

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R24 domyka obie linie INT2 i INT6 między buforem U21 a FPGA. Po wypełnieniu stref na całej płytce pozostało **11 otwartych połączeń na 11 sieciach**. W R23 było ich 13. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista otwartych sieci](Kontrola/Otwarte_sieci_R24.csv)

## Połączenia przerwań

| Sieć od U21 do FPGA | Styk KEL | Wejście → wyjście U21 | Pin FPGA | Długość U21 → FPGA |
| --- | --- | --- | --- | ---: |
| `P32SRC_INT2` | J400.82 | U21.13 → U21.7 | U1.132 | 87,656 mm |
| `P32SRC_INT6` | J400.43 | U21.15 → U21.5 | U1.134 | 79,173 mm |

Długości zmierzono po osi ścieżek, z pominięciem pionowej części przelotek. Na zapisanym PCB sprawdzono miedź po obu stronach U21, przyporządkowanie pinów obu kanałów i ciągłość ich wspólnego sygnału zezwolenia `P4_INPUT_OE_N` do pinu 19 bufora. [Mapa padów i pomiary](Kontrola/INT2_INT6_R24.csv)

Model nieodwracającego bufora SN74LVC244A sprawdzono dla czterech kombinacji poziomów logicznych na stykach KEL 82 i 43 przy obu stanach /OE. Przy /OE = 0 obydwa wyjścia odtwarzały poziom odpowiedniego wejścia. Przy /OE = 1 oba wyjścia modelu przechodziły w stan wysokiej impedancji. [Wyniki ośmiu prób](Kontrola/INT2_INT6_U21_R24.csv)

W manifeście FPGA piny 132 i 134 pozostają na liście `unused_fpga_gpio_input_only`. R24 przygotowuje fizyczne doprowadzenie obu sygnałów. Obecna logika przekazuje poziom przerwania do Raspberry Pi przez osobne linie IPL2…IPL0. Powtórzono ich testy, w tym 56 przejść między poziomami i siedem cykli IACK. [Manifest FPGA](Design/evidence/v198/firmware/PIN_MANIFEST.json) · [Test regresji IPL](Kontrola/IPL_RTL.txt)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 11 przerw, 0 innych błędów DRC i 0 rozbieżności między PCB a schematem. DRC wykazał 166 ostrzeżeń, w tym 0 nowych. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Wcześniejsze połączenia | Wszystkie grupy padów połączone w R23 zachowały ciągłość. Sprawdzono 32/32 linie DA, 16/16 linii danych Pi i 96/96 przypadków testu mapowania CN651. [Testy PCB](Kontrola/Testy_PCB_R24.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie i masa | Po przetrasowaniu i wypełnieniu stref połączono rozdzielone fragmenty GND i 3,3 V. Kontrola objęła 237 padów GND, 104 pady +5 V, 86 padów 3,3 V i 35 padów 1,2 V. [Wyniki i zmiany miedzi względem R23](Kontrola/Wyniki_R24.json) |
| Montaż | 220 pozycji SMT na górze i 0 na spodzie. [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |

## Powtórzenie testów

Z katalogu R24, w środowisku z KiCad 10 i modułem Python `pcbnew`, uruchom poniższe polecenia. Opcja `--baseline ../R23/Hardware/Pistorm4000.kicad_pcb` pozwala dodatkowo porównać przerwy z R23.

```sh
python3 Verification/tools/check_int_inputs.py
python3 Verification/tools/check_ipl.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r24-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R24 routes both buffered interrupt signals to the FPGA. KEL contact 82 reaches U1 pin 132 through U21, and contact 43 reaches U1 pin 134. PCB connectivity and the eight input/enable combinations of a digital U21 model were checked. The current FPGA manifest reserves both pins as unused inputs. The Pi receives encoded interrupt levels through the separate IPL inputs. After zone refill, 11 connections remain open across 11 nets, down from 13. Hardware measurements are pending. [Pin map and lengths](Kontrola/INT2_INT6_R24.csv) · [Open nets](Kontrola/Otwarte_sieci_R24.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R24 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
