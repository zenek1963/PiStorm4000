# PiStorm4000 Beta 1.0 · CAM R1

**[Pobierz ZIP do JLCPCB / Download CAM R1](JLCPCB/PiStorm4000_Beta_1_0_CAM_R1_JLCPCB.zip)** · [PCB Remark (EN)](JLCPCB/Uwagi_CAM_EN.txt) · [KiCad i raporty / KiCad and verification](PiStorm4000_Beta_1_0_CAM_R1_KiCad_i_kontrola.zip) · [BOM i CPL](Montaz)

Pakiet pochodzi z [płytki Beta 1.0](../Hardware/Pistorm4000.kicad_pcb) dla Amigi 4000 Desktop Rev.B. Metryka źródłowej PCB ma oznaczenie `NOT FOR MANUFACTURE`. Dane są przygotowane do wyceny prototypu i przeglądu CAM. W R1 nominalna średnica 200 otworów lutowniczych J400 wynosi 0,90 mm. Przed produkcją CAM musi potwierdzić grubość gotowej płyty oraz tolerancję dwóch otworów zatrzasków KEL. Uruchomienie sprzętu jest nadal otwarte.

## Zamówienie gołej PCB

Wgraj ZIP oznaczony CAM R1 do nowej wyceny w JLCPCB. Wybierz 6 warstw, FR-4, nominalnie 1,6 mm, wykończenie ENIG, zieloną maskę i biały nadruk po obu stronach. Do pola **PCB Remark** skopiuj [uwagi po angielsku](JLCPCB/Uwagi_CAM_EN.txt). Dotyczą głównie złącza KEL na spodzie karty.

| Parametr | Wartość dla Bety |
|---|---|
| Obrys po osi frezowania | 206,8909 × 97,9934 mm, pojedynczy zamknięty kontur |
| Stos projektowy | JLC06161H-3313E, miedź 35 µm na zewnątrz i 15,2 µm wewnątrz |
| Grubość gotowej karty | 1,50–1,76 mm według założeń projektu |
| J400, 200 styków lutowniczych | Nominalnie Ø0,90 mm. Tolerancja JLCPCB −0,08/+0,13 mm daje Ø0,82–1,03 mm po metalizacji. Minimum według KEL wynosi Ø0,80 mm. Pole miedzi ma 1,40 mm, pierścień nominalnie 0,25 mm |
| J400, dwa otwory zatrzasków | Ø2,30 ±0,05 mm, niemetalizowane. Zakres do potwierdzenia przez producenta |
| Przelotki | 2058 przewlekanych, najmniejsze wiercenie Ø 0,20 mm. Projekt przewiduje przykrycie maską z obu stron. Pełny raport DFM bazowej Bety i pomiary otworów J400 w R1 znajdują się w sekcji kontroli. |

ZIP zawiera 6 warstw miedzi, 2 maski, 2 nadruki, obrys i oddzielne wiercenia PTH oraz NPTH. W podglądzie CAM kolejność miedzi od góry to F.Cu, In1.Cu, In2.Cu, In3.Cu, In4.Cu, B.Cu. Na drugim końcu karty względem górnego gniazda GPIO znajduje się dolne złącze KEL. [Gerbery i opis stosu](JLCPCB/Gerber) · [Wiercenia](JLCPCB/Wiercenia) · [Netlista testowa IPC-D-356A](JLCPCB/PiStorm4000_Beta_1_0.ipc) · [Rysunek KEL, s. 6](https://www.kel.jp/files/user/product_design/assets/pdf/380_ext_19_en_0.pdf#page=6) · [Tolerancje JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities)

## Montaż

Do wyceny montażu SMT służą dwa pliki z tym samym zestawem 220 oznaczeń. **174 elementy są na górze, a 46 na spodzie**, w tym zatrzaski U6–U9. Współrzędne JGPIO odnoszą się do środka korpusu. W podglądzie PCBA trzeba potwierdzić pin 1 i obroty dla wybranych części z katalogu montażysty. Dla gniazda JGPIO pozostaje wybór wysokości i dokładnego numeru katalogowego. Puste pola LCSC oznaczają części wymagające doboru. [BOM SMT](Montaz/BOM_SMT_JLCPCB.csv) · [CPL SMT](Montaz/CPL_SMT_JLCPCB.csv)

Pełna lista zawiera 224 oznaczenia elektryczne. Trzy złącza przewlekane, EXT, J400 i JTAG1, mają osobną listę. R345 pozostaje nieobsadzony. W szablonie tego wariantu pominięto oba otwory pasty dla R345. [Pełny BOM](Montaz/BOM_wszystkie.csv) · [Montaż przewlekany](Montaz/Montaz_THT.csv) · [Szablon góry i spodu](Montaz/Szablon)

## Sprawdzenie eksportu

Wszystkie 2288 wierceń porównano z położeniami i średnicami w PCB. W plikach są 2278 otworów metalizowanych i 10 niemetalizowanych. Porównanie objęło wszystkie 200 otworów stykowych KEL. Osobno potwierdzono nazwy sieci i położenia 40 padów górnego GPIO w Gerberze miedzi. KiCad 10.0.8 zgłosił 0 naruszeń według reguł projektu, 0 otwartych połączeń i 0 różnic ze schematem. [Wyniki CAM R1, w tym 1200 pól J400 na sześciu warstwach](Kontrola/Sprawdzenie_R1.json) · [Podsumowanie CAM](Kontrola/Kontrola_CAM.json) · [DRC R1](Kontrola/DRC.json) · [Pełny raport DFM bazowej Bety przed R1](Kontrola/DFM.json) · [Sumy SHA-256](SHA256SUMS.txt)

## English · Prototype quotation

Upload the CAM R1 Gerber and drill ZIP for a new six-layer, 1.6 mm FR-4 ENIG quotation. Copy the supplied English PCB Remark into the order form. J400 now has 200 solder contact holes with a nominal finished bore of 0.90 mm. The standard −0.08/+0.13 mm tolerance gives 0.82–1.03 mm. The 1.40 mm copper lands provide a nominal 0.25 mm annular ring. Before fabrication, obtain confirmation of 1.50–1.76 mm finished board thickness and both 2.30 ±0.05 mm non-plated hook holes. The hole centres follow the A3660 pattern. Dry-fit the KEL on the prototype before soldering.

KiCad 10.0.8 reported zero project-rule violations, unrouted items or schematic parity issues. The CAM check covered every J400 copper land on all six copper layers and all 2,288 drill locations. Hardware bring-up is pending.
