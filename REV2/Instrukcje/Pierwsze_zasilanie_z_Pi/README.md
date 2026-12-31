# R41 · Pierwsze włączenie z Raspberry Pi 3A+ poza Amigą

Pierwszy egzemplarz karty z obsadzonym HCTL J2 i fabrycznym Raspberry Pi 3 Model A+. Warunkiem rozpoczęcia są protokoły OK z R39 i R40 dla tej samej karty. KEL pozostaje poza Amigą.

[Instrukcja i formularz pomiarowy PDF](PISTORM4000_REV2_R41_Pierwsze_zasilanie_z_Pi_3Aplus.pdf) · [Osadzenie i mapa 40 styków R39](../J2/README.md) · [Punkty na PCB i próba R40](../Pierwsze_zasilanie/README.md) · [Warunki użytku prywatnego i niekomercyjnego](../../../LICENSES.md)

**Nastawy zasilacza.** Ustaw 5,00 V DC i ograniczenie 1,00 A dla całego zestawu bez urządzeń USB. To roboczy limit pierwszej próby. Producent podaje typowo 350 mA dla samego aktywnego Pi 3A+ i zaleca zasilacz o wydajności 2,5 A. Zapisz rzeczywisty prąd Pi z kartą. Utrzymujące się CC kończy próbę również wtedy, gdy podejrzewasz za mały limit.

## Przygotowanie przy wyłączonym zasilaniu

Przed próbą potwierdź stan konfiguracji układów na egzemplarzu. Linie GPIO złącza muszą być bezpieczne od chwili narastania zasilania. Użyj udokumentowanego stanu wejściowego / wysokiej impedancji po stronie karty albo konfiguracji sprawdzonej dla tej próby. Jeśli karta ma nieznany wsad, wyjaśnij stan wyjść przed założeniem Pi.

1. **Odłącz wszystko.** Wyłącz zasilacz i potwierdź 0 V na C17.1, C22.1, C20.1 i J2.17 względem J3.2. Usuń z J2 cały wtyk testowy i przewody kanału 3,30 V z R40. Odłącz micro-USB zasilające Pi, USB, HDMI, JTAG i inne przewody. Na początek wyjmij microSD.
2. **Osadź Pi.** Sprawdź orientację z R39 i zgodność obu skrajnych kolumn J8/J2. Przy J2 u góry karty pin 1 jest na dole po prawej. Pi wchodzi pinami w dół, USB-A jest po lewej. Ustal wszystkie cztery dystanse M2,5 × 13 mm bez wygięcia laminatów. Jeżeli po R39 zmieniono osadzenie Pi, powtórz próbę B z R39 przed podaniem napięcia.
3. **Podłącz jedyne źródło.** Przy wyłączonym wyjściu połącz plus z J3.1, minus z J3.2. J3.3 jest drugą masą, J3.4 pozostaw wolny. Przed wpięciem zmierz biegunowość na odłączonym wtyku, wyłącz wyjście i potwierdź 0 V. Użyj krótkich przewodów i dopasowanego wtyku. Do karty nie podawaj 12 V. Pi otrzyma +5 V przez J2.2 i J2.4, a własnym 3,3 V na J8.17 włączy Q1 przez R19 i Q2.
4. **Przygotuj sondy.** Przy wyłączonym zasilaniu załóż izolowane chwytaki. Napięcia karty mierz względem J3.2. Po stronie Pi mierz na odsłoniętych lutach J8 od strony microSD, względem J8.6. Podeprzyj zestaw na izolacyjnych podporach. Chwytaki przestawiaj dopiero po odłączeniu zasilania i zaniku napięć. Przewody miernika podłącz do COM i V/Ω. Prąd odczytuj z zasilacza.

## Gdzie mierzyć napięcie pod obciążeniem

Czerwoną sondę przyłóż do pierwszego punktu w parze, czarną do drugiego. J3 i kondensatory należą do karty, J8 do Raspberry Pi. Z J2 przy górnej krawędzi karty C17.1 to lewy pad, C20.1 i C22.1 to prawe pady. Te trzy kondensatory leżą poza obrysem zamontowanego Pi. Na J8 licz styki od oznaczenia pinu 1 według R39. [Mapa elementów na PCB](../Pierwsze_zasilanie/Mapa_R40.svg) · [Numeracja J8/J2 od góry złożonej karty](../J2/J2_numeracja.svg)

| Szyna | Punkt pomiarowy / masa | Roboczy zakres DC |
| --- | --- | --- |
| Wejście +5 V | C17.1 / J3.2 | 4,90–5,10 V |
| +5 V na samym Pi | J8.2 / J8.6 | 4,85–5,10 V |
| Drugi styk +5 V Pi | J8.4 / J8.6 | 4,85–5,10 V |
| 3,3 V z Pi | J8.17 / J8.6 | 3,25–3,35 V |
| Rdzeń FPGA | C22.1 / J3.2 | 1,19–1,24 V |
| Lokalne I/O karty | C20.1 / J3.2 | 3,23–3,37 V |

Robocze okna odbioru dotyczą tego prototypu. Przyjmij maks. 0,10 V różnicy między odczytem wejściowym i odczytem +5 V na Pi przy tym samym obciążeniu. Pomiar obejmuje również tor powrotny. Oba piny +5 V są na Pi połączone, więc ich pomiar pod obciążeniem uzupełnia indywidualny test styków R39.

## Włączenie i obciążenie

1. **A · Pi bez microSD.** Włącz wyjście, obserwując prąd i tryb CV/CC. W razie nieprawidłowości natychmiast wyłącz zasilanie. Przy stabilnej pracy odczytaj punkty z tabeli, zapisz prąd po ustaleniu i 10 s później. Układ Pi jest już obciążeniem. Brak startu systemu w tej próbie jest oczekiwany. Wyłącz zasilacz i potwierdź zanik napięć.
2. **B · rozruch i obciążenie CPU.** Po zaliczeniu A użyj sprawdzonej na tym Pi karty testowej Raspberry Pi OS Lite z dostępem SSH przez Wi-Fi. Użyj konfiguracji bez sterowników PiStorm, nakładek GPIO, aktywnego UART, SPI i I²C. Sprawdź stan logiki karty po stronie GPIO, aby nie było równoczesnego sterowania liniami przez Pi i FPGA. Jeśli konfiguracji systemu testowego nie sprawdzono na samym Pi, zakończ po A i zapisz B jako BRAK.
3. **Zmierz w czasie pracy.** Włącz zasilanie przy tych samych nastawach. Zapisz maksymalny zaobserwowany prąd rozruchu oraz napięcia w spoczynku. Odczytaj flagi, obciąż jeden rdzeń przez 20 s i odczytaj flagi ponownie. W czasie obciążenia zapisz prąd i minima napięć. Przy jednym mierniku powtórz identyczny cykl dla kolejnego punktu. Zastosuj MIN/MAX do powtarzalnych pomiarów. Szybsze zapady sprawdź oscyloskopem, bo multimetr może je pominąć.

**Przygotowanie microSD do próby B.** Na oddzielnie zasilonym Pi przygotuj SSH przez Wi-Fi. W aktywnej sekcji config.txt dla tego Pi ustaw enable_uart=0, dtparam=spi=off, dtparam=i2c_arm=off, force_eeprom_read=0 i disable_poe_fan=1. Usuń konsolę szeregową z cmdline.txt oraz nakładki i usługi używające pinów złącza. Sprawdź tę kartę SD na samym Pi przed użyciem w R41. Nastawy ograniczają aktywność hosta po odczytaniu konfiguracji.

Polecenia przez SSH po stabilnym rozruchu w próbie B, w kolejności wykonania.

```sh
vcgencmd get_throttled
timeout 20s yes > /dev/null
vcgencmd get_throttled
```

Wartość get_throttled odczytaj przed obciążeniem i po nim. Bit 0 (0x1) oznacza zbyt niskie napięcie teraz, bit 16 (0x10000) sygnalizuje taki epizod od włączenia. Każdy z tych bitów wymaga wyjaśnienia. Pozostałe bity opisz oddzielnie.

## Przerwanie próby i ocena wyniku

1. **Jeśli spada +5 V.** Porównaj napięcie na zaciskach zasilacza z C17.1/J3.2 oraz z lutami J8.2/J8.6. Spadek do wejścia kieruje do przewodów i J3. Dobre wejście i zaniżone napięcie na Pi kierują do J2/J8, osadzenia styków oraz toru masy. Sprawdzaj przy tym samym obciążeniu.
2. **Jeśli brakuje lokalnych napięć.** Sprawdź kolejno 3,3 V Pi na J8.17, sygnał obecności na R19.2, przełączane +5 V na C19.1 i 1,8 V na C329.1. Potem sprawdź rdzeń na C22.1 i lokalne I/O na C20.1. Skorzystaj z diagnostyki Q1, U29, U13, U26 i U12 w R40.
3. **Kiedy wyłączyć.** STOP przy utrzymującym się CC, powtarzanych resetach, napięciu poza oknem, stałym wzroście prądu lub szybkim miejscowym grzaniu. Nie podnoś limitu ani napięcia w celu skompensowania spadku. Przy objawach usterki odłącz zasilanie od razu.
4. **Jak zakończyć.** Przy prawidłowym przebiegu B zakończ pracę poleceniem sudo poweroff. Po zakończeniu zamykania systemu wyłącz wyjście zasilacza. Przed wyjęciem Pi, karty SD lub zmianą połączeń potwierdź zanik zasilania.

OK wymaga zaliczonych R39 i R40 oraz obu prób R41, stabilnej pracy w CV, napięć w oknach i braku sygnałów niedonapięcia lub przegrzewania. Wynik dotyczy zasilania zestawu na stole. Odbiór magistrali KEL, wsadów FPGA/CPLD i pracy Emu68 należy do próby w A4000D Rev.B. Wpisz wyniki do pustej karty PDF. Gdy któregoś pomiaru lub próby brakuje, wpisz BRAK. Przy wykryciu usterki wpisz STOP oraz objaw.

## Źródła

[Montaż i mapa styków R39](https://github.com/zenek1963/PiStorm4000/blob/REV2-R41/REV2/Instrukcje/J2/README.md) · [Punkty na PCB i próba R40](https://github.com/zenek1963/PiStorm4000/blob/REV2-R41/REV2/Instrukcje/Pierwsze_zasilanie/README.md) · [Montaż R38](https://github.com/zenek1963/PiStorm4000/blob/REV2-R41/REV2/R38/README.md) · [Zasilanie Raspberry Pi](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply) · [Schemat J8 Pi 3A+](https://pip-assets.raspberrypi.com/categories/512-raspberry-pi-3-model-a/documents/RP-008332-DS-1-raspberry-pi-3-a-plus-reduced-schematics.pdf) · [Flagi zasilania Pi](https://www.raspberrypi.com/documentation/computers/os.html#get_throttled) · [Konfiguracja rozruchu Pi](https://www.raspberrypi.com/documentation/computers/config_txt.html)

## English

Bench power-up of the assembled R38 board with a Raspberry Pi 3 Model A+ on four 13 mm spacers. Record passing R39 and R40 results first. Remove the auxiliary 3.3 V test supply. With KEL and micro-USB disconnected, apply 5.00 V to J3 pin 1, return on pin 2, and set a 1.00 A current limit for the whole assembly. Check +5 V at both Pi J8 pins 2 and 4 relative to J8 pin 6, Pi 3.3 V at J8 pin 17, and the card rails at C17 pad 1, C22 pad 1 and C20 pad 1 relative to J3 pin 2. Stop on sustained current limiting, repeated resets, heating or out-of-range readings. The blank form is for the first physical prototype.
