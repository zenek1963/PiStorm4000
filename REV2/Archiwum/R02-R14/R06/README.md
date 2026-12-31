# PISTORM4000 REV.2 · R06

**Sprzęt RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** Warunki korzystania ze sprzętu, licencje oprogramowania i informacje o autorach są w [LICENSES.md](LICENSES.md).

W R06 domknięto rozprowadzenie masy i wspólnej szyny +5 V na karcie do Amigi 4000 Desktop Rev.B. Po wypełnieniu stref i ponownym otwarciu PCB KiCad wykazał **199 brakujących połączeń** na całej płytce. W R05 było ich 389. [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb)

| Sieć | Pady z ciągłością w R05 | Pady z ciągłością w R06 | Brakujące połączenia w R06 |
| --- | ---: | ---: | ---: |
| GND · P32SRC_GND | 119/237 | 237/237 | 0 |
| +5 V · P32SRC_+5 | 32/104 | 104/104 | 0 |

## Złącze KEL i zasilanie Raspberry Pi

Każdy z 24 styków zasilających KEL dochodzi do wejściowego padu własnego rezystora 0,27 Ω. Pad wyjściowy każdego rezystora łączy się ze wspólną szyną +5 V. Jako punkt odniesienia dla tej szyny przyjęto pad R379.2. Dla masy punktem odniesienia jest J400.2. Wszystkie 45 styków masy KEL należy do tej samej grupy przewodzącej. [24 tory od KEL](Kontrola/Tory_5V_KEL_R06.csv) · [Ciągłość wszystkich 341 padów](Kontrola/Masa_i_5V_R06.csv)

Na złączu Raspberry Pi piny 2 i 4 mają po dwa wyprowadzenia do przelotek. Każde z nich ma ścieżkę o szerokości 0,90 mm i przelotkę o średnicy 0,85 mm z otworem 0,40 mm. Połączono również osiem pinów masy złącza GPIO. Aby zmieścić przelotkę masy obok C303.2, skorygowano miejscowo przebieg ścieżki 3,3 V z zachowaniem jej szerokości 0,30 mm. Wszystkie 170 dodanych przelotek leży poza padami SMT. Wszystkie 220 obsadzanych pozycji SMT znajduje się na górze. [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv)

## Wyniki kontroli

| Sprawdzenie | Wynik R06 |
| --- | --- |
| Pozostałe 199 przerw | 39 na 3,3 V, 10 na 1,2 V, 150 na innych sieciach |
| DRC poza otwartymi połączeniami | 0 błędów, 218 ostrzeżeń obecnych również w R05 |
| Porównanie schematu z PCB | 0 rozbieżności |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń etykiet na pojedynczych pinach |
| Grupy padów połączonych w R05 rozdzielone w R06 | 0 |
| Zasilanie i masa układów logiki | FPGA U1 40/40, CPLD U20 15/15 |
| Złącza | KEL 32/32 adresy i 32/32 dane, EXT 5/5 sygnałów, JTAG 12/12 pinów |
| Symulacje RTL | CN651 96/96 prób, reset FPGA 45/45, reset CPLD 24/24 |

Sprawdzenia dotyczą miedzi i połączeń w zapisanym projekcie. Pomiary spadku napięcia na torach KEL i na złączu Raspberry Pi pod obciążeniem pozostają do wykonania na prototypie. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Wyniki R06](Kontrola/Wyniki_R06.json)

## Powtórzenie pomiaru

Z katalogu R06 uruchom poniższe polecenia w środowisku z modułem Pythona `pcbnew` z KiCada 10.

```sh
python3 Verification/tools/check_board_power.py
python3 Verification/tools/check_logic_power.py
python3 Verification/tools/check_connectors.py
python3 Verification/tools/check_kel_pcb.py
python3 przygotuj.py sprawdz
```

Skrypt `check_board_power.py` sprawdza każdą końcówkę obu sieci, ich ścieżki i przelotki, obie strony 24 rezystorów zasilających oraz przypisania pinów GPIO. Przy układzie katalogów takim jak w repozytorium polecenie `python3 Verification/tools/check_board_power.py --baseline ../R05/Hardware/Pistorm4000.kicad_pcb --csv pady.csv --feeds tory_KEL.csv` odtwarza oba raporty. [Kontrola KEL](Kontrola/Ciaglosc_KEL_R06.csv) · [Kontrola EXT](Kontrola/Ciaglosc_EXT_R06.csv) · [Kontrola JTAG](Kontrola/Ciaglosc_JTAG.csv)

## English

R06 connects all 237 ground pads and all 104 pads on the common +5 V rail. The check covers all 45 KEL ground contacts and both sides of each of the 24 series feed resistors. Raspberry Pi header pins 2 and 4 each have two 0.90 mm traces to separate through vias. The board now has 199 open connections, down from 389 in R05. All previous pad connections are preserved. Voltage drop under load and prototype bring-up remain to be tested. [Per-pad results](Kontrola/Masa_i_5V_R06.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R06 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
