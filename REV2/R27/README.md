# PISTORM4000 REV.2 · R27

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R27 domyka wyjście /RMC i odgałęzienie sygnału RESET_SENSE do CPLD. Po ponownym wypełnieniu stref KiCad wykazał **5 otwartych połączeń na 5 sieciach**. W R26 było ich 7. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pozostałe połączenia](Kontrola/Otwarte_sieci_R27.csv)

## Droga sygnału

| Sieć | Przebieg | Odcinek mierzony po stronie 3,3 V | Długość |
| --- | --- | --- | ---: |
| `P4_RMC_N_3V3` | FPGA U1.140 → U7.2 → U7.3 → KEL J400.108 | U1.140 → U7.2 | 64,408 mm |
| `P4_RESET_SENSE_3V3` | KEL J400.117 → U22.17 → U22.3 → FPGA U1.111 | U22.3 → U1.111 | 51,657 mm |
| `P4_RESET_SENSE_3V3` | To samo wyjście U22.3 → CPLD U20.17 | U22.3 → U20.17 | 123,240 mm |

W R26 odczyt stanu /RESET przez FPGA miał już ciągłość. Nowy odcinek łączy istniejącą miedź z gałęzią do pinu 17 CPLD. Obecny projekt logiczny CPLD nie przypisuje temu pinowi aktywnego portu. W FPGA wejście U1.111 przechodzi przez dwustopniowy synchronizator, a wyjście U1.75 podaje stan do złącza Pi JGPIO.7 (GPIO4). Sprawdzono także odgałęzienie Q42.3 po stronie KEL i wejścia zezwolenia U7.1 i U22.19. Długości w tabeli zmierzono po osi ścieżek, z pominięciem pionowej części przelotek. [Mapa padów i pomiary](Kontrola/RMC_RESET_SENSE_R27.csv) · [Manifest FPGA/CPLD](Design/evidence/v198/firmware/PIN_MANIFEST.json)

## Zachowanie w symulacji

W ośmiu próbach TAS (*test and set*) FPGA odczytał bajt, zachował stan niski /RMC przez przerwę między odczytem i zapisem, a następnie zapisał ten sam bajt z ustawionym bitem 7. Sprawdzono wszystkie cztery pozycje bajtu w słowie 32-bitowym w przestrzeniach danych użytkownika i nadzorcy. Każde zlecenie miało jeden zatrzaśnięty adres i dwa stroby /AS. Host otrzymał jeden wynik zawierający pierwotną wartość bajtu. W osobnym zwykłym odczycie i zapisie /RMC pozostał nieaktywny.

W próbie przerwania TAS podano stan niski na `BUS_RESET_SENSE_N` podczas odczytu, przy nieaktywnym /CPURST. FPGA zakończył cykl, zwolnił /RMC i pominął zapis. Osobno sprawdzono oba zbocza zwrotnego sygnału GPIO4 po dwóch taktach zegara FPGA. Pomiary czasowe na złączu KEL pozostają do wykonania na prototypie. [Log symulacji](Kontrola/RMC_RESET_SENSE_RTL.txt) · [Kod testu](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 5 przerw, 0 innych błędów DRC i 0 rozbieżności między PCB a schematem. DRC wykazał 161 ostrzeżeń, w tym 0 nowych. Domknięcie RESET_SENSE usunęło wcześniejsze ostrzeżenia dotyczące zakończenia ścieżki i przelotki. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Zachowano wszystkie grupy padów połączone w R26. Sprawdzono 32/32 linie DA i 16/16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. [Testy PCB](Kontrola/Testy_PCB_R27.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Po wypełnieniu stref odtworzono połączenie C508.1 z szyną 1,2 V ścieżką 0,60 mm. Wszystkie 237 padów masy, 104 pady +5 V, 86 padów 3,3 V i 35 padów 1,2 V mają ciągłość. Obsada SMT to 220 pozycji na górze i 0 od spodu. [Wyniki i zmiany miedzi](Kontrola/Wyniki_R27.json) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |

## Powtórzenie testów

Z katalogu R27, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R26/Hardware/Pistorm4000.kicad_pcb` dodaje porównanie połączeń z R26.

```sh
python3 Verification/tools/check_rmc_reset_sense.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r27-drc.json Hardware/Pistorm4000.kicad_pcb
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_RMC_RESET=1 -o /tmp/r27-rmc-reset.vvp $(find Design/rtl -name '*.v') Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/r27-rmc-reset.vvp
```

## English

R27 routes /RMC from U1.140 through U7 to KEL contact 108 and completes the reset-sense branch to CPLD pin 17. The FPGA already received reset feedback at U1.111 in R26. The refilled board has five opens across five nets, down from seven. RTL tests covered eight locked TAS operations, ordinary reads and writes, reset feedback on Pi GPIO4 and interruption of a TAS read before its write. Hardware timing awaits prototype measurements. [Pin map and lengths](Kontrola/RMC_RESET_SENSE_R27.csv) · [Open nets](Kontrola/Otwarte_sieci_R27.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R27 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
