# PISTORM4000 REV.2 · R10

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R10 domyka strob zatrzasków adresowych i sygnał żądania magistrali na karcie do Amigi 4000 Desktop Rev.B. Po wypełnieniu stref KiCad 10.0.8 raportuje **110 otwartych połączeń na 73 sieciach**. W R09 było ich 117 na 75 sieciach. [Projekt](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Pozostałe połączenia według sieci](Kontrola/Otwarte_sieci_R10.csv)

| Sieć | Sprawdzone pady | Przerwy R09 | Przerwy R10 |
| --- | --- | ---: | ---: |
| P32SRC_ADDR_LE | U1.89 oraz pin 11 każdego zatrzasku U8, U9, U10 i U11 | 4 | 0 |
| P32SRC_BR | Wyjście U22.7, wejście CPLD U20.6, pad FPGA U1.112 | 3 | 0 |

## Zatrzaski adresowe

FPGA podaje wspólny sygnał LE na cztery układy SN74LVC573A. Poniżej podano długość najkrótszej drogi po środkach ścieżek od U1.89 do każdego wejścia LE. Pomiar sumuje odcinki ścieżek na wszystkich warstwach i pomija długości pionowe przelotek.

| Wejście LE | Długość od U1.89 |
| --- | ---: |
| U8.11 | 70,673 mm |
| U9.11 | 44,677 mm |
| U10.11 | 99,201 mm |
| U11.11 | 46,280 mm |

W symulacji adaptera DA każdy z czterech wzorców adresu sprawdzono przy odczycie i przy zapisie. W każdym cyklu adres był obecny przed otwarciem zatrzasków. LE pozostawał wysoki przez dwa takty modelu, a zatrzaśnięty adres pozostał stabilny w fazie danych. Czasy narastania i marginesy czasowe na pinach rzeczywistych układów wymagają pomiaru na prototypie. [Długości ścieżek](Kontrola/Dlugosci_ADDR_LE_R10.csv) · [Wynik testu LE](Kontrola/ADDR_LE_RTL.txt)

## Żądanie magistrali

W PCB styk J400.25 łączy się z wejściem bufora U22.13 przez sieć P32SRC_P111. Po stronie 3,3 V sprawdzono wszystkie trzy pady sieci P32SRC_BR i całą przypisaną jej miedź. W obecnym RTL za arbitraż odpowiada wejście `kel_br_n` na U20.6. Pad U1.112 jest połączony na PCB, a manifest FPGA nie przypisuje mu portu użytkowego. W symulacji asercja /BR prowadzi do przyznania magistrali DMA z odłączonymi bankami CPU. [Kontrola padów i miedzi](Kontrola/Linie_LE_BR_R10.csv) · [Test CPLD](Kontrola/Reset_cpld.txt)

Przy U9.11 odsunięto lokalnie ścieżkę P32SRC_PS37 na F.Cu, żeby wyprowadzić LE na przelotkę poza padem. Szerokość ścieżki wynosi 0,20 mm, a korekta wydłużyła ją o 0,394 mm. Po ponownym wypełnieniu stref domknięto również lokalne połączenia obszarów zasilania 3,3 V i +5 V. Elementy zachowały położenie z R09. Wszystkie 220 pozycji do obsadzenia SMT znajduje się na górze.

## Kontrole

| Sprawdzenie | Wynik R10 |
| --- | --- |
| KiCad DRC na całej PCB | 110 otwartych połączeń, 0 innych błędów, 197 ostrzeżeń (203 w R09, 0 nowych) |
| Schemat i PCB | 0 rozbieżności |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń |
| Cztery główne szyny | GND 237/237 padów, +5 V 104/104, 3,3 V 86/86, 1,2 V 35/35 |
| Sterowanie i tory pomiarowe | 19/19 sieci sterowania z R08, oba tory Kelvin z R09 mają ciągłość |
| Grupy padów połączone w R09, które straciły ciągłość | 0 |
| KEL, EXT i JTAG | 32/32 adresy i 32/32 dane KEL, 5/5 sygnałów EXT, 12/12 pinów JTAG |
| Symulacje RTL | LE 8/8 cykli, CN651 96/96 prób, reset FPGA 45/45, sterowanie i reset CPLD 32/32 |

[DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Wyniki R10](Kontrola/Wyniki_R10.json)

## Powtórzenie testów

Z katalogu R10, w środowisku z modułem Pythona `pcbnew` z KiCada 10, uruchom poniższe polecenia. Opcja `--baseline ../R09/Hardware/Pistorm4000.kicad_pcb --csv linie.csv --lengths dlugosci.csv` w pierwszym poleceniu zapisuje porównanie i długości czterech tras LE.

```sh
python3 Verification/tools/check_latch_br.py
python3 Verification/tools/check_board_power.py
python3 Verification/tools/check_kelvin.py
python3 Verification/tools/check_bus_controls.py
python3 Verification/tools/check_connectors.py
python3 przygotuj.py sprawdz
```

Test LE z Icarus Verilog można uruchomić z tego samego katalogu.

```sh
iverilog -g2012 -s tb_addr_le -o /tmp/pistorm4000-r10.vvp \
  Design/rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v \
  Design/tools/v198/validation/tb_addr_le.sv
vvp /tmp/pistorm4000-r10.vvp
```

## English

R10 routes the FPGA address-latch strobe to U8–U11 and connects the 3.3 V bus-request signal from U22 to the CPLD and FPGA pads. Whole-board opens dropped from 117 to 110. Both nets passed full copper continuity. The digital latch test passed four reads and four writes, and the CPLD test confirmed a DMA grant with the CPU bus banks isolated. Prototype measurements are still needed to verify physical timing. [Connectivity results](Kontrola/Linie_LE_BR_R10.csv) · [Remaining opens](Kontrola/Otwarte_sieci_R10.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R10 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
