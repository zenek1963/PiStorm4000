# PISTORM4000 REV.2 · R13

**Projekt sprzętowy RetroZen do użytku prywatnego i niekomercyjnego / RetroZen hardware for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R13 domyka pięć ostatnich sieci GPIO złącza Raspberry Pi 3 Model A+ w karcie dla Amigi 4000 Desktop Rev.B. Po wypełnieniu stref wszystkie **28 sieci GPIO0–GPIO27** ma ciągłość między złączem Pi a układem Trion T8. Na całej płytce pozostały **94 otwarte połączenia na 62 sieciach**. W R12 było 100 na 67 sieciach. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Wykaz pozostałych połączeń](Kontrola/Otwarte_sieci_R13.csv)

| Sieć | Funkcja | Pin złącza Pi | Pad FPGA | Odgałęzienie | Przerwy R12 | Przerwy R13 |
| --- | --- | --- | --- | --- | ---: | ---: |
| P32SRC_GPIO2 | Poziom przerwania do Pi, PI_IPL_N[2] | JGPIO.3 | U1.76 | — | 2 | 0 |
| P32SRC_GPIO3 | Niewykorzystane wejście FPGA | JGPIO.5 | U1.77 | — | 1 | 0 |
| P32SRC_GPIO5 | Żądanie resetu, PI_RESET_REQUEST | JGPIO.29 | U1.14 | — | 1 | 0 |
| P32SRC_GPIO7 | Strob zapisu, PI_WR | JGPIO.26 | U1.3 | D1.2 | 1 | 0 |
| P32SRC_GPIO24 | Najmłodszy bit adresu rejestru, PI_A[0] | JGPIO.18 | U1.31 | R13.2 | 1 | 0 |

GPIO2 miało w R12 odłączony fragment miedzi pomiędzy stroną Pi i stroną FPGA. Domknięcie tej linii usunęło dwie przerwy. GPIO3 dochodzi do pinu 77, zarezerwowanego w manifeście jako nieużywane wejście. GPIO7 łączy się także z padem 2 diody BAT54C (D1). GPIO24 ma odgałęzienie do padu 2 rezystora R13 o wartości 1 kΩ, którego drugi koniec jest połączony z masą. [Pady i kierunki pięciu sieci](Kontrola/Sterowanie_GPIO_R13.csv) · [Wszystkie GPIO złącza Pi](Kontrola/GPIO_0_27_R13.csv)

## Zmiany w sąsiedztwie FPGA

Aby wyprowadzić GPIO7 z pinu U1.3, przesunięto przelotkę linii D2 Amigi (P32SRC_P76) z (76,245; 32,364) na (79,270; 32,689) mm. Zachowano średnicę miedzi 0,45 mm, otwór 0,20 mm i ciągłość J400.180 – U4.14 – RN8.6. Suma długości ścieżek tej sieci zmieniła się o +0.340 mm. [Kontrola sieci KEL](Kontrola/Ciaglosc_KEL_R13.csv)

Po ponownym wypełnieniu miedzi dwa lokalne połączenia 1,2 V o szerokości 0,60 mm łączą obszary zasilania pomiędzy istniejącymi przelotkami. Długości wynoszą 4,69 mm (In1.Cu), 6,02 mm (In4.Cu). Sprawdzono wszystkie 35 padów szyny 1,2 V oraz 55 padów zasilania i masy FPGA i CPLD. [Raport połączeń zasilania](Kontrola/Szyny_3V3_i_1V2_R13.csv) · [Geometria zmian](Kontrola/Wyniki_R13.json)

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| GPIO2 | Symulacja wszystkich 8 stabilnych kodów IPL i odrzucenia impulsu trwającego jeden cykl. |
| GPIO3 | Spójność całej miedzi i przypisania pinu 77 w wykazie nieużywanych wejść FPGA. |
| GPIO5 | Bezpieczne żądanie resetu po zboczu, odrzucenie żądania podczas uzbrojenia i zwolnienie po powrocie do stanu niskiego. |
| GPIO7 i GPIO24 | Aktywny strob zmienia stronę diagnostyczną. Przy nieaktywnym strobie zawartość pozostaje stała. Zmiana samego A0 między adresami 6 i 7 wybiera oczekiwany rejestr. |
| Magistrala danych Pi | Ciągłość 16/16, symulacja 32 zapisów i 32 odczytów. |
| KEL, JTAG, EXT | Sprawdzono 137 sieci KEL, mapę CN651 (96/96), 12 pinów JTAG i 5 sygnałów EXT. |
| DRC, KiCad 10.0.8 | 94 otwarte połączenia. 0 innych błędów, 0 nowych ostrzeżeń. Liczba ostrzeżeń spadła ze 185 do 176. |
| Schemat | 0 rozbieżności PCB–schemat. ERC 0 błędów i 17 dotychczasowych ostrzeżeń. |
| Montaż SMT | 220 obsadzanych elementów na górze, 0 na dole. |

Pomiary czasów, napięć pod obciążeniem i start z Emu68 wymagają zmontowanego prototypu. [Test sterowania](Kontrola/Sterowanie_GPIO_RTL.txt) · [Test danych](Kontrola/Magistrala_PI_D_RTL.txt) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json)

## Powtórzenie testów

Z katalogu R13, w środowisku z modułem Pythona pcbnew z KiCada 10 i Icarus Verilog, poniższe polecenia sprawdzają PCB i interfejs logiczny.

```sh
python3 Verification/tools/check_pi_controls.py
python3 Verification/tools/check_pi_data.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_PI_CONTROL=1 \
  -o /tmp/pistorm4000-r13.vvp $(find Design/rtl -name '*.v') \
  Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r13.vvp
```

Porównanie z płytką R12 i eksport tabeli weryfikacyjnej są dostępne przez opcje `--baseline ../R12/Hardware/Pistorm4000.kicad_pcb --csv gpio.csv` pierwszego polecenia.

## English

R13 completes BCM GPIO2, GPIO3, GPIO5, GPIO7 and GPIO24. All 28 named Pi GPIO nets now connect the 40-pin header to the FPGA. GPIO3 remains reserved as an unused FPGA input. GPIO7 includes the D1 diode branch, and GPIO24 includes the R13 pulldown. KiCad reports 94 open connections across 62 nets, down from 100 on 67 nets. The IRQ, reset, write strobe and register-select simulations passed. The D2 layer transition moved locally and two 0.60 mm core-supply links use existing vias. Hardware timing and startup with Emu68 await a prototype. [GPIO map](Kontrola/GPIO_0_27_R13.csv) · [Open nets](Kontrola/Otwarte_sieci_R13.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R13 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
