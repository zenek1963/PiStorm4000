# PISTORM4000 REV.2 · R20

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R20 domyka stroby adresu i danych oraz obie linie asynchronicznego potwierdzenia magistrali. Po ponownym wypełnieniu stref KiCad wykazał **22 otwarte połączenia na 22 sieciach**. W R19 było 26 przerw na 26 sieciach. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista pozostałych połączeń](Kontrola/Otwarte_sieci_R20.csv)

## Połączenia z KEL

| Sieć | Pin KEL J400 | Droga sygnału | Przerwy R19 → R20 |
| --- | ---: | --- | ---: |
| `P32SRC_AS` | 133 | FPGA U1.99 → U6.6. Za przełącznikiem U6.7 łączy się z KEL i U23.13. Z U23.7 stan strobu trafia do CPLD U20.40. | 1 → 0 |
| `P32SRC_DS` | 97 | FPGA U1.98 → U6.5. Za przełącznikiem U6.4 łączy się z KEL i U23.15. Z U23.5 stan strobu trafia do CPLD U20.41. | 1 → 0 |
| `P32SRC_DSACK0` | 91 | KEL → U22.2. Wyjście U22.18 łączy się z FPGA U1.103 i CPLD U20.16. | 1 → 0 |
| `P32SRC_DSACK1` | 1 | KEL → U22.4. Wyjście U22.16 łączy się z FPGA U1.105 i CPLD U20.12. | 1 → 0 |

Sprawdzono miedź po obu stronach U6, U22 i U23, łącznie 10 sieci oraz 8 przypisań pinów w manifeście FPGA i CPLD. Od pada FPGA do wejścia U6 ścieżka `/AS` ma 64,092 mm, a `/DS` ma 77,242 mm (po osiach ścieżek, bez wysokości przelotek). Przy wyjściu spod FPGA skorygowano także odcinek D1 na sieci `P32SRC_P77` oraz połączenia zasilania i masy. [Mapa padów](Kontrola/AS_DS_DSACK_R20.csv) · [Log kontroli PCB](Kontrola/Testy_PCB_R20.txt)

## Próba asynchronicznego cyklu magistrali

W symulacji modułu najwyższego poziomu FPGA host przez GPIO zlecał odczyt i zapis wyrównanego słowa 32-bitowego o wartości `0x3AC7956E`. Test sprawdzał kolejność bajtów, kierunek buforów, oba stroby i liczbę zakończeń widzianych przez hosta. Przy nieaktywnych liniach DSACK stroby pozostawały aktywne przez 16 taktów zegara 100 MHz. Podczas odczytu `/DS` pojawiał się razem z `/AS`, a podczas zapisu po `/AS`.

| Stan /DSACK1, /DSACK0 po potwierdzeniu | Szerokość portu | Cykle magistrali na odczyt | Cykle magistrali na zapis |
| --- | ---: | ---: | ---: |
| 1, 0 | 8 bitów | 4 | 4 |
| 0, 1 | 16 bitów | 2 | 2 |
| 0, 0 | 32 bity | 1 | 1 |

Wszystkie sześć zleceń zakończyło się poprawnie, każde z jednym potwierdzeniem dla hosta. Dla portu 32-bitowego druga linia DSACK opadała 7 ns po pierwszej. Czasy propagacji na fizycznej płytce pozostają do pomiaru na prototypie. [Log symulacji](Kontrola/AS_DS_DSACK_RTL.txt) · [Kod testu](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| DRC KiCad 10.0.8 | 22 otwarte połączenia, 0 innych błędów. Pozostało 166 ostrzeżeń, o 3 mniej niż w R19. [DRC](Kontrola/DRC_KiCad.json) |
| Schemat | 0 rozbieżności PCB–schemat. ERC wykazał 0 błędów i 17 ostrzeżeń. [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Ciągłość 32/32 linii DA do zatrzasków i przełączników, 16/16 linii danych Pi i 96/96 prób mapowania CN651. Przeszły regresje resetu, HOLD, /STERM, /BERR i zegara. [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Ciągłość 237 padów GND, 104 padów +5 V, 86 padów 3,3 V i 35 padów 1,2 V. Sprawdzono 24 doprowadzenia +5 V z KEL. Obsada SMT to 220 elementów na górze i 0 na dole. |

Porównanie z R19 potwierdziło geometrię i przypisania wszystkich padów oraz ciągłość wszystkich wcześniej połączonych grup padów. Pakiet ma status prototypu w trasowaniu. [Pełne wyniki](Kontrola/Wyniki_R20.json)

## Powtórzenie testów

Z katalogu R20, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R19/Hardware/Pistorm4000.kicad_pcb` dodaje do kontroli padów porównanie z R19.

```sh
python3 Verification/tools/check_as_ds_dsack.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_ASYNC_PORT=1 \
  -o /tmp/pistorm4000-r20.vvp $(find Design/rtl -name '*.v') \
  Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r20.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json \
  -o /tmp/pistorm4000-r20-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R20 routes the address and data strobes and both DSACK inputs. The refilled board has 22 open connections on 22 nets, down from 26 on 26 nets. Physical connectivity was verified at the FPGA, CPLD, bus switches, receivers and KEL contacts. In simulation an aligned 32-bit read and write each took four bus cycles on an 8-bit port, two on a 16-bit port and one on a 32-bit port. All six host requests returned one completion each. Hardware timing awaits prototype measurements. [Pad map](Kontrola/AS_DS_DSACK_R20.csv) · [Open nets](Kontrola/Otwarte_sieci_R20.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R20 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
