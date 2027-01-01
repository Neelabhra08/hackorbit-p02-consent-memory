"""Command-line entry point for the default report or one JSON case."""
import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from hackorbit.case_protocol import CaseFormatError, invalid_result, load_case, result_json
from hackorbit.http_json_model import HttpJsonModel
from hackorbit.model_protocol import ModelAdapterError

from .cases import RESULT_SCHEMA, SCHEMA, run_case
from .evaluate import main as report_main


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m hackorbit.p02_consent")
    parser.add_argument("--input", type=Path, help="read one hackorbit.p02/v1 JSON case")
    parser.add_argument(
        "--http-model",
        action="store_true",
        help="use HACKORBIT_LLM_ENDPOINT/MODEL/API_KEY with --input",
    )
    args = parser.parse_args(argv)
    if args.http_model and args.input is None:
        parser.error("--http-model requires --input")
    composer = None
    if args.http_model:
        try:
            composer = HttpJsonModel.from_environment()
        except ModelAdapterError as error:
            parser.error(str(error))
    if args.input is None:
        report_main()
        return 0
    case_id = ""
    try:
        case = load_case(args.input, SCHEMA)
        case_id = case.case_id
        result = run_case(case, composer=composer)
    except (CaseFormatError, OSError) as error:
        result = invalid_result(RESULT_SCHEMA, case_id, error)
    sys.stdout.write(result_json(result))
    return 0 if result.status == "ok" else 2
