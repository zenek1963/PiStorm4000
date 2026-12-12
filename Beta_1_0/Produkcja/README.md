# PiStorm4000 Beta 1.0 · pliki produkcyjne prototypu

[Pobierz ZIP do wyceny gołej płytki w JLCPCB](JLCPCB/PiStorm4000_Beta_1_0_JLCPCB.zip) · [Uwagi dla producenta do pola PCB Remark](JLCPCB/Uwagi_CAM_EN.txt) · [BOM i CPL do montażu](Montaz)

Pakiet pochodzi z [płytki Beta 1.0](../Hardware/Pistorm4000.kicad_pcb) dla Amigi 4000 Desktop Rev.B. Metryka źródłowej PCB ma oznaczenie `NOT FOR MANUFACTURE`. Dane są przygotowane do wyceny prototypu i przeglądu CAM. Przed zwolnieniem do wykonania wymagają potwierdzenia tolerancje gotowej płyty i otworów J400. Uruchomienie sprzętu jest nadal otwarte.

## Zamówienie gołej PCB

W formularzu JLCPCB wgraj powyższy ZIP. Wybierz 6 warstw, FR-4, nominalnie 1,6 mm, wykończenie ENIG, zieloną maskę i biały nadruk po obu stronach. Do pola **PCB Remark** skopiuj [uwagi po angielsku](JLCPCB/Uwagi_CAM_EN.txt). Dotyczą głównie złącza KEL na spodzie karty.

| Parametr | Wartość dla Bety |
|---|---|
| Obrys po osi frezowania | 206,8909 × 97,9934 mm, pojedynczy zamknięty kontur |
| Stos projektowy | JLC06161H-3313E, miedź 35 µm na zewnątrz i 15,2 µm wewnątrz |
| Grubość gotowej karty | 1,50–1,76 mm według założeń projektu |
| J400, 200 styków | Gotowy otwór metalizowany Ø 0,80 mm **minimum**. W pliku wierceń nominalnie Ø 0,80 mm. Wymaga potwierdzenia przez CAM |
| Przelotki | 2058 przewlekanych, najmniejsze wiercenie Ø 0,20 mm. Projekt przewiduje przykrycie maską z obu stron. Kontrola Bety wykazała 0 przecięć wierceń przelotek z otwarciami maski padów |

ZIP zawiera 6 warstw miedzi, 2 maski, 2 nadruki, obrys i oddzielne wiercenia PTH oraz NPTH. W podglądzie CAM kolejność miedzi od góry to F.Cu, In1.Cu, In2.Cu, In3.Cu, In4.Cu, B.Cu. Na drugim końcu karty względem górnego gniazda GPIO znajduje się dolne złącze KEL. [Gerbery i opis stosu](JLCPCB/Gerber) · [Wiercenia](JLCPCB/Wiercenia) · [Netlista testowa IPC-D-356A](JLCPCB/PiStorm4000_Beta_1_0.ipc) · [Rysunek KEL, s. 6](https://www.kel.jp/files/user/product_design/assets/pdf/380_ext_19_en_0.pdf#page=6) · [Tolerancje JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities)

## Montaż

Do wyceny montażu SMT służą dwa pliki z tym samym zestawem 220 oznaczeń. **174 elementy są na górze, a 46 na spodzie**, w tym zatrzaski U6–U9. Współrzędne JGPIO odnoszą się do środka korpusu. W podglądzie PCBA trzeba potwierdzić pin 1 i obroty dla wybranych części z katalogu montażysty. Dla gniazda JGPIO pozostaje wybór wysokości i dokładnego numeru katalogowego. Puste pola LCSC oznaczają części wymagające doboru. [BOM SMT](Montaz/BOM_SMT_JLCPCB.csv) · [CPL SMT](Montaz/CPL_SMT_JLCPCB.csv)

Pełna lista zawiera 224 oznaczenia elektryczne. Trzy złącza przewlekane, EXT, J400 i JTAG1, mają osobną listę. R345 pozostaje nieobsadzony. W szablonie tego wariantu pominięto oba otwory pasty dla R345. [Pełny BOM](Montaz/BOM_wszystkie.csv) · [Montaż przewlekany](Montaz/Montaz_THT.csv) · [Szablon góry i spodu](Montaz/Szablon)

## Sprawdzenie eksportu

Wszystkie 2288 wierceń porównano z położeniami i średnicami w PCB. W plikach są 2278 otworów metalizowanych i 10 niemetalizowanych. Porównanie objęło wszystkie 200 otworów stykowych KEL. Osobno potwierdzono nazwy sieci i położenia 40 padów górnego GPIO w Gerberze miedzi. KiCad 10.0.8 zgłosił 0 naruszeń według reguł projektu, 0 otwartych połączeń i 0 różnic ze schematem. [Kontrola CAM](Kontrola/Kontrola_CAM.json) · [Raport DRC](Kontrola/DRC.json) · [Kontrola geometrii DFM](Kontrola/DFM.json) · [Sumy SHA-256](SHA256SUMS.txt)
