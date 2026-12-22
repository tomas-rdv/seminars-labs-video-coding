"""Download Big Buck Bunny from Blender's official archive into media/."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve
from zipfile import ZipFile
from shutil import copyfileobj

URL = ("https://download.blender.org/peach/bigbuckbunny_movies/"
       "BigBuckBunny_320x180.mp4.zip")
DEST = Path(__file__).resolve().parents[1] / "practice1" / "media" / "bbb.mp4"

if __name__ == "__main__":
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        archive = Path(directory) / "bbb.zip"
        urlretrieve(URL, archive)
        with ZipFile(archive) as zipped:
            with zipped.open("BigBuckBunny_320x180.mp4") as source:
                with DEST.open("wb") as target:
                    copyfileobj(source, target)
    print(f"Downloaded {DEST.name} ({DEST.stat().st_size} bytes)")
