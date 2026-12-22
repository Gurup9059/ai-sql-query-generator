
import argparse
import json
import math
import sqlite3
import time
from pathlib import Path

import sqlglot
from sqlglot import exp

try:
    from .baseline_generator import generate_sql, correct_sql
except ImportError:
    from baseline_generator import generate_sql, correct_sql


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

BENCHMARK = ROOT / "benchmark" / "bird_benchmark_100.json"

DB_ROOT = (
    ROOT
    / "benchmark"
    / "bird_package"
    / "minidev"
    / "MINIDEV"
    / "dev_databases"
)

RESULTS = ROOT / "benchmark" / "results"

TIMEOUT_SECONDS = 10
FLOAT_TOLERANCE = 1e-6


# --------------------------------------------------
# SQL CLEANING
# --------------------------------------------------

def clean_sql(sql):
    """Remove Markdown code fences and trailing semicolons."""

    if not isinstance(sql, str):
        raise ValueError("SQL must be a string")

    sql = sql.strip()

    if sql.startswith("```"):
        lines = sql.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        sql = "\n".join(lines).strip()

    return sql.rstrip(";").strip()


# --------------------------------------------------
# SQLGLOT READ-ONLY VALIDATION
# --------------------------------------------------

def validate_readonly_sql(sql):
    """
    Allow one SELECT, WITH or SELECT set-operation query.
    Reject malformed SQL and non-query statements.
    """

    sql = clean_sql(sql)

    if not sql:
        raise ValueError("Generated SQL is empty")

    statements = sqlglot.parse(sql, read="sqlite")

    valid_statements = [
        statement
        for statement in statements
        if statement is not None
    ]

    if len(valid_statements) != 1:
        raise ValueError("Only one SQL statement is allowed")

    parsed = valid_statements[0]

    if not isinstance(parsed, exp.Query):
        raise ValueError("Only SELECT or WITH queries are allowed")

    forbidden_nodes = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Drop,
        exp.Create,
        exp.Alter,
        exp.Command,
    )

    for node in parsed.walk():
        if isinstance(node, forbidden_nodes):
            raise ValueError(
                f"Forbidden SQL operation: {type(node).__name__}"
            )

    return True


# --------------------------------------------------
# RESULT COMPARISON
# --------------------------------------------------

def values_match(value1, value2):
    """Compare values with floating-point tolerance."""

    if (
        isinstance(value1, (int, float))
        and not isinstance(value1, bool)
        and isinstance(value2, (int, float))
        and not isinstance(value2, bool)
    ):
        return math.isclose(
            float(value1),
            float(value2),
            rel_tol=FLOAT_TOLERANCE,
            abs_tol=FLOAT_TOLERANCE,
        )

    return value1 == value2


def rows_match(row1, row2):
    """Compare two result rows."""

    if len(row1) != len(row2):
        return False

    return all(
        values_match(value1, value2)
        for value1, value2 in zip(row1, row2)
    )


def results_match(gold_rows, predicted_rows):
    """
    Compare results without depending on row order.
    Preserve duplicate rows and support float tolerance.
    """

    if len(gold_rows) != len(predicted_rows):
        return False

    unmatched_rows = list(predicted_rows)

    for gold_row in gold_rows:
        matched_index = None

        for index, predicted_row in enumerate(unmatched_rows):
            if rows_match(gold_row, predicted_row):
                matched_index = index
                break

        if matched_index is None:
            return False

        unmatched_rows.pop(matched_index)

    return len(unmatched_rows) == 0


# --------------------------------------------------
# SQLITE READ-ONLY AUTHORIZER
# --------------------------------------------------

def authorizer(action, arg1, arg2, database, trigger):
    """Allow only read-only SQLite operations."""

    allowed = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    }

    if action not in allowed:
        return sqlite3.SQLITE_DENY

    if action == sqlite3.SQLITE_FUNCTION:
        function_name = (arg2 or arg1 or "").lower()

        if function_name == "load_extension":
            return sqlite3.SQLITE_DENY

    return sqlite3.SQLITE_OK


# --------------------------------------------------
# READ-ONLY SQL EXECUTION
# --------------------------------------------------

def execute_readonly(db_path, sql):
    """
    Validate and execute SQL using read-only SQLite.
    Apply an authorizer and a query execution timeout.
    """

    sql = clean_sql(sql)

    validate_readonly_sql(sql)

    uri = db_path.resolve().as_uri() + "?mode=ro"

    with sqlite3.connect(uri, uri=True) as conn:
        conn.set_authorizer(authorizer)

        start = time.perf_counter()

        conn.set_progress_handler(
            lambda: (
                1
                if time.perf_counter() - start > TIMEOUT_SECONDS
                else 0
            ),
            1000,
        )

        cursor = conn.execute(sql)
        rows = cursor.fetchall()

    return rows


# --------------------------------------------------
# GENERATE, VALIDATE, EXECUTE AND SELF-CORRECT
# --------------------------------------------------

def evaluate_generated_sql(
    db_path,
    question,
    db_id,
    evidence,
    initial_sql,
):
    """
    Try the original SQL first.

    If SQL validation or execution fails, ask Gemini
    to correct the SQL exactly once.
    """

    initial_validation = False
    final_validation = False

    correction_attempted = False
    correction_success = False

    correction_time = 0.0

    initial_error = None
    correction_error = None

    # FIRST ATTEMPT

    try:
        validate_readonly_sql(initial_sql)
        initial_validation = True
        final_validation = True

        predicted_rows = execute_readonly(
            db_path,
            initial_sql,
        )

        return {
            "final_sql": initial_sql,
            "predicted_rows": predicted_rows,
            "initial_validation": initial_validation,
            "final_validation": final_validation,
            "correction_attempted": correction_attempted,
            "correction_success": correction_success,
            "correction_time": correction_time,
            "initial_error": initial_error,
            "correction_error": correction_error,
        }

    except Exception as exc:
        initial_error = f"{type(exc).__name__}: {exc}"

        print("Initial SQL failed:", initial_error)

    # ONE SELF-CORRECTION ATTEMPT

    correction_attempted = True

    print("Self-correction: attempting one repair...")

    correction_start = time.perf_counter()

    try:
        corrected_sql = correct_sql(
            question=question,
            db_id=db_id,
            evidence=evidence,
            previous_sql=initial_sql,
            error=initial_error,
        )

        correction_time = time.perf_counter() - correction_start

        corrected_sql = clean_sql(corrected_sql)

        print("Corrected SQL:", corrected_sql)

        validate_readonly_sql(corrected_sql)
        final_validation = True

        print("Corrected SQL validation: PASSED")

        predicted_rows = execute_readonly(
            db_path,
            corrected_sql,
        )

        correction_success = True

        print("Self-correction execution: SUCCESS")

        return {
            "final_sql": corrected_sql,
            "predicted_rows": predicted_rows,
            "initial_validation": initial_validation,
            "final_validation": final_validation,
            "correction_attempted": correction_attempted,
            "correction_success": correction_success,
            "correction_time": correction_time,
            "initial_error": initial_error,
            "correction_error": correction_error,
        }

    except Exception as exc:
        if correction_time == 0.0:
            correction_time = time.perf_counter() - correction_start

        correction_error = f"{type(exc).__name__}: {exc}"

        print("Self-correction failed:", correction_error)

        return {
            "final_sql": initial_sql,
            "predicted_rows": None,
            "initial_validation": initial_validation,
            "final_validation": final_validation,
            "correction_attempted": correction_attempted,
            "correction_success": correction_success,
            "correction_time": correction_time,
            "initial_error": initial_error,
            "correction_error": correction_error,
        }


# --------------------------------------------------
# MAIN BENCHMARK
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--output",
        type=str,
        default="baseline_100_self_correction.json",
    )

    parser.add_argument(
        "--db",
        type=str,
        default=None,
        help="Evaluate only questions from the specified database",
    )
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="Path to a custom benchmark JSON file",
    )

    args = parser.parse_args()

    if args.limit <= 0:
        parser.error("--limit must be greater than zero")

    input_file = Path(args.input) if args.input else BENCHMARK

    if not input_file.is_absolute():
        input_file = ROOT / input_file

    with open(input_file, encoding="utf-8") as f:
        questions = json.load(f)

    # FILTER BY DATABASE WHEN REQUESTED

    if args.db:
        questions = [
            q for q in questions
            if q["db_id"] == args.db
        ]
    else:
        questions = questions[:args.limit]

    if not questions:
        parser.error(
            f"No benchmark questions found for database: {args.db}"
        )

    RESULTS.mkdir(parents=True, exist_ok=True)

    output_file = RESULTS / args.output

    results = []

    for index, item in enumerate(questions, 1):

        question_id = item["question_id"]
        db_id = item["db_id"]
        question = item["question"]
        evidence = item.get("evidence", "")
        gold_sql = item["SQL"]

        print(
            f"\n[{index}/{len(questions)}] "
            f"Question {question_id} | {db_id}"
        )

        record = {
            "question_id": question_id,
            "db_id": db_id,
            "difficulty": item["difficulty"],
            "question": question,
            "gold_sql": gold_sql,

            "generated_sql": None,
            "corrected_sql": None,
            "final_sql": None,

            "generation_time_seconds": None,
            "correction_time_seconds": None,

            "gold_execution_success": False,

            "initial_sqlglot_validation": False,
            "sqlglot_validation": False,

            "self_correction_attempted": False,
            "self_correction_success": False,

            "execution_success": False,
            "execution_accuracy": False,

            "initial_error": None,
            "correction_error": None,
            "error": None,
        }

        try:

            # FIND DATABASE

            db_matches = list(
                DB_ROOT.rglob(f"{db_id}.sqlite")
            )

            if len(db_matches) != 1:
                raise FileNotFoundError(
                    f"Expected one database for {db_id}, "
                    f"found {len(db_matches)}"
                )

            db_path = db_matches[0]

            # GENERATE ORIGINAL SQL

            generation_start = time.perf_counter()

            generated_sql = generate_sql(
                question,
                db_id,
                evidence,
            )

            generation_time = (
                time.perf_counter() - generation_start
            )

            record["generated_sql"] = generated_sql

            record["generation_time_seconds"] = round(
                generation_time,
                3,
            )

            # EXECUTE GOLD SQL

            gold_rows = execute_readonly(
                db_path,
                gold_sql,
            )

            record["gold_execution_success"] = True

            print("Gold SQL executed successfully.")

            # EVALUATE GENERATED SQL

            evaluation = evaluate_generated_sql(
                db_path=db_path,
                question=question,
                db_id=db_id,
                evidence=evidence,
                initial_sql=generated_sql,
            )

            record["initial_sqlglot_validation"] = (
                evaluation["initial_validation"]
            )

            record["sqlglot_validation"] = (
                evaluation["final_validation"]
            )

            record["self_correction_attempted"] = (
                evaluation["correction_attempted"]
            )

            record["self_correction_success"] = (
                evaluation["correction_success"]
            )

            record["correction_time_seconds"] = round(
                evaluation["correction_time"],
                3,
            )

            record["initial_error"] = (
                evaluation["initial_error"]
            )

            record["correction_error"] = (
                evaluation["correction_error"]
            )

            record["final_sql"] = evaluation["final_sql"]

            if evaluation["correction_attempted"]:
                record["corrected_sql"] = (
                    evaluation["final_sql"]
                    if evaluation["correction_success"]
                    else None
                )

            predicted_rows = evaluation["predicted_rows"]

            # FINAL EXECUTION RESULT

            if predicted_rows is not None:

                record["execution_success"] = True

                record["execution_accuracy"] = results_match(
                    gold_rows,
                    predicted_rows,
                )

                print(
                    "Generation time:",
                    record["generation_time_seconds"],
                    "seconds",
                )

                print(
                    "Correction attempted:",
                    record["self_correction_attempted"],
                )

                print(
                    "Correction successful:",
                    record["self_correction_success"],
                )

                print("Gold rows:", len(gold_rows))

                print("Generated rows:", len(predicted_rows))

                print(
                    "Execution accuracy:",
                    record["execution_accuracy"],
                )

                print("Final SQL:", record["final_sql"])

            else:

                record["error"] = (
                    evaluation["correction_error"]
                    or evaluation["initial_error"]
                )

        except Exception as exc:

            record["error"] = (
                f"{type(exc).__name__}: {exc}"
            )

            print("ERROR:", record["error"])

        results.append(record)

        # SAVE PROGRESS AFTER EVERY QUESTION

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(
                results,
                f,
                indent=2,
                ensure_ascii=False,
            )

    # FINAL SUMMARY

    attempted = len(results)

    gold_executed = sum(
        r["gold_execution_success"]
        for r in results
    )

    validated = sum(
        r["sqlglot_validation"]
        for r in results
    )

    executed = sum(
        r["execution_success"]
        for r in results
    )

    correct = sum(
        r["execution_accuracy"]
        for r in results
    )

    correction_attempts = sum(
        r["self_correction_attempted"]
        for r in results
    )

    correction_successes = sum(
        r["self_correction_success"]
        for r in results
    )

    print("\n========== BENCHMARK SUMMARY ==========")

    print("Questions attempted:", attempted)

    print("Gold SQL executed:", gold_executed)

    print("Final SQLGlot validations passed:", validated)

    print("Generated SQL successfully executed:", executed)

    print("Correct results:", correct)

    print("Self-correction attempts:", correction_attempts)

    print("Self-correction executions successful:", correction_successes)

    if attempted:
        accuracy = correct / attempted * 100

        print(
            "Execution accuracy:",
            f"{accuracy:.2f}%",
        )

    if correction_attempts:
        correction_rate = (
            correction_successes / correction_attempts * 100
        )

        print(
            "Correction execution success rate:",
            f"{correction_rate:.2f}%",
        )

    print("Results saved:", output_file)


if __name__ == "__main__":
    main()
