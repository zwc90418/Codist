"""Give offline fixtures private, normally inherited workspace permissions."""

import shutil
from pathlib import Path
from uuid import uuid4


class Scratch:
    def __init__(self) -> None:
        self.path = Path(__file__).resolve().parent / f"drw0065-test-{uuid4().hex}"
        self.path.mkdir()

    def cleanup(self) -> None:
        shutil.rmtree(self.path)
