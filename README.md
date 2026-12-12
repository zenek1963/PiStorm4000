# PiStorm4000 · Amiga 4000 Desktop Rev.B

> **V210 — montaż wstrzymany.** Nie podłączaj ani nie zasilaj fabrycznej maliny 3A+ na gnieździe JGPIO V210. Napięcie +5 V trafiłoby na GPIO20 i GPIO21, a pin 1 zasilania 3,3 V na masę. [Błąd orientacji i tabela 40 styków](Docs/JGPIO/README.md)

**V210 · prototyp w opracowaniu.** Jednopłytowa karta procesorowa RetroZen do Amigi 4000 Desktop Rev.B z Raspberry Pi 3A+ i Emu68. Płytka ma sześć warstw, obrys A3660 i złącze procesorowe KEL 200 od spodu. Zasilanie +5 V pobiera ze złącza KEL. Projekt obejmuje logikę Efinix Trion T8 oraz Xilinx XC95144XL.

[Pełny pakiet MASTER V210](https://github.com/zenek1963/PiStorm4000/releases/download/v210/PiStorm4000_V210_MASTER_PROTOTYP.zip) · [Schemat PDF](Docs/Pistorm4000_V210_schemat.pdf) · [Otwórz projekt KiCad](Hardware/Pistorm4000.kicad_pro)

![Górna strona PCB PiStorm4000 V210](Docs/PCB_top.png)

[Spód PCB](Docs/PCB_bottom.png) · [Nadruki obu stron w skali 1:1](Docs/Pistorm4000_V210_Nadruk_1do1.pdf). Widoki 3D pochodzą z KiCada. W renderach brakuje modeli złączy J400 i JGPIO oraz dławika L1. Ich położenie i pola montażowe widać w projekcie PCB.

## Co zmieniło się od V209

Uprościliśmy prowadzenie 52 sieci. Na DA25 usunęliśmy dwie zbędne przelotki. Odcinek adresowy A3 między U1.83 a U8.5 skrócił się o 4,24 mm. Na DA1 dodatkowa przelotka GND zmniejszyła odległość do połączenia obu płaszczyzn masy z 5,12 do 2,65 mm. Jedna gałąź DA1 między U1.70 i U9.9 wydłużyła się przez tę zmianę o 0,083 mm.

| Pomiar na źródłowej PCB | V209 | V210 |
| --- | ---: | ---: |
| Segmenty ścieżek | 12 557 | 12 156 |
| Przelotki ogółem | 2 513 | 2 508 |
| Sprawdzone przejścia sygnału między płaszczyznami odniesienia z powrotem masy dalej niż 5 mm | 1 | 0 |
| Drogi od KEL do pierwszego układu powyżej 101,6 mm | 17 z 97 | 17 z 97 |

Na 302 różnych parach padów 43 połączenia się skróciły. Pomiary obejmują długość przewodnika w przelotkach. Pozycje wszystkich 232 footprintów, w tym złączy KEL i GPIO, są zgodne z V209. Obrys mierzony po osi konturu ma 206,8909 × 97,9934 mm.

![Zmiana trasy DA25 w V210 względem V209](Docs/Trasy_DA25_V209_V210.png)

[Porównanie dróg między padami](Verification/routes_V209_V210.csv) · [Kontrola powrotów masy](Verification/routing.json) · [Zgodność mechaniki](Verification/mechanics.json)

## Wyniki kontroli i otwarte kwestie

- **KiCad 10.0.8** zwrócił 0 naruszeń DRC według zapisanych reguł projektu, 0 brakujących połączeń i 0 rozbieżności PCB ze schematem. ERC schematu zwrócił 0 błędów i 17 ostrzeżeń o etykietach przy pojedynczych pinach. [DRC](Verification/DRC.json) · [ERC](Verification/ERC.json)
- **Magistrala KEL** wymaga dalszej oceny. Dla 17 sygnałów droga do pierwszego układu przekracza przyjęte 101,6 mm. Najdłuższa jest A0, 135,81 mm. [Pomiary od KEL](Fabrication/SIGNAL_PATHS/KEL_FIRST_ACTIVE_PATHS.csv)
- **Zasilanie** wymaga pomiaru na sprzęcie. Dla obciążenia całkowitego 3,5 A i nierównych rezystancji styków model powrotu GND wskazuje do 1,062 A na styku J400.198 przy wartości katalogowej 0,5 A na styk. [Model GND](Verification/KEL_ground_DC.json) · [Model +5 V](Verification/KEL_positive_DC.json)
- **Wykonanie płytki** wymaga uzgodnienia z producentem wypełnienia i pokrycia miedzią 11 przelotek w padach. Przy montażu trzeba również sprawdzić wysokość GPIO i dystansów Pi w obudowie. [Uwagi dla producenta](Fabrication/PCB_CAM_REVIEW/FABRICATION_NOTES_PL.txt) · [Współrzędne przelotek](Fabrication/PCB_CAM_REVIEW/VIPPO_MANIFEST_DUAL_COORDINATES.csv)
- **Logika i uruchomienie** przeszły symulacje wybranych funkcji, m.in. resetu, obsługi przerwań i arbitrażu DMA. Pozostają implementacja i analiza czasowa w Efinity oraz Xilinx ISE, końcowe wsady obu układów i rozruch Emu68 na rzeczywistej A4000D Rev.B. [Wyniki symulacji](Verification/HDL) · [Źródła](Design)

## Pliki projektu

| Katalog | Zawartość |
| --- | --- |
| [Hardware](Hardware) | Edytowalna płytka, schemat, reguły i lokalne biblioteki KiCad |
| [Docs](Docs) | Schemat, widoki 3D, nadruki i porównanie tras |
| [Verification](Verification) | Raporty, tabela długości V209/V210 i instrukcja powtórzenia kontroli |
| [Fabrication](Fabrication) | Gerbery, wiercenia, BOM, CPL i raporty do przeglądu prototypu |
| [Design](Design) | Źródła FPGA i CPLD, integracja z Emu68 i testy |

**Podziękowania** dla Claude’a Schwarza za PiStorm, dla Michała Schulza za Emu68 i dla Wiretap – Retro za inspirację.

[RetroZen](https://www.retrozen.pl) · [PiStorm](https://github.com/captain-amygdala/pistorm) · [Emu68](https://github.com/michalsc/Emu68)
