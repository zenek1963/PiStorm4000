# PiStorm4000 REV.2 · Amiga 4000 Desktop Rev.B

REV.2 jest główną wersją jednopłytowej karty procesorowej RetroZen dla Amigi 4000 Desktop Rev.B z Raspberry Pi 3 Model A+ i Emu68. Płytka ma sześć warstw, elementy SMT na górze i złącze procesorowe KEL 200 od spodu. Pi jest osadzone na czterech dystansach 13 mm. **Status sprzętu: prototyp do weryfikacji na pierwszym egzemplarzu.**

**Sprzęt RetroZen do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje / Terms, credits and licences](LICENSES.md)

## Główne pliki REV.2

| Materiał | Pliki |
| --- | --- |
| Projekt KiCad R38 | [Pełny MASTER ZIP](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/PISTORM4000_REV2_R38_MASTER.zip) · [Projekt](REV2/R38/Hardware/Pistorm4000.kicad_pro) · [PCB](REV2/R38/Hardware/Pistorm4000.kicad_pcb) · [Schemat](REV2/R38/Hardware/Pistorm4000.kicad_sch) |
| **[Produkcja](Produkcja)** | [Gerbery i wiercenia JLCPCB · CAM2, 6 warstw](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/PISTORM4000_REV2_R38_CAM2_JLCPCB_6L.zip) · [BOM](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/BOM_JLCPCB_R38.csv) · [CPL](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/CPL_JLCPCB_R38.csv) · [iBOM do otwarcia offline](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/PISTORM4000_REV2_R38_iBOM.html) |
| Kontrola przed włączeniem | [R39 · osadzenie Pi i ciągłość 40 styków](REV2/Instrukcje/J2/README.md) · [R40 · zasilanie bez Pi](REV2/Instrukcje/Pierwsze_zasilanie/README.md) |
| Pierwsze włączenie z Pi | [R41 · instrukcja stołowa](REV2/Instrukcje/Pierwsze_zasilanie_z_Pi/README.md) · [Karta pomiarowa PDF](REV2/Instrukcje/Pierwsze_zasilanie_z_Pi/PISTORM4000_REV2_R41_Pierwsze_zasilanie_z_Pi_3Aplus.pdf) |
| Firmware FPGA i CPLD | [Budowa, testy i instrukcja JTAG](REV2/Firmware/README.md) · [Wyniki R42](REV2/Firmware/Wyniki_R42.json) · wsady po implementacji i analizie czasowej |

## REV.2 w 3D

**Góra · strona elementów, gniazdo GPIO J2 i zasilanie J3**

![Widok góry PiStorm4000 REV.2 bez Raspberry Pi, z gniazdem J2 i wejściem MOLEX Pi4/5](REV2/3D/PISTORM4000_REV2_gora.png)

**Dół · złącze procesorowe KEL 200**

![Widok dołu PiStorm4000 REV.2 ze złączem KEL 200 do płyty głównej Amigi](REV2/3D/PISTORM4000_REV2_dol.png)

Złożenie z Raspberry Pi 3A+ na dystansach 13 mm pokazują dwa widoki — [góra](REV2/R38/3D/PISTORM4000_R38_Pi3Aplus_gora.png) · [bok](REV2/R38/3D/PISTORM4000_R38_Pi3Aplus_bok.png).

## Stan projektu

Bazą wykonawczą jest R38. W raportach KiCad są 0 naruszeń ERC, 0 naruszeń DRC, 0 otwartych połączeń i 0 rozbieżności PCB–schemat. Dokumentację kontroli pierwszego egzemplarza zamyka R41. Potwierdzenia na sprzęcie wymagają osadzenie J2, napięcia pod obciążeniem oraz start Emu68 w A4000D Rev.B. Do odbioru logiki potrzebne są również końcowe wsady FPGA i CPLD z raportami czasowymi. [Wyniki kontroli projektu](REV2/R38/Kontrola/Wyniki_R38.json) · [Źródła i przygotowanie wsadów](REV2/R38/przygotuj.py)

Wcześniejsze konstrukcje Alfa V211.1 i Beta 1.0 mają osobne katalogi w [archiwum projektu](Archiwum/README.md). [Historia prac nad REV.2](REV2/Archiwum/README.md)

**English.** REV.2 is the main prototype for the Amiga 4000 Desktop Rev.B. R38 contains the fabrication files. R39–R41 cover assembly inspection and bench power-up. Physical board acceptance and final programmable logic timing validation are pending. [Bench test with Pi](REV2/Instrukcje/Pierwsze_zasilanie_z_Pi/README.md#english) · [Fabrication package](https://github.com/zenek1963/PiStorm4000/releases/tag/REV2-R38) · [Earlier boards](Archiwum/README.md)
