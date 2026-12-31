# R40 · Pierwsze zasilenie karty bez Raspberry Pi

Pierwsze zasilenie zmontowanej karty R38 poza Amigą. Raspberry Pi, KEL, JTAG, USB i wszystkie pozostałe przewody odłączone. Celem jest pomiar napięć stałych przed podłączeniem Pi 3A+.

**[Instrukcja i karta pomiarowa PDF](PISTORM4000_REV2_R40_Pierwsze_zasilanie_bez_Pi.pdf)** · [Kontrola J2 · R39](../J2/README.md) · [Warunki użytku prywatnego i niekomercyjnego](../../../LICENSES.md)

J2.17 otrzymuje 3,3 V z Raspberry Pi. Przez R19 i Q2 sygnał ten włącza klucz Q1. Po włączeniu Q1 przetwornica U29 zasila U13 napięciem 1,8 V. Gdy U26 potwierdzi napięcie rdzenia, odblokuje U12. Lokalne 3,3 V logiki zmierz na C20.1. Sprawdź najpierw samo wejście +5 V (próba A), a dopiero później regulatory z zastępczym sygnałem z Pi (próba B).

## Gdzie przyłożyć sondy

![Położenie J3, J2 i punktów pomiarowych na górze karty R38](Mapa_R40.svg)

Widok od strony elementów, z J2 przy górnej krawędzi. W tym widoku podano strony padów. Numer po kropce oznacza numer pada elementu. Czarną sondę przypnij do J3.2. Napięcia w tabeli zmierz czerwoną sondą w trybie V DC.

| Funkcja | Punkt | A · samo +5 V | B · aktywne regulatory | Lokalizacja i drugi punkt |
| --- | --- | --- | --- | --- |
| Masa / COM | J3.2 | GND | GND | J3.3 lub J2.6. Tu przypnij czarną sondę. |
| Wejście +5 V | C17.1 | 4,90–5,10 V | 4,90–5,10 V | J3.1 przy wejściu. C17.1 to lewy pad. |
| Zasilanie za Q1 | C19.1 | blisko 0 V | jak C17.1 (±0,10 V) | Lewy pad, za kluczem Q1. |
| Wyjście przetwornicy 1,8 V | C329.1 | blisko 0 V | 1,75–1,85 V | Lewy pad, za L1. To zasilanie wejścia U13. |
| Rdzeń FPGA 1,2 V | C22.1 | blisko 0 V | 1,19–1,24 V | Prawy pad. Drugi punkt bliżej FPGA to C13.2. |
| Lokalne I/O 3,3 V | C20.1 | blisko 0 V | 3,23–3,37 V | Prawy pad. Drugi punkt to JTAG2.1 (VTREF). |
| Sygnał 3,3 V z Pi | J2.17 | bez wymuszenia | 3,25–3,35 V | Ten sam sygnał na R19.2. W próbie B zasila go CH2. |

Zakresy są roboczymi kryteriami odbioru DC na płytce, przy 5,00 V na zasilaczu. Z dzielników i odniesienia 0,8 V wynikają około 1,214 V na C22.1 i 3,301 V na C20.1. Dla T8Q144C4 producent podaje 1,15–1,25 V na pinach rdzenia. Multimetr pokazuje poziomy ustalone. Kolejność zboczy i przepięcia rozruchowe można sprawdzić oscyloskopem na C22.1 i C20.1 względem masy karty.

## Przygotowanie

1. **Przygotuj stanowisko.** Użyj zasilacza laboratoryjnego z dwoma niezależnie włączanymi kanałami CV/CC ze wspólnym odniesieniem, miernika V DC i izolowanych chwytaków. Wyłącz śledzenie kanałów i oba wyjścia. Połóż kartę na izolacyjnych podporach. Obejrzyj luty zasilania oraz polaryzację kondensatorów tantalowych C17, C18, C19 i C21.
2. **Sprawdź odłączoną kartę.** Zaczekaj na rozładowanie kondensatorów i potwierdź 0 V. Zmierz rezystancję C17.1, C22.1 i C20.1 do J3.2 oraz między tymi trzema szynami. Odczyt może rosnąć podczas ładowania przez miernik. Trwały wynik jak przy zwartych sondach wymaga wyjaśnienia przed włączeniem.
3. **Sprawdź wiązkę.** J3 „MOLEX Pi4/5” ma pin 1 = +5 V, piny 2 i 3 = masa, pin 4 = NC. Użyj wtyku z przewodami tylko do +5 V i masy. Sprawdź polaryzację na odłączonym od karty wtyku, potem wyłącz wyjście i potwierdź 0 V. Do J3 nie doprowadzaj 12 V.
4. **Ustaw ograniczenia.** CH1 ustaw na 5,00 V z limitem 50 mA dla próby A. CH2 ustaw na 3,30 V z limitem 2 mA. Są to zachowawcze nastawy pierwszego włączenia. Pobór prądu tej płytki bez Pi wymaga pomiaru na egzemplarzu. CV oznacza stabilizację napięcia, CC ograniczenie prądu. Prąd odczytuj z zasilacza, sondy włącz do COM i V/Ω. Przestawiaj chwytaki przy wyłączonych kanałach.

## Próba A · samo +5 V z ograniczeniem 50 mA

1. **Podłącz tylko CH1.** Przy wyłączonych wyjściach podłącz CH1+ do J3.1, CH1− do J3.2. J2 zostaw puste. Przypnij czarną sondę do J3.2 lub J3.3, a czerwoną do C17.1. Włącz CH1, obserwując prąd i tryb CV/CC.
2. **Odczytaj stan spoczynkowy.** Po naładowaniu wejścia CH1 ma pracować w CV. Zapisz napięcie na C17.1 i prąd CH1. Przy braku sygnału z Pi Q1 ma być wyłączony. Sprawdź C19.1, C329.1, C22.1 i C20.1. Przyjmij poniżej 0,10 V po ustaleniu jako kryterium tego testu. Jeśli szyna pozostaje zasilona lub CH1 utrzymuje CC, wyłącz wyjście i ustal przyczynę.

## Próba B · uruchomienie regulatorów bez Pi

1. **Podłącz sygnał zastępujący Pi.** Po zaliczeniu A wyłącz CH1 i potwierdź zanik napięć. Ustaw CH1 na 5,00 V / 150 mA. Wspólną masę CH2− połącz z J3.2 lub J3.3. Dla CH2+ przygotuj pojedynczy przewód we wtyku 2×20 na J2.17. Od góry karty, z J2 przy górnej krawędzi, to dziewiąta kolumna od prawej w rzędzie nieparzystym, od strony środka karty. Przy odłączonym końcu CH2+ sprawdź omomierzem ciągłość od tego przewodu do R19.2 i brak zwarcia do GND i +5 V. Dopiero wtedy podłącz go do wyłączonego CH2+.
2. **Włącz CH1, następnie CH2.** Najpierw sprawdź +5 V i CV na CH1. Potem włącz CH2 (3,30 V / 2 mA) i obserwuj oba kanały. CH2 steruje dwiema bazami przez rezystory 10 kΩ, więc oczekiwany prąd jest rzędu 0,5 mA. Nie podawaj 5 V na J2.17, nie zwieraj Q1 i nie zasilaj z zewnątrz C20.1 ani C22.1.
3. **Zmierz napięcia robocze.** Przy stabilnych wyjściach zmierz kolejno C17.1, C19.1, C329.1, C22.1 oraz C20.1 względem J3.2. Zweryfikuj C22.1 również na C13.2, a C20.1 na JTAG2.1. Zapisz odczyty, prąd CH1 i CH2 oraz ich zmianę po 10 s. Chwytaki przestawiaj przy wyłączonych wyjściach i powtarzaj kolejność włączenia.
4. **Zakończ próbę.** Wyłącz CH2, potem od razu CH1. Odłącz obydwa przewody zasilające oraz wtyk testowy J2. Potwierdź zanik napięć na wejściu, rdzeniu, lokalnym I/O i J2.17. Dopiero po zaliczeniu pomiarów załóż Pi na odłączoną kartę i wykonaj próbę J2 według R39.

**STOP · kiedy wyłączyć zasilanie.** Wyłącz oba kanały od razu, jeśli utrzymuje się CC, napięcie zapada się lub przekracza zakres, prąd stale rośnie albo element szybko się nagrzewa. Krótki impuls ładowania kondensatorów zapisz osobno. Trwałe CC może też oznaczać zbyt niski limit dla sprawnego egzemplarza. Nie zwiększaj limitu w ciemno. Odłącz zasilanie, rozładuj kartę i powtórz kontrolę rezystancji i montażu.

## Jeśli brakuje napięcia

- **C17.1 ma 5 V, C19.1 blisko 0 V.** W A to oczekiwane. W B sprawdź CH2, masę wspólną, 3,30 V na J2.17/R19.2 i montaż R19, Q2, R2 oraz Q1.
- **C19.1 ma 5 V, brak 1,8 V lub 1,2 V.** Sprawdź najpierw C329.1 za L1. Przy braku 1,8 V obejrzyj U29 i L1. Przy poprawnym 1,8 V i braku rdzenia sprawdź U13 i jego dzielnik R322/R323/R324.
- **Rdzeń jest prawidłowy, brak lokalnego 3,3 V.** U26 nadzoruje rdzeń i zwalnia wejście EN układu U12. Z wyłączoną kartą przygotuj sondę na R363.2 (CORE_GOOD). Po powtórzeniu B sprawdź, czy sygnał przechodzi w stan wysoki. Stan niski kieruje do toru pomiaru U26, wysoki do U12, jego wejścia i dzielnika R320/R321.

## Odbiór egzemplarza

Wpisz do formularza napięcia, tryb CV/CC, prąd obu kanałów i wynik kontroli po wyłączeniu. Zaznacz **OK** dopiero po zaliczeniu A i B, stabilnym prądzie, zgodnych napięciach oraz usunięciu przewodu CH2 z J2. Przy jednym kanale można wykonać próbę A. Próbę B oznacz wtedy jako niewykonaną. Formularz czeka na wyniki z pierwszego egzemplarza.

## Źródła

[PCB R38](https://github.com/zenek1963/PiStorm4000/blob/REV2-R38/REV2/R38/Hardware/Pistorm4000.kicad_pcb) · [Netlista R38](https://github.com/zenek1963/PiStorm4000/blob/REV2-R38/REV2/R38/Kontrola/Pistorm4000_R38.xml) · [KiCad i iBOM R38](https://github.com/zenek1963/PiStorm4000/blob/REV2-R38/REV2/R38/README.md) · [Kontrola J2 · R39](https://github.com/zenek1963/PiStorm4000/blob/REV2-R39/REV2/Instrukcje/J2/README.md) · [TI TPS62161](https://www.ti.com/lit/ds/symlink/tps62160.pdf) · [TI TPS7A91](https://www.ti.com/lit/ds/symlink/tps7a91.pdf) · [TI TPS3703](https://www.ti.com/lit/ds/symlink/tps3703.pdf) · [Efinix T8 · warunki pracy](https://www.efinixinc.com/docs/trion8-ds-v4.8.pdf) · [Zasilacz CV/CC · Keysight](https://www.keysight.com/us/en/assets/9018-01164/user-manuals/9018-01164.pdf)

**English.** Test the accelerator outside the Amiga with the Pi removed. Use a current-limited 5.00 V source on J3. Local regulators are gated by the Pi 3.3 V presence signal. A second 3.30 V channel limited to 2 mA on J2 pin 17 enables the normal power path. Measure core at C22 pad 1 and local I/O at C20 pad 1. Remove both supplies and all test wiring before installing the Pi.
