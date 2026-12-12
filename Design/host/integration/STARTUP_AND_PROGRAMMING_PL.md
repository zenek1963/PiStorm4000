# Emu68 V203 — odtworzenie i uruchomienie laboratoryjne

Status: **ENGINEERING HOLD, niepotwierdzony boot**. Pełny kernel jest zbudowany, lecz samo skopiowanie go na SD nie zastępuje kwalifikacji PCB i wsadów logiki. Jedynym docelowym komputerem jest Amiga 4000 Desktop Rev.B; Raspberry Pi 3A+. Zasilanie +5 V pochodzi wyłącznie z KEL. Nie dodawać niezależnego zasilania Pi przez USB.

## Odtworzenie źródeł i obrazu

W katalogu Design, z Python3, CMake, Ninja i `aarch64-linux-gnu-gcc/g++` na PATH:

```sh
python3 tools/v198/host/run_host_tests.py --out /tmp/p4000-v198-host-tests
python3 tools/v198/host/build_emu68.py --work /tmp/p4000-v198-emu68-build --jobs 4
```

W zmierzonym środowisku użyto GCC/G++14.2, binutils2.44, CMake3.31.6 i Ninja1.12.1; dokładny wynik `--version` jest w evidence. `SOURCE_DATE_EPOCH` jest ustalony w skrypcie. Skrypt sprawdza wszystkie hashe pełnego upstream, tworzy osobny katalog roboczy, nakłada dokładnie opisane zmiany, kompiluje i linkuje pełny target `raspi64/pistorm4000`, sprawdza big-endian/AArch64 oraz brak niezdefiniowanych symboli i brak starego `ps32_protocol.c` w mapie linkowania. Nie pobiera nieprzypiętych plików firmware Raspberry Pi.

Na GCC14 potrzebne są trzy jawne poprawki kompilacyjne: definicja `ptrdiff_t` przez `<stddef.h>`, prototypy własnego freestanding `malloc/free` w tiny-stl oraz przekierowanie listy stubów LP64 dla BE. Ostatnia czynność odpowiada procedurze kopiowania nagłówka w README i CI przypiętego Emu68. Nie linkujemy little-endian glibc. Ostrzeżenie linkera o segmencie RWX pochodzi z odziedziczonego skryptu kernela/JIT i pozostaje zapisane; nie zostało ukryte.

Nowe pliki trafiają do `host/integration/experimental_build/`. Manifest zawiera SHA-256 i wielkości. Liczby w historycznych logach nie zastępują ostatniego manifestu. Native testy korzystają z niezależnego modelu rejestrów i pinów, a nie z fizycznego BCM2837.

## Programowanie logiki i kolejność startu

Docelowy proces V200, porty Pi, narzędzia tworzące nośnik, stany commissioning oraz wyniki pomiarów modelowych opisuje plik [ROZRUCH_FPGA_PL.md](ROZRUCH_FPGA_PL.md). JTAG1 prowadzi do U20. Jądro Emu68 ładuje SRAM U1 z właściwego kontenera initramfs przez pasywny SPI przy zimnym starcie, przed sprawdzeniem ABI i próbą uzbrojenia. Do pierwszej próby należy mieć pasujący wsad Efinity oraz właściwy JED dla CPLD. Pakiet zawiera źródła oraz skompilowany obraz Emu68 V203. Wyniki symulacji GPIO i KEL są w katalogu Sprawdzenie/Logika.

## Profil A4000

Stałe128MiB CPU-local w `$08000000–0FFFFFFF`, zachowane fizyczne motherboard/Zorro i AutoConfig, oddzielne pule kernel/JIT/MMU oraz kernelowy framebuffer pod wysokim aliasem. Guest RTG i syntetyczny Z2 RAM są wyłączone. Pi-private Fast RAM nie jest osiągalna dla Zorro DMA. Zasady nośników, exact mapa, wymagania przyszłej integracji RTG/DMA oraz testy opisuje `A4000_MEMORY_PROFILE_PL.md`.

Przykład nie wymaga dodatkowego obrazu Kickstart: z initramfs zawierającym wyłącznie konfigurację T8 i bez `copy_rom` kernel zaczyna od adresu0, a odczyty początkowych wektorów i ROM przechodzą przez fizyczną magistralę KEL i OVL płyty A4000. To jest zaimplementowana ścieżka do istniejącego ROM-u motherboard, jeszcze niepotwierdzona na sprzęcie. Opcjonalny obraz ROM można dołączyć do tego samego kontenera za pomocą `--rom`, ale nie jest dołączony ani konieczny do tej ścieżki. Coffeine/AmigaOS i dane dysków nie są częścią pakietu; należy użyć posiadanego legalnego systemu/nośnika. Natywne Amiga IDE/PIO i Pi-side SD są odrębnymi ścieżkami; nie oznaczają obsługi Zorro DMA do Pi RAM.

Stała faza GPIO1µs jest konserwatywnym ustawieniem commissioning. Serializowane transfery i wiele faz rejestrowych ograniczają przepustowość; nie są pomiarem wydajności ani końcową optymalizacją. Skracanie faz wymaga vendor STA, pomiarów fizycznych i ponownej kwalifikacji niezawodności.

## Co nie zostało zatwierdzone

Brak fizycznego bootu, pomiarów GPIO/fabric/CPU, potwierdzenia działania SD/RTG/sterowników na tej płycie, testów Kickstart/AutoConfig, pełnych ramek BERR/retry/reset oraz SR.M/format1. Kontrolowany RESET odracza pracę do bezpiecznego punktu pętli wykonania, usuwa tylko własne strony ROM/FDT, invaliduje TLB i zwalnia JIT dopiero po powrocie z bieżącego kodu. Nadal wymaga rzeczywistego testu warm reset; reset zewnętrzny pozostaje fail-stop. Fizyczne CAS/CAS2 i MOVES zatrzymują wykonanie. TAS ma dedykowaną operację sprzętową pod RMC i sprawdzony dekoder pułapki JIT; nieobsługiwane mapy/tryby adresowania TAS pozostają fail-stop. BERR podczas normalnego sondowania pustych obszarów może zatrzymać start; nie zastępujemy go sztucznymi danymi. Cache/writeback i wszystkie przypadki FC wymagają dalszego testu. Parametry licznika i fazy1µs są kontraktem programu, nie zmierzonym timingiem PCB.

## Źródła i licencje

Pełny Emu68 i tiny-stl mają MPL2.0; modyfikacje tych plików są dostarczone jako patch do kompletnych przypiętych źródeł. Capstone zachowuje własną licencję BSD oraz `LICENSE_LLVM.TXT`; libdeflate zachowuje licencję MIT w `COPYING`. Wszystkie oryginalne notices są w `upstream_cf4b8f9/`. Nowe samodzielne moduły P4000 oznaczono SPDX MIT; tekst jest w `../LICENSE_MIT.txt`. Wybrane oryginalne źródła devicetree/68040.library/VideoCore.card z Emu68-tools-old4739a6c i ich MPL zachowano jako referencję audytu. Wbudowany ROM devicetree deklaruje `dirty`; nie oznaczamy opublikowanego commitu jako dokładnie odtworzonych źródeł tego binarnego ROM-u. Nie dołączono własnościowych narzędzi Efinity/ISE ani nie przypisano im otwartej licencji.

Dokumenty pierwotne: przypięte `upstream_cf4b8f9/README.md`, `.github/workflows/cmake.yml`, `scripts/config.txt`, `docs/Options.md`; instrukcje Motorola MC68030/MC68040 dla IACK i ramek; Commodore A4000/A3000 Hardware Developer Notes (sekcja lokalnego interfejsu A4000); oficjalna dokumentacja [Raspberry Pi config.txt](https://www.raspberrypi.com/documentation/computers/config_txt.html). Użycie dokumentu zbiorczego Commodore nie zmienia docelowego modelu na A3000.
