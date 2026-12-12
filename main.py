"""Instant noodles Yelp review entry for make.fun.

The review is modelled as its constituent beats -- a star rating, an
opening circumstance, the sequence of indignities the noodles endure,
and a closing verdict -- and composed into a single line at run time.
Keeping the beats separate makes the joke editable piece by piece
without touching the writing machinery, and lets validation check the
composed line (one line, within the character limit) rather than
trusting a pre-baked string.

Output contract, unchanged from the first version:
  * the composed review is written with no trailing newline;
  * the destination is the first positional argument if given, else
    the OUTPUT_PATH environment variable, else /output/entry.txt;
  * -h / --help prints usage and writes nothing.
"""

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MAX_ENTRY_CHARS = 199
DEFAULT_OUTPUT = Path("/output/entry.txt")
USAGE = "usage: main.py [OUTPUT_PATH]\n"


@dataclass(frozen=True)
class NoodleReview:
    """One Yelp-style review, told by the noodles about their cook."""

    stars: int
    opening: str
    incidents: tuple
    verdict: str

    def compose(self):
        """Join the beats into the single review line.

        The opening and each incident are comma-separated clauses of
        one sentence; the verdict stands as its own sentence.
        """
        clauses = ", ".join((self.opening, *self.incidents))
        return f"{self.stars} stars: {clauses}. {self.verdict}"


REVIEW = NoodleReview(
    stars=2,
    opening="third night running",
    incidents=(
        "he calls me 'emergency dinner'",
        "boils me in the unwashed mug",
        "eats me over the sink",
        "then blames me for his 9am assignment",
    ),
    verdict="Sir, I am noodles, not a life plan.",
)


def validate_entry(entry):
    """Return ``entry`` if it satisfies the bounty constraints."""
    if not entry.strip():
        raise ValueError("entry must not be blank")
    if "\n" in entry or "\r" in entry:
        raise ValueError("entry must be a single line")
    if len(entry) > MAX_ENTRY_CHARS:
        raise ValueError(
            f"entry is {len(entry)} characters; limit is {MAX_ENTRY_CHARS}"
        )
    return entry


def build_entry(review=REVIEW):
    """Compose and validate the review text ready to write."""
    return validate_entry(review.compose())


def resolve_output_path(argv, environ):
    """Pick the destination: positional argument beats OUTPUT_PATH."""
    if argv:
        return Path(argv[0])
    return Path(environ.get("OUTPUT_PATH") or DEFAULT_OUTPUT)


def write_entry(output_path, entry):
    """Write ``entry`` atomically, creating parent folders as needed.

    The text lands in a temporary file in the destination folder and
    is renamed over the target, so a reader never sees a half-written
    entry and a failed run leaves any previous entry untouched.
    """
    output_path = Path(output_path)
    folder = output_path.parent
    folder.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=folder, prefix=output_path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(entry)
        # mkstemp makes the file owner-only (0600); the grader reads
        # entry.txt as a different user, so make it world-readable
        # before the rename or the output counts as unreadable.
        os.chmod(temp_name, 0o644)
        os.replace(temp_name, output_path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def main(argv=None, environ=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in ("-h", "--help"):
        sys.stdout.write(USAGE)
        return
    target = resolve_output_path(args, os.environ if environ is None else environ)
    write_entry(target, build_entry())


if __name__ == "__main__":
    main()
