import base64
import logging
import subprocess
import os
import signal
import sys

from flask import Flask, render_template, request
from ltlf2dfa.parser.ltlf import LTLfParser
from ltlf2dfa.parser.ppltl import PPLTLParser

app = Flask(__name__)

logger = logging.getLogger(__name__)

FUTURE_OPS = {"X", "F", "U", "G", "W", "R"}
PAST_OPS = {"Y", "O", "S", "H", "W", "P"}

MAX_FORMULA_LENGTH = 1000
GRAPHVIZ_TIMEOUT = 10


CONVERSION_TIMEOUT = 30


def convert_formula(formula_string, formula_type):
    """Run MONA conversion in an isolated process group."""
    process = subprocess.Popen(
        [sys.executable, "-m", "conversion_worker", formula_type],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(
            input=formula_string,
            timeout=CONVERSION_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        logger.warning("MONA conversion exceeded %s seconds", CONVERSION_TIMEOUT)
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise

    if process.returncode != 0:
        logger.error("MONA conversion failed: %s", stderr.strip())
        raise RuntimeError("Automaton conversion failed")

    if not stdout.strip():
        raise RuntimeError("MONA returned an empty automaton")

    return stdout


def render_svg(dot_source):
    """Render a DOT graph to SVG without temporary files."""
    result = subprocess.run(
        ["dot", "-Tsvg"],
        input=dot_source,
        text=True,
        capture_output=True,
        timeout=GRAPHVIZ_TIMEOUT,
        check=True,
    )
    return base64.b64encode(
        result.stdout.encode("utf-8")
    ).decode("ascii")


def error_response(message):
    """Render an error using the existing templates."""
    template = "dfa.html" if request.form.get("exampleCheck1") else "index.html"
    return render_template(template, error=message)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/ltlf_syntax")
def ltlf_syntax():
    return render_template("ltlf_syntax.html")


@app.route("/pltlf_syntax")
def pltlf_syntax():
    return render_template("pltlf_syntax.html")


@app.route("/dfa", methods=["POST"])
def dfa():
    formula_string = request.form.get("inputFormula", "").strip()

    if not formula_string:
        return error_response("Please enter a formula.")

    if len(formula_string) > MAX_FORMULA_LENGTH:
        return error_response("Formula is too long.")

    # Preserve the original LTLf/PPLTL selection logic.
    uppercase_ops = {c for c in formula_string if c.isupper()}

    if uppercase_ops.issubset(FUTURE_OPS):
        parser = LTLfParser()
    elif uppercase_ops.issubset(PAST_OPS):
        parser = PPLTLParser()
    else:
        return error_response("Unsupported or mixed temporal operators.")

    try:
        formula = parser(formula_string)
    except Exception:
        return error_response("Invalid formula syntax.")

    try:
        formula_type = "ltlf" if isinstance(parser, LTLfParser) else "ppltl"
        dot_source = convert_formula(formula_string, formula_type)
        dot_source = str(dot_source).replace(
            ' size = "7.5,10.5";', ""
        ).replace("rankdir = LR", "rankdir = TB")

        svg_base64 = render_svg(dot_source)

    except subprocess.TimeoutExpired:
        logger.warning("Conversion or Graphviz execution timed out")
        return error_response("Automaton generation timed out.")

    except (subprocess.CalledProcessError, OSError):
        logger.exception("Automaton generation process failed")
        return error_response("Unable to generate the automaton.")

    except Exception:
        logger.exception("Automaton conversion failed")
        return error_response("Unable to convert the formula.")

    return render_template(
        "dfa.html",
        formula=formula,
        output=svg_base64,
    )


if __name__ == "__main__":
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
