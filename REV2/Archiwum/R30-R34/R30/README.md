# PISTORM4000 REV.2 · R30

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R30 usuwa wszystkie 41 zgłoszeń DRC dotyczących luźnych końcówek ścieżek i przelotek. Na całej płytce pozostało **0 otwartych połączeń, 0 błędów DRC i 112 ostrzeżeń dotyczących nadruku**. Wynik potwierdzono ponownym wypełnieniem stref w zapisanym pliku PCB. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Raport DRC](Kontrola/DRC_KiCad.json)

## Wyniki KiCad 10.0.8

| Kontrola | R29 | R30 |
| --- | ---: | ---: |
| Końcówki ścieżek zgłoszone przez DRC | 38 | 0 |
| Przelotki zgłoszone jako luźne | 3 | 0 |
| Nadruk wchodzący w otwarcie maski lutowniczej | 76 | 76 |
| Odstępy między elementami nadruku | 36 | 36 |
| **Ostrzeżenia DRC łącznie** | **153** | **112** |
| Otwarte połączenia | 0 | 0 |
| Błędy DRC / rozbieżności PCB–schemat | 0 / 0 | 0 / 0 |

## Zmiany w miedzi

Korekta objęła 20 sieci. Usunięto 186 zbędnych segmentów i 13 przelotek oraz skorygowano 15 segmentów. DRC wskazywał koniec odgałęzienia, które często obejmowało kilka odcinków i przejść między warstwami. Łączna długość ścieżek zmalała o 329,31 mm. [Zestawienie dla każdej sieci](Kontrola/Korekta_miedzi_R30.csv)

Na `P32SRC_P72` odgałęzienie od U4.22 dochodzi do wspólnego punktu ścieżek na F.Cu. Na `P32SRC_P77` odgałęzienie od RN8.7 dochodzi na In4.Cu do środka istniejącej przelotki. Zachowano ciągłość odpowiednio do styków KEL 196 i 176. Na linii zasilania od styku KEL 18 usunięto boczną końcówkę. Połączenie tego styku z rezystorem R377 przeszło oddzielną kontrolę. [Pady i liczby segmentów](Kontrola/Korekta_miedzi_R30.csv) · [Tory zasilania KEL](Kontrola/Tory_5V_KEL_R30.csv)

## Sprawdzenia

- Porównanie R29 i R30 potwierdziło te same grupy połączonych padów w całym projekcie. Na każdej z 20 poprawionych sieci sprawdzono również, że wszystkie pozostałe ścieżki i przelotki dochodzą do jej padów. Sprawdzenie objęło 68 padów. [Test miedzi](Verification/tools/check_copper_cleanup.py) · [Wyniki](Kontrola/Wyniki_R30.json)
- Powtórzono pełny DRC z wypełnieniem stref i kontrolą zgodności ze schematem. Reguły projektu odpowiadają R29. Pozostałe 112 ostrzeżeń ma te same typy i wskazuje te same obiekty co w R29. ERC zgłasza 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json)
- Kontrola PCB potwierdziła ciągłość 462 padów zasilania i masy, 32 linii DA oraz 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Powtórzono symulacje RTL, w tym reset CPLD, przerwania i transakcje magistrali. [Testy PCB](Kontrola/Testy_PCB_R30.txt) · [CN651](Kontrola/CN651.json) · [Symulacja CPLD](Kontrola/Reset_cpld.txt)

R30 ma status prototypu. Pomiary pod obciążeniem i pierwszy rozruch w A4000D Rev.B pozostają do wykonania na sprzęcie.

## Powtórzenie kontroli

W katalogu R30, w środowisku z KiCad 10 i modułem Python `pcbnew`, uruchom poniższe polecenia. Do porównania z R29 dodaj w pierwszym poleceniu `--baseline ../R29/Hardware/Pistorm4000.kicad_pcb --csv /tmp/r30-miedz.csv`.

```sh
python3 Verification/tools/check_copper_cleanup.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r30-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R30 resolves all 38 dangling-track and three dangling-via warnings on 20 nets. All 68 pads on those nets remain connected. The complete board has zero opens and zero DRC errors after a second zone refill. The 112 remaining warnings concern only silkscreen, including 76 solder-mask clipping and 36 clearance findings. Board-level checks and RTL regressions passed. Hardware bring-up is pending. [Per-net copper changes](Kontrola/Korekta_miedzi_R30.csv) · [Full DRC](Kontrola/DRC_KiCad.json) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R30 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
