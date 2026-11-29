"""Run a single LTLf/PPLTL conversion in an isolated process."""

import importlib
import subprocess
import sys
import tempfile

from ltlf2dfa.parser.ltlf import LTLfParser
from ltlf2dfa.parser.ppltl import PPLTLParser

MONA_TIMEOUT = 25


def main():
    formula_type = sys.argv[1]
    formula_string = sys.stdin.read()

    # Import the backend module, not the installed package directory.
    backend = importlib.import_module("ltlf2dfa.ltlf2dfa")

    # Every conversion gets its own MONA input file.
    with tempfile.TemporaryDirectory(prefix="ltlf2dfa-") as workdir:
        backend.PACKAGE_DIR = workdir

        def invoke_mona():
            result = subprocess.run(
                ["mona", "-q", "-u", "-w", f"{workdir}/automa.mona"],
                capture_output=True,
                text=True,
                timeout=MONA_TIMEOUT,
                check=True,
            )
            return result.stdout.strip()

        # Override only inside this short-lived worker.
        backend.invoke_mona = invoke_mona

        if formula_type == "ltlf":
            formula = LTLfParser()(formula_string)
        elif formula_type == "ppltl":
            formula = PPLTLParser()(formula_string)
        else:
            raise ValueError("Unsupported formula type")

        dot = formula.to_dfa()
        sys.stdout.write(dot)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(
            f"Conversion failed: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        sys.exit(1)
