from pathlib import Path

path = Path("client/src/App.jsx")
backup = Path("client/src/App.jsx.backup")

# Read the current file without changing it.
text = path.read_text(encoding="utf-8")

# Confirm the React component is present.
if "export default function App()" not in text:
    raise SystemExit("ERROR: React component not found. No changes made.")

# Create a safety backup of the current version before editing.
backup.write_text(text, encoding="utf-8")

# Map the corrupted strings to their intended characters.
replacements = {
    "ðŸ“¦": "\U0001F4E6",
    "ðŸ‘¤": "\U0001F464",
    "ðŸ“Š": "\U0001F4CA",
    "ðŸ“": "\U0001F4CB",
    "â†’": "\u2192",
    "âž•": "\u2795",
    "Ã—": "\u00D7",
    "â€”": "\u2014",
    "â€“": "\u2013",
}

updated = text
for old, new in replacements.items():
    updated = updated.replace(old, new)

# Report how many replacements were made.
if updated == text:
    print("No matching text was replaced. The file was not changed.")
else:
    # Write to a temporary file and validate before replacing App.jsx.
    temp = path.with_suffix(".jsx.tmp")
    temp.write_text(updated, encoding="utf-8")

    check = temp.read_text(encoding="utf-8")
    if "export default function App()" not in check:
        temp.unlink(missing_ok=True)
        raise SystemExit("ERROR: Validation failed. Original file preserved.")

    temp.replace(path)
    print("App.jsx repaired and saved as UTF-8.")
    print("Safety backup:", backup)

print("File size:", len(path.read_text(encoding="utf-8")), "characters")
