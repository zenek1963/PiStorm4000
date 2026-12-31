# PISTORM4000 REV.2 · R36

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

Prototyp karty procesorowej dla Amigi 4000 Desktop Rev.B. W R36 przelotka sygnału P32SRC_PS23 znajduje się poza polem lutowniczym U8.18. Gniazdo GPIO J2 ma ustalony numer zamówieniowy i wysokość montażu z Raspberry Pi 3 Model A+. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Widok góry](3D/R36_top.png) · [Widok spodu](3D/R36_bottom.png)

## Montaż Pi 3A+

| Element | Dobór |
| --- | --- |
| J2 na górze karty | Samtec **SSW-120-22-G-D-VS-K-TR**, pionowe gniazdo SMT 2 × 20, raster 2,54 mm, rolka z folią do chwytaka |
| Wysokość gniazda po montażu | **9,78 mm** od powierzchni laminatu do wlotu gniazda. Sam izolator ma 8,51 mm |
| Mocowanie HPI1–HPI4 | **4 × dystans M2,5 o długości 13,00 mm** pomiędzy zwróconymi ku sobie powierzchniami laminatów, rozstaw 58 × 49 mm |
| Fabryczna listwa Pi J8 | Końcówki pinów 8,50 mm nad stroną elementów Pi. Nominalne wsunięcie **9,78 + 8,50 − 13,00 = 5,28 mm** |
| Zakres wsunięcia Samteca | 3,68–6,35 mm. Margines nominalny 1,60 mm do minimum i 1,07 mm do maksimum |
| Punkt montażu J2 w CPL | X 151,500 mm, Y −9,500 mm, Top, obrót 0°. Oznaczenie pinu 1 jest na dole po prawej w widoku z góry karty |

Po lutowaniu J2 usuń folię do chwytaka. Pi montuj stroną elementów ku karcie, z USB-A po lewej. Na pierwszym egzemplarzu sprawdź, czy Pi osiada równolegle na wszystkich czterech dystansach bez dociągania śrubami. Wymiarowanie dotyczy fabrycznego Pi 3A+ bez dodatkowego radiatora. W modelach 18 elementów karty pod obrysem Pi najwyższy ma 1,20 mm. Dla gniazda USB-A Pi o wysokości 7,10 mm pozostaje nominalnie co najmniej 4,70 mm nad tymi elementami. Model STEP gniazda ma górną powierzchnię na wysokości 9,78 mm i uproszczone styki. Przymiarka w A4000D pozostaje do wykonania. [Rysunek Raspberry Pi](https://pip-assets.raspberrypi.com/categories/512-raspberry-pi-3-model-a/documents/RP-008328-DS-1-raspberry-pi-3-a-mechanical-drawing.pdf) · [Gniazdo Samtec](https://www.samtec.com/products/ssw-120-22-g-d-vs-k-tr) · [Rysunek i głębokość styków](https://suddendocs.samtec.com/catalog_english/ssw_sm.pdf) · [Zalecane pola SMT](https://suddendocs.samtec.com/prints/ssw-dvs.pdf) · [Kontrola wszystkich 40 pinów J2](Kontrola/J2_40.csv)

## U8.18 i wiercenia

Środek przelotki przesunięto z (89,600; 78,400) na **(91,350; 78,350) mm** we współrzędnych PCB. Na F.Cu pad łączy się z przelotką ścieżką 0,17 mm, a na In3.Cu z dotychczasową trasą P32SRC_PS23. Przelotka ma średnicę miedzi 0,45 mm i otwór 0,20 mm. Od krawędzi pada U8.18 do miedzi przelotki jest **1,250 mm**, a do krawędzi otworu **1,375 mm**. CAM potwierdza jedno wiercenie w nowym miejscu i pełne przykrycie przelotki górną maską, poza pastą U8. Na całej płytce żaden z 1736 otworów przelotek nie przecina pada SMT. [Kontrola miedzi](Verification/tools/check_via_in_pad.py) · [Raport CAM](Kontrola/CAM_R36.json)

## Wyniki kontroli

| Kontrola | Wynik |
| --- | --- |
| ERC i DRC, KiCad 10.0.8, reguły projektu | 0 błędów, 0 ostrzeżeń |
| Otwarte połączenia i rozbieżności PCB–schemat | 0 i 0 |
| Natywna aktualizacja PCB ze schematu (F8) | 234 footprinty, 0 operacji. Po zastosowaniu aktualizacji i zapisie identyczna suma PCB |
| Eksport netlisty XML | 424 sieci, 1340 przypisań pinów, 0 komunikatów |
| Kontrola względem R35 | Te same pozycje i przypisania wszystkich 1360 padów. Zmiany tras tylko w P32SRC_PS23 |
| Dane CAM | 13 Gerberów, w tym 6 warstw miedzi. Jeden zamknięty obrys 206,8909 × 97,9934 mm. 1962 otwory PTH i 10 NPTH |
| Kontrola montażu | 220 pozycji SMT na górze i 5 ręcznych THT. BOM i CPL mają ten sam zestaw pozycji SMT. iBOM działa lokalnie i wyszukuje J2 po numerze Samteca |

[ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Aktualizacja F8](Kontrola/F8_R36.txt) · [Wyniki i suma PCB](Kontrola/Wyniki_R36.json) · [Netlista XML](Kontrola/Pistorm4000_R36.xml)

## Pliki dla JLCPCB

| Plik | Przeznaczenie |
| --- | --- |
| [Gerbery i wiercenia](Produkcja/PISTORM4000_REV2_R36_JLCPCB.zip) | Laminat FR-4, 6 warstw, 1,6 mm, ENIG. ZIP zawiera również uwagi do tolerancji złączy KEL i J3 |
| [BOM SMT](Produkcja/Montaz/BOM_JLCPCB_R36.csv) i [CPL SMT](Produkcja/Montaz/CPL_JLCPCB_R36.csv) | 59 grup części, 220 pozycji. J2 ma dokładny numer Samteca. Pole LCSC pozostaje puste do potwierdzenia źródła w JLCPCB. CPL ma identyczną treść jak R35 |
| [Pełny BOM](Produkcja/Montaz/BOM_ALL_R36.csv) | Montaż ręczny obejmuje J1, J3 i oba złącza JTAG od góry oraz J400 od spodu. R345 pozostaje DNP |
| [iBOM](Produkcja/Montaz/PISTORM4000_REV2_R36_iBOM.html) | Pobierz plik HTML i otwórz lokalnie. Obejmuje 225 montowanych elementów |
| [Uwagi CAM](Produkcja/FAB_NOTES_EN.txt) | Parametry produkcji i instrukcja osadzenia Pi na dystansach |

Dodatkowe J3 z nadrukiem **MOLEX Pi4/5** zasila wspólną szynę +5 V karty i Pi równolegle z KEL z tego samego zasilacza Amigi. Piny 2 i 3 to masa, pin 4 od strony przewodu +12 V jest odizolowany na PCB. Przy takim połączeniu Pi nie należy jednocześnie zasilać przez USB z drugiego zasilacza. Dla Pi 4 i Pi 5 pozostają do sprawdzenia mechanika, prąd, spadki napięcia i rozruch na sprzęcie. [Kontrola J3](Verification/tools/check_j3_power.py)

## English

R36 moves the 0.20 mm P32SRC_PS23 via bore clear of U8 pad 18. The via copper is 1.25 mm from the pad. For an unmodified Pi 3A+, install Samtec **SSW-120-22-G-D-VS-K-TR** on top, remove the pickup film after reflow and use four **13 mm M2.5 standoffs** between the facing boards. The 9.78 mm installed socket height and the 8.50 mm Pi header give a nominal 5.28 mm engagement. Physical assembly and host bring-up remain to be tested. The refreshed Gerbers, drills, SMT BOM, CPL and offline iBOM accompany this prototype release. [Fabrication notes](Produkcja/FAB_NOTES_EN.txt) · [Licence notices](LICENSES.md)

Pliki produkcyjne można odtworzyć z katalogu etapu w Pythonie z modułem KiCad 10 `pcbnew`, uruchamiając `python3 Verification/tools/export_fabrication.py` i `python3 Verification/tools/export_assembly.py`. Wejścia do implementacji FPGA i CPLD sprawdza `python3 przygotuj.py sprawdz`. Eksport interaktywny wykonano w InteractiveHtmlBom 2.13.0. [Licencja iBOM](Produkcja/Montaz/InteractiveHtmlBom-LICENSE.txt)
