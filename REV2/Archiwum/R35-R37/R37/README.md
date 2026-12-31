# PISTORM4000 REV.2 · R37

**Sprzęt RetroZen do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R37 to wydanie montażowe dla fizycznej płytki REV.2 R36 do Amigi 4000 Desktop Rev.B. Uzupełnia numer JLCPCB gniazda GPIO J2 oraz pokazuje kartę z fabrycznym Raspberry Pi 3 Model A+ na czterech dystansach. Pliki PCB, schemat, model produkcyjny J2 i sprawdzony komplet Gerberów i wierceń pochodzą z R36.

## Gniazdo GPIO J2

| Parametr | Wartość |
| --- | --- |
| Producent i wariant | Samtec **SSW-120-22-G-D-VS-K-TR**, gniazdo żeńskie SMT 2 × 20, raster 2,54 mm |
| Numer w BOM JLCPCB | **C7322595**, kategoria **Extended** |
| Publiczny magazyn montażowy JLCPCB, 31 grudnia 2026 | **0 szt.** |
| Opcja wyświetlona przez JLCPCB | **Pre-order** od 1 szt. Cena orientacyjna przy 1 szt. wynosiła 16,88 USD |
| Złożenie z Pi 3A+ | 4 × M2,5 o długości **13,00 mm** pomiędzy powierzchniami laminatów, rozstaw 58 × 49 mm |

Kod jest wpisany w źródle zakupowym projektu, w BOM do JLCPCB, pełnym BOM i iBOM. Stan i cena dotyczą chwili sprawdzenia. Przed zleceniem montażu J2 wymaga dostępnych sztuk w magazynie do montażu. [Karta J2 w JLCPCB](https://jlcpcb.com/partdetail/Samtec-SSW_120_22_G_D_VS_KTR/C7322595) · [Wynik wyszukiwania ze stanem magazynowym](https://jlcpcb.com/parts/componentSearch?searchTxt=C7322595) · [Dane LCSC](https://www.lcsc.com/product-detail/female-headers_samtec-ssw-120-22-g-d-vs-k-tr_C7322595.html) · [Zapis sprawdzenia](Kontrola/J2_JLCPCB_R37.json)

## Pi 3A+ na karcie

![Widok z góry z zamontowanym Raspberry Pi 3A+](3D/PISTORM4000_R37_Pi3Aplus_gora.png)

![Widok boczny z dystansami M2,5 × 13 mm](3D/PISTORM4000_R37_Pi3Aplus_bok.png)

Pi jest zamontowane stroną elementów do karty, z USB-A po lewej. Od góry widać koszyk microSD. Osią odniesienia modelu montażowego jest otwór HPI1 na górnej powierzchni karty. J2 pochodzi z produkcyjnego PCB. Wysokość jego wlotu wynosi 9,78 mm. Końce fabrycznych pinów J8 sięgają 8,50 mm od laminatu Pi, dzięki czemu przy dystansach 13 mm wchodzą w gniazdo na **5,28 mm**. Producent podaje zakres 3,68–6,35 mm. Po rozpływie należy zdjąć folię chwytaka z J2. Model przedstawia uproszczone obudowy, elementy oraz śruby. Bazą jest poglądowy model Pi 3A+ z tego projektu, dostosowany do wysokości montażu i modelu Samteca. Przymiarka i uruchomienie prototypu w A4000D pozostają do wykonania. [Model poglądowy Pi i dystansów STEP](3D/Pi3Aplus_HPI1_13mm.step) · [Rysunek Raspberry Pi](https://pip-assets.raspberrypi.com/categories/512-raspberry-pi-3-model-a/documents/RP-008328-DS-1-raspberry-pi-3-a-mechanical-drawing.pdf) · [Rysunek Samtec](https://suddendocs.samtec.com/catalog_english/ssw_sm.pdf)

## Kontrola przed wydaniem

| Kontrola | Wynik |
| --- | --- |
| KiCad 10.0.8, reguły projektu | ERC i DRC po wypełnieniu stref po 0 błędów i 0 ostrzeżeń. 0 otwartych połączeń, 0 rozbieżności PCB–schemat |
| J2 i model złożenia | 40/40 przypisań i pozycji padów. Osie 40 pinów trafiają w otwory modelu J2. Odstęp pomiędzy plastikowymi korpusami obu listew wynosi nominalnie 0,73 mm |
| BOM i CPL | 220 oznaczeń SMT na górze w obu plikach. W porównaniu z BOM montażowym R36 zmienił się wyłącznie kod LCSC w wierszu J2. CPL jest identyczny bajtowo |
| Interaktywny BOM | 225 montowanych elementów, w tym 5 THT do ręcznego lutowania. J2 można wyszukać po kodzie C7322595 lub pełnym numerze Samteca |

[Raport ERC](Kontrola/ERC_R37.json) · [Raport DRC](Kontrola/DRC_R37.json) · [Geometria złożenia](Kontrola/Zlozenie_Pi_R37.json) · [Wyniki R37](Kontrola/Wyniki_R37.json)

## Pliki

[Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [BOM do JLCPCB](Produkcja/Montaz/BOM_JLCPCB_R37.csv) · [CPL do JLCPCB](Produkcja/Montaz/CPL_JLCPCB_R37.csv) · [Pełny BOM](Produkcja/Montaz/BOM_ALL_R37.csv) · [iBOM do otwarcia lokalnie](Produkcja/Montaz/PISTORM4000_REV2_R37_iBOM.html) · [Gerbery i wiercenia dla tej płytki](Produkcja/PISTORM4000_REV2_R36_JLCPCB.zip)

W katalogu etapu można ponowić eksport BOM przez `python3 Verification/tools/export_assembly.py`. Widoki złożenia generuje `python3 Verification/tools/render_pi_assembly.py` z KiCad 10 i zainstalowanymi modelami 3D. Oba narzędzia korzystają z modułu `pcbnew`.

## English

R37 is the assembly update for the R36 board. J2 is Samtec **SSW-120-22-G-D-VS-K-TR**, JLCPCB/LCSC **C7322595**. The JLCPCB assembly library listed it as Extended with zero public stock and pre-order available on 31 December 2026. The top and side renders show the factory Pi 3A+ fitted face down using four 13 mm M2.5 standoffs. Nominal pin engagement is 5.28 mm. The refreshed BOM and offline viewer include the exact sourcing code. Electrical checks and modeled fit passed. Hardware bring-up is pending.
