# PISTORM4000 REV.2 · R31

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R31 usuwa wszystkie 112 ostrzeżeń dotyczących nadruku. Na całej płytce KiCad 10.0.8 zgłasza **0 ostrzeżeń DRC, 0 błędów DRC i 0 otwartych połączeń**. Wynik powtórzono na zapisanym projekcie po ponownym wypełnieniu stref miedzi. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Raport DRC](Kontrola/DRC_KiCad.json)

## Wyniki kontroli całej płytki

| Kontrola | R30 | R31 |
| --- | ---: | ---: |
| Nadruk wchodzący w otwarcie maski lutowniczej | 76 | 0 |
| Zbyt mały odstęp między elementami nadruku | 36 | 0 |
| **Ostrzeżenia DRC łącznie** | **112** | **0** |
| Błędy DRC | 0 | 0 |
| Otwarte połączenia | 0 | 0 |
| Rozbieżności PCB ze schematem | 0 | 0 |

## Oznaczenia na górze płytki

Zmieniono położenie 54 oznaczeń elementów, dwóch oznaczeń pinu 1 przy U7 i U9 oraz znaku biegunowości „+” przy C21. Łącznie skorygowano 57 napisów na F.SilkS, w tym 21 obrócono. W zagęszczonym rzędzie przy FPGA opis C510 znajduje się tuż obok własnego kondensatora. Tabela zmian zawiera współrzędne w układzie płytki i kąt każdego napisu przed korektą i po niej. [Położenia 57 oznaczeń](Kontrola/Korekta_nadruku_R31.csv)

Porównanie plików KiCad potwierdziło zachowanie treści, kroju, rozmiarów i grubości napisów, grafik pinu 1 oraz obrysów. Geometria miedzi, otwarcia maski i rozmieszczenie elementów są zgodne z R30. Eksport Gerber potwierdził identyczne rysunki obu masek lutowniczych i dolnego nadruku. Plik pozycyjny montażu SMT zawiera 220 pozycji na górze i 0 na spodzie. [Test nadruku](Verification/tools/check_silkscreen.py) · [Plik pozycyjny SMT](Kontrola/Pozycje_SMT_robocze.csv)

## Testy elektryczne

Zastosowano te same ustawienia i reguły DRC co w R30. Drugi przebieg DRC z kontrolą zgodności ze schematem potwierdził wyniki z tabeli. ERC schematu zgłasza 0 błędów i 17 dotychczasowych ostrzeżeń typu `isolated_pin_label`. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json)

Sprawdzono grupy połączonych padów, 462 pady zasilania i masy, 32 linie DA i 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Powtórzono symulacje RTL magistrali, przerwań i resetu. Pierwszy rozruch prototypu w A4000D Rev.B pozostaje do wykonania na sprzęcie. [Zestawienie wyników](Kontrola/Wyniki_R31.json) · [Testy PCB](Kontrola/Testy_PCB_R31.txt) · [CN651](Kontrola/CN651.json)

## Powtórzenie kontroli

Polecenia dla katalogu R31 wymagają KiCad 10 i jego modułu Python `pcbnew`. Ostatnie polecenie porównuje pozycje napisów z plikiem PCB rewizji R30 w sąsiednim katalogu.

```sh
kicad-cli pcb drc --refill-zones --schematic-parity --exit-code-violations --format json -o /tmp/pistorm4000-r31-drc.json Hardware/Pistorm4000.kicad_pcb
python3 przygotuj.py sprawdz
python3 Verification/tools/check_silkscreen.py --baseline ../R30/Hardware/Pistorm4000.kicad_pcb --drc /tmp/pistorm4000-r31-drc.json --csv /tmp/pistorm4000-r31-silk.csv
```

## English

R31 clears all 76 silkscreen-to-mask findings and all 36 silkscreen spacing findings. The changes cover 54 reference designators, two pin-one labels and the positive polarity mark on C21. After refilling copper zones, a repeat KiCad run confirms zero board DRC warnings, errors, opens or schematic parity issues. The PCB file comparison verifies all copper geometry, pad assignments and legend content. Schematic ERC reports zero errors and the same 17 isolated-pin-label warnings. The board remains a prototype pending hardware bring-up. [Legend changes](Kontrola/Korekta_nadruku_R31.csv) · [DRC](Kontrola/DRC_KiCad.json) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R31 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
