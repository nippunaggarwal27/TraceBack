from tempfile import TemporaryDirectory
from main import TraceBack, StorageManager
import csv
from pathlib import Path

with TemporaryDirectory() as temp:
    app = TraceBack(StorageManager(temp))

    app.signup("demo", "DemoPass123")
    app.login("demo", "DemoPass123")

    lost = app.register(
        "lost", "wallet", "black", "library", "black leather wallet"
    )

    found_items = [
        ("wallet", "black", "library", "black leather wallet"),
        ("wallet", "black", "library", "black wallet"),
        ("wallet", "black", "cafeteria", "black wallet"),
        ("wallet", "brown", "library", "brown wallet"),
        ("wallet", "brown", "hostel", "brown pouch"),
        ("bottle", "black", "library", "black bottle")
    ]

    results = []

    for category, color, location, description in found_items:
        item = app.register(
            "found", category, color, location, description
        )

        score = app.engine.score(lost, item)
        accepted = score >= 50

        results.append((
            item.id, category, color, location,
            description, score, accepted
        ))

    file_path = Path(__file__).with_name("sample_scores.csv")

    with file_path.open("w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "id", "category", "color", "location",
            "description", "score", "accepted"
        ])

        writer.writerows(results)

    print("\nRanked Matching Results:")

    for score, item in app.matches(lost.id):
        print(f"Item ID: {item.id} | Match Score: {score}%")

    average = sum(row[5] for row in results) / len(results)

    print(f"\nAverage Matching Score: {average:.2f}%")

    print("\nProject Dashboard:")
    app.show_dashboard()
