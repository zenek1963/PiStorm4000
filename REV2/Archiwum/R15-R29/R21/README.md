# PISTORM4000 REV.2 · R21

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R21 domyka linię kierunku odczyt/zapis oraz dwa bity rozmiaru transferu. Po ponownym wypełnieniu stref na całej płytce zostało **19 otwartych połączeń na 19 sieciach**. W R20 były 22. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pozostałe połączenia](Kontrola/Otwarte_sieci_R21.csv)

## FPGA, przełącznik U6 i złącze KEL

| Sieć | Pin FPGA | Piny U6 od FPGA → do KEL | Styk KEL | FPGA → U6 (mm) | Przerwy R20 → R21 |
| --- | --- | --- | --- | ---: | ---: |
| `P32SRC_RW` | U1.97 | U6.2 → U6.3 | J400.5 | 101,755 | 1 → 0 |
| `P32SRC_SIZ0` | U1.100 | U6.9 → U6.8 | J400.121 | 104,688 | 1 → 0 |
| `P32SRC_SIZ1` | U1.101 | U6.10 → U6.11 | J400.129 | 74,184 | 1 → 0 |

W R20 brakowało ścieżek z U1 do U6. W R21 zweryfikowano oba odcinki każdego toru, przypisania trzech wyjść FPGA i sterowanie bankiem U6. Długości w tabeli zmierzono po osiach ścieżek od U1 do U6, z pominięciem wysokości przelotek. Przy wyprowadzaniu tych sygnałów skorygowano także odcinki sąsiednich sieci, m.in. DA20, GPIO17, /BERR i HOLD. Po wypełnieniu stref połączono rozdzielone pola 3,3 V i +5 V. W pliku wyników pole `copper_changes` wymienia dla każdej z nich dodane i usunięte odcinki oraz przelotki. Porównanie z R20 potwierdziło zachowanie wszystkich wcześniej połączonych grup padów. [Mapa padów i pomiary](Kontrola/RW_SIZ_R21.csv) · [Zmiany miedzi i wyniki](Kontrola/Wyniki_R21.json)

## Odczyt, zapis i rozmiar transferu

W symulacji modułu najwyższego poziomu FPGA host przez GPIO zlecał operacje 1-, 2- i 4-bajtowe. Każdy rozmiar sprawdzono przy czterech przesunięciach adresu początkowego (0–3), na portach 8-, 16- i 32-bitowych, w obu kierunkach. Daje to **72 zlecenia hosta i 128 cykli magistrali**. Przy każdym strobie adresu i podczas oczekiwania na DSACK sprawdzano kierunek R/W i oba bity SIZ. Test porównywał bajty na właściwych liniach danych i wymagał jednego zakończenia na zlecenie.

| SIZ1:SIZ0 | Liczba bajtów pozostających do przesłania |
| --- | ---: |
| `00` | 4 |
| `01` | 1 |
| `10` | 2 |
| `11` | 3 |

Przykładowo, przy przesyłaniu czterech bajtów przez port 8-bitowy na kolejnych cyklach występują kody `00 → 11 → 10 → 01`. R/W pozostaje w stanie wysokim dla odczytu i niskim dla zapisu. W dwóch kontrolnych przebiegach symulacji zamiana kolejności bitów SIZ oraz odwrócenie R/W zostały wykryte już w pierwszym transferze. Pomiary czasowe sygnałów na złączu KEL pozostają do wykonania na prototypie. [Log 72 prób](Kontrola/RW_SIZ_RTL.txt) · [Kod testu](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 19 otwartych połączeń i 0 innych błędów DRC. Ostrzeżenia DRC: 166, w tym 0 nowych. PCB i schemat mają 0 rozbieżności. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Ciągłość 32/32 linii DA i 16/16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Sprawdzono poprzednio domknięte /AS, /DS, /DSACK, reset, HOLD i /STERM. [PCB](Kontrola/Testy_PCB_R21.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Ciągłość 237 padów GND, 104 padów +5 V, 86 padów 3,3 V i 35 padów 1,2 V oraz 24 doprowadzeń +5 V z KEL. Obsada SMT to 220 elementów na górze i 0 na dole. |

## Powtórzenie testów

Z katalogu R21, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R20/Hardware/Pistorm4000.kicad_pcb` dodaje do kontroli padów porównanie z R20.

```sh
python3 Verification/tools/check_rw_size.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_RW_SIZE=1 \
  -o /tmp/pistorm4000-r21.vvp $(find Design/rtl -name '*.v') \
  Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r21.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json \
  -o /tmp/pistorm4000-r21-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R21 routes R/W, SIZ0 and SIZ1 from the FPGA to U6. Copper continuity was verified on both sides of the switch up to KEL contacts 5, 121 and 129. The refilled board has 19 opens on 19 nets, down from 22. All 72 simulated host reads and writes passed, covering four starting-address offsets on three port widths, all four bus size codes, data ordering and wait states. Hardware timing awaits prototype measurements. [Pad map](Kontrola/RW_SIZ_R21.csv) · [Open nets](Kontrola/Otwarte_sieci_R21.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R21 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
