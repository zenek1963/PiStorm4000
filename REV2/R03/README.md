# PISTORM4000 REV.2 · R03

**Użytek prywatny i niekomercyjny / Private, non-commercial use only.** Warunki dotyczą projektu sprzętowego RetroZen. Wykaz autorów, zakres licencji MIT, licencje Emu68 i pozostałych składników są w [LICENSES.md](LICENSES.md).

W R03 domknięto magistrale adresową i danych przy złączu KEL 200 karty do Amigi 4000 Desktop Rev.B. Kontrola KiCad 10.0.8 obejmuje każdą sieć od rzeczywistego styku J400 do wszystkich przypisanych do niej padów, w tym odgałęzienia do drabinek rezystorowych. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb)

| Kontrola po wypełnieniu stref miedzi | R02 | R03 |
| --- | ---: | ---: |
| Kompletne linie adresowe A0–A31 | 14/32 | **32/32** |
| Kompletne linie danych D0–D31 | 21/32 | **32/32** |
| Wszystkie kompletne sieci KEL z pominięciem wspólnej masy i NC | 99/137 | **128/137** |
| Otwarte sieci KEL | 38 | **9** |
| Brakujące połączenia na całej PCB | 490 | **460** |

Domknięte linie adresowe obejmują A0, A2, A5, A8, A9, A10, A11, A15, A21, A22, A23, A24, A26, A27, A28, A29, A30, A31. Domknięte linie danych obejmują D8, D9, D10, D14, D15, D16, D19, D20, D27, D28, D29. Na D10 osobne grupy tworzyły J400.160, RN6.6 i U4.8. Ich połączenie usunęło dwie przerwy, dlatego 29 domkniętych linii dało spadek o 30 połączeń całej płytki. [Wszystkie 137 sieci KEL, numery padów i stan połączeń](Kontrola/Ciaglosc_KEL_R03.csv)

Po trasowaniu połączono rozdzielone fragmenty stref +5 V i +3,3 V. Powtórny odczyt PCB potwierdził ciągłość wszystkich 24 doprowadzeń +5 V od KEL, zasilania i masy przeniesionych układów oraz wszystkich grup padów już połączonych w R02. [Wyniki dla padów zasilania](Kontrola/Zasilanie_R03.csv)

## Sprawdzenia

Po zapisaniu i ponownym otwarciu PCB pełny licznik KiCada wskazał 460 otwartych połączeń. DRC wykazał 230 ostrzeżeń dotyczących nadruku i pozostałości tras. Poza brakującymi połączeniami nie zgłosił błędów. Zgodność sieci schematu i PCB przeszła bez różnic. Symulacja RTL mapowania CN651 przeszła 96/96 prób. Symulacje resetu przeszły 45 sprawdzeń U1 i 24 sprawdzenia U20. Sprawdzono także 116 przypisań pinów logiki oraz ciągłość 12 pinów JTAG. Weryfikacja czasowa magistrali i próba na fizycznej Amidze pozostają do wykonania. [DRC](Kontrola/DRC_KiCad.json) · [Wynik etapu](Kontrola/Wyniki_R03.json) · [Symulacja mapowania](Kontrola/CN651.json)

Kontrolę miedzi można powtórzyć w katalogu R03 w Pythonie z modułem `pcbnew` KiCada 10. W systemie Linux z pakietem KiCad polecenie ma postać `/usr/bin/python3 Verification/tools/check_kel_pcb.py`. Polecenie `python3 przygotuj.py sprawdz` sprawdza powiązanie PCB z manifestem U1 i U20.

## Montaż i złącze EXT

220 obsadzanych pozycji SMT znajduje się na górze. Dolna warstwa pasty jest pusta. Złącze KEL jest przewlekane i montowane ręcznie od spodu. JTAG1, JTAG2 i EXT są przewlekane i montowane od góry. [Pozycje SMT do przeglądu](Kontrola/Pozycje_SMT_robocze.csv)

EXT to opcjonalna listwa diagnostyczna 2×5 o rastrze 2,54 mm do podłączenia sond w czasie uruchamiania karty. JTAG1 służy do programowania CPLD U20, JTAG2 do FPGA U1. EXT można pozostawić nieobsadzone przy zwykłym użytkowaniu.

| Pin EXT | Funkcja na schemacie | Stan ścieżki w R03 |
| ---: | --- | --- |
| 1 | HOLD_REQ · żądanie wstrzymania | Ciągłość do U1.135 i R341.1. Otwarte do U24.3. |
| 2 | NEW_CYCLE_PERMIT · zezwolenie na nowy cykl | Ciągłość do U1.137 i R342.1. Otwarte do U24.6. |
| 3 | QUIESCENT_ACK · potwierdzenie wstrzymania cykli | Ciągłość do U20.24 i R339.1. Otwarte do U1.136. |
| 4 | FPGA_READY · gotowość FPGA | Pad EXT.4 czeka na połączenie. |
| 5 | FPGA_POWER_GOOD · stan zasilania FPGA | Pad EXT.5 czeka na połączenie. |
| 6–8 | NC | Wolne. |
| 9 | GND | Połączony z masą karty. |
| 10 | +3,3 V | Połączony z szyną +3,3 V. |

## English

R03 closes all 32 address and all 32 data lines at the A4000D Rev.B CPU connector, including resistor-array branches. Nine other KEL nets and 460 board-wide connections remain open. All previously connected pad groups and the 24 individual +5 V connector feeds passed the copper regression check. This is a routing checkpoint. Board timing and hardware operation have yet to be verified. [Connectivity report](Kontrola/Ciaglosc_KEL_R03.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R03 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
