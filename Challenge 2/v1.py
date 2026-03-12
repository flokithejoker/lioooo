import csv
import json
from itertools import combinations
from decimal import Decimal

def cents(x):
    return int(Decimal(x) * 100)

headers = list(csv.DictReader(open("Challenge 2/order_headers.csv")))
lines = list(csv.DictReader(open("Challenge 2/order_lines.csv")))

for line in lines:
    line["price"] = cents(line["price"])

result = []

for header in headers:
    total_price = cents(header["total_price"])
    total_lines = int(header["total_lines"])

    for combo in combinations(lines, total_lines):
        if sum(line["price"] for line in combo) == total_price:
            result.append({
                "id": int(header["id"]),
                "total_price": float(Decimal(total_price) / 100),
                "total_lines": total_lines,
                "order_lines": [
                    {
                        "description": line["description"],
                        "price": float(Decimal(line["price"]) / 100)
                    }
                    for line in combo
                ]
            })

            for line in combo:
                lines.remove(line)
            break

print(json.dumps(result, indent=2))
