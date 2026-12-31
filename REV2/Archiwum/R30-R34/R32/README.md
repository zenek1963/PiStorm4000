# PISTORM4000 REV.2 · R32

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R32 usuwa wszystkie 17 ostrzeżeń ERC dotyczących etykiet pinów. W KiCad 10.0.8 zarówno ERC schematu, jak i DRC płytki zgłaszają **0 błędów i 0 ostrzeżeń**. Na całej płytce pozostało **0 otwartych połączeń**. [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro)

| Kontrola | R31 | R32 |
| --- | ---: | ---: |
| Ostrzeżenia ERC | 17 | 0 |
| Błędy ERC | 0 | 0 |
| Ostrzeżenia / błędy DRC | 0 / 0 | 0 / 0 |
| Otwarte połączenia | 0 | 0 |
| Rozbieżności PCB ze schematem | 0 | 0 |

## Które piny sprawdzono

Szesnaście sygnałów złącza KEL kończy się na stykach J400 o numerach 13, 16, 31, 55, 66, 100, 104, 110, 112, 113, 116, 126, 134, 136, 147 i 159. Siedemnasty sygnał to wyjście diagnostyczne `P4_CPLD_FAULT` na U20.36. Na karcie każda z tych sieci obejmuje dokładnie jeden pad, bez ścieżek, przelotek i stref miedzi przypisanych do tej sieci. Wyjściu `fault` nadal odpowiada pin P36 w pliku ograniczeń CPLD. [Tabela pinów i nazw sygnałów](Kontrola/Piny_NC_R32.csv) · [Przypisania CPLD](Design/rtl/board_v198/p4000_v198_cpld.ucf)

Na schemacie umieszczono 17 znaczników „bez połączenia” bezpośrednio na pinach. Wszystkie etykiety sygnałów pozostały widoczne. Porównanie całej netlisty z R31 potwierdza te same nazwy sieci i przypisania pinów dla 423 sieci. Plik PCB różni się wyłącznie numerem rewizji, a geometria miedzi, maski i nadruku jest identyczna. [Test pinów](Verification/tools/check_isolated_pins.py) · [Wyniki](Kontrola/Wyniki_R32.json)

## Sprawdzenia

ERC i DRC uruchomiono ponownie z raportowaniem błędów, ostrzeżeń i wykluczeń. Zastosowano reguły projektu R31. Ponowne wypełnienie stref i kontrola zgodności ze schematem dały ten sam wynik. Testy objęły również 462 pady zasilania i masy, 32 linie DA, 16 linii danych Pi, mapowanie CN651 (96/96) i symulacje RTL magistrali, przerwań i resetu. [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Testy płytki](Kontrola/Testy_PCB_R32.txt)

Na roboczej kopii usunięcie 17 znaczników przywróciło wszystkie 17 ostrzeżeń. W osobnej próbie połączenie J400.13 z U20.36 spowodowało zgłoszenie `no_connect_connected`. Po przywróceniu R32 ERC ponownie zakończył się wynikiem 0. [Próby kontrolne ERC](Kontrola/ERC_proby_kontrolne_R32.json)

Podczas eksportu netlisty XML KiCad wyświetla osobny komunikat o numeracji oznaczeń. Tak samo zachowuje się R31. Sprawdzenie na kopii potwierdziło związek z historycznymi oznaczeniami bez końcowej cyfry (`EXT`, `JGPIO`, `LED_FPGA`, `LED_PI`). R32 zachowuje te nazwy w schemacie, PCB i dokumentacji. Pierwszy rozruch prototypu w A4000D Rev.B pozostaje do sprawdzenia na sprzęcie.

## Powtórzenie kontroli

Polecenia dla katalogu R32 wymagają KiCad 10 i jego modułu Python `pcbnew`. Aby porównać wszystkie sieci ze schematem R31, można dodać do trzeciego polecenia `--baseline ../R31/Hardware/Pistorm4000.kicad_sch`.

```sh
kicad-cli sch erc --severity-all --exit-code-violations --format json -o /tmp/pistorm4000-r32-erc.json Hardware/Pistorm4000.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations --format json -o /tmp/pistorm4000-r32-drc.json Hardware/Pistorm4000.kicad_pcb
python3 Verification/tools/check_isolated_pins.py
python3 przygotuj.py sprawdz
```

## English

R32 explicitly marks 16 single-pad KEL signals and the unused diagnostic output on CPLD pin U20.36 as intentionally unconnected on the card. The 423 schematic net names and pin assignments match R31. After refilling copper zones, a repeat KiCad run confirms zero ERC or DRC errors or warnings, zero board opens and zero schematic parity issues. A negative-control test confirmed that ERC detects an accidental connection between two marked pins. Board-level and RTL checks passed. Hardware bring-up is pending. [Pin audit](Kontrola/Piny_NC_R32.csv) · [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R32 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
