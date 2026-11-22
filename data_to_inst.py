import csv
import requests

from pathlib import Path
from json_to_sfz import json_to_sfz


def process_csv(csv_path):
    output_root = Path("inst")
    output_root.mkdir(parents=True, exist_ok=True)

    with requests.Session() as session:

        with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:

            reader = csv.DictReader(f)

            if not {"output_name", "link"}.issubset(reader.fieldnames or []):
                raise ValueError("CSV must contain 'link' and 'output_name' columns")

            for row in reader:

                link = row["link"].strip()
                output_name = row["output_name"].strip()

                if not link or not output_name:
                    print("Skipping row with missing link or output_name")
                    continue

                output_dir = output_root / output_name
                output_dir.mkdir(parents=True, exist_ok=True)

                json_path = output_dir / "instrument.json"

                print(f"\nProcessing: {output_name}")

                try:
                    # Download instrument JSON
                    response = session.get(link, timeout=30)
                    response.raise_for_status()

                    # Validate JSON before saving
                    response.json()

                    with open(json_path, "w", encoding="utf-8") as jf:
                        jf.write(response.text)

                    # Convert JSON to SFZ
                    json_to_sfz(
                        json_path=json_path,
                        output_dir=output_dir,
                        sfz_name=f"{output_name}.sfz"
                    )

                    print(f"Finished: {output_name}")

                except (requests.RequestException, ValueError) as e:
                    print(f"Failed: {output_name}: {e}")

                except Exception as e:
                    print(f"Conversion error for {output_name}: {e}")


if __name__ == "__main__":
    process_csv("./instruments.csv")
