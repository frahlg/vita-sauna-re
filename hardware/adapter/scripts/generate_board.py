#!/usr/bin/env python3
"""Generate KiCad 9 schematic + PCB for the Vita 1 / M5Stack Dial adapter."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_sch import write_schematic, ROOT, PROJ
from gen_pcb import write_pcb


def main():
    placed = write_schematic()
    print("schematic", ROOT / ("%s.kicad_sch" % PROJ))
    write_pcb(placed)
    print("pcb", ROOT / ("%s.kicad_pcb" % PROJ))


if __name__ == "__main__":
    main()
