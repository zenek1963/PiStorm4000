# PISTORM4000 REV.2 · R17

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R17 domyka osiem kanałów zatrzasku U8 (A12–A19) wraz z odgałęzieniami do przełączników danych U2 i U3. Po przeliczeniu pól miedzi KiCad wykazuje **46 otwartych połączeń na 36 sieciach**. W R16 było 61 na 44 sieciach. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Otwarte sieci](Kontrola/Otwarte_sieci_R17.csv)

## Droga sygnału przez U8

W fazie adresowej FPGA podaje sygnał na wejście D zatrzasku. Wyjście Q prowadzi do styku adresowego KEL. W fazie danych drugi tor tej samej linii DA biegnie przez U2 lub U3 do styku danych KEL. DA28 miała już ciągłość między U1 a U8 i wymagała jednego odgałęzienia do U2. Pozostałe siedem sieci wymagało po dwa połączenia.

| Linia | FPGA | U8 D → Q (piny) | Adres · pin J400 | Przełącznik · piny DA ↔ KEL | Dane · pin J400 |
| --- | --- | --- | --- | --- | --- |
| DA29 | U1.87 | 2 → 19 | A12 · 49 | U2 · 6 ↔ 7 | D29 · 145 |
| DA28 | U1.86 | 3 → 18 | A13 · 53 | U2 · 5 ↔ 4 | D28 · 149 |
| DA24 | U1.84 | 4 → 17 | A14 · 57 | U2 · 19 ↔ 18 | D24 · 165 |
| DA25 | U1.83 | 5 → 16 | A15 · 61 | U2 · 20 ↔ 21 | D25 · 161 |
| DA19 | U1.82 | 6 → 15 | A16 · 65 | U3 · 6 ↔ 7 | D19 · 181 |
| DA18 | U1.81 | 7 → 14 | A17 · 69 | U3 · 5 ↔ 4 | D18 · 177 |
| DA14 | U1.72 | 8 → 13 | A18 · 73 | U3 · 19 ↔ 18 | D14 · 144 |
| DA15 | U1.71 | 9 → 12 | A19 · 77 | U3 · 20 ↔ 21 | D15 · 140 |

Długości ścieżek od U1 do wejść U8 wynoszą od 40,736 do 64,405 mm. Ścieżka sygnału ADDR_LE od U1.89 do U8.11 ma 70,673 mm. Pomiary biegną po osiach ścieżek i pomijają wysokość przelotek. Przy wyprowadzeniach FPGA skorygowano lokalny przebieg ADDR_LE, GPIO18, P32SRC_P78 i 1,2 V. Dodano także połączenia między istniejącymi przelotkami GND, 3,3 V i +5 V. [Mapa i długości obu gałęzi](Kontrola/DA_U8_R17.csv) · [Długości ADDR_LE](Kontrola/Dlugosci_ADDR_LE_R17.csv)

## Wyniki kontroli

| Sprawdzenie | Wynik R17 |
| --- | --- |
| Miedź i mapa A4000D Rev.B | Osiem kompletnych sieci U1–U8–przełącznik. Wszystkie 8 wyjść zatrzasku i 8 torów danych dochodzi do właściwych styków KEL. |
| Symulacja U8 | 256 wzorców A12–A19 w odczycie i zapisie, 512 cykli i 512 impulsów ADDR_LE. W fazie danych odwracano wszystkie osiem bitów banku i sprawdzano utrzymanie zatrzaśniętego adresu oraz kierunek transmisji. |
| Regresja | U9 i U10 zachowały pełną ciągłość. Symulacje obu zatrzasków, /BERR, zegara, resetu i magistrali Pi przeszły poprawnie. Mapowanie CN651 przeszło 96/96 prób. |
| Zasilanie i masa | Wszystkie 462 pady GND, +5 V, 3,3 V i 1,2 V oraz 24 tory doprowadzenia +5 V z KEL zachowały ciągłość. |
| KiCad 10.0.8 | 46 otwartych połączeń. DRC wykazał 0 innych błędów i te same 173 ostrzeżenia co w R16. Zgodność PCB–schemat bez rozbieżności. ERC wykazał 0 błędów i te same 17 ostrzeżeń. Wszystkie wcześniej połączone grupy padów zachowały ciągłość. |
| Montaż | 220 obsadzanych elementów SMT na górze. Spód ma 0 obsadzanych elementów SMT. |

Na całej płytce **25 z 32** linii DA ma kompletne połączenie FPGA–zatrzask–przełącznik. Pozostałe 14 przerw magistrali należy do siedmiu sieci U11 (DA13, DA20, DA21, DA22, DA23, DA30 i DA31). Czasy ustalenia i podtrzymania adresu względem ADDR_LE pozostają do sprawdzenia po implementacji FPGA i na prototypie. [Wyniki](Kontrola/Wyniki_R17.json) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Symulacja U8](Kontrola/DA_U8_RTL.txt)

## Powtórzenie testów

Z katalogu R17, z KiCadem 10, modułem pcbnew i Icarus Verilog w systemie:

```sh
python3 Verification/tools/check_da_latch.py --latch U8
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_addr_le -Ptb_addr_le.TEST_U8=1 -o /tmp/pistorm4000-r17.vvp \
  Design/rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v \
  Design/tools/v198/validation/tb_addr_le.sv
vvp /tmp/pistorm4000-r17.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r17-drc.json Hardware/Pistorm4000.kicad_pcb
```

Skrypt kontroli zatrzasków obsługuje także U9 i U10, porównanie przez `--baseline ../R16/Hardware/Pistorm4000.kicad_pcb` i zapis tabeli przez `--csv u8.csv`.

## English

R17 completes all eight U8 address-latch channels (A12–A19) and their data branches to U2 and U3. The FPGA-to-U8 path on DA28 was already connected in R16. The refilled board has 46 open connections on 36 nets, down from 61 on 44 nets. All 256 address patterns passed in both read and write simulations. All 16 external address and data paths reach their expected KEL contacts. Supply continuity and all previously connected pad groups were verified on the saved board. PCB timing and hardware operation await prototype validation. [Channel map](Kontrola/DA_U8_R17.csv) · [Open nets](Kontrola/Otwarte_sieci_R17.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R17 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
