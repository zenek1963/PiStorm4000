# PISTORM4000 REV.2 · R26

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R26 domyka wejście /CIIN i wyjście /CIOUT. Po wypełnieniu stref KiCad wykazał **7 otwartych połączeń na 7 sieciach**. W R25 było ich 9. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pozostałe połączenia](Kontrola/Otwarte_sieci_R26.csv)

## Kierunek i połączenia

| Sieć | Źródło | Przejście przez układ | Odbiornik | Długość po stronie 3,3 V |
| --- | --- | --- | --- | ---: |
| `P4_CIIN_N_3V3` | KEL J400.132 | U23.17 → U23.3 (SN74LVC244A) | FPGA U1.142, `BUS_CIIN_N` | 84,833 mm |
| `P4_CIOUT_N_3V3` | FPGA U1.141, `MC_CIOUT_N_OUT` | U7.5 → U7.4 (SN74CBTD3384C) | KEL J400.101 | 56,722 mm |

Dla /CIIN połączono dwa istniejące odcinki miedzi, a dla /CIOUT poprowadzono ścieżkę od FPGA do przełącznika U7. Długości obejmują całą trasę między padem FPGA a padem U23 lub U7, mierzoną po osi ścieżek z pominięciem pionowej części przelotek. Na zapisanym PCB sprawdzono również miedź po obu stronach układów, wejście zezwolenia U23.19 i wejście zezwolenia U7.1. Po wypełnieniu stref połączono rozdzielone fragmenty zasilania 1,2 V dwiema ścieżkami o szerokości 0,60 mm. [Pomiary i mapa padów](Kontrola/CIIN_CIOUT_R26.csv) · [Wykaz zmian miedzi](Kontrola/Wyniki_R26.json)

## Zachowanie w symulacji

W obecnym RTL każdy dostęp zewnętrzny odbywa się z pominięciem pamięci podręcznej. /CIIN jest doprowadzony do wejścia FPGA. Logika utrzymuje /CIOUT w stanie niskim podczas dostępu dla obu stanów /CIIN. Wyjściem pinu 141 steruje `CTRL_PAD_OE[1]`. [Manifest FPGA](Design/evidence/v198/firmware/PIN_MANIFEST.json)

Test obejmował odczyty i zapisy 32-bitowej wartości na portach 8-, 16- i 32-bitowych. Dla każdej szerokości przetestowano /CIIN ustawione na 0, na 1 oraz zmiany 0→1→0 i 1→0→1 w trakcie oczekiwania na DSACK. Sprawdzono stan /CIOUT przy strobie /AS i w taktach oczekiwania, kolejność i wartości bajtów, zwolnienie wyjścia po zakończeniu oraz pojedynczy wynik dla hosta. Łącznie 24 żądania zajęły 56 cykli magistrali. [Log symulacji](Kontrola/CIIN_CIOUT_RTL.txt) · [Kod testu](Design/tools/v198/validation/tb_board_reset_acceptance.sv)

## Kontrola całej płytki

| Sprawdzenie | Wynik |
| --- | --- |
| KiCad 10.0.8 | 7 przerw, 0 innych błędów DRC i 0 rozbieżności między PCB a schematem. Pozostały 163 ostrzeżenia DRC, w tym 0 nowych. Domknięcie /CIIN usunęło dwa wcześniejsze ostrzeżenia o wolnych końcach ścieżek. ERC wykazał 0 błędów i 17 ostrzeżeń. [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) |
| Magistrale | Wszystkie grupy padów połączone w R25 zachowały ciągłość. Sprawdzono 32/32 linie DA, 16/16 linii danych Pi i 96/96 przypadków testu mapowania CN651. [Testy PCB](Kontrola/Testy_PCB_R26.txt) · [CN651](Kontrola/CN651.json) |
| Zasilanie i montaż | Ciągłość 237 padów masy, 104 padów +5 V, 86 padów 3,3 V i 35 padów 1,2 V. Obsada SMT to 220 pozycji na górze i 0 od spodu. [Wyniki](Kontrola/Wyniki_R26.json) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv) |

## Powtórzenie testów

Z katalogu R26, w środowisku z KiCad 10, modułem Python `pcbnew` i Icarus Verilog, uruchom poniższe polecenia. Opcja `--baseline ../R25/Hardware/Pistorm4000.kicad_pcb` dodaje porównanie połączeń z R25.

```sh
python3 Verification/tools/check_cache_inhibit.py
python3 Verification/tools/check_board_power.py
python3 przygotuj.py sprawdz
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/pistorm4000-r26-drc.json Hardware/Pistorm4000.kicad_pcb
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_CACHE=1 -o /tmp/r26-cache.vvp $(find Design/rtl -name '*.v') Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/r26-cache.vvp
```

## English

R26 completes both cache-inhibit signals. /CIIN reaches FPGA pin 142 from KEL contact 132 through U23. /CIOUT reaches KEL contact 101 from FPGA pin 141 through U7. The refilled board has seven opens on seven nets, down from nine. RTL simulation covered 24 host requests and 56 bus cycles, including CIIN changes during wait states. External accesses remain non-cacheable. Electrical timing at the connector awaits prototype measurements. [Pin map and lengths](Kontrola/CIIN_CIOUT_R26.csv) · [Open nets](Kontrola/Otwarte_sieci_R26.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R26 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
