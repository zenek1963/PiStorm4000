# PISTORM4000 REV.2 · R08

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** Informacje o autorach, zapożyczonych materiałach i warunkach korzystania znajdują się w [LICENSES.md](LICENSES.md).

Po domknięciu sterowania buforami i sygnału POWER_GOOD na karcie do Amigi 4000 Desktop Rev.B zostały **122 otwarte połączenia**. W R07 było ich 150. KiCad 10.0.8 wyliczył oba wyniki według tych samych reguł. [Projekt](Hardware/Pistorm4000.kicad_pro) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Pozostałe połączenia według sieci](Kontrola/Otwarte_sieci_R08.csv)

## Sterowanie buforami

| Sieć | Pady | Przerwy R07 | Przerwy R08 |
| --- | ---: | ---: | ---: |
| Wejścia · P4_INPUT_OE_N | 10 | 9 | 0 |
| Adresy · P4_ADDR_BANK_OE_N | 6 | 5 | 0 |
| Dane · P4_DATA_BANK_OE_N | 9 | 0 | 0 |
| Sterowanie · P4_CTRL_BANK_OE_N | 4 | 3 | 0 |
| Przyznanie magistrali · P4_BG_BUFFER_OE_N | 3 | 0 | 0 |
| P4_HW_POWER_GOOD | 12 | 6 | 0 |
| P32SRC_ADDR_OE | 3 | 2 | 0 |
| P32SRC_HIZ_CTRL | 3 | 1 | 0 |
| P4_BG_STACK_0 | 2 | 2 | 0 |

Oba wyjścia RESET_N układów nadzorujących U25.4 i U27.4 mają ciągłość z wejściem CPLD U20.99, bramkami Q30, Q31, Q33, Q35, Q37 i Q40 oraz padami R327.2, R328.1 i R370.1. Za R370 biegnie osobna sieć P4_FPGA_POWER_GOOD, dostępna również na EXT.5. Na wszystkich 19 sprawdzonych sieciach sterowania każdy pad, segment i przelotka należy do jednego połączonego obszaru danej sieci. [Wyniki dla 79 padów](Kontrola/Sterowanie_magistrali_R08.csv)

Wśród 28 zlikwidowanych wskazań KiCada 25 odpowiada połączeniu grup padów. Pozostałe trzy wynikały z odłączonych fragmentów miedzi na P4_HW_POWER_GOOD, P32SRC_ADDR_OE i P4_BG_STACK_0. Usunięto z nich 44 segmenty i siedem przelotek po sprawdzeniu, że żaden fragment nie dochodził do padu. Przy wyprowadzeniu /OE z U24.4 odsunięto lokalnie ścieżkę P32SRC_PS8 na B.Cu, zachowując szerokość 0,20 mm. Trasa wydłużyła się o 0,702 mm. Dodatkowe połączenia między obszarami zasilania zapewniają ciągłość po wypełnieniu stref. Po połączeniu obszarów 3,3 V usunięto dawny, zbędny mostek tej szyny (cztery segmenty i dwie przelotki). W końcowym PCB wszystkie 86 padów i wszystkie elementy miedzi tej szyny są połączone. Elementy zachowały położenie z R07. Wszystkie 220 pozycji do obsadzenia SMT znajduje się na górze.

## Kontrole

| Sprawdzenie | Wynik R08 |
| --- | --- |
| KiCad DRC na całej PCB | 122 otwarte połączenia, 0 innych błędów, 211 ostrzeżeń, wszystkie obecne w R07 |
| Zgodność PCB ze schematem | 0 rozbieżności |
| ERC | 0 błędów, 17 dotychczasowych ostrzeżeń |
| Pady na czterech głównych sieciach zasilania | 237/237 GND, 104/104 na +5 V, 86/86 na 3,3 V, 35/35 na 1,2 V |
| Grupy padów połączone w R07, które utraciły ciągłość | 0 |
| KEL, EXT i JTAG | 32/32 adresy, 32/32 linie danych, 5/5 sygnałów EXT, 12/12 pinów JTAG |
| Symulacja RTL | CN651 96/96, reset FPGA 45/45, sterowanie i reset CPLD 32/32 |

Symulacja objęła osiem kombinacji żądań włączenia banków adresu, danych i sterowania po uzyskaniu magistrali przez CPU. Sprawdzono także blokadę banków po zaniku POWER_GOOD między zboczami zegara. Progi i czasy zadziałania układów nadzorujących wymagają pomiaru na prototypie. W dalszym trasowaniu pozostają m.in. wejścia pomiarowe P4_IO_SENSE_KELVIN i P4_CORE_SENSE_KELVIN. [Raport DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json) · [Symulacja CPLD](Kontrola/Reset_cpld.txt) · [Wyniki etapu](Kontrola/Wyniki_R08.json)

## Powtórzenie kontroli

W katalogu R08, w środowisku z modułem Pythona `pcbnew` z KiCada 10, uruchom poniższe polecenia. Opcja `--baseline ../R07/Hardware/Pistorm4000.kicad_pcb --csv sterowanie.csv` w pierwszym poleceniu zapisuje porównanie z płytką R07.

```sh
python3 Verification/tools/check_bus_controls.py
python3 Verification/tools/check_board_power.py
python3 Verification/tools/check_logic_power.py
python3 Verification/tools/check_connectors.py
python3 Verification/tools/check_kel_pcb.py
python3 przygotuj.py sprawdz
```

Test sterowania bankami można odtworzyć z Icarus Verilog z katalogu R08.

```sh
iverilog -g2012 -s tb_cpld_reset_acceptance -o /tmp/pistorm4000-r08.vvp \
  $(find Design/rtl -name '*.v') Design/tools/v198/validation/tb_cpld_reset_acceptance.sv
vvp /tmp/pistorm4000-r08.vvp
```

## English

R08 completes all five active-low bus buffer enable nets and the 12-pad hardware POWER_GOOD net. The full control-path check covers 19 nets and 79 pads. The board now has 122 opens, down from 150 in R07. Routing joined 25 pad groups and removed three disconnected copper fragments. All four supply rails passed continuity after zone refill. The CPLD simulation exercised all eight address, data and control bank request combinations and asynchronous loss of POWER_GOOD. Supervisor thresholds and timing still require prototype measurements. [Control-net results](Kontrola/Sterowanie_magistrali_R08.csv) · [Remaining opens](Kontrola/Otwarte_sieci_R08.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R08 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
