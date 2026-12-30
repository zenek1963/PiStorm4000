# PISTORM4000 REV.2 · R14

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R14 domyka sygnał błędu magistrali i zegar procesora w karcie dla Amigi 4000 Desktop Rev.B. Po wypełnieniu stref KiCad naliczył **90 otwartych połączeń na 60 sieciach**. W R13 były 94 na 62 sieciach. Każda z dwóch tras usunęła po dwie przerwy. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Pozostałe połączenia](Kontrola/Otwarte_sieci_R14.csv)

| Sieć | Od KEL do wejścia bufora | Wyjście bufora i odbiorniki | Przerwy za buforem R13 → R14 |
| --- | --- | --- | ---: |
| P32SRC_BERR | J400.29 → U22.8 | U22.12 → U1.102 i U20.14 | 2 → 0 |
| P32SRC_CPU_CLK | J400.135 → U30.1 | U30.6 → U1.124 i U20.22 | 2 → 0 |

BERR jest aktywny w stanie niskim. Zachowano tor od U22 do FPGA i połączono odgałęzienie do CPLD przy użyciu istniejących przelotek. W FPGA sygnał wchodzi na BUS_BERR_N. Pad 14 CPLD ma połączenie na PCB i pozostaje bez przypisanej funkcji w obecnej logice. [Pady i ciągłość obu stron buforów](Kontrola/BERR_CPU_CLK_R14.csv)

Zegar 25 MHz rozdziela się przy wspólnej przelotce tuż za U30.6. Od wyjścia bufora do wejścia odniesienia PLL FPGA (U1.124) jest **49,955 mm**, a do wejścia zegarowego CPLD (U20.22) **30,464 mm**. Na każdej drodze są dwie przelotki, w tym wspólna przy źródle. Długości wyznaczono po osiach ścieżek, z pominięciem pionowej długości przelotek. [Pomiary z PCB](Kontrola/Dlugosci_CPU_CLK_R14.csv)

## Wyniki testów

| Próba | Wynik R14 |
| --- | --- |
| Odczyt z Pi z potwierdzeniem /DSACK | Impuls /BERR przed cyklem nie wpływa na odczyt. Kod zakończenia 1 (OK). |
| Odczyt z impulsem /BERR podczas cyklu | Impuls 2 ns pomiędzy zboczami zegara w modelu RTL. Kod 2 (błąd magistrali). |
| Jednoczesne /BERR i /DSACK | Kod 2. Każdy z trzech odczytów kończy się raz i zwalnia magistralę. |
| Zegar | Zatrzymanie modelowanego zegara 25 MHz przy pracującym 100 MHz gasi FPGA_READY. Powrót 25 MHz i ponowne potwierdzenie blokady PLL przywracają gotowość. |
| DRC, KiCad 10.0.8 | 90 otwartych połączeń, 0 innych błędów. Liczba ostrzeżeń spadła ze 176 do 173. Wszystkie wcześniej połączone grupy padów zachowały ciągłość. |
| Schemat | 0 rozbieżności PCB–schemat. ERC 0 błędów i 17 dotychczasowych ostrzeżeń. |
| Regresja | 96/96 prób mapowania CN651, 137 sieci KEL, 55 padów zasilania i masy FPGA/CPLD oraz 28 sieci GPIO złącza Pi. |
| Montaż SMT | 220 obsadzanych elementów na górze, 0 na dole. |

Próby RTL wykonano na projekcie logicznym FPGA przez rejestry interfejsu Raspberry Pi. Parametry elektryczne obu gałęzi zegara i minimalnej szerokości impulsu /BERR wymagają pomiaru na prototypie. [Log symulacji](Kontrola/BERR_CPU_CLK_RTL.txt) · [Wyniki kontroli](Kontrola/Wyniki_R14.json) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json)

## Powtórzenie testów

Z katalogu R14, używając KiCad 10 z modułem pcbnew i Icarus Verilog, można sprawdzić obie sieci i powtórzyć odczyty przez interfejs Pi.

```sh
python3 Verification/tools/check_berr_clock.py
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_board_reset_acceptance -Ptb_board_reset_acceptance.CHECK_BERR_CLOCK=1 \
  -o /tmp/pistorm4000-r14.vvp $(find Design/rtl -name '*.v') \
  Design/tools/v198/validation/tb_board_reset_acceptance.sv
vvp /tmp/pistorm4000-r14.vvp
```

Pierwsze polecenie przyjmuje również opcje `--baseline ../R13/Hardware/Pistorm4000.kicad_pcb`, `--csv ciaglosc.csv` i `--lengths zegar.csv`.

## English

R14 completes the buffered bus-error and 25 MHz CPU-clock nets. Four gaps were closed, leaving 90 open connections on 60 nets. The FPGA handles /BERR, and the same signal reaches the currently unassigned CPLD pad 14. The clock reaches both the FPGA PLL reference input and the CPLD clock input. All three host read scenarios passed, including /BERR coincident with /DSACK. The clock-monitor simulation also passed. PCB lengths are measured in the layout. Signal integrity and hardware timing await a prototype. [Clock paths](Kontrola/Dlugosci_CPU_CLK_R14.csv) · [Open nets](Kontrola/Otwarte_sieci_R14.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R14 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
