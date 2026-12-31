# PISTORM4000 REV.2 · R22

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R22 domyka trzy bity kodu funkcji magistrali procesora. Na całej płytce po ponownym wypełnieniu stref zostało **16 otwartych połączeń na 16 sieciach**. W R21 było ich 19. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pozostałe połączenia](Kontrola/Otwarte_sieci_R22.csv)

## FPGA, przełącznik U7 i złącze KEL

| Sieć | Pin FPGA | Piny U7 od FPGA → do KEL | Styk KEL | FPGA → U7 (mm) | Przerwy R21 → R22 |
| --- | --- | --- | --- | ---: | ---: |
| `P32SRC_FC0` | U1.113 | U7.6 → U7.7 | J400.20 | 30,098 | 1 → 0 |
| `P32SRC_FC1` | U1.114 | U7.9 → U7.8 | J400.24 | 33,609 | 1 → 0 |
| `P32SRC_FC2` | U1.115 | U7.10 → U7.11 | J400.125 | 33,821 | 1 → 0 |

W R21 każda linia miała jedną przerwę między FPGA a U7. Sprawdzono miedź po obu stronach U7 i przypisania trzech wyjść `MC_FC_OUT[2:0]` do padów układu U1. Podane długości dotyczą osi ścieżek do wejść U7, z pominięciem wysokości przelotek. Przy wyprowadzaniu sygnałów skorygowano lokalnie m.in. DA20, DA25, GPIO2, /RESET, /RMC i masę. Porównanie z R21 potwierdziło zachowanie wszystkich wcześniej połączonych grup padów. [Mapa padów i pomiary](Kontrola/FC_R22.csv) · [Zmiany miedzi i wyniki](Kontrola/Wyniki_R22.json)

## Kody funkcji w symulacji

W teście host zadawał kod FC przez rejestry GPIO. Wartość na trzech wyjściach FPGA sprawdzano przy aktywnym strobie adresu i podczas oczekiwania na potwierdzenie DSACK.

| FC2:FC0 | Znaczenie w tym projekcie | Sprawdzony przebieg |
| --- | --- | --- |
| `001`, `010` | Dane i program użytkownika | Odczyt i zapis 32-bitowej wartości na portach 8- i 32-bitowych. |
| `101`, `110` | Dane i program nadzorcy | Te same próby, ze sprawdzeniem kolejności bajtów i stabilności FC w każdym cyklu. |
| `111` z poleceniem IACK | Przestrzeń CPU, potwierdzenie przerwania | Dla poziomów IRQ 1–7 host otrzymał zadane przez test wektory 73–79, po jednym na zlecenie. |
| `000`, `011`, `100`, `111` w zwykłym odczycie | Kombinacje nieobsługiwane przez bieżący sterownik sprzętowy dla zwykłego dostępu | Każdy z czterech odczytów zwrócił błąd bez wystawienia strobu /AS. |

Łącznie wykonano 16 transferów pamięci w 40 cyklach magistrali oraz 7 potwierdzeń przerwań. Monitor na wyjściu /AS zliczył 47 strobów. W osobnych przebiegach kontrolnych test wykrył zamianę każdej z trzech możliwych par bitów FC. Pomiary czasowe sygnałów na złączu KEL pozostają do wykonania na prototypie. [Log symulacji](Kontrola/FC_RTL.txt) · [Kod testu](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 16 otwartych połączeń i 0 innych błędów DRC. Pozostało 166 ostrzeżeń DRC, w tym 0 nowych. PCB i schemat mają 0 rozbieżności. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Ciągłość 32/32 linii DA i 16/16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Powtórzono kontrolę R/W, SIZ, /AS, /DS, /DSACK, resetu, HOLD i /STERM. [PCB](Kontrola/Testy_PCB_R22.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Ciągłość 237 padów GND, 104 padów +5 V, 86 padów 3,3 V i 35 padów 1,2 V oraz 24 doprowadzeń +5 V z KEL. Obsada SMT to 220 elementów na górze i 0 na dole. |

## Powtórzenie testów

Z katalogu R22, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R21/Hardware/Pistorm4000.kicad_pcb` dodaje do kontroli padów porównanie z R21.

```sh
python3 Verification/tools/check_function_codes.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_FC=1 \
  -o /tmp/pistorm4000-r22.vvp $(find Design/rtl -name '*.v') \
  Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r22.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json \
  -o /tmp/pistorm4000-r22-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R22 routes FC0, FC1 and FC2 from the FPGA to U7. Copper continuity was verified on both sides of the switch up to KEL contacts 20, 24 and 125. The refilled board has 16 opens on 16 nets, down from 19. Simulations covered 16 memory requests, all seven interrupt acknowledge levels and four rejected ordinary function codes. The 47 accepted bus cycles carried the expected function code. Hardware timing awaits prototype measurements. [Pad map](Kontrola/FC_R22.csv) · [Open nets](Kontrola/Otwarte_sieci_R22.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R22 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
