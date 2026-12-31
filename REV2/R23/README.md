# PISTORM4000 REV.2 · R23

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R23 domyka trzy linie poziomu przerwania między buforem U21 a wejściami FPGA U1. Po wypełnieniu stref KiCad wykazał **13 otwartych połączeń na 13 sieciach**. W R22 było ich 16. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista otwartych sieci](Kontrola/Otwarte_sieci_R23.csv)

## Droga sygnału przerwania

| Sieć od U21 do FPGA | Styk KEL | Wejście → wyjście U21 | Wejście U1 | Wyjście U1 → pin Raspberry Pi | U21 → U1 (mm) |
| --- | --- | --- | --- | --- | ---: |
| P32SRC_IPL0 | J400.120 | U21.6 → U21.14 | U1.118 | U1.16 → JGPIO.27 | 52,381 |
| P32SRC_IPL1 | J400.124 | U21.8 → U21.12 | U1.117 | U1.17 → JGPIO.28 | 65,006 |
| P32SRC_IPL2 | J400.128 | U21.11 → U21.9 | U1.116 | U1.76 → JGPIO.3 | 75,876 |

Każda z trzech sieci miała w R22 jedną przerwę. Na zapisanym PCB sprawdzono również odcinki od KEL do wejść U21 oraz od osobnych wyjść FPGA do złącza GPIO. Długości w tabeli zmierzono po osi ścieżek od padu do padu. Pomiar pomija pionową część przelotek. [Mapa padów i pomiary](Kontrola/IPL_R23.csv)

## Poziomy przerwań i IACK

Na wyjściach do Pi kod zachowuje polaryzację wejść KEL. W kolejności IPL2, IPL1, IPL0 wartość `111` oznacza brak żądania. Poziomom od 1 do 7 odpowiadają kolejno `110`, `101`, `100`, `011`, `010`, `001`, `000`.

W symulacji sprawdzono wszystkie 56 przejść między różnymi poziomami i 56 impulsów o długości jednego taktu zegara FPGA. Przy stabilnej zmianie na wyjściu pojawiał się oczekiwany poziom. Filtr odrzucił wszystkie pojedyncze impulsy. Podczas resetu FPGA wyjście wróciło do stanu bez żądania, a po odblokowaniu zgłosiło nadal aktywne IRQ7.

Dla każdego poziomu 1–7 symulowany host odczytał wyjścia IPL i wystawił przez GPIO zlecenie potwierdzenia przerwania. Test sprawdził bity adresu A3…A1 przy zatrzaśnięciu adresu, kod FC=111 podczas cyklu oraz odbiór wskazanego przez model wektora (73–79). W osobnych próbach test wykrył zamianę każdej pary linii wejściowych i odwrócenie polaryzacji. Pomiary czasowe na złączu KEL i próbę z Emu68 trzeba wykonać na prototypie. [Log symulacji](Kontrola/IPL_RTL.txt) · [Próby z zamianą bitów i polaryzacji](Kontrola/IPL_kontrola_negatywna.txt) · [Kod testu](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

Przy trasowaniu IPL skorygowano lokalne odcinki DA20, DA27, /BR i PS2. Po wypełnieniu stref połączono również rozdzielone fragmenty masy i zasilania 3,3 V. [Wykaz zmienionych sieci](Kontrola/Wyniki_R23.json)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 13 przerw, 0 innych błędów DRC i 0 rozbieżności między PCB a schematem. DRC wykazał 166 ostrzeżeń, w tym 0 nowych. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Ciągłość 32/32 linii DA i 16/16 linii danych Pi. Mapowanie CN651 przeszło 96/96 prób. Powtórzono testy FC, R/W, SIZ, /AS, /DS, /DSACK, resetu, HOLD i /STERM. [PCB](Kontrola/Testy_PCB_R23.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie | Ciągłość 237 padów GND, 104 padów +5 V, 86 padów 3,3 V i 35 padów 1,2 V. Po lokalnych korektach miedzi wszystkie grupy padów połączone w R22 nadal mają ciągłość. [Zmiany miedzi i wyniki](Kontrola/Wyniki_R23.json) |
| Montaż | 220 pozycji SMT na górze, 0 na spodzie. [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |

## Powtórzenie testów

Z katalogu R23, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R22/Hardware/Pistorm4000.kicad_pcb` pozwala dodatkowo porównać przerwy z R22.

```sh
python3 Verification/tools/check_ipl.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_IPL=1 -o /tmp/pistorm4000-r23.vvp $(find Design/rtl -name '*.v') Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r23.vvp
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r23-drc.json Hardware/Pistorm4000.kicad_pcb
```

## English

R23 completes the three interrupt-level connections from U21 to the FPGA. The refilled board has 13 open connections across 13 nets, down from 16 in R22. PCB checks covered the KEL, buffer, FPGA and Raspberry Pi header pin assignments. RTL simulation covered all 56 transitions between the eight stable codes, 56 single-cycle glitches, reset recovery and all seven host-issued interrupt acknowledge levels. Electrical timing and Emu68 operation still require a physical prototype. [Pin map and lengths](Kontrola/IPL_R23.csv) · [Open nets](Kontrola/Otwarte_sieci_R23.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R23 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
