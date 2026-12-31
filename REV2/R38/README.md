# PISTORM4000 REV.2 · R38

**Sprzęt RetroZen do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R38 dostosowuje montaż karty do gniazda GPIO **HCTL PM254-2-20-S-8.5**, numer JLCPCB **C3975165**. JLCPCB pokazało **1136 szt.** w publicznym magazynie montażowym 31 grudnia 2026 r. około 12.03 czasu polskiego. Jest to część **Extended**, żeńskie gniazdo SMT 2 × 20 o rastrze 2,54 mm. [Karta i rysunek HCTL](https://jlcpcb.com/partdetail/HCTL-PM254_2_20_S_85/C3975165) · [Dostępność w JLCPCB](https://jlcpcb.com/parts/componentSearch?searchTxt=C3975165) · [Zapis sprawdzenia](Kontrola/J2_JLCPCB_R38.json)

## Pliki do montażu

[Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [BOM JLCPCB](Produkcja/Montaz/BOM_JLCPCB_R38.csv) · [CPL JLCPCB](Produkcja/Montaz/CPL_JLCPCB_R38.csv) · [iBOM offline](Produkcja/Montaz/PISTORM4000_REV2_R38_iBOM.html) · [Pełny BOM](Produkcja/Montaz/BOM_ALL_R38.csv) · [Gerbery i wiercenia do JLCPCB · CAM2, 6 warstw](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/PISTORM4000_REV2_R38_CAM2_JLCPCB_6L.zip) · [Uwagi dla producenta](Produkcja/FAB_NOTES_EN.txt)

## J2 i Raspberry Pi 3 Model A+

| Wymiar | Wynik |
| --- | --- |
| Miedź na J2 | 40 prostokątnych padów 1,27 × 3,43 mm. Całkowity rozstaw zewnętrznych krawędzi miedzi wynosi 8,64 mm |
| Wyprowadzenia HCTL | Szerokość nominalna 0,64 mm. Rozpiętość końcówek 7,10 ± 0,25 mm. Przy wycentrowanym gnieździe nawet przy maksymalnej rozpiętości zostaje 0,645 mm miedzi za końcówką |
| Zalecane pola lutownicze | Rysunek HCTL podaje warianty 8,00 i 9,00 mm. Wszystkie pola wzorca 8,00 mm o szerokości 1,02 mm i odstępie 2,20 mm między rzędami mieszczą się na padach karty |
| Złożenie | Cztery dystanse M2,5 × 13,00 mm między laminatami, w rozstawie 58 × 49 mm. Górna powierzchnia gniazda po montażu wynosi 9,10 ± 0,25 mm nad PCB karty |
| Wsunięcie pinów | 9,10 + 8,50 − 13,00 = **4,60 mm**. Sama tolerancja wysokości J2 daje 4,35–4,85 mm. Odległość między korpusami złączy w modelu nominalnym wynosi **1,41 mm** |

Wariant bez końcowego „P” montuje się bez kołków ustalających. W CPL środek J2 wypada w X = 151,500 mm, Y = −9,500 mm, na górze karty. Po rozpływie należy zdjąć osłonę chwytaka. Oznaczenie pinu 1 na PCB wskazuje pin 1 **Raspberry Pi J8**, na dole po prawej przy oglądaniu karty od góry. HCTL numeruje kolumny od lewego końca rysunku. Gniazdo ma 40 niezależnych, jednakowych styków. Tabela kontroli podaje oznaczenia według obu konwencji. [Mapa 40 styków](Kontrola/J2_40.csv) · [Rysunek Raspberry Pi](https://pip-assets.raspberrypi.com/categories/512-raspberry-pi-3-model-a/documents/RP-008328-DS-1-raspberry-pi-3-a-mechanical-drawing.pdf)

W modelu sprawdzono osie wszystkich 40 pinów, wysokość dystansów i odstęp między korpusami. Rysunek HCTL nie określa minimalnej głębokości skutecznego styku. Na pierwszej zmontowanej karcie należy sprawdzić osadzenie Pi i ciągłość przez złącze po dokręceniu dystansów. Model STEP odwzorowuje obrys i wyprowadzenia. Wnętrza komór stykowych są uproszczone. [Pomiary złożenia](Kontrola/Zlozenie_Pi_R38.json) · [Model J2](Hardware/Pistorm4000.3dshapes/GPIO_HCTL_PM254_2x20.step) · [Widok z góry](3D/PISTORM4000_R38_Pi3Aplus_gora.png) · [Widok z boku](3D/PISTORM4000_R38_Pi3Aplus_bok.png)

## Kontrola przed wydaniem

KiCad 10.0.8 zgłosił 0 naruszeń ERC i DRC, 0 otwartych połączeń i 0 rozbieżności PCB–schemat. Powiązania 234 footprintów odpowiadają symbolom. W BOM zmienił się wyłącznie wiersz J2. Nazwa footprintu zawiera oznaczenie historycznego wzorca padów SSW. Współrzędne CPL, Gerbery i wiercenia są identyczne z R37. Test iBOM w przeglądarce offline potwierdził wyszukiwanie J2 po C3975165 i obecność 225 montowanych elementów, w tym 220 SMT na górze karty i 5 THT do ręcznego lutowania. [ERC](Kontrola/ERC_R38.json) · [DRC](Kontrola/DRC_R38.json) · [Wyniki R38](Kontrola/Wyniki_R38.json)

## English

R38 fits the HCTL PM254-2-20-S-8.5 vertical, postless SMT socket on the existing board. JLCPCB listed 1,136 pieces of C3975165 in its public assembly stock on 31 December 2026. The assembled CAD model places all 40 Pi pins in the socket on four 13 mm M2.5 standoffs. Nominal insertion is 4.60 mm with 1.41 mm between the two insulators. Check seating and contact continuity on the assembled prototype. The manufacturer's drawing does not state the minimum effective mating depth.
