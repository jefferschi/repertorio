"""Tons musicais aceitos no cadastro (maiores e menores, com sustenidos e bemóis)."""

# fmt: off
NOTAS = [
    "C", "C#", "Db", "D", "D#", "Eb", "E", "F", "F#",
    "Gb", "G", "G#", "Ab", "A", "A#", "Bb", "B",
]
# fmt: on

TONS_MAIORES = [(nota, nota) for nota in NOTAS]
TONS_MENORES = [(f"{nota}m", f"{nota}m") for nota in NOTAS]

TONS = [
    ("Maiores", TONS_MAIORES),
    ("Menores", TONS_MENORES),
]
