from pathlib import Path

path = Path("client/src/App.jsx")
text = path.read_text(encoding="utf-8")

# Check for common mojibake patterns using Unicode escapes.
patterns = {
    "Corrupted emoji": "\u00f0\u0178",
    "Corrupted em dash": "\u00e2\u20ac\u201d",
    "Corrupted en dash": "\u00e2\u20ac\u201c",
    "Corrupted arrow": "\u00e2\u2020",
    "Corrupted plus": "\u00e2\u017e",
    "Corrupted multiplication sign": "\u00c3\u2014",
}

print("App.jsx encoding verification")
print("-" * 35)

for label, pattern in patterns.items():
    count = text.count(pattern)
    print(f"{label}: {count} occurrence(s)")

print("React component present:", "export default function App()" in text)
