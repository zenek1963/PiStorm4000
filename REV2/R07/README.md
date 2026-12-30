# PISTORM4000 REV.2 · R07

**Sprzęt RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** Warunki korzystania ze sprzętu, licencje oprogramowania i informacje o autorach są zebrane w [LICENSES.md](LICENSES.md).

W R07 domknięto rozprowadzenie napięć 3,3 V i 1,2 V na karcie do Amigi 4000 Desktop Rev.B. Po wypełnieniu stref i ponownym otwarciu PCB KiCad wykazał **150 brakujących połączeń** na całej płytce. W R06 było ich 199. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb)

| Szyna | Wyjście stabilizatora | Pady z ciągłością w R06 | Pady z ciągłością w R07 | Przerwy w R07 |
| --- | --- | ---: | ---: | ---: |
| 3,3 V · P32SRC_VCC | U12.1 i U12.2 | 47/86 | 86/86 | 0 |
| 1,2 V · P32SRC_VCC_1.2 | U13.1 i U13.2 | 25/35 | 35/35 | 0 |

Raport obejmuje każdą końcówkę obu sieci, również pad R345.1 pozostawiony do opcjonalnego obsadzenia. Sprawdzono też wszystkie ścieżki i przelotki przypisane do tych sieci. [Ciągłość 121 padów](Kontrola/Szyny_3V3_i_1V2_R07.csv)

## Odsprzęganie FPGA

Kondensatory 100 nF C16 i C24 przeniesiono na górnej stronie PCB bliżej pinów rdzenia FPGA U1. Każdy ma osobną przelotkę do 1,2 V na B.Cu oraz osobną przelotkę do masy na In1.Cu. W tabeli podano długości po miedzi od środka padu kondensatora do środka jego przelotki. Ostatnia kolumna podaje odległość między padami w linii prostej.

| Element | Trasa do przelotki 1,2 V | Trasa do przelotki GND | Pin FPGA i odległość |
| --- | ---: | ---: | --- |
| C16 | 0,908 mm | 0,908 mm | U1.49 · 2,895 mm |
| C24 | 0,908 mm | 0,941 mm | U1.125 · 4,069 mm |

Zaktualizowano oznaczenie C24 i współrzędne montażowe obu kondensatorów. Wszystkie 220 obsadzanych pozycji SMT znajduje się na górze. [Współrzędne padów i przelotek](Kontrola/Odsprzeganie_R07.csv) · [Rysunek rozmieszczenia](Kontrola/Rozmieszczenie.svg) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv)

Przy C303.1 lokalnie odsunięto fragment sygnału P4_PERMIT_RAW na In2.Cu o szerokości 0,17 mm, uzyskując miejsce na przelotkę 3,3 V. Wydłużenie tej trasy wyniosło 0,315 mm. Najdłuższe nowe doprowadzenie 1,2 V ma 52,8 mm i zasila rezystor R5 o wartości 10 kΩ.

## Kontrole

| Sprawdzenie | Wynik R07 |
| --- | --- |
| Cztery główne sieci zasilania | 0 przerw na GND, +5 V, 3,3 V i 1,2 V |
| Pozostałe wskazania łączności całej PCB | 150 |
| DRC poza otwartymi połączeniami | 0 błędów, 218 ostrzeżeń obecnych również w R06 |
| Porównanie schematu z PCB | 0 rozbieżności |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń etykiet przy pojedynczych pinach |
| Grupy padów połączonych w R06, które rozdzielono w R07 | 0 |
| Masa i zasilanie +5 V | 237/237 padów GND, 104/104 pady +5 V, 24/24 tory od KEL |
| Zasilanie i masa układów logiki | FPGA U1 40/40, CPLD U20 15/15 |
| Złącza | KEL 32/32 adresy i 32/32 dane, EXT 5/5 sygnałów, JTAG 12/12 pinów |
| Symulacje RTL | CN651 96/96 prób, reset FPGA 45/45, reset CPLD 24/24 |

Pomiary napięć zasilania pod obciążeniem oraz rozruch na rzeczywistej Amidze pozostają do wykonania. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Wyniki R07](Kontrola/Wyniki_R07.json)

## Powtórzenie pomiarów

W katalogu R07, w środowisku z modułem Pythona `pcbnew` z KiCada 10, uruchom poniższe polecenia.

```sh
python3 Verification/tools/check_board_power.py
python3 Verification/tools/check_logic_power.py
python3 Verification/tools/check_connectors.py
python3 Verification/tools/check_kel_pcb.py
python3 przygotuj.py sprawdz
```

Porównanie z płytką R06 i raport dla wyjść U12 i U13 można odtworzyć poleceniem `python3 Verification/tools/check_board_power.py --baseline ../R06/Hardware/Pistorm4000.kicad_pcb --regulator-csv szyny.csv`. Opcje `--csv` oraz `--feeds` zapisują osobne raporty dla masy i zasilania +5 V oraz rezystorów przy KEL. [Kontrola masy i +5 V](Kontrola/Masa_i_5V_R07.csv) · [Zasilanie od KEL](Kontrola/Tory_5V_KEL_R07.csv) · [Kontrola JTAG](Kontrola/Ciaglosc_JTAG.csv)

## English

R07 connects all 86 pads on the 3.3 V rail and all 35 pads on the 1.2 V rail to their respective regulator outputs. The whole-board open count falls from 199 to 150. C16 and C24 were moved closer to the FPGA on the top side. Each has a 0.908 mm trace to its local 1.2 V via and a separate ground via. KiCad reports no new DRC violations or broken R06 pad connections. Voltage measurements under load and prototype bring-up are pending. [Per-pad results](Kontrola/Szyny_3V3_i_1V2_R07.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R07 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
