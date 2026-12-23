import requests
from pathlib import Path
import shutil
from json_to_sfz import json_to_sfz

def get_all():
    inst_count = 0

    output_root = Path("inst")

    if output_root.exists():
        shutil.rmtree(output_root)
    
    output_root.mkdir(parents=True, exist_ok=True)

    soundbanks_path = output_root / "soundbanks.json"

    with requests.Session() as session:
        response = session.get("https://www.bandlab.com/api/v4.3/soundbanks", timeout=30)
        response.raise_for_status()
        da_json = response.json()

        with open(soundbanks_path, "w", encoding="utf-8") as jf:
            jf.write(response.text)

        for soundbank in da_json["soundbanks"]:
            print(soundbank["name"])

            output_dir = output_root / soundbank["instrumentSlug"] / soundbank["slug"]
            json_path = output_dir / "instrument.json"
            preview_path = output_dir / "preview.wav"

            output_dir.mkdir(parents=True, exist_ok=True)

            # download json
            inst_response = session.get(soundbank["archive"]["wav"].rsplit('/', 1)[0].replace("https://static.bandlab.com/", "https://www.bandlab.com/api/"),
                                        timeout=30)
            inst_response.raise_for_status()
            inst_response.json()
            with open(json_path, "w", encoding="utf-8") as jf:
                jf.write(inst_response.text)

            # download preview
            prev_response = session.get(soundbank["preview"]["wav"],
                                        timeout=30, stream=True)
            prev_response.raise_for_status()
            with open(preview_path, "wb") as wf:
                for chunk in prev_response.iter_content(chunk_size=8192):
                    if chunk:
                        wf.write(chunk)

            result = json_to_sfz(
                json_path=json_path,
                output_dir=output_dir,
                sfz_name=f"{soundbank["name"]}.sfz"
            )

            if not result: # it is a premium sound
                shutil.rmtree(output_dir)
            else:
                inst_count += 1

            print(f"{inst_count} insts downloaded")

if __name__ == "__main__":
    get_all()
