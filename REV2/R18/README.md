# PISTORM4000 REV.2 · R18

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R18 domyka magistralę DA. Wszystkie **32 z 32** linii łączą FPGA, zatrzask adresu i przełącznik danych. Po ponownym wypełnieniu stref KiCad wykazał **32 otwarte połączenia na 29 sieciach**. W R17 było ich 46 na 36 sieciach. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista otwartych sieci](Kontrola/Otwarte_sieci_R18.csv)

## Zatrzask U11 i przełączniki U2–U3

Siedem linii (DA13, DA20, DA21, DA22, DA23, DA30 i DA31) miało po dwie przerwy. W fazie adresowej układ U11 podaje na KEL bity A24–A31. W fazie danych te same linie FPGA łączą się z odpowiednimi stykami KEL przez U2 lub U3. Ósmy kanał, DA12 dla A24, miał pełną ciągłość już w R17. Porównanie plików PCB potwierdziło identyczną miedź na DA12.

| Linia | FPGA | U11 D → Q (piny) | Adres · pin J400 | Przełącznik · piny DA ↔ KEL | Dane · pin J400 | U1 → U11 (mm) |
| --- | --- | --- | --- | --- | --- | ---: |
| DA31 | U1.46 | 2 → 19 | A31 · 96 | U2 · 10 ↔ 11 | D31 · 137 | 62,384 |
| DA30 | U1.45 | 3 → 18 | A30 · 92 | U2 · 9 ↔ 8 | D30 · 141 | 48,549 |
| DA23 | U1.43 | 4 → 17 | A29 · 88 | U2 · 16 ↔ 17 | D23 · 197 | 51,199 |
| DA22 | U1.42 | 5 → 16 | A28 · 84 | U2 · 15 ↔ 14 | D22 · 193 | 89,964 |
| DA20 | U1.41 | 6 → 15 | A27 · 80 | U3 · 9 ↔ 8 | D20 · 185 | 78,852 |
| DA21 | U1.40 | 7 → 14 | A26 · 76 | U3 · 10 ↔ 11 | D21 · 189 | 52,734 |
| DA13 | U1.39 | 8 → 13 | A25 · 72 | U3 · 16 ↔ 17 | D13 · 148 | 49,839 |
| DA12 | U1.38 | 9 → 12 | A24 · 68 | U3 · 15 ↔ 14 | D12 · 152 | 55,201 |

Ścieżki od FPGA do wejść U11 mają od 48,549 do 89,964 mm. Strob ADDR_LE od U1.89 do U11.11 ma 46,280 mm. Długości wyznaczono po osiach ścieżek, z pominięciem wysokości przelotek. W raporcie każdego kanału są długości do zatrzasku i do przełącznika. Sprawdzono wspólny strob ADDR_LE, sterowanie /OE, zasilanie i masę wszystkich czterech zatrzasków. [Mapa U11 i długości](Kontrola/DA_U11_R18.csv) · [Długości ADDR_LE](Kontrola/Dlugosci_ADDR_LE_R18.csv)

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| Miedź i CN651 A4000D Rev.B | Osiem wejść U11 połączonych z właściwym pinem FPGA i przełącznikiem. 8/8 wyjść U11 dochodzi do właściwego styku adresowego, 8/8 torów przez U2 lub U3 do właściwego styku danych. |
| Symulacja U11 | Każdy z 256 wzorców górnego bajtu adresu sprawdzono w odczycie i zapisie. W 512 cyklach wystąpiło 512 impulsów ADDR_LE. Podczas zmiany wszystkich ośmiu bitów DA w fazie danych zatrzaśnięty adres pozostał poprawny. |
| Pełna magistrala | Na zapisanej płytce sprawdzono 32 niezależne sieci DA oraz 32 styki adresowe i 32 styki danych. Testy mapowania adresu, zapisu i odczytu CN651 przeszły 96/96 prób. |
| Regresja | U8, U9 i U10 zachowały pełną ciągłość. Przeszły testy RTL zatrzasków, /BERR, zegara, resetu i magistrali Pi. Wszystkie grupy padów połączone w R17 zachowały ciągłość. |
| Zasilanie i montaż | Wszystkie 462 pady GND, +5 V, 3,3 V i 1,2 V oraz 24 tory zasilania z KEL mają ciągłość. Plik pozycji pokazuje 220 obsadzanych elementów SMT na górze i 0 na dole. |
| KiCad 10.0.8 | 32 otwarte połączenia i 0 innych błędów DRC. Nie pojawiły się nowe ostrzeżenia. ERC wykazał 0 błędów i 17 ostrzeżeń. Porównanie PCB ze schematem wykazało 0 rozbieżności. |

Przy U11 zmieniono przebieg kilku istniejących ścieżek, m.in. /OE i trzech wyjść adresowych. Lokalne połączenia zasilania i masy zachowują ciągłość po ponownym wypełnieniu stref. Czasy ustalenia i podtrzymania adresu względem ADDR_LE pozostają do sprawdzenia po implementacji FPGA i na prototypie. [Wyniki](Kontrola/Wyniki_R18.json) · [Log kontroli PCB](Kontrola/Testy_PCB_R18.txt) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Symulacja U11](Kontrola/DA_U11_RTL.txt)

## Powtórzenie testów

Z katalogu R18, z KiCadem 10, modułem pcbnew i Icarus Verilog:

```sh
for bank in U8 U9 U10 U11; do
  python3 Verification/tools/check_da_latch.py --latch "$bank" || exit 1
done
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_addr_le -Ptb_addr_le.TEST_U11=1 -o /tmp/pistorm4000-r18.vvp \
  Design/rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v \
  Design/tools/v198/validation/tb_addr_le.sv
vvp /tmp/pistorm4000-r18.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r18-drc.json Hardware/Pistorm4000.kicad_pcb
```

Skrypt kontroli zatrzasków obsługuje porównanie przez `--baseline ../R17/Hardware/Pistorm4000.kicad_pcb` i zapis tabeli przez `--csv u11.csv`.

## English

R18 completes the seven remaining U11 lanes and their branches to data switches U2 and U3. DA12 was already routed. All 32 DA nets now connect the FPGA, an address latch and a data switch. The refilled board has 32 open connections on 29 nets, down from 46 on 36 nets. All 256 high-address-byte patterns passed in both read and write simulations. Copper continuity was verified to every address and data contact on KEL. Hardware timing awaits prototype measurements. [U11 channel map](Kontrola/DA_U11_R18.csv) · [Open nets](Kontrola/Otwarte_sieci_R18.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R18 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
