# PISTORM4000 REV.2 · R04

**Użytek prywatny i niekomercyjny / Private, non-commercial use only.** Warunki dotyczą projektu sprzętowego RetroZen. Wykaz autorów, zakres licencji MIT, licencje Emu68 i pozostałych składników są w [LICENSES.md](LICENSES.md).

W R04 domknięto dziewięć pozostałych sieci złącza KEL karty do Amigi 4000 Desktop Rev.B oraz pięć sygnałów diagnostycznych EXT. KiCad 10.0.8 po wypełnieniu stref i ponownym otwarciu PCB wskazał **438 brakujących połączeń**, o 22 mniej niż w R03. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb)

| Kontrola | R03 | R04 |
| --- | ---: | ---: |
| Sieci KEL z przerwą między padami | 9 | **0** |
| Kompletne linie adresowe i danych KEL | 32 + 32 | **32 + 32** |
| Kompletne sieci sygnałowe EXT | 0/5 | **5/5** |
| Brakujące połączenia na całej PCB | 460 | **438** |
| Ostrzeżenia DRC | 230 | **218** |

## Złącze KEL

| Styk J400 | Sieć w KiCadzie | Pady połączone ze stykiem w R04 |
| ---: | --- | --- |
| 5 | `P32SRC_P93` | U6.3 |
| 17 | `P4000_KEL__BOSS` | R4.1, U23.2 |
| 21 | `P4000_KEL__STERM` | U30.3 |
| 24 | `P32SRC_P104` | U7.8 |
| 43 | `P4000_KEL__INT6` | U21.15 |
| 67 | `P4000_KEL__DMAEN` | U23.11 |
| 101 | `P4000_KEL__CIOUT` | U7.4 |
| 121 | `P32SRC_P90` | U6.8 |
| 124 | `P32SRC_P82` | U21.8 |

Raport obejmuje 137 nazwanych sieci KEL poza masą i NC. Spośród nich 121 ma co najmniej dwa pady, a 16 występuje w netliście wyłącznie na jednym styku J400. DRC nie zgłasza przerw na żadnej ze 137 sieci. Osobno potwierdzono połączenie wszystkich 45 styków masy J400 z EXT.9 oraz ciągłość wszystkich 24 doprowadzeń +5 V od KEL. [Wynik dla każdej sieci i numery padów](Kontrola/Ciaglosc_KEL_R04.csv)

Dziewięć sieci KEL i pięć sieci EXT wymagało 14 połączeń między grupami padów. Pozostałe osiem wskazań zniknęło dzięki włączeniu dawnego fragmentu miedzi do trasy BOSS i usunięciu siedmiu odłączonych grup ścieżek z sieci KEL. Te siedem grup obejmowało 31 segmentów i pięć przelotek. Przed usunięciem sprawdzono, że żadna nie dochodziła do padu. Po wypełnieniu stref połączono również dwa fragmenty szyny +5 V, aby zachować zasilanie U6 i C405. Ponowny pomiar wszystkich grup padów potwierdził zachowanie ciągłości z R03. [Kontrola padów zasilania](Kontrola/Zasilanie_R04.csv)

## Złącze diagnostyczne EXT

EXT to opcjonalna listwa pomiarowa 2×5 o rastrze 2,54 mm. Na prototypie służy do obserwacji sygnałów sondą oscyloskopu lub analizatora logicznego. Przy zwykłym użytkowaniu karty EXT można pozostawić nieobsadzone. JTAG1 służy do programowania CPLD U20, JTAG2 do programowania FPGA U1.

| Pin EXT | Funkcja | Sprawdzone połączenie na PCB |
| ---: | --- | --- |
| 1 | HOLD_REQ · żądanie wstrzymania | R341.1, U1.135, U24.3 |
| 2 | NEW_CYCLE_PERMIT · zezwolenie na nowy cykl | R342.1, U1.137, U24.6 |
| 3 | QUIESCENT_ACK · potwierdzenie wstrzymania cykli | R339.1, U1.136, U20.24 |
| 4 | FPGA_READY · gotowość FPGA | R338.1, U1.138, U20.25 |
| 5 | FPGA_POWER_GOOD · stan zasilania FPGA | R370.2, R371.1, U1.139 |
| 6–8 | NC | Pady bez ścieżek |
| 9 | GND | Masa złącza KEL |
| 10 | +3,3 V | Wyjście U12, pady 1 i 2 |

[Raport ciągłości EXT](Kontrola/Ciaglosc_EXT_R04.csv)

## Sprawdzenia

Poza 438 brakującymi połączeniami DRC wykazał 0 błędów i 218 ostrzeżeń dotyczących nadruku i pozostałości tras. Schemat i PCB są zgodne. Symulacja mapowania CN651 przeszła 96/96 prób. Symulacje resetu przeszły 45 sprawdzeń U1 i 24 sprawdzenia U20. Kontrola objęła 116 przypisań pinów logiki oraz ciągłość 12 pinów JTAG. Próba czasowa magistrali, pomiary sygnałów EXT i uruchomienie na fizycznej Amidze pozostają do wykonania. [DRC](Kontrola/DRC_KiCad.json) · [Wynik etapu](Kontrola/Wyniki_R04.json) · [Symulacja mapowania](Kontrola/CN651.json)

Z katalogu R04 można powtórzyć kontrole z użyciem Pythona z modułem `pcbnew` KiCada 10. Polecenie `python3 Verification/tools/check_connectors.py` sprawdza KEL i EXT, a `python3 Verification/tools/check_kel_pcb.py` sprawdza mapę 64 linii adresowych i danych. Polecenie `python3 przygotuj.py sprawdz` weryfikuje powiązanie PCB z manifestem U1 i U20.

Wszystkie 220 obsadzanych pozycji SMT znajduje się na górze. Dolna warstwa pasty jest pusta. Złącze KEL montuje się ręcznie od spodu, obie listwy JTAG i EXT od góry. [Pozycje SMT do przeglądu](Kontrola/Pozycje_SMT_robocze.csv)

## English

R04 completes the nine remaining KEL nets and all five EXT diagnostic signals. The 45 ground contacts on KEL connect to EXT pin 9. EXT pin 10 connects to the 3.3 V regulator and pins 6–8 are NC. KiCad reports 438 open connections across the board, down from 460. This is a routing checkpoint. Timing and prototype bring-up are pending. [Connector report](Kontrola/Ciaglosc_EXT_R04.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R04 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
