# PISTORM4000 REV.2 · R29

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

Trasowanie wszystkich połączeń według schematu jest domknięte. KiCad 10.0.8 po wypełnieniu stref wykazał **0 otwartych połączeń na całej płytce**, 0 błędów DRC i 0 rozbieżności PCB–schemat. W R28 pozostawały trzy otwarte sieci. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pełny raport DRC](Kontrola/DRC_KiCad.json)

## Ostatnie trzy sieci

| Sieć | Połączone pady | Wynik |
| --- | --- | --- |
| `P32SRC_NetQ1_1` | R2.1, Q1.1, Q2.3 | Rezystor podciągający jest połączony z bramką tranzystora Q1 i kolektorem Q2. Nowy odcinek na F.Cu ma szerokość 0,18 mm. |
| `P4_CORE_PRE1V8` | L1.2, C602.1, U29.6, C329.1, U13.9 i U13.10 | Połączono wyjście filtra przetwornicy 1,8 V z obydwoma wejściami regulatora 1,2 V. Nowe ścieżki mają szerokość 0,45 mm. Na całej drodze od L1.2 do wejść U13 i obu kondensatorów sprawdzono ciągłość przez ścieżki o szerokości co najmniej 0,35 mm. |
| `P4_PERMIT_RAW` | U20.20, R344.1, U24.5 | Wyjście zezwolenia na nowy cykl z CPLD dochodzi do wejścia bufora U24 oraz rezystora ściągającego do masy. Sprawdzono dalszy tor od wyjścia U24.6 do FPGA U1.137 i złącza EXT.2. |

Przy prowadzeniu szyny 1,8 V lokalnie skorygowano przebieg `P4000_KEL__RMC` i `P4_CORE_LDO_NR_SS`. Po wypełnieniu stref przy U13 połączono dwie istniejące przelotki masy ścieżką 0,60 mm na In3.Cu. Końcowa kontrola objęła również te trzy sieci. [Pady i liczba przerw przed i po zmianie](Kontrola/Trzy_ostatnie_sieci_R29.csv) · [Zmiany miedzi i wyniki pomiarów](Kontrola/Wyniki_R29.json)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad | Po zapisaniu PCB powtórzono wypełnienie stref i kontrolę z opcją zakończenia błędem przy dowolnym błędzie DRC. Oba przebiegi potwierdziły 0 przerw oraz zgodność PCB ze schematem. [DRC](Kontrola/DRC_KiCad.json) |
| Ostrzeżenia | Pozostały 153 ostrzeżenia DRC (157 w R28). Spośród nich 112 dotyczy nadruku, 38 końcówek ścieżek i 3 przelotek oznaczonych przez KiCad jako `via_dangling`. ERC zgłasza 0 błędów i 17 ostrzeżeń. [ERC](Kontrola/ERC_KiCad.json) |
| Zasilanie i montaż | Ciągłość wszystkich 462 padów zasilania i masy. Wszystkie 220 pozycji montowanych SMT znajduje się na górze. [Testy PCB](Kontrola/Testy_PCB_R29.txt) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |
| Magistrale i RTL | Sprawdzono 32 linie DA i 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. W symulacji CPLD sprawdzono m.in. blokadę nowych cykli po resecie i po utracie sygnału POWER_GOOD. [CN651](Kontrola/CN651.json) · [Symulacja CPLD](Kontrola/Reset_cpld.txt) |

R29 ma status prototypu. Do weryfikacji sprzętowej pozostają napięcia pod obciążeniem i pierwszy rozruch w A4000D Rev.B.

## Powtórzenie kontroli

W katalogu R29, w środowisku z KiCad 10 i modułem Python `pcbnew`, uruchom poniższe polecenia. Opcja `--baseline ../R28/Hardware/Pistorm4000.kicad_pcb` w teście ostatnich trzech sieci uzupełnia kolumnę z wynikami poprzedniej rewizji.

```sh
python3 Verification/tools/check_final_routing.py --csv /tmp/pistorm4000-r29-routing.csv
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --severity-error --exit-code-violations --format json -o /tmp/pistorm4000-r29-errors.json Hardware/Pistorm4000.kicad_pcb
```

[Lista pozostałych sieci](Kontrola/Otwarte_sieci_R29.csv) zawiera sam nagłówek. Pełny raport DRC zawiera wszystkie ostrzeżenia.

## English

R29 closes the final three nets on the Amiga 4000 Desktop Rev.B accelerator. The Q1 supply-switch gate, the 1.8 V intermediate rail feeding U13 and the raw CPLD cycle-permit signal are connected. The complete board has zero unconnected items and zero DRC errors after a second zone refill. All 462 supply and ground pads passed continuity checks. The remaining 153 DRC warnings concern silkscreen, trace ends and vias. Load testing and the first hardware boot are pending. [Routing results](Kontrola/Trzy_ostatnie_sieci_R29.csv) · [Full DRC](Kontrola/DRC_KiCad.json) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R29 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
