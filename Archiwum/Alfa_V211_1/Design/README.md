# Logika PiStorm4000 i Emu68

Wersja PCB V211 korzysta z implementacji dla Trion T8Q144C4 (U1) i XC95144XL-10TQG100C (U20). Numery V198–V209 w nazwach modułów wskazują pochodzenie interfejsów i testów. Aktualne przypisania 116 pinów pochodzą z płytki V211. [Tabela pinów](evidence/v198/firmware/PIN_MANIFEST.csv) · [Źródła RTL](rtl/board_v198) · [Wyniki testów](../Verification/HDL)

W wydaniu V211.1 sprawdzono kolejność 32 linii adresu i 32 linii danych względem CN651 na płycie głównej. [Wyniki wszystkich prób](../Verification/KEL/README.md)

## Odtworzenie źródeł

Pełny pakiet MASTER zawiera przypięte źródła Emu68 wraz z zależnościami. Przy pracy na klonie Git pobierz je poleceniem z katalogu repozytorium.

```sh
git submodule update --init --recursive
```

W katalogu `Design` można powtórzyć syntezę ogólną przy użyciu Icarus Verilog i Yosys oraz zbudować eksperymentalny wariant Emu68. Budowa Emu68 wymaga Python 3, CMake, Ninja, GCC/G++ i binutils dla `aarch64-linux-gnu`. Skrypt porównuje źródła Emu68 z manifestem przypiętej wersji przed kompilacją.

```sh
python3 tools/v198/firmware/build_generic.py --output /tmp/p4000-synteza
python3 tools/v198/host/build_emu68.py --work /tmp/p4000-emu68-build
```

Eksperymentalny obraz Emu68 znajduje się w `production/SD_BOOT_REVIEW/Emu68.img`. W nazwach katalogów zachowano ścieżki używane przez testy. Do uruchomienia karty brakuje końcowych wsadów Efinity i Xilinx ISE oraz potwierdzonych czasów po rozmieszczeniu. Pierwszy rozruch z Raspberry Pi 3A+ w A4000D Rev.B pozostaje do sprawdzenia.

[Integracja i mapa pamięci](host/integration/A4000_MEMORY_PROFILE_PL.md) · [Źródła Emu68](https://github.com/michalsc/Emu68/tree/cf4b8f9f4b5349b499abf80d1bec1082139e9bca) · [Licencje składników obrazu](production/SD_BOOT_REVIEW/LICENSES)
