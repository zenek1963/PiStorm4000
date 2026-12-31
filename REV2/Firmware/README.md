# REV.2 R42 · wsady FPGA i CPLD oraz programowanie JTAG

**Status wydania: przygotowanie i testy RTL. Pliki do programowania oczekują na kompilację w Efinity i ISE 14.7 oraz kontrolę czasową.** Poniższe nazwy to oczekiwane wyniki kompilacji. Pierwsze programowanie na stole pozostaje do wykonania. Instrukcja dotyczy PCB REV.2 z pakietu R38, z gniazdami 1×6. [Wyniki wykonanych testów](Wyniki_R42.json) · [Projekt sprzętowy](../R38/README.md)

| Układ | Projekt | Plik na JTAG | Raport do oceny |
| --- | --- | --- | --- |
| U20 · Xilinx XC95144XL-10TQG100C | ISE 14.7 z obsługą XC9500XL, cel `xc95144xl-10-tq100` | `p4000_v198_cpld.jed` na JTAG1, zapis nieulotny | `p4000_v198_cpld.tim` z TAEngine i raport dopasowania |
| U1 · Efinix Trion T8Q144C4 | Efinity z obsługą T8Q144, model czasowy C4 | `p4000_v198.bit` na JTAG2, konfiguracja ulotna CRAM | `p4000_v198.timing.rpt` i `p4000_v198.place.rpt` |

Nazwa `v198` pochodzi od modułów RTL. Rewizję identyfikuje PCB i skróty jej źródeł. SHA-256 płytki REV.2 użytej w tym sprawdzeniu to `ea0166630f642a3a5a501275ea429be770a179f8455b24ac2e7c6db4eefbce89`. [Projekty Efinity i ISE](../R38/Design/rtl/board_v198)

## Kompilacja na stanowisku z narzędziami producenta

Wykonuj polecenia z katalogu głównego repozytorium. Użyj dwóch oddzielnych terminali z Pythonem 3 obsługującym skrypty projektu (np. 3.11). W pierwszym załaduj środowisko ISE 14.7 z narzędziami `xst`, `ngdbuild`, `cpldfit`, `taengine`, `hprep6` w PATH. W drugim załaduj środowisko Efinity zgodnie z instrukcją instalacji. Sprawdź dostępność DesignAPI, `EFINITY_HOME`, `EFXPT_HOME` i licencji. Skrypt tworzy oddzielny katalog dla każdej próby. [Sterownik kompilacji i walidacji](../R38/przygotuj.py)

```sh
# Kontrola projektu wejściowego
python3 REV2/R38/przygotuj.py sprawdz

# Terminal z ISE 14.7
python3 REV2/R38/przygotuj.py cpld --wyniki ../wyniki-pistorm4000

# Terminal z Efinity
python3 REV2/R38/przygotuj.py fpga --wyniki ../wyniki-pistorm4000
```

Zachowaj cały katalog wskazany przez skrypt, w tym `implementation.json`, dzienniki, raporty i kopię źródeł. W katalogu implementacji plik JED leży w `rtl/board_v198/`, a plik BIT i raporty FPGA w `rtl/board_v198/outflow/`. Projekt generuje też pliki HEX/BIN dla ścieżki pasywnego SPI. Do okna programowania JTAG FPGA wskaż **BIT**. Zapisz wersje narzędzi i SHA-256 obu plików użytych przy programowaniu.

## Jak ocenić raporty czasowe

1. **U20.** W raporcie dopasowania sprawdź układ, obudowę, prędkość −10, zgodność 24 przypisanych sygnałów i pozostawienie nieużywanych I/O w wysokiej impedancji. W `.tim` odszukaj ograniczenie `TS_cpu_clk` dla 40 ns. Zapisz uzyskany najkrótszy dopuszczalny okres i margines do 40 ns, najgorszą ścieżkę oraz opóźnienia wejście–wyjście dla arbitrażu i odłączenia buforów. Osobno oceń asynchroniczne wyłączenia, reset i synchronizatory.
2. **U1.** Potwierdź w implementacji obudowę Q144, model C4, przypisania padów i konfigurację PLL. Zegar odniesienia ma 25 MHz (40 ns), drugi zegar 100 MHz (10 ns) z przesunięciem +90°, czyli +2,5 ns względem początku okresu 100 MHz. Sprawdź rzeczywiste zegary i przejścia między nimi po trasowaniu. Dla każdej badanej domeny i relacji zapisz najgorszy margines setup i hold oraz liczbę naruszeń. Ujemny margines lub pominięta wymagana ścieżka pozostawia wynik otwarty.
3. **Timingi zewnętrzne.** Obecne SDC zawiera ograniczenia zegarów wewnętrznych, a UCF okres zegara CPLD. W REV.2 R38 brakuje kompletnego budżetu min./maks. wejść i wyjść względem KEL. Sprawdź osobno DA względem zamknięcia zatrzasków przez ADDR_LE, odpowiedzi STERM/DSACK względem CPU_CLK, przełączanie kierunku i /OE buforów oraz GPIO Pi. Udokumentuj założenia dla A4000D Rev.B, obciążenie i wszystkie istotne ścieżki poza analizą. Dodatni margines wewnętrzny sam nie potwierdza pracy magistrali. [SDC FPGA](../R38/Design/rtl/board_v198/p4000_v198_internal.sdc) · [UCF CPLD](../R38/Design/rtl/board_v198/p4000_v198_cpld.ucf)

## Stanowisko i dwa niezależne złącza

Programuj kartę na stole z odłączonym KEL i zdjętym Raspberry Pi. Zostaw nieobsadzony R345 (ARM), sprawdź niski stan na R337.1. Uruchom i potwierdź lokalne szyny według próby B z R40, z tymczasowym sygnałem obecności Pi na J2.17. Samo +5 V na J3 nie włącza wszystkich regulatorów. Na odłączonym programatorze sprawdź 3,23–3,37 V między pinem 1 i 3 danego złącza i 1,19–1,24 V na C22.1 względem J3.2. Do zmian wiązki wyłącz wyjścia i poczekaj na zanik napięć. Programator ma wykrywać napięcie celu i utrzymywać wyjścia nieaktywne przy wyłączonej karcie. Pin 1 jest odniesieniem poziomów. Zasilanie zapewnia stanowisko według R40. [Zasilanie i mapa punktów R40](../Instrukcje/Pierwsze_zasilanie/README.md)

| Pin od oznaczenia „1” na PCB | Funkcja | JTAG1 · pad U20 | JTAG2 · pad U1 |
| --- | --- | --- | --- |
| 1 | VTREF, lokalne 3,3 V | 57 (VCCINT) | 23 (VCCIO1A) |
| 2 | TDI, wyjście programatora | 45 | 27 |
| 3 | GND | 62 | 37 |
| 4 | TMS, wyjście programatora | 47 | 25 |
| 5 | TDO, wejście programatora | 83 | 24 |
| 6 | TCK, wyjście programatora | 48 | 26 |

Każdy nagłówek prowadzi do jednego układu. Użyj przewodów przypisanych według funkcji po obu końcach. W razie niestabilnego odczytu identyfikatora zatrzymaj próbę i sprawdź pin 1, masę, VTREF i TDO. [Połączenia z projektu KiCad](../R38/Kontrola/Ciaglosc_JTAG.csv) · [Wyprowadzenia T8, rys. 13](https://www.efinixinc.com/docs/trion-packaging-ug-v4.5.pdf#page=20)

### JTAG1 · CPLD w iMPACT

1. Po przygotowaniu zatwierdzonego JED podłącz zgodny z iMPACT kabel JTAG 3,3 V do JTAG1. W iMPACT otwórz **Boundary Scan → Initialize Chain**. Oczekiwany jest jeden XC95144XL. Zidentyfikuj obudowę również z oznaczenia U20 i raportu fit.
2. Przypisz `p4000_v198_cpld.jed` z tej implementacji. Wybierz **Program**, kasowanie przed zapisem i **Verify**. Pozostaw wyłączoną ochronę odczytu dla prototypu. Zapisz identyfikator i dziennik weryfikacji.
3. Po odłączeniu i ponownym podaniu zasilania uruchom **Verify** z tym samym JED. Zachowaj wynik. Przy błędzie przerwij przed kolejnym układem. [Xilinx XAPP069 · programowanie i weryfikacja XC9500XL](https://docs.amd.com/api/khub/documents/pxCuWgVXFJ4x4LHZ9i1YhA/content)

### JTAG2 · FPGA w Efinity Programmer

**Na tej płytce sam nagłówek 1×6 nie wyprowadza sterowania resetem i wyborem trybu.** Przy zdjętym Pi R8 (1,5 kΩ) ściąga CRESET_N do masy, a R13 (1 kΩ) ściąga SS_N do masy. CSI na J2.16 nie ma zewnętrznego podciągania na karcie. Tych warunków nie sprawdza samo wykrycie układu w łańcuchu.

| Funkcja | Dostępne miejsce na REV.2 | Co sprawdzić |
| --- | --- | --- |
| CRESET_N · U1.35 | R8.1 lub C23.1 | Sterowanie resetem z przystawki 3,3 V. Po resecie poziom wysoki przed przesyłaniem danych. |
| SS_N · U1.31 | J2.18 lub R13.2 | Sterowanie trybem konfiguracji zgodnie z sekwencją programatora dla T8. |
| CSI · U1.32 | J2.16 | Zapewnij stan wysoki podczas konfiguracji przez słabe podciągnięcie do lokalnego 3,3 V zgodnie z AN 006. |
| TEST_N · U1.74 | J2.11 lub R3.1 | Stan wysoki z fabrycznego podciągnięcia R3 do lokalnego 3,3 V. |
| CDONE · U1.34 | R7.1 lub R10.2 | Zarejestruj przejście po konfiguracji. Oceniaj łącznie z wynikiem programatora, bo R7 podciąga sygnał. |

1. Przy zdjętym Pi i wyłączonych wyjściach przygotuj przystawkę do T8. Dla **FT2232H Mini Module** według AN 006, rys. 25, kanał B daje BD0 → JTAG2.6, BD1 → JTAG2.2, BD2 ← JTAG2.5 i BD3 → JTAG2.4. Połącz wspólną masę z JTAG2.3. Drugi kanał daje **AD4 → CRESET_N** i **AD3 → SS_N**. Wyjścia przystawki muszą pracować w domenie 3,3 V, z zachowaniem kolejności zasilania celu. Sprawdź na padach, czy osiągają właściwe stany pomimo rezystorów do masy i pojemności C23. Programator z samymi czterema sygnałami TAP wymaga oddzielnego zapewnienia prawidłowej sekwencji konfiguracji.
2. Po ustabilizowaniu szyn i przygotowaniu zatwierdzonego BIT otwórz **Efinity Programmer**. Wybierz właściwy adapter, tryb **JTAG** i obraz `p4000_v198.bit`. Potwierdź wybór T8 i komunikację z jednym układem. Wybierz **Start Program**. Zapisz komunikat końcowy, zachowanie CRESET_N i CDONE. Błąd transmisji lub brak przejścia do trybu użytkownika wymaga wyjaśnienia przed podłączeniem Amigi.
3. Konfiguracja T8 zanika po wyłączeniu zasilania. Do kolejnej próby odtwórz ją przez JTAG albo osobno sprawdzony rozruch pasywnego SPI. Na stole poza Amigą układ nie otrzymuje zegara CPU z KEL. Potwierdzenie zapisu CRAM stanowi osobny krok od testu PLL, magistrali i Emu68 w A4000D Rev.B. Po odłączeniu zasilania usuń przystawkę i przewody tymczasowe z J2 przed montażem Pi. [Efinix AN 006 · konfiguracja i połączenia FTDI](https://www.efinixinc.com/docs/an006-configuring-trion-fpgas-v5.8.pdf) · [Efinity Programmer User Guide](https://www.efinixinc.com/docs/efinity-pgm-v4.4.pdf)

## Wykonane testy

Na źródłach R38 przeszło 20 konfiguracji symulacji Icarus Verilog i 96/96 prób odwzorowania adresu, zapisu i odczytu CN651. Yosys przeszedł syntezę ogólną obu układów oraz mapowanie FPGA na elementy Efinix. Ciągłość 12 styków obu złączy i punktów sterujących potwierdzono na miedzi projektu KiCad. Próby uruchomienia Efinity i ISE zakończyły się przed implementacją z powodu braku narzędzi. Wartości rzeczywistego marginesu czasowego i wyniki prób na fizycznej płytce pozostają do ustalenia.

```sh
python3 REV2/Firmware/test_rtl.py --out symulacja.json
python3 REV2/R38/Design/tools/v198/firmware/build_generic.py --output synteza-robocza
```

Pierwsze polecenie wymaga Icarus Verilog (`iverilog`, `vvp`), drugie dodatkowo Yosys z obsługą `synth_efinix` i ABC. [Wyniki R42](Wyniki_R42.json) · [ISE 14.7](https://www.amd.com/en/support/downloads/adaptive-socs-and-fpgas/legacy-ise/v2012_4---14_7.html) · [Efinity](https://www.efinixinc.com/products-efinity.html)

**English.** JTAG1 targets the nonvolatile XC95144XL CPLD (JED). JTAG2 targets the volatile T8 FPGA (BIT) and requires the board-specific configuration controls described above. RTL simulation passed. Vendor implementation, timing reports, programming images and physical programming are pending.

**Sprzęt RetroZen do użytku prywatnego i niekomercyjnego. Private, non-commercial hardware use only.** [Warunki, autorzy i licencje](../../LICENSES.md)
