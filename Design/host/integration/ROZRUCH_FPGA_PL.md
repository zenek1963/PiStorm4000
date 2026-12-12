# Zimny start FPGA z Raspberry Pi 3A+

U1 to Efinix Trion T8Q144C4 z ulotną pamięcią konfiguracji. Kernel V203 po każdym uruchomieniu ładuje ją z SD przez GPIO Raspberry Pi. U20 to nieulotny XC95144XL. Jego JED należy uprzednio zaprogramować i zweryfikować przez JTAG1. JTAG1 jest wyprowadzony wyłącznie do U20. Końcówki JTAG U1 są podciągnięte przez RN9.

## Przygotowanie FAT

Poniższe polecenia uruchamia się w katalogu `Design` po skonfigurowaniu narzędzi producentów. Pakiet roboczy zawiera Emu68 i źródła obu projektów. Dostarczony katalog `production/SD_BOOT_REVIEW` nie zawiera jeszcze pliku konfiguracji T8. Uruchomiony bez niego kernel przytrzymuje U1 w resecie.

```sh
python3 tools/v198/firmware/build_vendor.py fpga --output /tmp/p4000-implementacja
python3 tools/v198/firmware/build_vendor.py cpld --output /tmp/p4000-implementacja
```

Po odczytaniu raportów implementacji wybierz konkretne katalogi zakończonych przebiegów. Nazwę `/tmp/p4000-implementacja/fpga-XYZ` zastąp ścieżką wydrukowaną przez pierwszy skrypt. Zwykły profil używa fizycznego ROM-u Amigi. Opcja `--rom /ścieżka/własny.rom` umożliwia dołączenie posiadanego obrazu 256 KiB, 512 KiB, 1 MiB lub 2 MiB.

```sh
python3 host/boot_media/stage_sd_boot.py --implementation /tmp/p4000-implementacja/fpga-XYZ --output /tmp/FAT_A4000
```

Oficjalny konwerter Efinity zamienia pasywny plik `.hex` w surowy `.bin`. Generator SD weryfikuje skróty źródeł, manifest pinów powiązany z PCB oraz wyniki konkretnego przebiegu Efinity. Wpis `initramfs p4000.bin followkernel` przekazuje jeden kontener przez standardowe właściwości /chosen w DTB. Nagłówek P4T8V200 zawiera długości obu części oraz CRC32 każdej z nich. Po załadowaniu T8 kernel przekazuje jedynie opcjonalny ROM dalszemu mechanizmowi Emu68. Instrukcja profilu Universal Boot opisuje przygotowanie zachowującej oryginały kopii partycji.

## Przebieg startu

1. Emu68 pobiera i sprawdza kontener. Raspberry Pi wymusza oba wejścia diody D1 w stanie niskim i zeruje BCM5, aby utrzymać nieaktywną prośbę o reset Amigi. Przed odzyskaniem GPIO karty rozładowuje C23 przez R8 przez co najmniej 10 ms i wymaga stanu niskiego na zwrotnym CSO.
2. Pi ustawia CBUS[2:0]=111, TEST_N=1, SS_N=0 i CSI=1, zwalnia CRESET_N przez BCM6/7 i odczekuje co najmniej 1 ms. Nadaje pasywne dane x1 od najstarszego bitu w trybie SPI 3. CCK spoczywa w stanie wysokim, Pi ustawia dane po zboczu opadającym, a T8 je próbkuje na zboczu narastającym. Przerwy przed i po zboczu próbkującym CCK trwają co najmniej po 1 µs. Po danych wystawia 128 dodatkowych taktów, czeka 1 ms i sprawdza wysoki stan BCM27.
3. U1.33 pełni funkcję CSO podczas konfiguracji. Wzrost CSO potwierdza zakończenie transmisji przez T8. Po przejściu do trybu użytkownika wyjście PI_CONFIG_DONE na tym samym padzie pozostaje wysokie. Linia CDONE U1.34 steruje też wskaźnikiem LED_FPGA przez R10/Q6. Przy próbie na stole należy zmierzyć bezpośrednio CDONE i CRESET_N.
4. Pi zwalnia piny programujące i uruchamia zwykły transport. Dopiero po potwierdzeniu ID 0x5034, ABI 1, IACK/TAS, bitu 10 w CAPS (mapa pinów V200), bezczynności slotów i stanu commissioning host wysyła ARM. Przy błędzie ładowania, zegara, CSO, inicjalizacji transportu lub odpowiedzi ABI oba wejścia D1 są utrzymywane nisko, FPGA_READY wraca do stanu niskiego przez R338, a CPLD zamyka banki. Rozładowanie C23 zajmuje rzeczywisty czas. Dotychczasowe operacje magistrali mogą mieć skutek do chwili odcięcia.
5. Przy R345 nieobsadzonym wejście commissioning CPLD ma twardy stan niski z R337. Na stole najpierw obserwuje się CSO, wariant bez uzbrojenia i pozostającą w stanie zwolnienia magistralę. Po ocenie zasilania, faz zegara i kierunków banków można kwalifikować wariant uzbrojony na zgodnym A4000 Desktop Rev.B.

| Funkcja przy konfiguracji | T8 | BCM | Stan lub rola |
|---|---:|---:|---|
| CRESET_N | 35 | 6 i 7 | BAT54C D1, wspólna katoda, R8 do GND i C23 do GND |
| CCK / CDI0 | 30 / 29 | 22 / 10 | Zegar i dane od Pi |
| CSI / SS_N | 32 / 31 | 23 / 24 | 1 / 0, R13 ściąga SS_N do masy |
| CBUS0 / CBUS1 / CBUS2 | 78 / 79 / 80 | 14 / 15 / 18 | 111 wybiera pasywny x1 |
| TEST_N | 74 | 17 | Stan wysoki |
| CSO | 33 | 27 | Wejście Pi, oczekiwane 0 przed transmisją i 1 po niej |
| CDI1 | 28 | 25 | Podczas konfiguracji wejście Pi. Dopiero transport ustawia BCM25 jako bit adresu. |
| CDI14 / HOLD_REQ | 135 | — | Wejście konfiguracji równoległej poza używanym trybem x1. W user mode sygnał od U24.3. |
| NSTATUS / QUIESCENT_ACK | 136 | — | Przed konfiguracją U1 aktywnie steruje statusem. U20.24 jest odbiornikiem. R339 1 kΩ do GND. |
| CBSEL0 / NEW_CYCLE_PERMIT | 137 | — | Wejście trybu wieloobrazowego, w pasywnym x1 CPLD może utrzymać niski stan przez U24.6. R342 1 kΩ do GND. |
| CBSEL1 / FPGA_READY | 138 | — | R338 1 kΩ do GND utrzymuje READY nieaktywny przed wejściem w user mode. |

Przed zmianą U1.136 był połączony z aktywnym wyjściem U24.6. Podczas programowania status T8 zwykle jest wysoki, podczas gdy CPLD wycofuje zezwolenie. Zamiana funkcji U1.136 i U1.137 usuwa połączenie dwóch wyjść. Stan ACK przed READY nie daje uprawnień do prowadzenia KEL. W trybie użytkownika najmniejsza siła wyjścia T8 przy 3.3 V daje typowe IOH 14.4 mA przy 25°C. R339 stanowi obciążenie do ok. 3.5 mA. Producent nie oznaczył NSTATUS jako wyjścia z otwartym drenem ani nie wymaga dla niego rezystora podciągającego. Osobny gwarantowany prąd wyjścia NSTATUS podczas konfiguracji i dla wszystkich temperatur nie został podany.

## Budżet CRESET_N

Przy R8=1.50 kΩ ±1% i C23=100 nF stała czasowa wynosi nominalnie 150 µs. Poprzednie 10 kΩ z rezystorem wewnętrznym 27 kΩ do 3.47 V dawało 0.938 V przy niskich strobach. Dla nowej wartości, dwóch wyjść Pi wymuszających LOW i tego samego pull-up, napięcie stałe wynosi co najwyżej ok. 0.184 V przed dodaniem upływności. Konserwatywne zrównoleglenie trzech podciągań FPGA po 27 kΩ i dwóch BCM po 50 kΩ przy równym 3.47 V, z pominięciem korzystnego spadku na diodach, daje 0.646 V. Dodanie 40 µA w niekorzystną stronę podnosi wynik do ok. 0.696 V. Limit cyfrowego LOW to 0.8 V.

Podczas normalnego odczytu lub zapisu jeden strob utrzymuje CRESET_N w stanie HIGH. Przy napięciu węzła 2.55 V i R8 minimum 1.485 kΩ prąd rezystora wynosi 1.72 mA. BCM2837 przy fabrycznej sile wyjścia gwarantuje co najmniej 3.0 V przy 2 mA. Nexperia podaje dla BAT54C maks. spadek 0.40 V przy 10 mA w próbie impulsowej w 25°C. Zastosowanie tej wartości kontrolnej pozostawia poziom powyżej wymaganego 2.0 V. Na prototypie należy zarejestrować wartości minimalne i maksymalne, zwłaszcza w niskiej temperaturze, przy wolnym narastaniu zasilania i przy jednym aktywnym strobie.

## Zakres wykonanych testów

Model BCM uruchamia kod C wbudowany w jądro i sprawdza kolejność bitów, zbocza zegara, stan trybu, sterowanie każdym pinem, 128 taktów końcowych oraz sprzętowe podtrzymanie resetu na ścieżkach błędu. Testy obejmują stan CSO stale wysoki, stale niski i przedwczesny oraz zatrzymanie licznika przed zwolnieniem resetu lub wewnątrz transmisji. Sprawdzono błędy nagłówka, obu ładunków i skróconego initramfs. Dwie odrębne kompilacje jądra zwróciły identyczne ELF i IMG. Weryfikacja nie obejmuje przebiegu sygnałów na sprzęcie, działania prawdziwego obrazu konfiguracji ani startu Amigi.

Źródła sprzętowe opisują konfigurację i jej czasy oraz zakres pomiarów prądu i napięcia. [Efinix T8 Data Sheet v5.2, tabele 45–48, 65–73](https://www.efinixinc.com/docs/trion8-ds-v5.2.pdf) · [Efinix AN006, str. 10 i 20](https://www.efinixinc.com/docs/an006-configuring-trion-fpgas-v6.1.pdf) · [Efinity – eksport HEX do BIN](https://www.efinixinc.com/docs/efinity-ug-v18.3.pdf) · [Specyfikacja GPIO BCM2837](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) · [Nexperia BAT54C, tabela 7](https://assets.nexperia.com/documents/data-sheet/BAT54C.pdf)

W dwukierunkowej próbie zgodności docelowy kod hosta odczytał bezpośrednio rejestry dwóch symulowanych wersji rzeczywistego RTL. V199 przy identycznym ID/ABI zwrócił CAPS=0x037F i nie otrzymał komendy ARM. V200 zwrócił CAPS=0x077F i przy przydzielonej magistrali został uzbrojony dokładnie raz. Ten test identyfikuje wersję kontraktu FPGA. Oznaczenie PCB i wersję wsadu CPLD należy potwierdzić odrębnie.
