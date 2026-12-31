# PISTORM4000 REV.2 · R19

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R19 domyka reset procesora, żądanie HOLD z CPLD i synchroniczne zakończenie cyklu magistrali. Na całej płytce zostało **26 otwartych połączeń na 26 sieciach**. W R18 były 32 przerwy na 29 sieciach. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista pozostałych połączeń](Kontrola/Otwarte_sieci_R19.csv)

## Połączenia

| Sieć | Przebieg | Przerwy R18 → R19 |
| --- | --- | ---: |
| `P32SRC_RST` | `/CPURST` z J400.109 wchodzi na U21.2. Wyjście U21.18 prowadzi do FPGA U1.119 i CPLD U20.18. | 2 → 0 |
| `P4_HOLD_RAW` | Wyjście CPLD U20.19 prowadzi do wejścia bufora U24.2 i rezystora R343.1. R343 (1 kΩ) ma połączenie z masą. Wyjście U24.3 prowadzi osobną siecią `P4_HOLD_REQ` do FPGA U1.135 i złącza EXT.1. | 2 → 0 |
| `P4_STERM_3V3` | `/STERM` z J400.21 wchodzi na U30.3. Wyjście U30.4 prowadzi do FPGA U1.110 i CPLD U20.11. | 2 → 0 |

Po obu stronach buforów zweryfikowano mapę padów i ciągłość miedzi na zapisanym PCB. Od wyjścia bufora resetu do FPGA i CPLD ścieżki mają odpowiednio 66,602 mm i 42,238 mm. Dla `/STERM` długości wynoszą 59,404 mm i 31,635 mm. Pomiary obejmują osie ścieżek w płaszczyznach miedzi. Czas propagacji i zapas czasowy wejścia synchronicznego pozostają do potwierdzenia na prototypie. [Mapa padów](Kontrola/RST_HOLD_STERM_R19.csv) · [Pomiary i testy PCB](Kontrola/Testy_PCB_R19.txt)

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| HOLD i `/STERM` w symulacji FPGA | Przez rejestry GPIO zlecono odczyt i zapis przy aktywnym HOLD. FPGA potwierdził stan spoczynku i pozostawił bufory wyłączone. Po zwolnieniu HOLD krótki impuls `/STERM` poza oknem próbkowania został zignorowany. Prawidłowo podany `/STERM` zakończył każdy cykl dokładnie raz przy nieaktywnych `/DSACK` i `/BERR`. [Log](Kontrola/HOLD_STERM_RTL.txt) |
| Reset | Przeszło 45 sprawdzeń FPGA i 32 sprawdzenia CPLD. W teście CPLD stan niski `/CPURST` wymusza HOLD i odłącza bufory magistrali, także podczas przydziału DMA. [FPGA](Kontrola/Reset_board.txt) · [CPLD](Kontrola/Reset_cpld.txt) |
| Magistrale | Wszystkie 32 sieci DA mają ciągłość. Sprawdzono cztery banki zatrzasków i 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Po przeliczeniu pól miedzi uzupełniono lokalne połączenia GND, 3,3 V i 1,2 V. Wszystkie 462 pady czterech szyn i 24 doprowadzenia +5 V z KEL mają ciągłość. Obsada SMT to 220 elementów na górze i 0 na dole. |
| KiCad 10.0.8 | 26 otwartych połączeń i 0 innych błędów DRC. Pozostało 169 ostrzeżeń DRC, o 4 mniej niż w R18. ERC wykazał 0 błędów i 17 ostrzeżeń. Porównanie PCB ze schematem wykazało 0 rozbieżności. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |

Porównanie R18 i R19 potwierdziło zachowanie wszystkich wcześniej połączonych grup padów oraz geometrii i przypisań sieciowych padów. Pakiet ma status prototypu w trasowaniu. [Pełne wyniki](Kontrola/Wyniki_R19.json)

## Powtórzenie testów

Z katalogu R19, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R18/Hardware/Pistorm4000.kicad_pcb` dodaje do kontroli połączeń porównanie z R18.

```sh
python3 Verification/tools/check_rst_hold_sterm.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_HOLD_STERM=1 \
  -o /tmp/pistorm4000-r19.vvp $(find Design/rtl -name '*.v') \
  Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r19.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json \
  -o /tmp/pistorm4000-r19-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R19 connects the buffered CPU reset, raw CPLD hold request and buffered synchronous termination signal. Each net had two gaps in R18. The refilled board has 26 open connections on 26 nets, down from 32 on 29 nets. The GPIO-driven RTL test shows that HOLD keeps a queued read and write off the bus. After release, each transfer ignores an off-phase pulse and completes once on a sampled STERM with DSACK and BERR inactive. Power connectivity and all 32 DA nets pass regression. Physical timing awaits prototype measurements. [Pad map](Kontrola/RST_HOLD_STERM_R19.csv) · [Open nets](Kontrola/Otwarte_sieci_R19.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R19 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
