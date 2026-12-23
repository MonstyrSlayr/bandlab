
import json
import requests
import soundfile as sf

from pathlib import Path
from urllib.parse import urlparse, unquote


def json_to_sfz(json_path, output_dir="output", sfz_name="instrument.sfz"):

    # Load JSON
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    instrument_name = data.get("name", "BandLabInstrument")
    samples = data.get("samples", [])

    if len(samples) == 0:
        return False

    # Prepare directories
    output_dir = Path(output_dir)
    samples_dir = output_dir / "samples"

    output_dir.mkdir(parents=True, exist_ok=True)
    samples_dir.mkdir(parents=True, exist_ok=True)

    # Instrument settings
    release_time = data.get("release")

    sfz_lines = [
        f"// Auto-generated SFZ for {instrument_name}",
        ""
    ]

    if release_time is not None:
        sfz_lines.append(f"<group> ampeg_release={release_time}")
    else:
        sfz_lines.append("<group>")

    # Reuse a session for HTTP requests
    with requests.Session() as session:

        session.headers.update({
            "User-Agent": "BandLab-SFZ-Converter/1.0"
        })

        for sample in samples:

            # Retrieve sample metadata
            midi_number = sample.get("midiNumber")

            if midi_number is None:
                print("Skipping sample: missing MIDI number")
                continue

            min_range = sample.get("minRange")
            max_range = sample.get("maxRange")

            if min_range is None:
                min_range = midi_number

            if max_range is None:
                max_range = midi_number

            # Validate MIDI ranges
            if not (0 <= min_range <= midi_number <= max_range <= 127):
                print(f"Skipping invalid MIDI range: {midi_number}")
                continue

            # Retrieve WAV URL
            wav_url = sample.get("urls", {}).get("wav")

            if not wav_url:
                print(f"Skipping MIDI {midi_number}: missing WAV URL")
                continue

            # Determine filename
            file_name = Path(
                unquote(urlparse(wav_url).path)
            ).name

            if not file_name:
                print(f"Skipping MIDI {midi_number}: invalid URL")
                continue

            wav_path = samples_dir / file_name

            # Download WAV if necessary
            if not wav_path.exists():

                print(f"Downloading {file_name}")

                try:
                    with session.get(
                        wav_url,
                        stream=True,
                        timeout=30
                    ) as response:

                        response.raise_for_status()

                        with open(wav_path, "wb") as wf:
                            for chunk in response.iter_content(
                                chunk_size=8192
                            ):
                                if chunk:
                                    wf.write(chunk)

                except requests.RequestException as e:
                    print(f"Failed to download {file_name}: {e}")

                    if wav_path.exists():
                        wav_path.unlink()

                    continue

            # Read WAV metadata
            try:
                info = sf.info(wav_path)
            except Exception as e:
                print(f"Invalid WAV file {file_name}: {e}")
                continue

            # Convert loop points from seconds to samples
            loop_start_sec = sample.get("loopStart")
            loop_end_sec = sample.get("loopEnd")

            loop_points = ""

            if loop_start_sec is not None and loop_end_sec is not None:

                loop_start = round(loop_start_sec * info.samplerate)
                loop_end = round(loop_end_sec * info.samplerate)

                # Validate loop points
                if (
                    0 <= loop_start < loop_end <= info.frames
                ):
                    loop_points = (
                        "loop_mode=loop_continuous "
                        f"loop_start={loop_start} "
                        f"loop_end={loop_end} "
                    )
                else:
                    print(f"Invalid loop points for {file_name}")

            # Generate SFZ region
            line = (
                f"<region> "
                f"sample=samples/{file_name} "
                f"key={midi_number} "
                f"lokey={min_range} "
                f"hikey={max_range} "
                f"{loop_points}"
            )

            sfz_lines.append(line)

    # Write SFZ file
    sfz_path = output_dir / sfz_name

    with open(sfz_path, "w", encoding="utf-8") as f:
        f.write("\n".join(sfz_lines))

    print(f"\nSFZ generated: {sfz_path}")

    return True

if __name__ == "__main__":
    # Example usage:
    json_to_sfz("oldData/drive-bass-v4-v4.json", output_dir="newInst/driveBass", sfz_name="driveBass.sfz")
