# PISTORM4000 REV.2 · R09

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R09 domyka pomiar napięć 3,3 V i 1,2 V na karcie do Amigi 4000 Desktop Rev.B. Po wypełnieniu stref KiCad 10.0.8 raportuje **117 otwartych połączeń na 75 sieciach**. W R08 było to 122 na 77 sieciach. [Projekt](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Pozostałe połączenia według sieci](Kontrola/Otwarte_sieci_R09.csv)

## Tory pomiarowe

| Sieć | Początek i koniec odcinka | Przerwy R08 | Przerwy R09 | Suma długości ścieżek w R09 |
| --- | --- | ---: | ---: | ---: |
| P4_IO_SENSE_KELVIN | R369.2 → U27.1 (SENSE) | 3 | 0 | 94,304 mm |
| P4_CORE_SENSE_KELVIN | R368.2 → R361.1 (wejście dzielnika) | 2 | 0 | 70,210 mm |
| P4_SENSE_1V2 | R361.2, R362.1 i U26.1 (SENSE) | 0 | 0 | 4,155 mm |

**I/O 3,3 V.** Sprawdzono ciągłość szyny od U12.1 do R369.1 oraz osobnego przewodu pomiarowego od drugiego padu rezystora R369 (0 Ω) do wejścia SENSE nadzorcy U27.

**Rdzeń 1,2 V.** Szyna od U13.1 dochodzi do R368.1. Za rezystorem R368 (0 Ω) przewód pomiarowy dochodzi do R361 (105 Ω). Węzeł między R361 a R362 (1 kΩ) ma ciągłość z wejściem SENSE układu U26, a drugi pad R362 ma ciągłość z masą KEL. Przy dokładnie 1,200 V i nominalnych rezystancjach dzielnik daje na U26.1 około 1,086 V. Napięcie i progi przełączenia pozostają do pomiaru na prototypie. [Raport trzech sieci](Kontrola/Pomiary_Kelvin_R09.csv)

Każda z dwóch sieci Kelvin ma dokładnie dwa pady. W R08 ścieżki między nimi składały się z kilku rozdzielonych fragmentów, stąd pięć wskazań KiCada. W R09 wszystkie pady, ścieżki i przelotki każdej sieci tworzą jeden obszar miedzi. Zachowano długi środkowy fragment toru I/O, a krótkie odłączone końcówki w obu torach zastąpiono ciągłymi trasami. Zmiany miedzi dotyczą wyłącznie tych dwóch sieci. Długości w tabeli obejmują sumę segmentów na warstwach miedzi, bez długości pionowej przelotek.

## Wyniki kontroli

| Sprawdzenie | Wynik R09 |
| --- | --- |
| DRC całej PCB | 117 otwartych połączeń, 0 innych błędów, 203 ostrzeżenia (211 w R08, 0 nowych) |
| Schemat i PCB | 0 rozbieżności |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń |
| Zasilanie i masa | 86/86 padów 3,3 V, 35/35 padów 1,2 V, 104/104 pady +5 V, 237/237 padów GND |
| Sterowanie /OE i POWER_GOOD | 19/19 sieci, 79/79 padów |
| Pady wcześniej połączone, które straciły ciągłość | 0 |
| Złącza | KEL 32/32 adresy i 32/32 dane, EXT 5/5 sygnałów, JTAG 12/12 pinów |
| Symulacje cyfrowe | CN651 96/96, reset FPGA 45/45, sterowanie i reset CPLD 32/32 |
| Montaż SMT | 220 pozycji do obsadzenia na górze, 0 na spodzie |

[DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Podsumowanie testów R09](Kontrola/Wyniki_R09.json)

## Powtórzenie kontroli

W katalogu R09, z modułem Pythona `pcbnew` z KiCada 10, uruchom poniższe polecenia. Opcja `--baseline ../R08/Hardware/Pistorm4000.kicad_pcb --csv kelvin.csv` w pierwszym poleceniu zapisuje porównanie obu rewizji.

```sh
python3 Verification/tools/check_kelvin.py
python3 Verification/tools/check_board_power.py
python3 Verification/tools/check_bus_controls.py
python3 Verification/tools/check_logic_power.py
python3 Verification/tools/check_connectors.py
python3 Verification/tools/check_kel_pcb.py
python3 przygotuj.py sprawdz
```

## English

R09 completes the 3.3 V sense trace from R369 to U27 and the 1.2 V sense trace from R368 to the R361/R362 divider. The divider node is connected to U26.1 and R362 returns to ground. KiCad reports 117 open connections on 75 nets, down from 122 on 77 nets in R08. Only the two Kelvin nets required copper changes. All four main supply rails passed continuity after zone refill. The supervisor trip voltages and timing still require hardware measurements. [Voltage-sense report](Kontrola/Pomiary_Kelvin_R09.csv) · [Open nets](Kontrola/Otwarte_sieci_R09.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R09 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
