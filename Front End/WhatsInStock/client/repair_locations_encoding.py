from pathlib import Path

path = Path("src/pages/Locations.jsx")
text = path.read_text(encoding="utf-8")

replacements = {
    "Ã—": "\u00D7",
    "â€”": "\u2014",
}

updated = text
for old, new in replacements.items():
    updated = updated.replace(old, new)

if updated == text:
    print("No matching encoding issues were found.")
else:
    path.write_text(updated, encoding="utf-8")
    print("Locations.jsx encoding repaired.")

print("File saved as UTF-8.")
