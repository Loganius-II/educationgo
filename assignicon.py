import io
import re
import time
from pathlib import Path

import requests
from PIL import Image
from ddgs import DDGS



# =========================
# SETTINGS
# =========================

STATIC_DIR = Path("static")
ICON_NAME = "icon.png"
ICON_SIZE = (512, 512)

# Set to True if you want to replace existing icons
OVERWRITE = False

# Wait between searches so we don't hammer the search engine
DELAY = 1.5


# =========================
# HELPERS
# =========================

def clean_game_name(folder_name):
    """
    Turns folder names like:
        mario-kart -> Mario Kart
        geometry_dash -> Geometry Dash
    """
    name = folder_name.replace("-", " ").replace("_", " ")
    name = re.sub(r"\s+", " ", name).strip()
    return name


def find_image_url(game_name):
    """Search DuckDuckGo for game artwork."""

    queries = [
        f"{game_name} game icon",
        f"{game_name} game logo",
        f"{game_name} game cover",
    ]

    try:
        with DDGS() as ddgs:
            for query in queries:
                try:
                    results = ddgs.images(
                        query=query,
                        safesearch="moderate",
                        max_results=10,
                    )

                    for result in results:
                        url = result.get("image")

                        if url:
                            return url

                except Exception as e:
                    print(f"    Search error: {e}")

    except Exception as e:
        print(f"    Could not start image search: {e}")

    return None



def download_image(url):
    """
    Download an image and return it as a PIL Image.
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120 Safari/537.36"
        )
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=15,
    )

    response.raise_for_status()

    image = Image.open(io.BytesIO(response.content))
    image.load()

    return image


def make_icon(image, output_path):
    """
    Resize/crop the image into a 512x512 PNG.
    """
    image = image.convert("RGB")

    # Crop the image to a square without stretching it
    width, height = image.size

    if width != height:
        size = min(width, height)

        left = (width - size) // 2
        top = (height - size) // 2

        image = image.crop(
            (left, top, left + size, top + size)
        )

    image = image.resize(
        ICON_SIZE,
        Image.Resampling.LANCZOS
    )

    image.save(
        output_path,
        "PNG",
        optimize=True
    )


# =========================
# MAIN
# =========================

def main():
    if not STATIC_DIR.exists():
        print(f"ERROR: Could not find {STATIC_DIR.resolve()}")
        return

    game_folders = [
        folder
        for folder in STATIC_DIR.iterdir()
        if folder.is_dir()
    ]

    print(f"Found {len(game_folders)} game folders.")
    print()

    successful = []
    skipped = []
    failed = []

    for number, folder in enumerate(game_folders, start=1):

        game_name = clean_game_name(folder.name)
        icon_path = folder / ICON_NAME

        print(
            f"[{number}/{len(game_folders)}] "
            f"{game_name}"
        )

        # Don't overwrite existing icons
        if icon_path.exists() and not OVERWRITE:
            print("  -> icon.png already exists, skipping.")
            skipped.append(game_name)
            continue

        print("  -> Searching for artwork...")

        image_url = find_image_url(game_name)

        if not image_url:
            print("  -> Could not find an image.")
            failed.append(game_name)
            continue

        print(f"  -> Found: {image_url}")

        try:
            image = download_image(image_url)

            make_icon(image, icon_path)

            print("  -> Saved icon.png")
            successful.append(game_name)

        except Exception as e:
            print(f"  -> Download failed: {e}")
            failed.append(game_name)

        print()

        time.sleep(DELAY)

    # =========================
    # SUMMARY
    # =========================

    print()
    print("=" * 50)
    print("DONE")
    print("=" * 50)

    print(f"Successful: {len(successful)}")
    print(f"Skipped:    {len(skipped)}")
    print(f"Failed:     {len(failed)}")

    if failed:
        print()
        print("Games that need manual attention:")

        for game in failed:
            print(f"  - {game}")


if __name__ == "__main__":
    main()
