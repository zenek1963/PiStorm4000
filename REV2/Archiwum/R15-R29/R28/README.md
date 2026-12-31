# PISTORM4000 REV.2 · R28

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R28 domyka linię zakończenia konfiguracji FPGA oraz obwód diody sygnalizującej zasilanie rdzenia 1,2 V. Po wypełnieniu stref liczba otwartych połączeń na całej płytce spadła z **5 do 3**. Pozostały po jednej przerwie na `P32SRC_NetQ1_1`, `P4_CORE_PRE1V8` i `P4_PERMIT_RAW`. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista otwartych sieci](Kontrola/Otwarte_sieci_R28.csv)

## Zmiany na płytce

| Sieć | Połączone pady | Zmiana |
| --- | --- | --- |
| `P32SRC_CDONE` | U1.34, R7.1, R10.2 | Między dwiema istniejącymi przelotkami poprowadzono 27,005 mm ścieżki na In3.Cu, zastępując niedokończony odcinek na In2.Cu. |
| `P32SRC_NetLED_1.2_1` | Q3.3, LED_1.2.1 | Dwa końce istniejących ścieżek połączono odcinkiem 19,940 mm na F.Cu. Cała sieć biegnie na górnej warstwie. |

Obie nowe trasy mają szerokość 0,20 mm i wykorzystują istniejące rozmieszczenie elementów. Wskaźnik konfiguracji korzysta z osobnej diody `LED_FPGA`. R7 podciąga dedykowany pin CDONE układu U1 do 3,3 V, a R10 łączy go z bazą Q6. W drugim obwodzie R5 doprowadza napięcie z szyny 1,2 V do bazy Q3. Kolektor Q3 steruje katodą `LED_1.2`, a anoda diody jest zasilana z +5 V przez RN10. [Połączenia obu wskaźników](Kontrola/CDONE_LED_R28.csv) · [Pin konfiguracyjny U1](Design/evidence/v198/firmware/PIN_MANIFEST.json)

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| Ciągłość obu wskaźników | Kontrola w KiCad objęła siedem sieci sygnałowych obu wskaźników oraz przypisania padów zasilania i masy. W R27 ten sam test wykrywa po jednej przerwie na dwóch trasowanych sieciach. W R28 wszystkie siedem ma ciągłość. [Test](Verification/tools/check_cdone_led.py) · [CSV](Kontrola/CDONE_LED_R28.csv) |
| DRC i ERC | 3 przerwy, 0 innych błędów DRC, 157 ostrzeżeń DRC (o 4 mniej niż w R27), 0 rozbieżności PCB–schemat. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Zasilanie i montaż | Ciągłość 462 padów zasilania i masy. Wszystkie 220 pozycji montowanych SMT znajduje się na górze. [Testy PCB](Kontrola/Testy_PCB_R28.txt) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |
| Magistrale i logika | Kontrola objęła 32 linie DA i 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Powtórzono regresję RTL, w tym 8 operacji TAS i przerwanie TAS resetem. Świecenie obu diod i progi przełączania tranzystorów wymagają pomiaru na prototypie. [CN651](Kontrola/CN651.json) · [Wyniki](Kontrola/Wyniki_R28.json) |

## Powtórzenie kontroli

W katalogu R28, w środowisku z KiCad 10 i modułem Python `pcbnew`, uruchom poniższe polecenia. Opcja `--baseline ../R27/Hardware/Pistorm4000.kicad_pcb` w teście wskaźników dodaje wyniki poprzedniej rewizji do CSV.

```sh
python3 Verification/tools/check_cdone_led.py --csv /tmp/pistorm4000-r28-led.csv
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r28-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R28 connects the dedicated CDONE pin of the Trion FPGA to the R7 pull-up and the R10/Q6 configuration indicator. A separate top-side trace joins the collector of Q3 to the cathode of the 1.2 V indicator. Both routes use 0.20 mm traces. No new vias were needed. After zone refill, the board has three opens across three nets, down from five. All seven signal nets in the two indicator circuits passed the copper continuity check. The board and logic regressions also passed. LED operation and transistor switching thresholds await prototype measurements. [Indicator check](Kontrola/CDONE_LED_R28.csv) · [Open nets](Kontrola/Otwarte_sieci_R28.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R28 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
