# PiStorm4000 · Amiga 4000 Desktop Rev.B

**Do użytku prywatnego i niekomercyjnego.** Dotyczy własnego projektu sprzętowego RetroZen. **Private, non-commercial use only** for RetroZen hardware design materials. [Warunki, autorzy i wszystkie licencje / Terms, credits and licence texts](LICENSES.md)

Karta procesorowa RetroZen dla Amigi 4000 Desktop Rev.B z Raspberry Pi 3 Model A+ i Emu68. Wybierz wersję płytki, żeby otworzyć jej projekt i pliki wykonawcze.

## REV.2 · instrukcje pierwszego egzemplarza

Przed założeniem Raspberry Pi 3A+ sprawdź napięcia na karcie zasilanej z zasilacza laboratoryjnego. Osobna karta pomiarowa obejmuje osadzenie Pi na dystansach 13 mm i sprawdzenie 40 styków GPIO.

[**R40 · pierwsze zasilenie bez Pi**](REV2/Instrukcje/Pierwsze_zasilanie/README.md) · [R39 · osadzenie Pi i kontrola J2](REV2/Instrukcje/J2/README.md)

**[Projekt REV.2](REV2)** · **[Pobierz R38 · MASTER, BOM, iBOM, CPL i Gerbery](https://github.com/zenek1963/PiStorm4000/releases/tag/REV2-R38)** · [Archiwum REV.2](REV2/Archiwum)

**English.** [R40 first power-up without the Pi](REV2/Instrukcje/Pierwsze_zasilanie/README.md#english) · [R39 first-article inspection](REV2/Instrukcje/J2/README.md#english) · [Current prototype and assembly checks](REV2/R38/README.md#english) · [R38 release files](https://github.com/zenek1963/PiStorm4000/releases/tag/REV2-R38) · [Revision history](REV2/Archiwum)

## Wcześniejsze projekty

| Wersja | Projekt KiCad | Pliki do pobrania |
| --- | --- | --- |
| **[Alfa V211.1](Alfa_V211_1)** | [PCB i schemat Alfy](Hardware) | [Pełny pakiet MASTER Alfy](https://github.com/zenek1963/PiStorm4000/releases/download/v211.1/PiStorm4000_V211_1_MASTER_PROTOTYP.zip) · [Pliki wykonawcze Alfy](Fabrication) |
| **[Beta 1.0 · CAM R1](Beta_1_0)** | [PCB i schemat Bety](Beta_1_0/Hardware) | [ZIP do JLCPCB / Download CAM R1](https://raw.githubusercontent.com/zenek1963/PiStorm4000/main/Beta_1_0/Produkcja/JLCPCB/PiStorm4000_Beta_1_0_CAM_R1_JLCPCB.zip) · [PCB Remark (EN)](Beta_1_0/Produkcja/JLCPCB/Uwagi_CAM_EN.txt) · [Pliki produkcyjne / Fabrication files](Beta_1_0/Produkcja) |

<details>
<summary>Dokumentacja wcześniejszej wersji Alfa V211.1</summary>

**V211.1 · prototyp w opracowaniu · płytka V211.** Jednopłytowa karta procesorowa RetroZen do Amigi 4000 Desktop Rev.B z Raspberry Pi 3 Model A+ i Emu68. Płytka ma sześć warstw, obrys A3660 i złącze procesorowe KEL 200 od spodu. Zasilanie +5 V pobiera ze złącza KEL. Projekt obejmuje logikę Efinix Trion T8 oraz Xilinx XC95144XL.

[Pełny pakiet MASTER V211.1](https://github.com/zenek1963/PiStorm4000/releases/download/v211.1/PiStorm4000_V211_1_MASTER_PROTOTYP.zip) · [Pliki KiCad](Hardware) · [Schemat PDF](Docs/Pistorm4000_V211_schemat.pdf) · [Nadruki obu stron 1:1](Docs/Pistorm4000_V211_Nadruk_1do1.pdf)

**Dla testerów z Xilinx ISE 14.7** · [Jak wygenerować i sprawdzić plik JED dla U20 w wersji V211.1](Docs/JED_U20_V211_1.md)

## Magistrala Amigi i podgląd montażu

V211.1 koryguje przypisania sygnałów FPGA do fizycznych styków CN651. Symulacja przeszła 96 z 96 prób pojedynczego bitu. Do uruchomienia sprzętu potrzebne są jeszcze końcowe wsady obu układów. Na aktualnej PCB 17 tras od KEL przekracza 101,6 mm. [Pomiary i fizyczne nazwy sygnałów](Verification/KEL/README.md)

![PiStorm4000 V211 z fabrycznym Pi 3 Model A+](Docs/Montaz_Pi3Aplus/PiStorm4000_V211_Pi3Aplus_3D.png)

[Boczny widok złożenia i model mechaniczny STEP](Docs/Montaz_Pi3Aplus/README.md)

## Gniazdo Raspberry Pi

Patrząc z góry na PiStorm4000 ze złączem przy górnej krawędzi, **pin 1 jest na dole po prawej**. To układ dla fabrycznej maliny 3A+ wpiętej pinami w dół w górne gniazdo, na czterech dystansach. USB-A wypada po lewej. W V211 odwrócono kolejność 20 kolumn, poprowadzono od nowa połączenia przy gnieździe i poprawiono oznaczenia na nadruku. Sprawdzono numer i sieć każdego z 40 padów w PCB oraz w wyeksportowanym Gerberze.

![Numeracja JGPIO w widoku z góry na kartę PiStorm4000](Docs/JGPIO/JGPIO_V211_widok_z_gory.png)

**Montaż V210 pozostaje wstrzymany.** Nie zasilaj fabrycznego Pi 3A+ wpiętego w V210. W takim zestawie napięcie +5 V trafia na GPIO20 i GPIO21, a pin 1 szyny 3,3 V trafia na masę. [Szczegóły V210 i mapa V211](Docs/JGPIO/README.md)

## Płytka i wyniki kontroli

![Górna strona PCB V211](Docs/PCB_top.png)

Obrys karty ma 206,8909 × 97,9934 mm. Środek gniazda oraz cztery otwory pod Pi zachowały położenie. Wysokość gniazda i dystansów wymaga przymiarki w obudowie. W widokach KiCada brakuje modeli J400, JGPIO i L1. [Widok od spodu](Docs/PCB_bottom.png) · [Kontrola mechaniki](Verification/mechanics.json)

| Kontrola V211 | Wynik |
| --- | --- |
| KiCad 10.0.8, reguły projektu | 0 naruszeń DRC, 0 brakujących połączeń, 0 rozbieżności PCB ze schematem |
| ERC schematu | 0 błędów, 17 ostrzeżeń o etykietach przy pojedynczych pinach |
| Pady JGPIO w położeniu montażowym | 40/40 zgodnych z J8 maliny, z uwzględnieniem NC na pinie 1 karty |
| Zmiana płaszczyzny odniesienia na badanych trasach | 1060 przelotek sygnałowych, maks. 4,953 mm do połączenia masy z obiema płaszczyznami |
| Drogi KEL do pierwszego układu | 17 z 97 przekracza przyjęte 101,6 mm. Najdłuższa A9 ma 135,81 mm |

Przeniesienie styków JGPIO wydłużyło część tras. W porównaniu 334 różnych par padów cztery drogi skróciły się o ponad 0,001 mm, a 34 się wydłużyły. Dwie drogi od KEL do pierwszego układu skróciły się łącznie o 1,37 mm. [Pomiary każdej pary](Verification/routes_V210_V211.csv) · [Kontrola powrotów masy](Verification/routing.json)

## Status prototypu

- Pierwszy rozruch na rzeczywistej A4000D Rev.B oraz przymiarka Pi pozostają do wykonania. Logika przeszła testy symulacyjne m.in. dla resetu, przerwań i DMA. Do uruchomienia potrzebne są implementacja czasowa i końcowe wsady obu układów. [Źródła logiki i Emu68](Design) · [Wyniki symulacji](Verification/HDL)
- Zasilanie przez KEL wymaga pomiaru pod obciążeniem. Model przy obciążeniu 3,5 A przez GPIO i nierównych rezystancjach styków przewiduje przekroczenie 0,5 A na jednym styku powrotnym. [Model GND](Verification/KEL_ground_DC.json) · [Model +5 V](Verification/KEL_positive_DC.json)
- Wykonanie wymaga uzgodnienia z producentem wypełnienia i pokrycia miedzią 11 przelotek w padach. Gerbery, wiercenia, BOM i CPL przygotowano do przeglądu prototypu. [Dokumentacja wykonawcza](Fabrication/README_PL.md) · [Instrukcja powtórzenia kontroli](Verification/README.md)

Podziękowania dla Claude’a Schwarza za PiStorm, dla Michała Schulza za Emu68 i dla Wiretap – Retro za inspirację.

[RetroZen](https://www.retrozen.pl) · [PiStorm](https://github.com/captain-amygdala/pistorm) · [Emu68](https://github.com/michalsc/Emu68)

</details>
