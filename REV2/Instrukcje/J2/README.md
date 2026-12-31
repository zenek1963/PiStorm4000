# R39 · Kontrola gniazda GPIO J2 przed zasileniem

Instrukcja dla pierwszej płytki **PISTORM4000 REV.2**, montaż R38, gniazdo HCTL PM254-2-20-S-8.5 (C3975165), Raspberry Pi 3 Model A+ z fabrycznym J8. Przeprowadź próbę A niezależnych styków i próbę B ze skręconym Pi. Obie wykonuje się bez podawania zasilania.

**[Karta pomiarowa PDF do wydrukowania lub wypełnienia](PISTORM4000_REV2_R39_Kontrola_J2.pdf)** · [Projekt i iBOM R38](../../R38/README.md) · [Warunki użytku prywatnego i niekomercyjnego](../../../LICENSES.md)

## 1. Przygotowanie i orientacja

Przygotuj multimetr z zakresem Ω, cienkie izolowane sondy, lupę, suwmiarkę, cztery dystanse M2,5 × 13 mm oraz męską listwę testową z 40 niezależnymi pinami i dwoma izolacyjnymi ogranicznikami.

1. **Odłącz wszystkie źródła.** Wyjmij kartę z KEL Amigi. Odłącz J3 „MOLEX Pi4/5”, USB, HDMI, JTAG i pozostałe przewody od obu płytek. Połóż je na podkładce ESD. W trybie V DC potwierdź brak napięcia między +5 V i GND oraz między 3,3 V i GND na obu płytkach. Dopiero wtedy przełącz miernik na Ω.
2. **Obejrzyj oba złącza.** Pod lupą sprawdź oba rzędy lutów J2, szczególnie uniesione nóżki i mostki. Zdejmij osłonę chwytaka HCTL. Sprawdź prostoliniowość 40 pinów J8 i czystość wejść J2. Do gniazda wsuwa się wyłącznie pasujące piny listwy.
3. **Sprawdź orientację.** Patrz z góry na kartę, z J2 przy górnej krawędzi. Pin 1 jest na dole po prawej, pin 2 nad nim. Pi wchodzi stroną elementów do karty, pinami J8 w dół. Z góry widać koszyk microSD, USB-A jest po lewej. Użyj numeracji fizycznej J8 z karty. Rysunek katalogowy HCTL liczy kolumny od przeciwnego końca.

![Fizyczne numery pinów J8 i J2 od góry karty. Pin 1 jest na dole po prawej.](J2_numeracja.svg)

## 2. Przymiarka Pi 3A+

1. **Zmierz dystanse i ułóż Pi na próbę.** Zmierz odległość między powierzchniami oporowymi każdego z czterech dystansów M2,5. Cel to 13,00 mm. Osadź Pi pionowo, równomiernie przy obu końcach J8. Obejrzyj skrajne kolumny. Wszystkie cztery otwory mają trafić na podpory swobodnie.
2. **Sprawdź oparcie w czterech narożach.** Pi ma spoczywać płasko na czterech dystansach, bez kołysania, wygięcia ani dotykania elementów karty. Nie dociągaj Pi śrubami do podpór. Zmierz odstęp między zwróconymi ku sobie powierzchniami laminatów przy każdym dystansie i zapisz wyniki.
3. **Ustal głębokość do próby A.** Głębokość = wysokość wlotu J2 nad kartą + wysunięcie pinów od laminatu Pi − odstęp laminatów. Nominalnie 9,10 + 8,50 − 13,00 = 4,60 mm. Między plastikami zostaje nominalnie 1,41 mm. HCTL nie podaje minimalnej głębokości skutecznego styku. Zdejmij Pi pionowo przed próbą A.

[Widok z góry](../../R38/3D/PISTORM4000_R38_Pi3Aplus_gora.png) · [Widok boczny na dystansach](../../R38/3D/PISTORM4000_R38_Pi3Aplus_bok.png)

## 3. Miernik i kontrola zwarć

1. **Przygotuj miernik.** Użyj niskoprądowego zakresu Ω do elektroniki o rozdzielczości 0,1 Ω lub lepszej. Zewrzyj końcówki w konfiguracji pomiarowej, zapisz R₀ i użyj REL lub odejmij R₀ jeden raz. Po rozwarciu sprawdź wskazanie OL.
2. **Sprawdź szyny oddzielnie.** Na karcie punkty to +5 V = J3.1, GND = J3.2, 3,3 V = R9.2. Na odłączonym Pi użyj J8.2, J8.6 i J8.17. Zmierz +5 V–GND, 3,3 V–GND i +5 V–3,3 V. Zapisz ustalone odczyty z tą samą polaryzacją. Kondensatory mogą zmieniać pierwsze wskazanie. Stały odczyt jak przy zwartych sondach wymaga wyjaśnienia.
3. **Sprawdź sąsiednie pady J2.** Na karcie bez Pi i bez listwy obejrzyj pola pod powiększeniem. Sprawdź pary sąsiednich padów różnych sieci wzdłuż obu rzędów i w poprzek złącza. Stabilny wynik zbliżony do zwarcia sond wyjaśnij na schemacie. Porównuj z mapą. Sprawdź, że odizolowany pad J2.1 ma OL względem GND, +5 V i J2.17.

**Ocena ciągłości.** Do wykrywania przerw przyjmij roboczo stabilne R po kompensacji ≤ 0,5 Ω. Wpisuj odczyt w Ω. OL, skaczący wynik lub odczyt powyżej progu oznacza powtórzenie pomiaru po sprawdzeniu sond. To próg kontroli ciągłości, a obciążalność styków wymaga osobnego testu.

## 4. Próba A · każdy styk oddzielnie

1. **Przyrząd.** Użyj męskiej listwy 2×20 o rastrze 2,54 mm z pinami o takim samym przekroju i kształcie jak J8. Każdy pin musi mieć osobny dostęp od góry. Sprawdź poza kartą, że wyprowadzenia listwy są od siebie izolowane (OL). Nie używaj płytki łączącej piny masy lub zasilania.
2. **Pomiar A.** Ustaw dwa izolacyjne ograniczniki przy końcach listwy, aby wsunięcie odpowiadało zmierzonemu złożeniu Pi. Wsuń prosto. Sonda 1 na wolny koniec pinu n listwy, sonda 2 na punkt karty z tabeli. Pozostałe piny listwy zostaw bez przewodów. Zapisz wszystkie 40 wyników A, potem wyjmij listwę.

## 5. Próba B · rzeczywiste Pi na dystansach

1. **Pomiar B.** Osadź prawdziwe Pi w sprawdzonej orientacji. Wkręć cztery śruby stopniowo, na krzyż, do lekkiego ustalenia. Potwierdź odstępy. Sonda 1 na lut J8.n widoczny od strony microSD, sonda 2 na ten sam punkt karty co w próbie A. Zapisz 40 wyników B. Nie dociskaj Pi sondą.
2. **Dostęp do punktu.** J2.1 jest NC na karcie, a na Pi to 3,3 V. Dotknij zewnętrznego brzegu miedzi pada J2.1 poza nóżką. Jeśli Pi go zasłania, ustaw wcześniej cienką izolowaną sondę boczną, którą można wycofać bez rozkręcania. Punkt U1.n znajdź w iBOM R38 po znaczniku pinu 1 i numerze pada. Raster U1 to 0,5 mm. Użyj igły pod lupą lub dostępnej miedzi J2.n. Zapisz użyty zamienny punkt.
3. **Wspólne szyny.** Na prawdziwym Pi piny 2 i 4 mają wspólne +5 V. Masę dzielą 6, 9, 14, 20, 25, 30, 34 i 39. Prąd miernika może ominąć uszkodzony styk. Dla tych pinów B potwierdza drogę przez wspólną szynę, a rozstrzygający pomiar pojedynczego styku daje A.

## 6. Protokół 40 styków

Numer to fizyczna pozycja J8/J2. BCM oznacza numer GPIO. W kolumnie „Punkt karty” kropka oddziela oznaczenie elementu od numeru pada, np. U1.76. A i B podaj w Ω po kompensacji. Wpisz brak pomiaru jako BRAK. Gwiazdka oznacza wspólną szynę, dla której pojedynczy styk rozstrzyga próba A.

| Pin | Sygnał Pi | Punkt karty | A · listwa [Ω] | B · Pi [Ω] | Uwagi |
| ---: | --- | --- | --- | --- | --- |
| 1 | 3,3 V / NC karty | J2.1 | | | |
| 2 | +5 V * | J3.1 | | | |
| 3 | BCM2 | U1.76 | | | |
| 4 | +5 V * | J3.1 | | | |
| 5 | BCM3 | U1.77 | | | |
| 6 | GND * | J3.2 | | | |
| 7 | BCM4 | U1.75 | | | |
| 8 | BCM14 | U1.78 | | | |
| 9 | GND * | J3.2 | | | |
| 10 | BCM15 | U1.79 | | | |
| 11 | BCM17 | R3.1 | | | |
| 12 | BCM18 | U1.80 | | | |
| 13 | BCM27 | U1.33 | | | |
| 14 | GND * | J3.2 | | | |
| 15 | BCM22 | U1.30 | | | |
| 16 | BCM23 | U1.32 | | | |
| 17 | 3,3 V | R9.2 | | | |
| 18 | BCM24 | R13.2 | | | |
| 19 | BCM10 | U1.29 | | | |
| 20 | GND * | J3.2 | | | |
| 21 | BCM9 | U1.20 | | | |
| 22 | BCM25 | U1.28 | | | |
| 23 | BCM11 | U1.18 | | | |
| 24 | BCM8 | U1.19 | | | |
| 25 | GND * | J3.2 | | | |
| 26 | BCM7 | D1.2 | | | |
| 27 | BCM0 / ID_SD | U1.16 | | | |
| 28 | BCM1 / ID_SC | U1.17 | | | |
| 29 | BCM5 | U1.14 | | | |
| 30 | GND * | J3.2 | | | |
| 31 | BCM6 | D1.1 | | | |
| 32 | BCM12 | U1.15 | | | |
| 33 | BCM13 | U1.10 | | | |
| 34 | GND * | J3.2 | | | |
| 35 | BCM19 | U1.7 | | | |
| 36 | BCM16 | U1.11 | | | |
| 37 | BCM26 | U1.4 | | | |
| 38 | BCM20 | U1.8 | | | |
| 39 | GND * | J3.2 | | | |
| 40 | BCM21 | U1.6 | | | |

## 7. Decyzja po kontroli

Po wycofaniu sond obejrzyj J2 i powtórz trzy pomiary między szynami na złożonym zestawie. Wynik przy połączonych układach może się zmienić. Przy trwałym zwarciu, braku dostępu do pinu lub niepewnym wyniku wpisz STOP i pozostaw zasilanie odłączone. Po poprawce powtórz pomiar. Po ponownym osadzeniu Pi powtórz B, a po poprawie lutów J2 także A. Odbiór J2 wymaga 40/40 w A, 40 stabilnych odczytów B w przyjętym progu, prawidłowej mechaniki i wyjaśnionych wyników szyn.

W karcie PDF wpisz numer egzemplarza, datę, osobę wykonującą pomiar, R₀, cztery odstępy po skręceniu, wyniki szyn i decyzję. Odbiór dotyczy J2 przed pierwszym zasileniem. Formularz jest pusty do czasu wykonania pomiarów sprzętowych.

## Źródła

[Mapa J2 na PCB R38](https://github.com/zenek1963/PiStorm4000/blob/REV2-R38/REV2/R38/Kontrola/J2_40.csv) · [Pomiary złożenia R38](https://github.com/zenek1963/PiStorm4000/blob/REV2-R38/REV2/R38/Kontrola/Zlozenie_Pi_R38.json) · [Rysunek Pi 3A+](https://pip-assets.raspberrypi.com/categories/512-raspberry-pi-3-model-a/documents/RP-008328-DS-1-raspberry-pi-3-a-mechanical-drawing.pdf) · [Schemat J8 Raspberry Pi](https://pip-assets.raspberrypi.com/categories/512-raspberry-pi-3-model-a/documents/RP-008332-DS-1-raspberry-pi-3-a-plus-reduced-schematics.pdf) · [Gniazdo HCTL i rysunek](https://jlcpcb.com/partdetail/HCTL-PM254_2_20_S_85/C3975165) · [Pomiar ciągłości · Fluke](https://assets.fluke.com/manuals/187_189_umeng0200.pdf#page=44)

**English.** Unpowered first-article inspection of J2 on the R38 assembly. Use an isolated 40-pin test header at the actual mating depth, then check the factory Pi header with all four 13 mm spacers secured. Check shared rails individually with the isolated header. The printable worksheet records both sets of readings.
