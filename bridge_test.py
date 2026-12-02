from pathlib import Path

PROJECT_DIR = Path(__file__).parent
COMMANDS_FILE = PROJECT_DIR / "emulator" / "commands.txt"
SCREENSHOTS_DIR = PROJECT_DIR / "artifacts" / "screenshots"

SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

# Formato: identificador | frames | botones
commands = [
    "1|120|Right,B",
    "2|30|Right",
    "3|30|-",
]

COMMANDS_FILE.write_text("\n".join(commands), encoding="utf-8")

print(f"{len(commands)} instructions sent.")
