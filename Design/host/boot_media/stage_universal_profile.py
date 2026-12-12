#!/usr/bin/env python3
"""Compose or restore a PiStorm4000 FAT directory on a private copy of Universal Boot."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import zipfile

from audit_boot_bundle import verify_profile
from cold_bundle import encode, decode, read_implementation

PROFILE = "P4PROFILE"
INDEX = "original.json"
LOADER = ("bootcode.bin", "start.elf", "fixup.dat")
DTB = "bcm2710-rpi-3-b-plus.dtb"


def safe_name(name):
    path = PurePosixPath(name)
    if (path.is_absolute() or not path.parts or any(p in (".", "..") or
        any(c in p for c in '\\:<>|?*"') or p.rstrip(" .") != p for p in path.parts)):
        raise ValueError(f"Invalid FAT path: {name}")
    return path.as_posix()


def file_hash(path):
    digest = sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hashes(folder):
    result = {}
    for p in folder.rglob("*"):
        if p.is_symlink():
            raise ValueError(f"Unexpected symlink in FAT tree: {p.name}")
        if p.is_file():
            name = safe_name(p.relative_to(folder).as_posix())
            key = name.casefold()
            if key in result:
                raise ValueError(f"Case-insensitive FAT filename collision: {name}")
            result[key] = (name, file_hash(p))
    return result


def copy_input(source, target):
    if source.is_dir():
        for src in source.rglob("*"):
            if src.is_symlink() or not (src.is_dir() or src.is_file()):
                raise ValueError(f"Unsupported FAT source entry: {src.name}")
            dest = target / safe_name(src.relative_to(source).as_posix())
            if src.is_dir():
                dest.mkdir(exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest)
        return
    if not source.is_file():
        raise ValueError("Supply an extracted FAT directory or the original Universal Boot ZIP")
    with zipfile.ZipFile(source) as z:
        seen = set()
        for info in z.infolist():
            name = safe_name(info.filename)
            if PurePosixPath(name).parts[0] == "__MACOSX":
                continue
            if info.is_dir():
                (target / name).mkdir(parents=True, exist_ok=True)
                continue
            if name.casefold() in seen:
                raise ValueError(f"Duplicate source filename: {name}")
            seen.add(name.casefold())
            dst = target / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, dst.open("xb") as out:
                shutil.copyfileobj(src, out)


def activate(folder, bundle, rom, implementation=None):
    originals = hashes(folder)
    vault = folder / PROFILE
    if any(p.name.casefold() == PROFILE.casefold() for p in folder.iterdir()):
        raise ValueError("The source already contains the reserved profile directory")
    if "config.txt" not in originals or any(f not in originals for f in LOADER):
        raise ValueError("The input lacks the original Pi boot configuration or loader trio")
    package = json.loads((bundle / "SD_BOOT_MANIFEST.json").read_text())
    expected = {row["path"]: row["sha256"] for row in package["files"]}
    notices = [p for p in expected if p.startswith("LICENSES/") or p in ("LICENCE.broadcom", "COPYING.linux")]
    needed = [*LOADER, DTB, "Emu68.img", "cmdline.txt", "config.txt", *notices]
    for name in needed:
        if file_hash(bundle / safe_name(name)) != expected[name]:
            raise ValueError(f"A4000 review bundle hash mismatch: {name}")
    design = Path(__file__).resolve().parents[2]
    bm=json.loads((design/"host/integration/experimental_build/BUILD_MANIFEST.json").read_text())
    if expected["Emu68.img"]!=bm["artifacts"]["Emu68.img"]["sha256"] or not bm.get("cold_boot_spi_x1"):
        raise ValueError("Select the reviewed V200 cold-boot kernel for this revision")
    cfg = (bundle / "config.txt").read_text()
    expected_init = "initramfs p4000.bin followkernel"
    configured = package.get("cold_boot_payload",False)
    payload = None
    if configured:
        if cfg.splitlines().count(expected_init)!=1 or file_hash(bundle/"p4000.bin")!=expected.get("p4000.bin"):
            raise ValueError("Boot profile and SPI payload disagree")
        payload=(bundle/"p4000.bin").read_bytes()
        decode(payload)
        cfg="\n".join(l for l in cfg.splitlines() if l!=expected_init)+"\n"
    verify_profile(cfg, (bundle / "cmdline.txt").read_text())
    if implementation:
        payload=encode(read_implementation(implementation,design))
    cfg = cfg.replace("kernel=Emu68.img", "kernel=P4PROFILE/Emu68.img\ncmdline=P4PROFILE/cmdline.txt")
    if rom:
        key = safe_name(rom).casefold()
        if key not in originals:
            raise ValueError("Requested private Kickstart/ROM is absent from the input")
        actual = originals[key][0]
        if any(c.isspace() or c == "#" for c in actual):
            raise ValueError("Raspberry Pi initramfs needs a filename without spaces or '#'")
        if (folder / actual).stat().st_size not in (262144, 524288, 1048576, 2097152):
            raise ValueError("ROM length is outside the sizes handled by this Emu68 initrd loader")
        if payload is None:raise ValueError("A private ROM requires a matching T8 configuration image")
        payload=encode(decode(payload)[0],(folder/actual).read_bytes())
    if payload is not None:cfg+="\ninitramfs P4PROFILE/p4000.bin followkernel\n"
    vault.mkdir()
    if payload is not None:(vault/"p4000.bin").write_bytes(payload)
    backup = vault / "original"
    backup.mkdir()
    displaced, additions = [], []
    for key in ["config.txt", *LOADER, DTB]:
        if key in originals:
            name = originals[key][0]
            shutil.copyfile(folder / name, backup / name)
            displaced.append(name)
        else:
            name = key
            additions.append(name)
        if key == "config.txt":
            (folder / name).write_text(cfg)
        else:
            shutil.copyfile(bundle / key, folder / name)
    for name in ["Emu68.img", "cmdline.txt", *notices]:
        dest = vault / safe_name(name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(bundle / name, dest)
    record = {"mode": "fixed-PiStorm4000-Pi3Aplus", "replaced": displaced,
              "added_at_root": additions, "original_files": list(originals.values())}
    (vault / INDEX).write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n")
    return len(originals)


def restore(folder):
    vault = folder / PROFILE
    record = json.loads((vault / INDEX).read_text())
    for name in record["replaced"]:
        name = safe_name(name)
        shutil.copyfile(vault / "original" / name, folder / name)
    for name in record["added_at_root"]:
        (folder / safe_name(name)).unlink()
    shutil.rmtree(vault)
    actual = hashes(folder)
    for name, digest in record["original_files"]:
        if actual.get(name.casefold()) != (name, digest):
            raise ValueError(f"Restoration differs from original input at {name}")
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["a4000", "restore"])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--bundle", type=Path, default=Path(__file__).resolve().parents[2] / "production/SD_BOOT_REVIEW")
    parser.add_argument("--rom", help="Optional private ROM path already present on the input FAT volume")
    parser.add_argument("--implementation",type=Path,help="Efinity output run for this board and logic")
    args = parser.parse_args()
    source, out = args.source.resolve(), args.output.resolve()
    if out.exists() or out == source or source in out.parents:
        raise SystemExit("Choose a new output directory outside the input tree")
    if args.mode == "restore" and (args.rom or args.implementation):
        raise SystemExit("--rom is available only for the a4000 profile")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        tree = Path(temp) / "tree"
        tree.mkdir()
        copy_input(source, tree)
        count = activate(tree, args.bundle, args.rom,args.implementation) if args.mode == "a4000" else restore(tree)
        hashes(tree)
        tree.rename(out)
    print(json.dumps({"profile": args.mode, "preserved_source_files": count, "output": str(out)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
