# Produkcja · PiStorm4000 REV.2

Pliki do wykonania pierwszej płytki REV.2 i montażu z gniazdem GPIO J2 HCTL PM254-2-20-S-8.5. Projekt wykonawczy pochodzi z R38. Do pola **Add Gerber File** w JLCPCB wgraj cały ZIP CAM2.

W próbie bez logowania formularz JLCPCB przyjął ZIP CAM2, ale pozostawił zaznaczone 2 warstwy i puste wymiary. Ten sam wynik dała próba z plikami RS-274X bez atrybutów X2. Do wyceny wybierz **6 warstw**, ustaw jednostkę **mm** i wpisz osobno X `206.89` oraz Y `97.99`. Przed zatwierdzeniem produkcji sprawdź w podglądzie CAM producenta obie zewnętrzne i wszystkie cztery wewnętrzne warstwy miedzi oraz zamknięty obrys z wycięciem przy narożniku.

W polu **Layer Stackup** wybierz **JLC06161H-3313E**. Odpowiada przekrojowi w pliku PCB R38 przy ustawieniu **1.6 mm**, **Outer Copper Weight 1 oz**, **Inner Copper Weight 0.5 oz**. Po wyborze JLCPCB pokazuje komunikat „Reminder” z rzeczywistą grubością **1,6504 mm ±10%**. Projekt wymaga grubości gotowej płytki **1,50–1,76 mm w miejscu złącza KEL J400**. Przed zamówieniem uzyskaj potwierdzenie tego zakresu od producenta. [Tabela przekrojów JLCPCB](https://jlcpcb.com/impedance) · [Wymagania mechaniczne projektu](FAB_NOTES_EN.txt)

| Zastosowanie | Pliki do pobrania |
| --- | --- |
| Zamówienie PCB w JLCPCB | [Pobierz ZIP CAM2 · 6 warstw i wiercenia PTH/NPTH](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/PISTORM4000_REV2_R38_CAM2_JLCPCB_6L.zip) |
| Montaż SMT w JLCPCB | [BOM · lista elementów](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/BOM_JLCPCB_R38.csv) i [CPL · pozycje i obroty](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/CPL_JLCPCB_R38.csv) |
| Montaż ręczny i kontrola | [iBOM · pobierz i otwórz w przeglądarce](https://github.com/zenek1963/PiStorm4000/releases/download/REV2-R38/PISTORM4000_REV2_R38_iBOM.html) · [Pełny BOM](BOM_ALL_R38.csv) |
| Kontrola plików CAM | [Źródłowy eksport KiCad i oba pliki wierceń](Gerber) · [Uwagi dla producenta](FAB_NOTES_EN.txt) |

Płytka ma sześć warstw, nominalną grubość 1,6 mm i wykończenie ENIG. CPL obejmuje 220 pozycji SMT na górze. Ręcznie lutuje się J1, J3, JTAG1 i JTAG2 od góry oraz J400 (KEL) od spodu.

**Materiały sprzętowe RetroZen do użytku prywatnego i niekomercyjnego. Private, non-commercial hardware use only.** [Warunki i autorzy](../LICENSES.md) · [Licencja iBOM](InteractiveHtmlBom-LICENSE.txt)

[Strona główna projektu](../README.md) · [Projekt i wyniki kontroli R38](../REV2/R38/README.md)
