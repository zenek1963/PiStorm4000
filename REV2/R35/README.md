# PISTORM4000 REV.2 · R35

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R35 dodaje pionowe, polaryzowane złącze zasilania FDD **J3**. Na górze płytki, poza obrysem Pi 3A+, widać napis **MOLEX Pi4/5**, oznaczenie **+5V** przy kwadratowym padzie 1 oraz **NC** przy padzie 4. Model STEP odwzorowuje obrys i wyprowadzenia, a kształt zatrzasku jest uproszczony. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Góra](3D/R35_top.png) · [Spód](3D/R35_bottom.png)

## Zasilanie KEL + FDD

| J3 · TE Connectivity 171825-4 | Wiązka FDD | Połączenie na PCB |
| --- | --- | --- |
| 1 · kwadratowy pad | czerwony, +5 V | Bezpośrednio do szyny P32SRC_+5 na In3.Cu, wspólnej z KEL i pinami 2 i 4 J2 |
| 2 i 3 | czarne, GND | Każdy pin do płaszczyzn In1.Cu i In4.Cu oraz do wszystkich ośmiu pinów masy J2 |
| 4 · NC | żółty, +12 V | Po wpięciu wiązki napięcie występuje na samym styku i jego padzie. Pad jest odizolowany od obwodów karty. |

Wiązka ma pochodzić z **tego samego zasilacza Amigi** co złącze KEL. Oba tory +5 V pracują równolegle. R35 nie ma przełącznika ani układu rozdzielającego prąd między źródła. Nie podłączaj równocześnie osobnego zasilacza USB-C do Pi. Przed pierwszym załączeniem sprawdź orientację obudowy J3 i zgodność czerwonego przewodu z oznaczeniem +5V. Raster J3 wynosi 2,50 mm. [Rysunek TE](https://www.te.com/en/product-171825-4.html) · [Pinout wiązki](https://amigawiki.de/doku.php?id=de:parts:connector_power) · [Kontrola miedzi J3](Verification/tools/check_j3_power.py)

**Pi 5.** Nadruk identyfikuje zastosowanie dodatkowego wejścia. Pełny budżet zalecany dla Pi 5 wynosi 5 V / 5 A. Przy zasilaniu 3 A producent przewiduje limit 600 mA na peryferia USB. Dodatkowy przewód odciąża złącze KEL w zależności od rezystancji obu dróg. Dostępny prąd nadal zależy od zasilacza A4000D, przewodów, styków i złącza GPIO. Na prototypie trzeba zmierzyć napięcie na J2, prąd w każdej gałęzi i temperaturę złączy podczas skoków obciążenia. Rozruch Pi 4 i Pi 5 z Emu68 oraz przymiarka mechaniczna pozostają do sprawdzenia. [Dokumentacja Raspberry Pi](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) · [Dane rodziny złączy TE](https://www.te.com/en/product-171825-4.html)

## Wyniki kontroli

| Kontrola | Wynik |
| --- | --- |
| KiCad 10.0.8, natywne „Aktualizuj PCB ze schematu” (F8) | 234/234 footprinty, 0 operacji, 0 ostrzeżeń, 0 błędów. Po wykonaniu i zapisaniu identyczny SHA-256 PCB |
| ERC / DRC po wypełnieniu stref | 0 błędów i 0 ostrzeżeń w obu testach, zgodnie z regułami projektu |
| Otwarte połączenia / rozbieżności PCB–schemat | 0 / 0 |
| Netlista XML | 424 sieci, 1340 przypisań pinów, eksport bez ostrzeżeń |
| Porównanie z R34 | Ta sama geometria i przypisania sieci 1356 dotychczasowych padów, 12 967 segmentów oraz 1736 przelotek |
| Testy regresji | 24/24 gałęzie +5 V z KEL, 32 linie DA, 16 linii danych Pi i 96/96 prób mapowania CN651 |

Pierwsze F8 na R34 proponowało aktualizacje nazw i plików arkuszy, metadanych jednostek oraz atrybutu pliku pozycyjnego otworów. W R35 osiem otworów mechanicznych jest wykluczonych z listy pozycyjnej również na schemacie. KiCad zsynchronizował opisy funkcji pinów. Zachowano wszystkie dotychczasowe niepuste nazwy funkcji z numerem pinu dodawanym przez KiCad. Po dodaniu J3 uzgodniono także jego pole MPN i metadane. Próba końcowa odbyła się z włączoną aktualizacją pól i footprintów, z identyfikacją według ścieżki symbolu. [Wejściowe F8 na R34](Kontrola/F8_R34_wejscie.txt) · [Końcowe F8 na R35](Kontrola/F8_R35.txt) · [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Wyniki i suma PCB](Kontrola/Wyniki_R35.json)

## Pliki dla JLCPCB

| Plik | Przeznaczenie |
| --- | --- |
| [Gerbery i wiercenia](Produkcja/PISTORM4000_REV2_R35_JLCPCB.zip) | 6 warstw miedzi, obie maski i nadruki, warstwy pasty oraz obrys. W tym samym ZIP są osobne pliki PTH i NPTH, plik zadania i uwagi dla CAM |
| [BOM SMT](Produkcja/Montaz/BOM_JLCPCB_R35.csv) i [CPL SMT](Produkcja/Montaz/CPL_JLCPCB_R35.csv) | Te same 220 oznaczeń, 59 wierszy grupowych BOM, wszystkie pozycje na górze. CPL w mm, ten sam początek co Gerbery, dodatni X w prawo i dodatni Y w górę |
| [Pełny BOM](Produkcja/Montaz/BOM_ALL_R35.csv) | 220 SMT, 5 złączy THT do ręcznego montażu, 1 DNP (R345), 8 otworów mechanicznych |
| [Interaktywny BOM](Produkcja/Montaz/PISTORM4000_REV2_R35_iBOM.html) | Pobierz HTML i otwórz lokalnie. Obejmuje 225 montowanych elementów, wyszukiwanie i obie strony. Pobranie w sekcji Release zachowuje interaktywny widok. |
| [Uwagi dla producenta](Produkcja/FAB_NOTES_EN.txt) i [raport CAM](Kontrola/CAM_R35.json) | Parametry KEL, tolerancja otworów J3 oraz pozycja przelotki w padzie U8.18 |

**Przed zatwierdzeniem montażu** dobierz wysokość i dokładny wariant gniazda GPIO J2 do listwy Pi i dystansów. J2 ma skorygowany punkt pobrania zgodny ze środkiem korpusu (151,500 / −9,500 mm w CPL). BOM podaje kody LCSC dla 17 sztuk. Pozostałe oznaczenia wymagają dopasowania w JLCPCB, a orientacje pinów 1 i polaryzację należy zatwierdzić na podglądzie po doborze części. Projekt przewiduje ręczny montaż J1, J3 i obu listew JTAG od góry, J400 od spodu. Pastę pominięto na R345. Dolna warstwa pasty jest pusta. [Instrukcja importu JLCPCB](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad)

**Przed wykonaniem PCB** uzgodnij z CAM wypełnienie i zakrycie miedzią przelotki Ø0,20 mm w padzie U8.18, tolerancje złączy oraz grubość gotowego laminatu. Obrys po osi linii wynosi 206,8909 × 97,9934 mm. Niezależny od KiCada odczyt Gerberów i Excellona potwierdził jeden zamknięty obrys i wszystkie 1962 otwory metalizowane oraz 10 niemetalizowanych. [Lista przelotek w padach](Kontrola/Vias_R35.csv) · [Raport wierceń](Kontrola/Wiercenia_R35.txt)

## English

R35 adds the top-mounted, hand-soldered J3 floppy-power header marked **MOLEX Pi4/5**. Pin 1 accepts +5 V from the same Amiga PSU that feeds KEL. Pins 2 and 3 are ground. Pin 4 receives +12 V from the cable and is electrically isolated on the PCB. The FDD and KEL feeds share the load according to their resistance. Pi 5 power, software compatibility and mechanical fit require hardware testing. The original host target remains the A4000D Rev.B with a Pi 3A+.

Native KiCad F8 processes all 234 footprints with zero changes. Applying and saving preserves the PCB hash. ERC, DRC, schematic parity and open-connection counts are zero. The JLCPCB ZIP contains 13 Gerbers, through and non-plated drill files, a job file and fabrication notes. Confirm the via-in-pad treatment at U8.18 and connector tolerances with CAM, select the exact J2 mating height, match parts and check rotations in the assembly preview. The offline iBOM includes hand-fitted connectors. The card remains a prototype pending bring-up. [Fabrication notes](Produkcja/FAB_NOTES_EN.txt) · [Licence notices](LICENSES.md)

## Powtórzenie eksportu

Z katalogu R35, w Pythonie z modułem KiCad 10 `pcbnew`, uruchom `python3 Verification/tools/export_fabrication.py` i `python3 Verification/tools/export_assembly.py`. Test `python3 Verification/tools/check_j3_power.py` sprawdza ciągłość i warstwy zasilania J3. Kontrola wejść do implementacji FPGA i CPLD jest dostępna przez `python3 przygotuj.py sprawdz`. Wersja przeglądarki iBOM to InteractiveHtmlBom 2.13.0. [Licencja przeglądarki](Produkcja/Montaz/InteractiveHtmlBom-LICENSE.txt)
