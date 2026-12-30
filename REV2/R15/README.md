# PISTORM4000 REV.2 · R15

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R15 domyka osiem sieci magistrali DA między FPGA U1, zatrzaskiem adresu U10 (SN74LVC573A) i przełącznikiem danych U4 (SN74CBTD3384C). W R14 każda z tych sieci miała trzy osobne grupy padów. Usunięcie 16 przerw zmniejszyło liczbę otwartych połączeń całej płytki z **90 na 60 sieciach** do **74 na 52 sieciach**. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pozostałe połączenia](Kontrola/Otwarte_sieci_R15.csv)

## Osiem kanałów zatrzasku U10

Podczas fazy adresowej FPGA wystawia adres na DA, a U10 zapamiętuje go po zamknięciu zatrzasku sygnałem ADDR_LE. Podczas fazy danych U4 łączy tę samą linię DA z odpowiednim bitem danych na KEL. Numery styków w tabeli odnoszą się do J400 na karcie, zgodnie z mapą CN651 dla A4000 Desktop Rev.B.

| Sieć | Pin FPGA | U10 D → Q (piny) | Adres · pin KEL | U4 DA ↔ KEL (piny) | Dane · pin KEL | U1 → U10 (mm) |
| --- | --- | --- | --- | --- | --- | ---: |
| DA8 | U1.59 | 2 → 19 | A23 · 93 | 5 ↔ 4 | D8 · 168 | 63,469 |
| DA9 | U1.58 | 3 → 18 | A22 · 89 | 6 ↔ 7 | D9 · 164 | 55,187 |
| DA5 | U1.56 | 4 → 17 | A21 · 85 | 20 ↔ 21 | D5 · 192 | 68,425 |
| DA4 | U1.55 | 5 → 16 | A20 · 81 | 19 ↔ 18 | D4 · 188 | 67,018 |
| DA3 | U1.54 | 6 → 15 | A11 · 45 | 16 ↔ 17 | D3 · 184 | 65,807 |
| DA2 | U1.53 | 7 → 14 | A10 · 41 | 15 ↔ 14 | D2 · 180 | 79,543 |
| DA10 | U1.48 | 8 → 13 | A9 · 37 | 9 ↔ 8 | D10 · 160 | 62,463 |
| DA11 | U1.47 | 9 → 12 | A8 · 33 | 10 ↔ 11 | D11 · 156 | 81,139 |

Sprawdzono osobno ciągłość miedzi obu stron każdego układu oraz przypisania wejścia, wyjścia i sterowania wyjściem FPGA. Długości wyznaczono po osiach ścieżek bez wysokości przelotek. Tory U1–U10 mają od 55,187 do 81,139 mm. Czasy ustalenia i podtrzymania względem ADDR_LE wymagają weryfikacji po implementacji FPGA i na prototypie. [Mapa padów, styki KEL i długości U1–U10 oraz U1–U4](Kontrola/DA_U10_R15.csv) · [Długości ADDR_LE](Kontrola/Dlugosci_ADDR_LE_R15.csv)

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| Magistrala DA | 9 z 32 sieci łączy wszystkie trzy układy. Połączenie FPGA z zatrzaskiem jest gotowe na 13 z 32 linii. Na pozostałych 23 niekompletnych sieciach DA są łącznie 42 przerwy. |
| Symulacja U10 | 16 odczytów i 16 zapisów. Każdy kanał sprawdzono pojedynczą jedynką i pojedynczym zerem, z przeciwnym wzorcem w fazie danych. Zatrzask utrzymał adres przez fazę danych, a każdy cykl wygenerował dokładnie jeden impuls ADDR_LE. |
| Mapowanie do Amigi | 8/8 wyjść U10 prowadzi do właściwego styku adresowego KEL, 8/8 torów U4 do właściwego styku danych. Testy mapy CN651 przeszły 96/96 prób. |
| DRC, KiCad 10.0.8 | 74 otwarte połączenia. Poza nimi 0 błędów. 173 dotychczasowe ostrzeżenia, 0 nowych. Wszystkie uprzednio połączone grupy padów zachowały ciągłość. |
| Schemat i zasilanie | 0 rozbieżności PCB–schemat. ERC 0 błędów, 17 dotychczasowych ostrzeżeń. Potwierdzono ciągłość wszystkich 462 padów GND, +5 V, 3,3 V i 1,2 V. |
| Montaż SMT | 220 obsadzanych elementów na górze, 0 na dole. |

[Test U10](Kontrola/DA_U10_RTL.txt) · [Wyniki kontroli](Kontrola/Wyniki_R15.json) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json)

## Powtórzenie testów

Z katalogu R15, w środowisku z modułem pcbnew z KiCada 10 oraz Icarus Verilog, można sprawdzić pady i przetestować przełączanie magistrali między fazami adresu i danych.

```sh
python3 Verification/tools/check_da_u10.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_addr_le -Ptb_addr_le.TEST_U10=1 -o /tmp/pistorm4000-r15.vvp \
  Design/rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v \
  Design/tools/v198/validation/tb_addr_le.sv
vvp /tmp/pistorm4000-r15.vvp
```

Pierwsze polecenie obsługuje porównanie przez `--baseline ../R14/Hardware/Pistorm4000.kicad_pcb` i zapis tabeli przez `--csv u10.csv`.

## English

R15 completes all eight DA lines serving U10. Each now joins the FPGA pin, a latch input and the corresponding U4 data-switch pin. The layout check also traced all eight latch outputs and all eight switch channels to their expected A4000D Rev.B KEL contacts. There are 74 remaining board connections on 52 nets, down from 90 on 60 nets. All 32 simulated read/write cycles passed. Hardware timing remains to be measured. [Channel map](Kontrola/DA_U10_R15.csv) · [Open nets](Kontrola/Otwarte_sieci_R15.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R15 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
