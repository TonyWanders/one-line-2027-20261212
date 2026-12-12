"""One Line for 2027: Bitcoin and AI entry for make.fun.

The prediction is modelled as its constituent claims -- a hedged price
call, a checkable share-of-payments call, and the reason behind both --
and composed into a single line at run time. Keeping the claims
separate makes each one editable on its own, and lets validation check
the composed line (one line, within the character limit) rather than
trusting a pre-baked string.

Output contract:
  * the composed line is written with no trailing newline;
  * the destination is the first positional argument if given, else
    the OUTPUT_PATH environment variable, else /output/entry.txt;
  * -h / --help prints usage and writes nothing.
"""

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MAX_ENTRY_CHARS = 200
DEFAULT_OUTPUT = Path("/output/entry.txt")
USAGE = "usage: main.py [OUTPUT_PATH]\n"


@dataclass(frozen=True)
class Prediction:
    """One honest, checkable forecast for Bitcoin and AI agents."""

    price_call: str
    payments_call: str
    reason: str

    def compose(self):
        """Join the claims into the single prediction line.

        The price and payments calls form one contrasted sentence;
        the reason follows after a colon as its own clause.
        """
        return f"{self.price_call}, but {self.payments_call}: {self.reason}"


PREDICTION = Prediction(
    price_call="In 2027 Bitcoin probably tops $150,000",
    payments_call="fewer than 1 in 10 AI-agent payments will be in BTC",
    reason=(
        "agents will spend stablecoins and treat Bitcoin as a vault, "
        "not a wallet."
    ),
)


def _reject_control_chars(text, label):
    """Reject tabs and other control characters in ``text``."""
    for char in text:
        if ord(char) < 32 or ord(char) == 127:
            raise ValueError(
                f"{label} must not contain tabs or control characters"
            )


def validate_entry(entry):
    """Return ``entry`` if it satisfies the bounty constraints."""
    if not entry.strip():
        raise ValueError("entry must not be blank")
    if entry != entry.strip():
        raise ValueError("entry must not have leading or trailing whitespace")
    # Covers "\n" and "\r" too: the entry really is one clean line.
    _reject_control_chars(entry, "entry")
    if "  " in entry:
        raise ValueError("entry must not contain consecutive spaces")
    if len(entry) > MAX_ENTRY_CHARS:
        raise ValueError(
            f"entry is {len(entry)} characters; limit is {MAX_ENTRY_CHARS}"
        )
    return entry


def build_entry(prediction=PREDICTION):
    """Compose and validate the prediction ready to write.

    Each claim is checked on its own first, so a blank or padded
    claim fails with its own name instead of surfacing only as a
    malformed composed line.
    """
    for label in ("price_call", "payments_call", "reason"):
        claim = getattr(prediction, label)
        if not claim.strip():
            raise ValueError(f"{label} must not be blank")
        if claim != claim.strip():
            raise ValueError(
                f"{label} must not have leading or trailing whitespace"
            )
        _reject_control_chars(claim, label)
    return validate_entry(prediction.compose())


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
        # mkstemp creates mode 0600; the grader reads entry.txt as
        # another user, so make it world-readable before the rename.
        os.chmod(temp_name, 0o644)
        os.replace(temp_name, output_path)
        os.chmod(output_path, 0o644)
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
