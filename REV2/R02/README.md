# PISTORM4000 REV.2 · R02

**Do użytku prywatnego i niekomercyjnego / Private, non-commercial use only.** Warunki sprzętu RetroZen, autorzy i licencje oprogramowania są zebrane w [LICENSES.md](LICENSES.md).

Karta do Amigi 4000 Desktop Rev.B z Raspberry Pi 3 Model A+. R02 obejmuje zasilanie i odsprzęganie ośmiu układów przeniesionych w R01 oraz pierwszą część tras magistrali KEL. Projekt otwiera się w KiCad 10 przez [Pistorm4000.kicad_pro](Hardware/Pistorm4000.kicad_pro). Etap roboczy. Do produkcji pozostają trasowanie, kontrola czasowa, DRC i uruchomienie prototypu.

## Wynik trasowania

| Pomiar KiCad po wypełnieniu stref | R01 | R02 |
| --- | ---: | ---: |
| Brakujące połączenia na całej PCB | 684 | 490 |
| Sieci KEL z ciągłością między wszystkimi padami | 49 / 137 | 99 / 137 |
| Linie adresowe A0–A31 KEL z ciągłością | 0 / 32 | 14 / 32 |
| Linie danych D0–D31 KEL z ciągłością | 6 / 32 | 21 / 32 |
| Otwarte sieci KEL | 88 | 38 |
| Brakujące połączenia pomiędzy grupami padów tych sieci KEL | 109 | 39 |

Pełny licznik płytki pochodzi z silnika łączności KiCada (`GetUnconnectedCount(False)`). W zestawieniu KEL jedna sieć może łączyć kilka padów. Wliczono indywidualne doprowadzenia +5 V od KEL do rezystorów. Wspólna masa i styki oznaczone NC są pominięte w liczbie 137. [Wynik dla każdej sieci i jej padów](Kontrola/Ciaglosc_KEL_R02.csv)

Osiem kondensatorów 100 nF łączy się bezpośrednio górną warstwą z pinami U6–U11, U21 i U30. Długości wynoszą 1,65–6,13 mm, przy szerokości 0,30 mm. Ciągłość zasilania i masy sprawdzono w miedzi do wyjść regulatorów, punktu +5 V przy R379 oraz masy złącza KEL. Zamkniętych jest 24 z 24 indywidualnych doprowadzeń +5 V od KEL. [Osiem ścieżek odsprzęgania](Kontrola/Odsprzeganie_R02.csv) · [Zasilanie pad po padzie](Kontrola/Zasilanie_R02.csv)

W pozostałych regułach DRC wykryto 0 błędów oraz 231 ostrzeżeń. Zgodność sieci schematu i PCB przeszła bez różnic. KiCad osobno raportuje połączenia otwarte. Przy samodzielnym eksporcie netlisty edytor schematów sygnalizuje też adnotację do przeglądu. Symulacja mapowania bitów CN651 przeszła 96/96 prób. Symulacje resetu przeszły 45 sprawdzeń U1 i 24 sprawdzenia U20. [Raport DRC](Kontrola/DRC_KiCad.json) · [Kontrola CN651](Kontrola/CN651.json)

## Montaż i widoki 3D

Lista montażowa zawiera 220 obsadzanych pozycji SMT, wszystkie na górze. R345 ma status DNP. Dolna warstwa pasty jest pusta. Złącze KEL 200 (J400) montuje się ręcznie od spodu, obie listwy JTAG 1×6 i EXT od góry. Obrys, geometria KEL i GPIO oraz otwory mocujące są zgodne z R01. Sześć warstw, laminat 1,6 mm. [Pozycje SMT do przeglądu](Kontrola/Pozycje_SMT_robocze.csv)

Widoki z rzeczywistego pliku PCB przedstawiają kartę bez Raspberry Pi. Lokalne modele STEP KEL, GPIO i dławika są uproszczone. Model GPIO zakłada wysokość gniazda ok. 8,5 mm. Wymiary montażowe KEL sprawdza się na [rysunku producenta P3D796](https://kelconnectors.com/wp-content/uploads/assets/product/drawing/pdf/w_P3D796_8817-xxx-170Sx-F.pdf). Pozostałe standardowe modele pochodzą z bibliotek 3D KiCada.

![R02 · góra](PISTORM4000_REV2_R02_3D_gora.png)

![R02 · dół, złącze KEL](PISTORM4000_REV2_R02_3D_dol.png)

## English

R02 is a routing checkpoint for the Amiga 4000 Desktop Rev.B accelerator. All 220 fitted SMT parts are on the top side. The bottom-mounted KEL connector is assembled by hand. KiCad reports 490 open connections across the board and 99 of 137 KEL nets fully connected. The supply and ground connections of all eight relocated ICs were checked against their supply sources. Production release and hardware validation are pending. [Hardware design](Hardware) · [Terms and licences](LICENSES.md)

## Programowanie

Obie pionowe listwy THT mają raster 2,54 mm i odpowiadają SV1/SV2 z BFG9000 Rev.1.1. Patrząc od góry, pin 1 wyróżnia kwadratowy pad. Sygnały oznaczono na F.SilkS.

| Pin | Sygnał | JTAG1 · U20 XC95144XL | JTAG2 · U1 Trion T8Q144C4 |
| --- | --- | --- | --- |
| 1 | VTref 3,3 V | pad 57 | pad 23 |
| 2 | TDI | pad 45 | pad 27 |
| 3 | GND | pad 62 | pad 37 |
| 4 | TMS | pad 47 | pad 25 |
| 5 | TDO | pad 83 | pad 24 |
| 6 | TCK | pad 48 | pad 26 |

Pin 1 służy programatorowi jako odniesienie napięcia. Zasilanie karty przychodzi przez KEL. Na wszystkich 12 pinach sprawdzono ciągłość przez segmenty i przelotki w zapisanym pliku PCB. Sprawdzono cztery odgałęzienia FPGA do RN9. Dostęp do obu listew sprawdzono względem obrysu 65 × 56 mm Raspberry Pi. Przymiarka wtyku i próba elektryczna należą do uruchomienia prototypu. Przy programowaniu FPGA przez JTAG rozruch SPI z Pi powinien pozostawać nieaktywny. [Dokumentacja konfiguracji Trion, AN 006](https://www.efinixinc.com/docs/an006-configuring-trion-fpgas-v6.6.pdf)

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R02 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
