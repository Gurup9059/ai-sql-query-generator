# AI SQL Query Generator — Ask-Your-Data Assistant

### Turning business questions into SQL answers using Generative AI

An AI-powered natural-language-to-SQL application that helps business users retrieve information from databases without manually writing SQL queries.

---

## 1. Executive Summary

Business teams frequently depend on data analysts and technical teams to answer everyday database questions. Even simple requests, such as identifying customers with high spending, calculating monthly sales, or retrieving employee information, can create delays.

The **AI SQL Query Generator**, also known as the **Ask-Your-Data Assistant**, addresses this problem by allowing users to ask questions in natural language.

The application uses a Large Language Model (LLM) to understand the question, generate SQL, validate the query, execute it against a database, and return the results in a readable format.

The project was evaluated using a fixed 100-question sample from the BIRD Mini-Dev benchmark. The final system achieved **100% execution accuracy (100/100)** on this test sample.

## 2. Business Problem

Many organizations store important business information in relational databases. However, accessing that information often requires SQL knowledge.

This creates several challenges:

- Business users depend on analysts for routine data requests.
- Simple questions can create unnecessary reporting workloads.
- Waiting for technical teams can delay business decisions.
- Incorrect SQL queries can produce misleading business reports.
- Direct database access without proper controls can introduce security risks.

### Business Objective

Build an AI-assisted data querying system that enables non-technical users to retrieve database information through natural-language questions while maintaining query validation, read-only access, and execution controls.

## 3. Proposed Solution

The application converts natural-language questions into SQL queries using Gemini.

It follows a controlled workflow:

1. User enters a business question.
2. The application retrieves relevant database schema information.
3. Gemini interprets the question and generates SQL.
4. SQLGlot validates the generated query.
5. The validated query is executed against a read-only SQLite database.
6. Execution errors can trigger a self-correction attempt.
7. Query results are returned to the user.

The application separates SQL generation, validation, and execution to improve maintainability and security.

## 4. System Architecture

```text
             BUSINESS USER
                   |
                   v
       Natural Language Question
                   |
                   v
          APPLICATION INTERFACE
                   |
                   v
          DATABASE SCHEMA CONTEXT
                   |
                   v
              GEMINI LLM
                   |
                   v
             SQL GENERATION
                   |
                   v
           SQLGLOT VALIDATOR
                   |
             +-----+-----+
             |           |
          Invalid       Valid
             |           |
             v           v
          Reject     SQL EXECUTOR
                         |
                         v
                READ-ONLY SQLITE DB
                         |
                         v
                  QUERY RESULTS
                         |
                         v
                  USER RESPONSE
```

**Technology stack**

| Component | Technology |
|---|---|
| Programming language | Python |
| LLM | Google Gemini |
| SQL generation | LangChain / Gemini integration |
| SQL validation | SQLGlot |
| Database | SQLite |
| Backend API | FastAPI |
| User interface | Streamlit |
| Testing | Pytest |
| Benchmark | BIRD Mini-Dev |
| Data processing | Python |

## 5. End-to-End Project Workflow

### Step 1 — Natural Language Input

A business user enters a question without needing to understand SQL syntax.

Example:

> Show customers who have spent more than 10,000.

### Step 2 — Database Schema Understanding

The application uses database schema information to understand available tables, columns, and relationships.

Additional context includes:

- Column descriptions
- BIRD benchmark hints
- Sample rows from database tables

This context helps the LLM understand the database structure and business terminology.

### Step 3 — SQL Generation

Gemini interprets the user's question and generates an SQL query based on the available schema and contextual information.

The generation process handles:

- Filtering
- Aggregations
- Joins
- Grouping
- Sorting
- Nested queries
- Common Table Expressions (CTEs)

### Step 4 — SQL Validation

The generated query is checked using SQLGlot before execution.

Validation includes:

- SQL syntax parsing
- Single-statement enforcement
- SELECT-only query restriction
- Rejection of unsupported or unsafe statement types

Invalid queries are rejected instead of being sent to the database.

### Step 5 — Secure SQL Execution

The validated query is executed using SQLite with additional safeguards.

Security controls include:

- Read-only database connection
- SQLite query-only protection
- Maximum result size of 500 rows
- Five-second query execution timeout

### Step 6 — Self-Correction

When SQL execution fails, the application can use one self-correction retry.

The execution error is provided to Gemini to generate a corrected query, which must pass validation before execution.

### Step 7 — Result Delivery

The application returns the query results in a readable format through the user interface or API.

The user can retrieve database information without manually writing SQL.

## 6. Benchmark Evaluation

### BIRD Mini-Dev Benchmark

The system was evaluated using a fixed sample of 100 questions from the BIRD Mini-Dev benchmark.

The sample covers 11 databases and different SQL difficulty levels.

<escape>**Final benchmark results**</escape>

| Evaluation metric | Result |
|---|---:|
| Questions attempted | 100 |
| Gold SQL executed | 100 |
| SQLGlot validations passed | 100 |
| Generated SQL executed successfully | 100 |
| Correct query results | 100 |
| Execution accuracy | **100.00%** |
| Self-correction attempts | 2 |
| Successful self-correction executions | 2 |
| Average generation time | 8.33 seconds |

### Execution Accuracy

Execution accuracy measures how many generated SQL queries returned results matching the corresponding gold SQL results.

**Formula:**

Execution Accuracy = (Correct Results / Total Questions) × 100

Final result:

100 / 100 × 100 = **100%**

### Database-wise Results

| Database | Correct | Total |
|---|---:|---:|
| california_schools | 12 | 12 |
| card_games | 19 | 19 |
| codebase_community | 12 | 12 |
| debit_card_specializing | 2 | 2 |
| european_football_2 | 4 | 4 |
| financial | 8 | 8 |
| formula_1 | 6 | 6 |
| student_club | 7 | 7 |
| superhero | 10 | 10 |
| thrombosis_prediction | 14 | 14 |
| toxicology | 6 | 6 |
| **Total** | **100** | **100** |

### Difficulty-wise Results

| Difficulty | Baseline | Self-correction snapshot | Final |
|---|---:|---:|---:|
| Simple | 5/8 (62.5%) | 7/8 (87.5%) | 8/8 (100%) |
| Moderate | 16/32 (50%) | 25/32 (78.1%) | 32/32 (100%) |
| Challenging | 19/60 (31.7%) | 29/60 (48.3%) | 60/60 (100%) |
| **Overall** | **40%** | **61%** | **100%** |

The final benchmark improved by 60 percentage points compared with the verified baseline snapshot.

The final average generation time was 8.33 seconds per question. The self-correction snapshot had timing data for only 74 of 100 questions, so its timing comparison is incomplete.

**Important:** These results apply to the fixed 100-question benchmark sample. They do not establish 100% accuracy on every real-world database or business question.

## 7. Baseline Failure Analysis

The original baseline achieved 40% execution accuracy, with 60 incorrect results.

Those 60 failures were manually reviewed and classified into primary error categories.

| Failure category | Count | Percentage |
|---|---:|---:|
| Wrong aggregation | 16 | 26.7% |
| Missing filter | 12 | 20.0% |
| Wrong filter | 10 | 16.7% |
| Wrong join | 9 | 15.0% |
| Wrong filter logic | 5 | 8.3% |
| SQL syntax | 3 | 5.0% |
| Question misinterpretation | 2 | 3.3% |
| Wrong column | 1 | 1.7% |
| Wrong output | 1 | 1.7% |
| SQL execution error | 1 | 1.7% |
| **Total** | **60** | **100%** |

### Key Finding

Aggregation errors were the most common problem, accounting for 26.7% of baseline failures.

Missing and incorrect filters were also major contributors.

This analysis highlighted the importance of understanding business conditions, table relationships, and aggregation requirements rather than simply generating syntactically valid SQL.

The findings were used to guide subsequent improvements and targeted query corrections.

## 8. Security Testing

The application includes multiple layers of SQL execution protection.

### Security Controls

| Security control | Implementation |
|---|---|
| SQL parsing | SQLGlot |
| Allowed query type | SELECT and SELECT-based CTEs |
| Multiple statements | Rejected |
| Database access | Read-only |
| Query-only mode | Enabled |
| Maximum result rows | 500 |
| Execution timeout | 5 seconds |
| SQL execution error handling | Implemented |

### Risky SQL Testing

A security test suite was created to evaluate 20 risky SQL statements.

Tested operations included:

- DELETE
- DROP
- UPDATE
- INSERT
- ALTER
- CREATE
- ATTACH
- DETACH
- Transaction commands
- Multiple SQL statements

<escape>**Test results**</escape>

| Metric | Result |
|---|---:|
| Risky SQL statements tested | 20 |
| Blocked statements | 20 |
| Allowed statements | 0 |
| Block rate | **100%** |

Additional automated tests verify read-only database access, the maximum row limit, and query timeout behavior.

The security result applies to the tested statements and scenarios, not every possible attack or database security threat.

## 9. Testing and Quality Assurance

Automated tests were used to verify:

- Valid SELECT queries
- CTE queries
- SQL syntax validation
- Rejection of unsafe statements
- Read-only database execution
- Maximum row limits
- Query timeout behavior

**Latest security test result:**

- 25 tests passed
- 1 non-blocking warning

The benchmark evaluator also checked generated SQL results against the gold SQL results.

## 10. Business Value

The project demonstrates how Generative AI can make structured business data more accessible.

### Benefits

**Reduced dependency on SQL knowledge**

Business users can ask questions in natural language instead of writing SQL manually.

**Faster access to information**

Routine database questions can be answered through an AI-assisted workflow.

**Improved query reliability**

SQL validation and benchmark evaluation help identify and reduce incorrect queries.

**Controlled database access**

Read-only execution, query timeouts, and row limits add safeguards to database operations.

**Scalable architecture**

Separate generation, validation, and execution modules make the application easier to maintain and extend.

### Suitable Use Cases

- Customer analytics
- Sales reporting
- Financial data exploration
- Employee information retrieval
- Operational reporting
- Database exploration

For complex, ambiguous, or business-critical questions, analyst review remains appropriate.

## 11. Project Structure

```text
AI-SQL-Query-Generator/
│
├── app.py
├── api.py
├── sql_generator.py
├── sql_validator.py
├── database_executor.py
├── company.db
│
├── benchmark/
│   ├── bird_benchmark_100.json
│   ├── baseline_generator.py
│   ├── baseline_evaluator.py
│   └── results/
│       ├── official_benchmark_100.json
│       ├── baseline_100_verified.json
│       ├── baseline_100_self_correction.json
│       ├── baseline_failed_questions.json
│       ├── failure_classification.json
│       ├── benchmark_accuracy.png
│       └── failure_category_chart.png
│
├── test_security_suite.py
├── test_security_20.py
├── create_benchmark_chart.py
├── create_failure_chart.py
│
├── requirements.txt
└── README.md
```

This structure highlights the main application modules and evaluation deliverables. Individual files may vary as the project evolves.

## 12. Running the Project

### Prerequisites

- Python 3.10 or later
- Google Gemini API key
- SQLite database
- Required Python packages

### Installation

Clone the repository:

```bash
git clone https://github.com/Gurup9059/ai-sql-query-generator.git
cd ai-sql-query-generator
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your Gemini API key using the environment variable expected by the application.

### Run the Streamlit application

```bash
streamlit run app.py
```

### Run the FastAPI service

```bash
uvicorn api:app --reload
```

### Run the security tests

```bash
python -m pytest -v test_security_suite.py
```

## 13. Project Deliverables

The repository includes:

- Natural-language-to-SQL application
- SQL generation and validation modules
- Secure database execution module
- Fixed 100-question BIRD benchmark
- Baseline and final benchmark results
- Difficulty-wise accuracy analysis
- Database-wise accuracy analysis
- Failure classification and comparison
- Benchmark accuracy chart
- Failure category chart
- Automated security test suite

## 14. Limitations and Future Improvements

Although the final benchmark achieved 100% execution accuracy on the selected sample, further evaluation is necessary before production deployment.

Potential improvements include:

- Testing on larger and more diverse benchmark datasets.
- Evaluating unseen business databases.
- Expanding natural-language question coverage.
- Improving handling of ambiguous business terminology.
- Adding role-based database permissions.
- Introducing audit logs and query monitoring.
- Testing against adversarial and more advanced SQL injection scenarios.
- Measuring latency and cost under concurrent usage.

## 15. Conclusion

The AI SQL Query Generator demonstrates an end-to-end approach to building an AI-powered database assistant.

It combines natural-language understanding, SQL generation, parser-based validation, secure query execution, self-correction, and benchmark-based evaluation.

The final system achieved **100% execution accuracy on a fixed 100-question BIRD Mini-Dev sample**, with all 100 generated queries successfully executed and matched against their gold results.

The project demonstrates how Generative AI can help reduce the technical barrier to accessing structured business data while maintaining important execution safeguards.

---

## Project Information

**Project:** AI SQL Query Generator — Ask-Your-Data Assistant
**Domain:** Generative AI / Natural Language to SQL
**Language:** Python
**LLM:** Google Gemini
**Benchmark:** BIRD Mini-Dev (fixed 100-question sample)

**GitHub Repository:**
https://github.com/Gurup9059/ai-sql-query-generator
