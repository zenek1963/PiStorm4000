# PISTORM4000 REV.2 · R16

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R16 domyka wszystkie osiem kanałów zatrzasku U9 odpowiadających za najmłodszy bajt adresu A0–A7 w Amidze 4000 Desktop Rev.B. Po wypełnieniu stref pozostało **61 otwartych połączeń na 44 sieciach**. W R15 były 74 na 52 sieciach. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro) · [Lista otwartych połączeń](Kontrola/Otwarte_sieci_R16.csv)

## Zatrzask adresu U9 i przełączniki danych U2–U5

Linie DA0, DA16 i DA26 miały już ciągłość między FPGA a U9. Zachowano te trzy trasy i dodano odgałęzienia do przełączników danych. Linie DA1, DA6, DA7, DA17 i DA27 wymagały połączenia wszystkich trzech układów. Łącznie ubyło 13 przerw. W fazie adresowej wyjścia U9 podają zatrzaśnięty adres na KEL. W fazie danych przełączniki U2–U5 łączą odpowiednie bity KEL z magistralą DA.

| Sieć | Pin FPGA | U9 D → Q (piny) | Adres · pin J400 | Przełącznik · piny DA ↔ KEL | Dane · pin J400 | U1 → U9 (mm) |
| --- | --- | --- | --- | --- | --- | ---: |
| DA27 | U1.60 | 2 → 19 | A7 · 64 | U2 · 2 ↔ 3 | D27 · 153 | 51,659 |
| DA26 | U1.61 | 3 → 18 | A6 · 60 | U2 · 23 ↔ 22 | D26 · 157 | 44,909 |
| DA17 | U1.65 | 4 → 17 | A5 · 56 | U3 · 2 ↔ 3 | D17 · 173 | 55,362 |
| DA16 | U1.66 | 5 → 16 | A4 · 52 | U3 · 23 ↔ 22 | D16 · 169 | 52,318 |
| DA7 | U1.67 | 6 → 15 | A3 · 48 | U4 · 2 ↔ 3 | D7 · 200 | 45,819 |
| DA6 | U1.68 | 7 → 14 | A2 · 44 | U4 · 23 ↔ 22 | D6 · 196 | 53,065 |
| DA0 | U1.69 | 8 → 13 | A1 · 40 | U5 · 5 ↔ 4 | D0 · 172 | 52,660 |
| DA1 | U1.70 | 9 → 12 | A0 · 36 | U5 · 2 ↔ 3 | D1 · 176 | 51,586 |

Sprawdzono rzeczywiste grupy padów i odcinki miedzi w zapisanym projekcie. Na obu stronach U9 i przełączników porównano sieci z mapą CN651 A4000D Rev.B. Długości wyznaczono po osiach ścieżek, z pominięciem wysokości przelotek. [Pełna mapa i długości obu gałęzi](Kontrola/DA_U9_R16.csv) · [Długości wspólnego strobu ADDR_LE](Kontrola/Dlugosci_ADDR_LE_R16.csv)

Przy FPGA dodano połączenie szyny 1,2 V o szerokości 0,60 mm i długości 10,353 mm oraz połączenie masy o szerokości 0,75 mm i długości 3,051 mm. Obie ścieżki łączą istniejące przelotki. Dodatkowa przelotka GND o średnicy 0,55 mm i otworze 0,25 mm łączy pola masy.

## Wyniki kontroli

| Sprawdzenie | Wynik |
| --- | --- |
| Test U9 w RTL | Wszystkie 256 kombinacji A0–A7 w odczycie i zapisie. Na 512 cykli przypadło 512 impulsów ADDR_LE. Po zamknięciu zatrzasku wzorzec danych odwracał stan wszystkich ośmiu linii DA banku. Zatrzaśnięty adres pozostał poprawny. |
| Tory do KEL | 8/8 wyjść U9 do styków adresowych i 8/8 torów danych przez U2–U5 do styków danych. 96/96 prób mapy CN651. |
| Magistrala DA na całej płytce | 17 z 32 sieci łączy FPGA, zatrzask i przełącznik danych. 18 z 32 ma połączenie FPGA–zatrzask. Na 15 niekompletnych sieciach DA pozostało 29 przerw. |
| Regresja U10 oraz /BERR | Wszystkie osiem kanałów U10 zachowało ciągłość. Symulacje odczytów, zapisów, obsługi błędu i odzyskania gotowości po powrocie zegara przeszły poprawnie. |
| KiCad 10.0.8 | 61 otwartych połączeń, 0 innych błędów DRC i 0 nowych ostrzeżeń. Pozostało 173 wcześniejszych ostrzeżeń. Wszystkie wcześniej połączone grupy padów zachowały ciągłość. |
| Schemat i zasilanie | 0 rozbieżności PCB–schemat. ERC 0 błędów, 17 dotychczasowych ostrzeżeń. Potwierdzono ciągłość 462 padów GND, +5 V, 3,3 V i 1,2 V. |
| Montaż SMT | 220 obsadzanych elementów na górze, 0 na dole. |

Czasy ustalenia i podtrzymania adresu względem ADDR_LE pozostają do sprawdzenia po implementacji FPGA i na prototypie. [Log symulacji U9](Kontrola/DA_U9_RTL.txt) · [Wyniki kontroli](Kontrola/Wyniki_R16.json) · [DRC](Kontrola/DRC_KiCad.json) · [ERC](Kontrola/ERC_KiCad.json)

## Powtórzenie testów

Z katalogu R16, używając KiCada 10 z modułem pcbnew i Icarus Verilog, można sprawdzić oba banki i powtórzyć test U9.

```sh
python3 Verification/tools/check_da_latch.py --latch U9
python3 Verification/tools/check_da_latch.py --latch U10
python3 przygotuj.py sprawdz
iverilog -g2012 -s tb_addr_le -Ptb_addr_le.TEST_U9=1 -o /tmp/pistorm4000-r16.vvp \
  Design/rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v \
  Design/tools/v198/validation/tb_addr_le.sv
vvp /tmp/pistorm4000-r16.vvp
```

Skrypt do kontroli połączeń obsługuje porównanie przez `--baseline ../R15/Hardware/Pistorm4000.kicad_pcb` i zapis tabeli przez `--csv u9.csv`.

## English

R16 completes all eight U9 channels and their branches to data switches U2–U5. Three existing FPGA-to-latch routes were retained. All eight address paths and eight data paths reach the expected A4000D Rev.B KEL contacts. There are 61 remaining board connections on 44 nets, down from 74 on 52 nets. All 256 low-address-byte patterns passed in both read and write simulations. Hardware timing awaits prototype measurements. Two local links between existing vias and one ground stitching via preserve supply and ground continuity near the FPGA. [Channel map](Kontrola/DA_U9_R16.csv) · [Open nets](Kontrola/Otwarte_sieci_R16.csv) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R16 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
