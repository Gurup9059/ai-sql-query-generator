from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from sql_generator import generate_sql
from sql_validator import validate_sql
from database_executor import execute_sql


app = FastAPI(
    title="AI SQL Query Generator API",
    description="REST API for generating and executing safe SQL queries using AI",
    version="1.0.0"
)


class SQLRequest(BaseModel):
    question: str


class SQLResponse(BaseModel):
    question: str
    sql: str
    columns: list
    results: list


@app.get("/")
def home():
    return {
        "message": "AI SQL Query Generator API is running"
    }


@app.post("/generate-sql", response_model=SQLResponse)
def generate_sql_api(request: SQLRequest):

    try:

        # 1. Generate SQL using Gemini
        sql = generate_sql(request.question)

        # 2. Validate generated SQL
        is_valid, validation_result = validate_sql(sql)

        if not is_valid:

            raise HTTPException(
                status_code=400,
                detail=f"SQL validation failed: {validation_result}"
            )

        # validation_result contains the cleaned SQL
        safe_sql = validation_result

        # 3. Execute only validated SQL
        columns, results = execute_sql(safe_sql)

        # 4. Convert SQLite rows to JSON-compatible lists
        formatted_results = [
            list(row)
            for row in results
        ]

        # 5. Return response
        return {
            "question": request.question,
            "sql": safe_sql,
            "columns": columns,
            "results": formatted_results
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )