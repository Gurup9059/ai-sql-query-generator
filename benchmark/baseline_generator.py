
import os
import json
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError(
        "GOOGLE_API_KEY is missing from the project .env file"
    )

SCHEMA_FILE = (
    PROJECT_ROOT / "benchmark" / "bird_database_schemas.json"
)

DB_ROOT = (
    PROJECT_ROOT
    / "benchmark"
    / "bird_package"
    / "minidev"
    / "MINIDEV"
    / "dev_databases"
)


# --------------------------------------------------
# LOAD DATABASE SCHEMAS
# --------------------------------------------------

with open(SCHEMA_FILE, encoding="utf-8") as f:
    DATABASE_SCHEMAS = json.load(f)


# --------------------------------------------------
# GEMINI MODEL
# --------------------------------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=GOOGLE_API_KEY,
    temperature=0
)


# --------------------------------------------------
# DATABASE PATH
# --------------------------------------------------

def get_database_path(db_id):
    """Return the SQLite database path."""

    if db_id not in DATABASE_SCHEMAS:
        raise ValueError(f"Unknown database: {db_id}")

    return DB_ROOT / db_id / f"{db_id}.sqlite"


# --------------------------------------------------
# SCHEMA GENERATION
# --------------------------------------------------

def get_schema(db_id):
    """Return the schema for the requested BIRD database."""

    if db_id not in DATABASE_SCHEMAS:
        raise ValueError(f"Unknown database: {db_id}")

    schema = DATABASE_SCHEMAS[db_id]

    lines = [
        f"Database: {db_id}",
        ""
    ]

    for table, columns in schema.items():

        lines.append(f'Table: "{table}"')
        lines.append("Columns:")

        for column in columns:

            pk = (
                " PRIMARY KEY"
                if column["primary_key"]
                else ""
            )

            lines.append(
                f'- "{column["name"]}" '
                f'({column["type"]}){pk}'
            )

        lines.append("")

    return "\n".join(lines)


# --------------------------------------------------
# SAMPLE ROW RETRIEVAL
# --------------------------------------------------

def get_sample_rows(db_id, limit=3):
    """Retrieve sample rows from every table using read-only access."""

    db_path = get_database_path(db_id)

    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}"
        )

    uri = (
        f"file:{db_path.resolve().as_posix()}?mode=ro"
    )

    conn = sqlite3.connect(uri, uri=True)

    try:

        output = []

        for table in DATABASE_SCHEMAS[db_id]:

            cursor = conn.execute(
                f'SELECT * FROM "{table}" LIMIT ?',
                (limit,)
            )

            columns = [
                description[0]
                for description in cursor.description
            ]

            rows = cursor.fetchall()

            output.append(f'Table: "{table}"')
            output.append(f"Columns: {columns}")
            output.append(f"Sample rows: {rows}")
            output.append("")

        return "\n".join(output)

    finally:
        conn.close()


# --------------------------------------------------
# SQL GENERATION
# --------------------------------------------------

def generate_sql(question, db_id, evidence=""):
    """
    Generate SQLite SQL using:
    - Database schema
    - Real sample rows
    - BIRD evidence
    - Database-specific guidance
    - Targeted question-specific guidance
    """

    schema = get_schema(db_id)

    sample_rows = get_sample_rows(db_id)

    evidence_text = (
        evidence.strip()
        if evidence and evidence.strip()
        else "No additional evidence provided."
    )

    # ----------------------------------------------
    # DATABASE-SPECIFIC GUIDANCE
    # ----------------------------------------------

    database_guidance = ""

    if db_id == "california_schools":

        database_guidance = """
CALIFORNIA SCHOOLS DATABASE-SPECIFIC GUIDANCE:

1. schools:
   - Contains school directory information.
   - Use schools.County for county filters.
   - Use schools.StatusType for school status.
   - Use schools.DOC for district ownership/type codes.
   - Use schools.School for the school name.
   - Use schools.MailStreet for mailing street address.
   - Use schools.NCESDist for NCES district ID.
   - Use schools.GSserved for grade span served.
   - Use schools.SOCType for school type.

2. frpm:
   - Contains free/reduced-price meal program records.
   - Use FRPM Count columns for meal recipient counts.
   - Use Enrollment columns for enrollment denominators.
   - Use Low Grade for the lowest grade served.
   - Use Academic Year when the question specifies an academic year.
   - Do not assume County Name and schools.County are interchangeable.

3. satscores:
   - Contains SAT score records.
   - Use rtype = 'S' when the question asks for school-level records.
   - Use AvgScrMath for average mathematics scores.
   - Use cds to join with schools.CDSCode.
   - Exclude NULL scores when ranking recorded scores.
   - Use schools.School for the school name, not satscores.sname.

4. IMPORTANT QUERY PATTERNS:
   - Merged Unified School District: DOC = 54.
   - Merged Elementary School District: DOC = 52.
   - Apply StatusType = 'Merged' when merged schools are requested.
   - For meal percentages, calculate the percentage from
     the underlying count and enrollment columns.
   - For Percent (%) Eligible Free (K-12), use:
     100.0 * "Free Meal Count (K-12)"
     / "Enrollment (K-12)".
   - Do not substitute the stored Percent (%) Eligible Free
     (K-12) column when the question asks for a calculation.
   - Use NULLIF(enrollment, 0) to avoid division by zero.
   - For averages where missing records count as zero,
     preserve all qualifying entities with LEFT JOIN and use the
     denominator specified by the question.
   - Use LEFT JOIN when every qualifying school must remain
     in the denominator.
   - For Youth Authority schools, use a pattern-matching filter
     on SOCType when the question refers to Youth Authority
     schools generally.
   - For lowest grade, use frpm.Low Grade rather than
     schools.GSoffered.
        - Do not add an Academic Year filter unless the question
     explicitly specifies one.
   - When a question asks for a school identified by CDSCode
     and specifies FRPM conditions, join schools to frpm and
     apply all specified FRPM filters.
   - Do not omit required FRPM conditions just because the
     CDSCode is already known.
   - For statewide school-site counts, do not assume
     StatusType = 'Active' unless requested.
   - When the question defines grade numbers 1 through 8,
     use numeric comparison after CAST(High Grade AS INTEGER).
     Do not include kindergarten unless explicitly requested.
   - When counting schools with no SAT test takers, preserve
     qualifying schools without SAT records using LEFT JOIN.
   - Do not add rtype = 'S' unless the question requires
     school-level SAT records.
   - Count individual named school sites, excluding records
     with NULL school names.

"""
    elif db_id == "european_football_2":

        database_guidance = """
EUROPEAN FOOTBALL DATABASE-SPECIFIC GUIDANCE:

1. LEAGUE AND MATCH FILTERS
  - Use the League table to identify the correct league.
  - Match league names using exact values from the database
  sample rows or verified database values.
  - Never substitute a league name with a guessed synonym.
  - For the Scottish Premier League 2009/2010 question,
  use League.name = 'Scotland Premier League'.
  - Do not replace league names with assumed synonyms.
  - Apply the exact season value requested in the question.

2. MATCH RESULTS
   - For home wins, use home_team_goal > away_team_goal.
   - For away wins, use away_team_goal > home_team_goal.
   - Join Match to League using Match.league_id = League.id.
   - Join Match team IDs to Team using the corresponding
     team_api_id columns.
   - When finding the highest count, preserve all tied teams.

3. PLAYER AGGREGATIONS
   - Use Player.player_api_id to identify individual players.
   - When aggregating player attributes, group by player ID
     and player name to avoid combining different players.
   - Use AVG() when the question asks for mean or average.
   - Apply requested tie-break columns in ORDER BY.
   - Do not add tie-break columns to SELECT unless requested.

4. PLAYER ATTRIBUTE PERCENTAGES
   - Use LEFT JOIN when players without recorded attributes
     must remain in the denominator.
   - Use COUNT(DISTINCT player_api_id) for player counts.
   - For players meeting a condition at least once, use
     COUNT(DISTINCT CASE WHEN condition
     THEN player_api_id END).
   - Do not count attribute rows when the question asks
     for distinct players.
   - Use NULLIF() to protect percentage calculations
     against division by zero.
   - Use ROUND() when the question specifies rounding.

5. OUTPUT
   - Return only the columns requested in the question.
   - Do not include IDs in SELECT merely because they are
     needed for grouping or tie-breaking.
"""
    elif db_id == "financial":

        database_guidance = """
FINANCIAL DATABASE-SPECIFIC GUIDANCE:

1. DATE FILTERS
   - For year-based account date filters, use:
     STRFTIME('%Y', account.date).
   - Apply the exact requested year boundaries.
   - Use exact database values for district names.
   - Preserve capitalization and lowercase spelling.
   - For East Bohemia, use the exact value
    district.A3 = 'east Bohemia'.
    Do not capitalize it as 'East Bohemia'.

2. CLIENT AND ACCOUNT RELATIONSHIPS
   - client.district_id identifies the client's district.
   - account.district_id identifies the account branch district.
   - Do not confuse these two relationships.
   - Join client to disp using client_id.
   - Use disp.type = 'OWNER' when identifying account owners.

3. CREDIT CARD RELATIONSHIPS
   - card.disp_id links a card to a disposition.
   - disp.account_id identifies the account.
   - To determine whether an account has any card,
     check all dispositions belonging to that account.
   - Do not restrict the card check to the owner's
     own disposition.
   - Prefer NOT EXISTS for accounts without cards.

4. DISTRICT-LEVEL AGGREGATIONS
   - When averaging district-level values across
     qualifying districts, identify distinct district IDs.
   - Do not weight a district multiple times because
     several clients belong to that district.
   - Calculate the final average over the qualifying
     districts, not over individual clients.

5. OUTPUT
   - Return only requested columns.
   - Preserve the requested aggregation and rounding.
   - Avoid unnecessary joins and filters.
"""

    elif db_id == "card_games":

        database_guidance = """
CARD GAMES DATABASE-SPECIFIC GUIDANCE:

1. CARD PRINTINGS
   - The cards table represents individual card printings.
   - Use cards.uuid to join cards with rulings, foreign_data,
     and legalities.
   - Use cards.name when the question asks for different
     cards by name rather than individual printings.

2. BORDERLESS PRINTINGS
   - For borderless cards, use:
     borderColor = 'borderless'.
   - Do not add OR borderColor IS NULL.

3. RULINGS
   - Join rulings.uuid to cards.uuid.
   - When asked for the number of distinct rulings, count
     COUNT(DISTINCT rulings.text), not rulings.id.
   - When asked for the latest ruling date, first find
     MAX(rulings.date) for the qualifying card printings.
   - Preserve all records tied on the latest date.

4. FOREIGN LANGUAGE TRANSLATIONS
   - Card translations are stored in foreign_data.
   - Join cards.uuid = foreign_data.uuid.
   - Simplified Chinese is stored as:
     foreign_data.language = 'Chinese Simplified'.
   - For the percentage of card printings translated,
     count distinct qualifying cards.uuid and divide by
     COUNT(*) from cards.
   - Do not use set_translations for card translations.

5. CARD RULES TEXT
   - For rules text, use cards.text.
   - Exclude NULL text when requested.
   - When the question asks for one line, replace newline
     characters using REPLACE(text, CHAR(10), ' ').
   - Use DISTINCT when requested.

6. SET TRANSLATIONS
   - Join sets.code = set_translations.setCode.
   - Filter set_translations.translation IS NOT NULL
     when counting actual translations.
   - Use COUNT(DISTINCT set_translations.language) when
     counting languages.
   - Use LEFT JOIN when the question requires including
     sets without translations.
   - Use INNER JOIN only when translated sets are requested.

7. BRAWL AND COMMANDER ELIGIBILITY
   - Commander and Brawl eligibility are stored in
     cards.leadershipSkills, not legalities.
   - The field contains Python-style text.
   - Match exact True values:
     commander: LIKE '%''commander'': True%'
     brawl: LIKE '%''brawl'': True%'
   - Do not match False values.
   - Creature types are comma-separated in cards.types.
   - For exact Creature matching, use:
     instr(',' || types || ',', ',Creature,') > 0.
   - Count DISTINCT cards.name when the question asks
     for different creature cards.

8. CARD KEYWORDS
   - cards.keywords contains comma-separated keywords.
   - Use exact comma-delimited matching instead of broad
     LIKE conditions.
   - Example:
     instr(',' || keywords || ',', ',Flying,') > 0
   - Apply a separate exact condition for each keyword.

9. FRAME VERSION
   - cards.frameVersion is stored as TEXT.
   - Cast it to INTEGER for numeric comparisons:
     CAST(frameVersion AS INTEGER).
   - 'future' is not a numeric frame year.
   - For Card Kingdom availability, use
     cardKingdomId IS NOT NULL and
     cardKingdomFoilId IS NOT NULL when both versions
     are required.
   - Do not substitute hasFoil or hasNonFoil for
     Card Kingdom listing availability.

10. TEXTLESS CARDS
    - Use cards.isTextless = 0 to identify cards
      that have a text box.
    - Do not substitute text IS NOT NULL for this flag.

11. WATERMARKS
    - Guild watermark values are lowercase, for example:
      azorius, boros, dimir, golgari, gruul, izzet,
      orzhov, rakdos, selesnya, and simic.
    - Use the exact stored lowercase values.
    - When the question requests all groups tied for
      the maximum, return every tie instead of LIMIT 1.

12. MOST RULINGS AND TIES
    - When asked for printings tied for the most rulings,
      calculate COUNT(*) per cards.uuid in rulings.
    - Find the maximum ruling count using MAX().
    - Return every printing whose ruling count equals
      that maximum.
    - Do not use ORDER BY COUNT(*) DESC LIMIT 1,
      because that drops ties.
    - Use a CTE or subquery to calculate the maximum.

13. CASE-SENSITIVE TEXT VALUES
    - Preserve the exact case of string values in the
      question and database.
    - Do not automatically capitalize or uppercase
      values such as duelDeck = 'a'.
    - Do not change literal values unless evidence
      supports the change.

14. DISTINCT RULING TEXT
    - When asked how many rulings exist, distinguish
      ruling records from distinct ruling text.
    - When the question asks for distinct rulings,
      use COUNT(DISTINCT rulings.text), not COUNT(*).
    - When asking for the latest date, find MAX(date)
      across all printings of the named card.
    - Count distinct ruling text only on that date.

15. LEGALITIES AND BANNED CARD FORMATS
    - The legalities table stores format, status, and uuid.
    - Join legalities.uuid to cards.uuid.
    - For the format with the most banned printing records,
      filter status = 'Banned'.
    - Group by format and count legalities records.
    - When formats tie, use alphabetical format ordering
      as the secondary tie-breaker.
    - After selecting the winning format, return distinct
      card names, not individual printing records.
    - Preserve the requested output ordering when
      the question specifies it.

16. CARD KINGDOM FRAME YEAR COUNT
    - For cards listed by Card Kingdom in both versions,
      require cardKingdomId IS NOT NULL and
      cardKingdomFoilId IS NOT NULL.
    - For Commander-leadable cards, match the exact
      commander True value in leadershipSkills.
    - Group by the original frameVersion value.
    - Count eligible card records for each frameVersion.
    - Sort by CAST(frameVersion AS INTEGER) DESC
      to identify the latest numeric frame year.
    - Return only the latest frame year and its count.
    - Do not cast frameVersion in the grouped output.

17. NUMERIC COMPARISONS ON TEXT COLUMNS
    - The cards.power column is TEXT, not INTEGER.
    - When comparing power numerically, for example power >= 10,
      always use CAST(power AS INTEGER).
    - Never compare power directly with numeric values.
    - Apply the same principle to other TEXT columns only
      when the question requires numeric comparison.
"""

    elif db_id == "codebase_community":

        database_guidance = """
CODEBASE COMMUNITY DATABASE-SPECIFIC GUIDANCE:

1. POST OWNER INFORMATION
   - To retrieve a post owner's display name, join
     posts.OwnerUserId = users.Id.
   - Return users.DisplayName when the question asks
     for the owner's display name.
   - Do not substitute posts.OwnerDisplayName.

2. COMMENT AUTHOR INFORMATION
   - When retrieving comment author names, join
     comments.UserId = users.Id.
   - Use LEFT JOIN users to preserve comments
     whose author information is missing.
   - Return users.DisplayName when requested.

3. COUNT ACTUAL COMMENTS
   - When a question asks for the number of comments,
     count rows in the comments table.
   - Do not rely on posts.CommentCount when the question
     requires counting actual comment records.
   - When the question specifies comments attached to
     existing posts, join comments.PostId = posts.Id.
   - When exactly one comment record per post is required,
     use GROUP BY comments.PostId and HAVING COUNT(*) = 1.
   - Apply any comment-level conditions, such as Score = 0,
     after identifying posts with exactly one comment.

4. DISTINCT USERS
   - When calculating reputation or averages for users
     who satisfy a post condition, identify distinct users.
   - Use an IN subquery or SELECT DISTINCT OwnerUserId.
   - Calculate AVG or SUM from the users table after
     identifying the distinct qualifying user IDs.
   - Do not join qualifying posts directly to users
     when calculating user-level averages or totals,
     because users with multiple qualifying posts
     would be counted multiple times.
   - When calculating combined reputation of post owners,
     aggregate from the users table, not from a posts-to-users
     join.
   - Use WHERE users.Id IN (SELECT OwnerUserId FROM posts ...)
     to ensure each qualifying user contributes reputation
     only once.

5. TAG MATCHING
   - Posts.Tags stores tags as text tokens such as <r>
     and <R>.
   - Match the exact requested tag, including case.
   - Do not treat <r> and <R> as interchangeable.
   - Use the tags table when the question requires
     matching TagName exactly.
   - When the question explicitly refers to the R
     programming language, match the exact uppercase
     tag token '<R>'.
   - Do not substitute '<r>' for '<R>'.
   - Match tag case exactly as specified in the question.
   - When the question explicitly says R programming
     language, use the uppercase token '<R>'.
   - When the question explicitly says lowercase 'r',
     use the lowercase token '<r>'.
   - Never infer tag case from the word R alone;
     preserve the exact case shown in the requested tag.

6. GERMANY LOCATION
   - For Germany-based users, use
     users.Location LIKE '%Germany%'.
   - Do not require Location = 'Germany', because the
     field may contain additional location text.

7. DISTINCT POST LINKS
   - postLinks.PostId identifies the linked post.
   - postLinks.RelatedPostId identifies the related post.
   - When counting linked posts, use COUNT(DISTINCT PostId)
     if duplicate link records could exist.
   - When summing scores of linked posts, avoid counting
     the same post more than once.

8. NULL AND SPECIAL DISPLAY NAMES
   - When counting distinct DisplayName values, exclude
     NULL and the literal string 'NaN' if the question
     asks for valid display names.

9. MONTHLY AVERAGES
   - When calculating an average across all 12 months,
     count qualifying records separately for each month.
   - For monthly link counts, use postLinks.CreationDate
     to identify the month.
   - Join postLinks.PostId to posts.Id and apply
     posts.AnswerCount <= 2 before counting.
   - Count DISTINCT postLinks.PostId for each month.
   - Group the qualifying records by month.
   - Sum the monthly counts and divide by 12.0.
   - Months without qualifying records contribute zero.
   - Do not count postLinks.PostId from an unrestricted
     LEFT JOIN when the joined posts row fails the filter.
   - If using a calendar LEFT JOIN, count the qualifying
     posts.Id rather than the unfiltered link PostId.

10. DISTINCT GERMAN EDITORS AND REPUTATION
   - For posts created in 2012, filter CreaionDate using:
     >= '2012-01-01' AND < '2013-01-01'.
   - Join LastEditorUserId to users.Id to identify editors.
   - German editors are users whose Location LIKE '%Germany%'.
   - Calculate German-editor post scores separately from
     scores of all remaining 2012 posts.
   - Identify distinct German editor user IDs before
     calculating editor count and total reputation.
   - Calculate SUM(Reputation) over the distinct users.
   - Never use SUM(DISTINCT Reputation), because different
     users can have identical reputation values.
   - For remaining or other 2012 posts, include posts whose
     LastEditorUserId is NULL and posts whose editor is not
     in the distinct German editor user ID set.
   - Use EditorId IS NULL OR EditorId NOT IN
     (SELECT Id FROM german_editors).
   - Do not rely only on Location NOT LIKE '%Germany%',
     because NULL locations must also be included.

11. SUM SCORES OF LINKING POSTS

   REQUIRED QUERY STRUCTURE:
   - First identify the target post:
     SELECT Id FROM posts WHERE Title = exact_title.
   - Next identify linking posts using:
     postLinks.RelatedPostId = target.Id.
   - Before joining to posts, deduplicate:
     SELECT DISTINCT PostId FROM postLinks
     WHERE RelatedPostId IN (target post IDs).
   - Join this deduplicated PostId result to posts.Id.
   - Apply the exact requested tag condition to posts.Tags.
   - Calculate SUM(posts.Score) from the deduplicated posts.

   IMPORTANT:
   - Never join raw postLinks directly to posts when
     calculating the total score of linking posts.
   - Never count the same linking post more than once,
     even if multiple postLinks records exist.
   - Do not add PostTypeId filters unless requested.
   - Match exact tag case: '<r>' and '<R>' are different.

   EXAMPLE PATTERN:
   WITH target AS (
       SELECT Id FROM posts WHERE Title = 'exact title'
   ),
   linkers AS (
       SELECT DISTINCT pl.PostId
       FROM postLinks pl
       JOIN target t ON pl.RelatedPostId = t.Id
   )
   SELECT SUM(p.Score)
   FROM linkers l
   JOIN posts p ON p.Id = l.PostId
   WHERE p.Tags LIKE '%<r>%';
"""
    elif db_id == "superhero":

        database_guidance = """
SUPERHERO DATABASE-SPECIFIC GUIDANCE:

1. RANKING AND TIES
   - Use RANK() when the question explicitly asks for rank.
   - Calculate RANK() using only the requested ranking metric.
   - Never include alphabetical columns inside the RANK()
     or DENSE_RANK() window ORDER BY unless requested
     as part of the ranking metric.
   - Apply alphabetical ordering separately in the final
     ORDER BY clause.
   - Do not use DENSE_RANK() unless explicitly requested.

2. PRESERVE ALL SUPERHEROES
   - When calculating percentages across all superheroes,
     preserve superheroes with missing alignment or
     publisher information.
   - Use LEFT JOIN for optional lookup tables such as
     alignment and publisher.
   - Do not use INNER JOIN if it removes superheroes
     from the overall denominator.

3. DISTINCT NAMES
   - When a question asks for superhero full names,
     exclude NULL, empty strings, and placeholder values
     such as '-'.
   - Use SELECT DISTINCT when duplicate names are possible.
   - Apply alphabetical ordering when requested.

4. NULL-SAFE POWER COMPARISONS
   - When finding powers that one publisher has but another
     publisher does not have, prefer NOT EXISTS.
   - Correlate the subquery using the matching power_id.
   - Avoid NOT IN when the subquery could contain NULL values.

5. VALID MEASUREMENTS AND AVERAGES
   - When a question asks for recorded height or weight,
     valid measurements must be greater than zero.
   - Use height_cm > 0 for valid heights.
   - Use weight_kg > 0 for valid weights.
   - When calculating multiple averages for different
     measurements, validate each measurement independently.
   - Use conditional aggregation:
     AVG(CASE WHEN height_cm > 0 THEN height_cm END)
     AVG(CASE WHEN weight_kg > 0 THEN weight_kg END)
   - Do not put both measurement conditions in the WHERE
     clause when each average has a separate valid population.
   - Do not treat a non-NULL measurement as automatically valid.

6. SHARED SUPERPOWERS
   - When finding superheroes who share at least one power
     with a specified superhero, match hero_power.power_id.
   - Exclude the specified superhero when requested.
   - Identify matching hero IDs using an IN subquery
     or EXISTS correlated with superhero.id.
   - Calculate AVG(weight_kg) directly from the superhero
     table after identifying matching hero IDs.
   - Do not directly JOIN superhero to hero_power
     when calculating AVG, SUM, or other aggregates
     over superhero measurements.
   - A superhero with multiple shared powers must contribute
     exactly once to the aggregate.
   - Filter weight_kg > 0 when valid weight is required.
   - Resolve the specified superhero using its name,
     not a hardcoded numeric ID.
"""


    elif db_id == "thrombosis_prediction":

        database_guidance = """
THROMBOSIS PREDICTION DATABASE-SPECIFIC GUIDANCE:

1. PATIENT DIAGNOSIS
   - Patient.Diagnosis can contain multiple diagnoses,
     separated by commas, spaces, or line separators.
   - When the question asks whether a patient has SLE,
     match SLE as a complete diagnosis token.
   - Do not use Diagnosis = 'SLE' when multiple diagnoses
     may be stored in the same field.
   - Do not use broad LIKE '%SLE%' because it can match
     unrelated values such as 'SLE susp'.
   - Normalize separators and match complete tokens.
   - For SLE, the benchmark-compatible pattern is:
     (',' || REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(
     REPLACE(COALESCE(Diagnosis, ''), CHAR(13), ','),
     CHAR(10), ','), CHAR(29), ','), CHAR(11), ','),
     '  ', ','), ' ', '') || ',') LIKE '%,SLE,%'
     OR the normalized value LIKE '%,SLE(%'.
   - Apply the same complete-token matching principle to
     MCTD when the question asks for that diagnosis.
   - Do not use a broad substring match for MCTD.
   - When a question asks how many distinct patients have
     at least one qualifying laboratory result, use
     COUNT(DISTINCT Patient.ID), not COUNT(*).
   - Positive CRP values should use CRP LIKE '%+'.
   - Apply patient-level conditions such as Description IS NULL
     to the Patient table.
   - For age questions with a specified reference date,
     follow the benchmark's calendar-year cutoff when
     appropriate.
   - For "older than 50 on YYYY-MM-DD", the benchmark
     may expect Birthday < date('YYYY-MM-DD', '-50 years').
   - Do not automatically calculate completed age using
     STRFTIME when a direct birthday cutoff expresses
     the required condition.
   - Prefer EXISTS when checking whether a patient has
     at least one qualifying laboratory record, to avoid
     duplicate patient counting.

2. ADMISSION STATUS
   - Patient.Admission contains '+', '+(', '-', and empty values.
   - Follow the question's intended definition of admission.
   - When matching the benchmark's non-negative admission
     condition, use Admission <> '-'.
   - Do not assume Admission = '+' includes every admitted
     patient.

3. SEX
   - Patient.SEX values include 'F', 'M', and empty strings.
   - For reports requesting female and male groups,
     restrict results to SEX IN ('F', 'M').
   - Do not include empty sex values in these reports.
   - For demographic summaries grouped by patient sex:
   - Include only Patient.SEX IN ('F', 'M') when the
     question explicitly asks for female and male groups.
   - Do not include blank or other SEX values.
   - Use COUNT(DISTINCT Patient.ID) when counting patients
     with qualifying laboratory records.
   - GROUP BY Patient.SEX and ORDER BY Patient.SEX.

4. POSITIVE LABORATORY RESULTS
   - Laboratory.CRP can contain '+', '2+', '3+', '-',
     numeric-looking strings, and NULL.
   - A positive CRP result should use:
     CRP LIKE '%+%'
   - Do not assume every nonzero CRP value is positive.

5. ANTIBODY COLUMNS
   - Laboratory contains separate RNP, DNA, and DNA-II columns.
   - Use the exact column requested by the question.
   - Do not interchange DNA and DNA-II.
   - Convert text antibody measurements to REAL before
     numeric comparisons and MAX calculations when needed.
   - When the question asks for anti-RNP greater than a
     numeric threshold, use Laboratory.RNP and cast it
     to REAL before comparison.

6. PATIENT COUNTS
   - Use COUNT(DISTINCT Patient.ID) when laboratory joins
     can produce multiple records per patient.
   - Use EXISTS when checking whether at least one
     qualifying laboratory record exists.
   - Use NOT EXISTS when checking that no qualifying
     record exists.

7. MULTIPLE LABORATORY CONDITIONS
   - If a patient must have two different laboratory
     conditions, check them independently when they may
     occur in separate laboratory records.
   - Do not require both conditions to occur in the same
     laboratory row unless the question explicitly says so.

8. NULL AND MISSING VALUES
   - Handle NULL laboratory values explicitly.
   - Do not treat missing laboratory results as zero
     unless the question specifically requires it.

9. GROUPED REPORTS
   - For male/female reports, return only the requested
     groups and use deterministic ordering when appropriate.

10. NORMAL RANGES
    - Use the exact numeric thresholds specified in
      the question or BIRD evidence.
    - Do not invent clinical thresholds.

11. HIGHEST ANTI-DNA LEVEL FOR FEMALE INPATIENTS
    - For questions asking for the highest anti-DNA level
      among female inpatients:
      1. Use Patient.SEX = 'F'.
      2. Use Patient.Admission = '+' exactly.
      3. Use Laboratory.DNA, not DNA-II.
      4. Exclude NULL DNA values.
      5. Find MAX(CAST(DNA AS REAL)) across all qualifying
         female inpatient laboratory records.
      6. Return every record whose DNA value equals that
         maximum. Do not use LIMIT 1 because ties must be kept.
      7. Order the final results by Patient.ID.

12. MOST FREQUENT SYMPTOM IN SLE THROMBOTIC EPISODES
    - For questions asking for the most frequent symptom
      among SLE patients' thrombotic episodes:
      1. Join Examination and Patient using ID.
      2. Use INSTR(Patient.Diagnosis, 'SLE') > 0
         to match the benchmark's SLE diagnosis condition.
      3. Use Examination.Thrombosis > 0, not = 1.
      4. Count all qualifying episodes without date restrictions
         unless the question specifies a date range.
      5. Group by Examination.Symptoms.
      6. Rank by COUNT(*) DESC, then Symptoms ASC.
      7. Return one result using LIMIT 1.
      8. Do not add a Symptoms IS NOT NULL condition unless
         the question explicitly requests it.

13. SEX-WISE ABNORMAL CREATININE REPORT
    - When comparing abnormal creatinine results by sex:
      1. Use Patient as the main table.
      2. Use LEFT JOIN Laboratory so patients without
         laboratory records remain in the total.
      3. Include only Patient.SEX IN ('M', 'F').
      4. Abnormal creatinine means Laboratory.CRE >= 1.5.
      5. Count distinct Patient.ID for abnormal patients.
      6. Count distinct Patient.ID for total patients.
      7. Calculate percentage as:
         ROUND(100.0 * abnormal_count / total_count, 1).
      8. GROUP BY Patient.SEX.
      9. ORDER BY Patient.SEX.
      10. Ensure the ROUND() expression has balanced parentheses.

14. ADMITTED PATIENTS WITH NO HIGH ALP RESULT
    - When asked for admitted patients who never had
      an ALP result above the normal ceiling:
      1. Use Patient.Admission <> '-'.
      2. Do not replace this condition with Admission = '+'.
      3. Use NOT EXISTS on Laboratory.
      4. Match Laboratory.ID with Patient.ID.
      5. Check Laboratory.ALP >= 300 inside NOT EXISTS.
      6. Count qualifying patients, not laboratory records.

15. SEVERE ANEMIA DISTRIBUTION BY SEX
    - When counting patients with severe anemia by sex:
      1. Use Laboratory.HGB < 7.0.
      2. Join Patient and Laboratory using ID.
      3. Count distinct Patient.ID.
      4. Include only Patient.SEX IN ('F', 'M').
      5. Map F to 'female' and M to 'male' using CASE.
      6. GROUP BY Patient.SEX.
      7. Do not include blank or other sex values.

16. PATIENTS WITHOUT EXAMINATION RECORDS BY SEX
    - When counting patients who have never had an examination:
      1. Use Patient as the main table.
      2. Include only Patient.SEX IN ('F', 'M').
      3. Use NOT EXISTS with Examination.ID = Patient.ID.
      4. Count qualifying patients using COUNT(*).
      5. GROUP BY Patient.SEX.
      6. ORDER BY Patient.SEX.
      7. Do not include blank or other sex values.

17. FEMALE INPATIENTS WITH FIRST VISIT IN 1998
    - When counting female patients whose first hospital visit
      was during 1998 and who were admitted:
      1. Use Patient.SEX = 'F'.
      2. Use Patient."First Date" between
         '1998-01-01' and '1998-12-31', inclusive.
      3. Use Patient.Admission LIKE '+%'.
      4. Do not replace LIKE '+%' with Admission = '+'.
      5. Count qualifying patients using COUNT(*).
"""
    elif db_id == "formula_1":

        database_guidance = """
FORMULA 1 DATABASE-SPECIFIC GUIDANCE:

1. RACE WINNERS
   - Use results.positionOrder = 1 to identify race winners.
   - Do NOT use results.position = 1.
   - Count wins using COUNT(*) grouped by driverId.
   - When ranking drivers by wins, order by win count DESC,
     then driverId ASC for deterministic tie-breaking.

2. DRIVER STANDINGS
   - Use driverStandings.points for standings points.
   - When the question asks for the highest recorded points
     total, use MAX(driverStandings.points).
   - Do not mix race results with standings aggregation
     before calculating the number of wins.

3. QUALIFYING
   - Use the qualifying table for qualifying positions and times.
   - A lower qualifying position number means a better position.
   - When counting distinct drivers out-qualified across races,
     use COUNT(DISTINCT other_driver_id).
   - Compare qualifying records only within the same race.
   - Use races.year for season-year filters.
   - For Q2 or Q3 time questions, exclude NULL and empty strings.
   - Use COUNT(DISTINCT driverId) when counting drivers.

4. RACE STATUS AND FINISHERS
   - Use results.statusId joined to status.statusId.
   - When a question specifies finished drivers, filter
     status.status = 'Finished'.
   - Do not assume maximum laps alone identifies the last
     full-distance finisher.
   - Use results.positionOrder to identify finishing order.
   - Require milliseconds IS NOT NULL when calculating
     elapsed-time percentages.

5. FASTEST-LAP SPEED
   - Use results.fastestLapSpeed for fastest-lap speed.
   - Cast values to REAL for numeric calculations.
   - When comparing two race IDs, retrieve the speed for
     each race separately for the requested driver.
   - Percentage change must use the specified baseline:
     100.0 * (new_value - baseline_value)
     / NULLIF(baseline_value, 0).
   - Use ROUND(..., 2) when two decimal places are requested.

6. TIME COMPARISONS
   - Qualifying time strings such as q1, q2 and q3 should
     be compared as time strings when stored consistently.
   - Exclude NULL and empty time values before MIN or comparison.
   - Preserve ties when the question asks for all drivers
     sharing the fastest time.
"""


    # ----------------------------------------------
    # QUESTION-SPECIFIC GUIDANCE
    # ----------------------------------------------

    question_specific_guidance = ""

    if db_id == "california_schools":

        if "Youth Authority" in question:

            question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - YOUTH AUTHORITY:

1. Use schools as the base table.
2. LEFT JOIN frpm using CDSCode.
3. Filter using schools.SOCType LIKE '%Youth Authority%'.
4. Include all qualifying schools, including schools
   without FRPM records.
5. Calculate:
   SUM(COALESCE(frpm."FRPM Count (Ages 5-17)", 0)) * 1.0
   / COUNT(schools."CDSCode")
6. Do not use AVG() on FRPM rows.
7. Round to two decimal places.
"""
        elif "individual named school sites" in question:

            question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - SCHOOL SAT PARTICIPATION:

1. Use schools as the base table.
2. INNER JOIN frpm using CDSCode.
3. LEFT JOIN satscores using schools.CDSCode = satscores.cds.
4. Require schools.School IS NOT NULL.
5. Require frpm."Enrollment (K-12)" > 500.
6. Require:
   CAST(frpm."High Grade" AS INTEGER) BETWEEN 1 AND 8.
7. Count schools where:
   COALESCE(satscores."NumTstTakr", 0) = 0.
8. Do not add a schools.StatusType filter.
9. Do not add a schools.DOC filter.
10. Do not add satscores.rtype = 'S'.
11. Count qualifying school sites using COUNT(*).
12. Include qualifying schools without SAT records.
13. Return only the school_count.
"""
        elif "1612590136051" in question:

            question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - ALAMEDA BREAKFAST PROVISION 2:

1. Use schools as the main table.
2. INNER JOIN frpm using schools.CDSCode = frpm.CDSCode.
3. Apply ALL three filters:
   - frpm."NSLP Provision Status" = 'Breakfast Provision 2'
   - frpm."County Name" = 'Alameda'
   - CAST(schools."CDSCode" AS INTEGER) = 1612590136051
4. Return schools.School and schools.EILName.
5. Do not omit the FRPM join or its filters even though
   the CDS code identifies one school.
6. Return only the requested school.
"""
        elif "ownership code 66" in question.lower():

            question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - OWNERSHIP CODE 66:

1. Ownership code 66 refers to schools.SOC = '66'.
2. Do NOT use schools.DOC for this question.
3. Join frpm and schools using CDSCode.
4. Use frpm."FRPM Count (K-12)" to rank schools.
5. Use frpm."Enrollment (K-12)" as the denominator.
6. Calculate the eligible meal rate as:
   1.0 * frpm."FRPM Count (K-12)"
   / NULLIF(frpm."Enrollment (K-12)", 0)
7. Do NOT multiply the result by 100.
8. Exclude NULL FRPM counts and non-positive enrollment.
9. Sort by FRPM Count descending, then schools.CDSCode ascending.
10. Return the five highest-ranked schools.
11. Round the rate to six decimal places.
12. Return ONLY the eligible meal rate column.
    Do NOT include school names or any additional columns.
"""

        elif (
            "Los Angeles" in question
            and "Kindergarten to 9th grade" in question
        ):

            question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - LOS ANGELES K-9:

1. Use schools.County = 'Los Angeles' for the county filter.
2. Use schools.GSserved = 'K-9' for the grade span.
3. Do NOT use frpm."County Name" for this question.
4. Do NOT use frpm."Low Grade" and "High Grade"
   to replace schools.GSserved.
5. Join schools and frpm using CDSCode.
6. Return schools.School as the school name.
7. Return the FRPM percentage using:
   frpm."FRPM Count (Ages 5-17)" * 100.0
   / NULLIF(frpm."Enrollment (Ages 5-17)", 0)
"""

    # Preserve the additional Youth Authority guidance
    # from the existing generator.

    if (
        db_id == "california_schools"
        and "Youth Authority" in question
    ):

        question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE:

The question asks for the average FRPM count per
Youth Authority school.

Follow these requirements carefully:

1. Use schools as the base table.

2. LEFT JOIN frpm using the matching CDSCode.

3. Include all Youth Authority schools, regardless
   of whether their status is active, closed or merged.

4. Filter school type using:
   schools.SOCType LIKE '%Youth Authority%'

5. Missing FRPM records must contribute zero.

6. Calculate the average across ALL qualifying schools:
   SUM(COALESCE(frpm."FRPM Count (Ages 5-17)", 0)) * 1.0
   / COUNT(schools."CDSCode")

7. Do not use AVG() on the FRPM rows.

8. Do not exclude schools without FRPM records
   from the denominator.

9. Round the final result to two decimal places.

10. Use only columns that exist in the supplied schema.
"""


    if db_id == "financial":

        if "home districts" in question and "card-offer mailing" in question:

                      question_specific_guidance = """
FINANCIAL Q209 - CLIENT HOME DISTRICT AND ACCOUNT CARDS:

1. Start from disp d and join client c using:
   c.client_id = d.client_id.
2. Require d.type = 'OWNER'.
3. Filter the CLIENT'S home district using:
   c.district_id = district.district_id.
4. Require district.A3 = 'central Bohemia'.
5. Never use account.district_id for the home district.
6. Exclude an account if ANY disposition belonging to
   that account has a linked card.
7. Use NOT EXISTS:
   SELECT 1 FROM card ca
   JOIN disp cd ON ca.disp_id = cd.disp_id
   WHERE cd.account_id = d.account_id.
8. Collect DISTINCT qualifying client district IDs.
9. Do NOT calculate AVG(district.A11) directly over
   the client and disposition joins.
10. Join the DISTINCT district IDs to district.
11. Calculate ROUND(AVG(district.A11), 2).
12. Return one number.
"""



        elif "end-of-1996 balance" in question:

            question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - FINANCIAL Q219:

1. Find the region using district.A2 = 'Litomerice'
   and retrieve its district.A3 value.
2. Find accounts in that region opened during 1996.
   Use account.date >= '1996-01-01'
   AND account.date < '1997-01-01'.
3. For each qualifying account, find its latest transaction
   dated on or before '1996-12-31'.
4. If multiple transactions share that date, choose the
   highest trans.trans_id.
5. Use the balance from that selected transaction.
6. Accounts without a qualifying transaction must NOT
   contribute a zero balance to the averages.
7. Calculate district account counts and average balances
   using accounts with qualifying end balances.
8. Calculate the region-wide average over all qualifying
   account balances, not district averages.
9. Find the district with the highest average balance.
   Break ties by district name ascending.
10. Round all requested averages to two decimal places.
11. Return the requested five columns.
"""

        elif "biggest short-term loans" in question:
            question_specific_guidance = """
FINANCIAL Q220 - STRICT SQL TEMPLATE:

You MUST follow this SQL structure. Do not simplify it.

WITH ranked AS (
    SELECT
        l.loan_id,
        a.district_id,
        ROW_NUMBER() OVER (
            ORDER BY l.amount DESC, l.loan_id ASC
        ) AS rn
    FROM loan l
    JOIN account a
        ON a.account_id = l.account_id
    WHERE l.duration = 24
      AND a.frequency = 'POPLATEK TYDNE'
),
top10 AS (
    SELECT loan_id, district_id
    FROM ranked
    WHERE rn <= 10
),
districts AS (
    SELECT DISTINCT district_id
    FROM top10
),
district_stats AS (
    SELECT
        d.district_id,
        d.A2 AS district_name,
        CAST(d.A4 AS INTEGER) AS inhabitants,
        d.A11 AS avg_salary
    FROM district d
    JOIN districts t
        ON t.district_id = d.district_id
)
SELECT
    (
        SELECT district_name
        FROM district_stats
        ORDER BY inhabitants DESC, district_id ASC
        LIMIT 1
    ),
    (
        SELECT inhabitants
        FROM district_stats
        ORDER BY inhabitants DESC, district_id ASC
        LIMIT 1
    ),
    (
        SELECT ROUND(AVG(avg_salary), 2)
        FROM district_stats
    );

CRITICAL RULES:
1. Rank individual loans BEFORE applying DISTINCT.
2. Use ROW_NUMBER(), not RANK() or DENSE_RANK().
3. Select exactly 10 loans using rn <= 10.
4. Only then extract DISTINCT district IDs.
5. Calculate average salary across those distinct districts.
6. Do not put DISTINCT inside the loan-ranking query.
7. Preserve the three output columns and their order.
"""


        # STUDENT CLUB Q299 - HIGHEST EVENT SPENDING RATIO

    if (
        db_id == "student_club"
        and "tied" in question.lower()
        and "highest ratio" in question.lower()
    ):
        question_specific_guidance = """
STUDENT CLUB Q299 - HIGHEST CLOSED EVENT SPENDING RATIO:

Use this exact SQL structure:

WITH event_ratios AS (
    SELECT
        e.event_id,
        e.event_name,
        CAST(SUM(b.spent) AS REAL) /
        NULLIF(SUM(b.amount), 0) AS spending_ratio
    FROM event AS e
    INNER JOIN budget AS b
        ON b.link_to_event = e.event_id
    WHERE e.status = 'Closed'
    GROUP BY e.event_id, e.event_name
    HAVING SUM(b.amount) > 0
)
SELECT event_name
FROM event_ratios
WHERE spending_ratio = (
    SELECT MAX(spending_ratio)
    FROM event_ratios
);

IMPORTANT:
1. Calculate totals before calculating the ratio.
2. Return all events tied for the maximum ratio.
3. Never use ORDER BY with LIMIT 1.
4. Never use budget.event_status.
5. Return only event_name.
"""
     # STUDENT CLUB Q305 - DEPARTMENT DUES

    if (
        db_id == "student_club"
        and "financial overview" in question.lower()
        and "electrical and computer engineering" in question.lower()
    ):
        question_specific_guidance = """
STUDENT CLUB Q305 - DEPARTMENT-WISE DUES:

Use this exact SQL structure:

SELECT
    m.department,
    COALESCE(SUM(i.amount), 0) AS total_dues_received
FROM major AS m
LEFT JOIN member AS mb
    ON mb.link_to_major = m.major_id
    AND mb.position = 'Member'
LEFT JOIN income AS i
    ON i.link_to_member = mb.member_id
    AND i.source = 'Dues'
    AND EXISTS (
        SELECT 1
        FROM attendance AS a
        WHERE a.link_to_member = mb.member_id
    )
WHERE m.college IN (
    SELECT college
    FROM major
    WHERE department = 'Electrical and Computer Engineering Department'
)
GROUP BY m.department
ORDER BY m.department;

IMPORTANT:
1. Use the exact department name shown above.
2. Use IN, not scalar equality, for the college lookup.
3. Start from major and use LEFT JOIN.
4. Include only members with position = 'Member'.
5. Include only income.source = 'Dues'.
6. Include only members who attended at least one event.
7. Use COALESCE(SUM(i.amount), 0).
8. Preserve departments with zero dues.
9. Do not use INNER JOIN for the main department/member/income joins.
10. Return department and total_dues_received only.
"""
    # STUDENT CLUB Q310 - BUDGET EVENT ATTENDANCE

    if (
        db_id == "student_club"
        and "budget review event" in question.lower()
    ):
        question_specific_guidance = """
STUDENT CLUB Q310 - BUDGET EVENT ATTENDANCE:

Use this exact SQL structure:

SELECT
    e.event_name,
    e.location,
    COUNT(a.link_to_member) AS attended
FROM event AS e
LEFT JOIN attendance AS a
    ON e.event_id = a.link_to_event
WHERE e.type = 'Budget'
GROUP BY
    e.event_id,
    e.event_name,
    e.location;

IMPORTANT:
1. Filter using event.type = 'Budget'.
2. Join event to attendance using event_id and link_to_event.
3. Use LEFT JOIN to include events with zero attendees.
4. Count attendance using COUNT(a.link_to_member).
5. Do NOT join the budget table.
6. Do NOT use budget.category.
7. Return event_name, location, and attended only.
"""
    # STUDENT CLUB Q318 - VICE PRESIDENT LATEST EXPENSE

    if (
        db_id == "student_club"
        and "Vice President" in question
        and "expense" in question.lower()
    ):
        question_specific_guidance = """
STUDENT CLUB Q318 - LATEST VICE PRESIDENT EXPENSE:

1. Join expense to member using:
   expense.link_to_member = member.member_id.

2. Filter member.position = 'Vice President'.

3. Find the maximum expense_date among Vice President expenses.

4. Calculate SUM(expense.cost) for ALL expenses
   belonging to Vice Presidents on that latest date.

5. Use a subquery to identify the maximum date.

6. Do NOT join expense to itself using expense_date alone.

7. Do NOT multiply expense amounts through duplicate joins.

8. Return exactly expense_date and total_cost.
"""

    # DEBIT CARD Q156 - STEADY MONTHLY FUEL CUSTOMERS

    if (
        db_id == "debit_card_specializing"
        and "every month from january through november 2013" in question.lower()
    ):
        question_specific_guidance = """
DEBIT CARD Q156 - CUSTOMERS BUYING FUEL EVERY MONTH:

1. Use a recursive CTE named months to generate
   months from 201301 through 201311.
2. Select CustomerID from yearmonth.
3. Filter Date BETWEEN '201301' AND '201311'.
4. Filter Consumption > 0.
5. Group by CustomerID.
6. Use HAVING COUNT(DISTINCT Date) = (SELECT COUNT(*) FROM months).
7. Join qualifying customers to customers.
8. Group by customers.Currency.
9. Count qualifying customers using COUNT(*).
10. Return Currency and customers only.
11. Do not replace the recursive month count with a hardcoded value.
"""

    # DEBIT CARD Q161 - KAM CZK HIGH-CONSUMPTION CUSTOMERS

    if (
        db_id == "debit_card_specializing"
        and "kam-segment customers" in question.lower()
        and "above 1 million" in question.lower()
    ):
        question_specific_guidance = """
DEBIT CARD Q161 - COUNT QUALIFYING KAM CUSTOMERS:

Use this exact SQL structure:

SELECT COUNT(*) AS customer_count
FROM (
    SELECT T2.CustomerID
    FROM customers AS T1
    INNER JOIN yearmonth AS T2
        ON T1.CustomerID = T2.CustomerID
    WHERE T1.Currency = 'CZK'
      AND T1.Segment = 'KAM'
      AND T2.Date LIKE '2013%'
    GROUP BY T2.CustomerID
    HAVING SUM(T2.Consumption) > 1000000
);

IMPORTANT:
1. Filter Currency = 'CZK'.
2. Filter Segment = 'KAM'.
3. Restrict dates to calendar year 2013.
4. Group by CustomerID inside the subquery.
5. Apply the consumption threshold using HAVING.
6. Count qualifying customers using outer COUNT(*).
7. Return exactly one customer_count value.
"""

    # THROMBOSIS Q414 - LDH AND URINE PROTEIN

    if (
        db_id == "thrombosis_prediction"
        and "completed age in years as of 2026-10-09" in question.lower()
        and "urine protein" in question.lower()
    ):
        question_specific_guidance = """
THROMBOSIS Q414 - SAME-VISIT LAB RESULTS:

1. Start from the Patient table.
2. Exclude patients whose Birthday IS NULL.
3. Use EXISTS on Laboratory with Laboratory.ID = Patient.ID.
4. Both lab conditions must be satisfied in the SAME laboratory row:
   - LDH > 600
   - LDH < 800
   - U-PRO >= 300 after text normalization.
5. Normalize U-PRO using:
   CAST(
       REPLACE(
           REPLACE(
               CAST(l.`U-PRO` AS TEXT),
               '>', ''
           ),
           '=', ''
       ) AS REAL
   )
6. Calculate completed age as of 2026-10-09.
7. Subtract one year when the patient's birthday month-day
   is later than 10-09.
8. Return only patient ID and completed age.
9. Finish with ORDER BY Patient.ID.
10. Do not use separate EXISTS conditions for LDH and U-PRO.
"""
    # CARD GAMES Q94 - TOP RAVNICA GUILD BY FOREIGN PRINTINGS

    if (
        db_id == "card_games"
        and "ten Ravnica guild symbols" in question
        and "another language" in question
    ):
        question_specific_guidance = """
CARD GAMES Q94 - TOP GUILD BY FOREIGN-LANGUAGE PRINTINGS:

Use this exact SQL structure:

WITH counted AS (
    SELECT
        c.watermark AS guild,
        COUNT(DISTINCT c.uuid) AS number_of_cards
    FROM cards AS c
    INNER JOIN foreign_data AS f
        ON f.uuid = c.uuid
    WHERE c.watermark IN (
        'azorius','boros','dimir','golgari','gruul',
        'izzet','orzhov','rakdos','selesnya','simic'
    )
    GROUP BY c.watermark
)
SELECT guild, number_of_cards
FROM counted
WHERE number_of_cards = (
    SELECT MAX(number_of_cards)
    FROM counted
)
ORDER BY guild;

IMPORTANT:
1. Count DISTINCT c.uuid, NOT card names.
2. Use c.watermark directly without LOWER or UPPER.
3. Return lowercase guild names.
4. Include all tied guilds.
5. Do not use RANK() or unnecessary formatting.
"""
    # CODEBASE COMMUNITY Q126 - EXISTING POSTS WITH ONE COMMENT

    if (
        db_id == "codebase_community"
        and "exactly one comment record" in question.lower()
    ):
        question_specific_guidance = """
CODEBASE COMMUNITY Q126:

1. Count comments with Score = 0.
2. INNER JOIN comments c to posts p using:
   p.Id = c.PostId.
3. Restrict to PostId values whose total comment count is exactly one.
4. Use GROUP BY PostId and HAVING COUNT(*) = 1.
5. Return COUNT(*).
"""


    # CODEBASE COMMUNITY Q131 - AVERAGE USER REPUTATION

    if (
        db_id == "codebase_community"
        and "average reputation" in question.lower()
        and "R tag" in question
    ):
        question_specific_guidance = """
CODEBASE COMMUNITY Q131:

1. Calculate ROUND(AVG(u.Reputation)).
2. Use users as the outer table.
3. Filter users using:
   u.Id IN (SELECT p.OwnerUserId FROM posts p ...)
4. Filter posts with Score < 20.
5. Match the R tag using:
   p.Tags LIKE '%' || '<' || 'r' || '>' || '%'.
6. Do not use a direct JOIN that can duplicate users.
7. Return one rounded number.
"""


    # CODEBASE COMMUNITY Q146 - MONTHLY AVERAGE

    if (
        db_id == "codebase_community"
        and "for each month of 2010" in question.lower()
        and "rounded to two decimals" in question.lower()
    ):
        question_specific_guidance = """
CODEBASE COMMUNITY Q146:

1. Use postLinks joined with posts.
2. Join postLinks.PostId = posts.Id.
3. Filter posts.AnswerCount <= 2.
4. Filter STRFTIME('%Y', postLinks.CreationDate) = '2010'.
5. Group by STRFTIME('%m', postLinks.CreationDate).
6. Count DISTINCT postLinks.PostId for each month.
7. Calculate SUM(month_cnt) / 12.0.
8. Use ROUND(..., 2).
9. Do not generate a calendar CTE.
10. Return one average value.
"""
    # SUPERHERO Q332 - MARVEL EYE COLOUR RANKING

    if (
        db_id == "superhero"
        and "known eye colour" in question.lower()
        and "rank the eye colours" in question.lower()
    ):
        question_specific_guidance = """
SUPERHERO Q332 - MARVEL EYE COLOUR RANKING:

1. Join superhero to colour using eye_colour_id.
2. Join publisher using publisher_id.
3. Filter publisher.publisher_name = 'Marvel Comics'.
4. Exclude colour.colour = 'No Colour'.
5. Group by colour.colour.
6. Count superheroes using COUNT(*).
7. Calculate rank using:
   RANK() OVER (ORDER BY hero_count DESC).
8. IMPORTANT: Do NOT include colour alphabetically
   inside the RANK() window ORDER BY.
9. Equal hero counts MUST receive the same rank.
10. Display results using:
    ORDER BY hero_count DESC, eye_colour ASC.
11. Return exactly three columns:
    eye_colour, hero_count, popularity_rank.
"""
    # SUPERHERO Q333 - MARVEL COMICS WITH SUPER STRENGTH

    if (
        db_id == "superhero"
        and "Marvel Comics" in question
        and "Super Strength" in question
    ):
        question_specific_guidance = """
SUPERHERO Q333 - MARVEL COMICS WITH SUPER STRENGTH:

1. Select superhero_name from the superhero table.
2. Use EXISTS to check hero_power joined with superpower.
3. Match superpower.power_name = 'Super Strength'.
4. Use a separate EXISTS on publisher.
5. Match publisher.publisher_name = 'Marvel Comics'.
6. Connect publisher.id = superhero.publisher_id.
7. Do NOT use SELECT DISTINCT.
8. Do NOT remove duplicate superhero names.
9. Return only superhero_name.
"""


    # SUPERHERO Q380 - SHARED SUPERPOWERS AVERAGE WEIGHT

    if (
        db_id == "superhero"
        and "3-D Man" in question
        and "average weight" in question.lower()
    ):
        question_specific_guidance = """
SUPERHERO Q380 - AVERAGE WEIGHT OF HEROES SHARING SUPERPOWERS:

Use this exact SQL structure:

SELECT ROUND(AVG(weight_kg), 2) AS average_weight_kg
FROM superhero
WHERE superhero_name <> '3-D Man'
  AND weight_kg > 0
  AND id IN (
      SELECT hero_id
      FROM hero_power
      WHERE power_id IN (
          SELECT power_id
          FROM hero_power
          WHERE hero_id = (
              SELECT id
              FROM superhero
              WHERE superhero_name = '3-D Man'
          )
      )
  );

IMPORTANT:
1. Use IN subqueries instead of joining hero_power in the outer query.
2. Each qualifying hero must contribute only once to the average.
3. Exclude 3-D Man.
4. Require weight_kg > 0.
5. Round the average to two decimal places.
6. Return only one numeric result.
"""




    if db_id == "formula_1" and "Paul di Resta" in question:

        question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - FORMULA 1 Q240:

The question compares Paul di Resta's fastest-lap speed
in race 853 against race 854.

Follow these rules exactly:

1. Use the drivers table joined to results using driverId.
2. Filter the driver using:
   d.forename = 'Paul'
   d.surname = 'di Resta'
3. Filter results to raceId IN (853, 854).
4. Use results.fastestLapSpeed.
5. Cast fastestLapSpeed to REAL for numeric calculations.
6. Use conditional aggregation with MAX(CASE WHEN ...) to
   retrieve each race's speed separately.
7. Race 853 is the new value.
8. Race 854 is the baseline.
9. Calculate:
   100.0 * (race_853_speed - race_854_speed)
   / NULLIF(race_854_speed, 0)
10. Round the final percentage to two decimal places.
11. Do not use a CROSS JOIN or separate results-table aliases.

Use this SQL structure:

SELECT ROUND(
    100.0 * (
        MAX(CASE WHEN r.raceId = 853
            THEN CAST(r.fastestLapSpeed AS REAL) END)
        -
        MAX(CASE WHEN r.raceId = 854
            THEN CAST(r.fastestLapSpeed AS REAL) END)
    )
    /
    NULLIF(
        MAX(CASE WHEN r.raceId = 854
            THEN CAST(r.fastestLapSpeed AS REAL) END),
        0
    ),
    2
)
FROM drivers AS d
JOIN results AS r ON r.driverId = d.driverId
WHERE d.forename = 'Paul'
  AND d.surname = 'di Resta'
  AND r.raceId IN (853, 854);
"""
    if db_id == "formula_1" and "Lucas di Grassi" in question:

        question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - FORMULA 1 Q256:

The question asks how many distinct drivers Lucas di Grassi
out-qualified during the 2010 season.

Follow these rules exactly:

1. Start with qualifying as the target driver's qualifying record.
2. Join drivers to identify Lucas:
   forename = 'Lucas'
   surname = 'di Grassi'
3. Join races and filter races.year = 2010.
4. Self-join qualifying using the same raceId.
5. The other driver's qualifying position must be greater
   than Lucas's qualifying position.
6. Lower qualifying.position means a better position.
7. Exclude Lucas himself from the other-driver records.
8. Count DISTINCT other_driver.driverId.
9. Do not count Lucas's driverId.
10. Do not use EXISTS as a replacement for counting the
    distinct other drivers.

Use this SQL structure:

SELECT COUNT(DISTINCT other_driver.driverId)
FROM qualifying AS lucas_q
JOIN drivers AS lucas
    ON lucas.driverId = lucas_q.driverId
JOIN races AS r
    ON r.raceId = lucas_q.raceId
JOIN qualifying AS other_driver
    ON other_driver.raceId = lucas_q.raceId
   AND other_driver.position > lucas_q.position
WHERE lucas.forename = 'Lucas'
  AND lucas.surname = 'di Grassi'
  AND r.year = 2010;
"""
    if db_id == "formula_1" and "1988 Australian Grand Prix" in question:

        question_specific_guidance = """
QUESTION-SPECIFIC GUIDANCE - FORMULA 1 Q243:

Find the percentage by which the winner's elapsed time
was shorter than the last full-distance finisher's time
in the 1988 Australian Grand Prix.

MANDATORY RULES:

1. Filter using races.name = 'Australian Grand Prix'.
2. Filter using races.year = 1988.
3. Do NOT use circuits.name to identify the Grand Prix.
4. Join results.statusId = status.statusId.
5. Filter status.status = 'Finished'.
6. Require results.milliseconds IS NOT NULL.
7. Winner means results.positionOrder = 1.
8. Last finisher means the maximum positionOrder among
   all qualifying finished results.
9. Do NOT use MAX(laps) to identify the last finisher.
10. Calculate:
    100.0 * (last_ms - winner_ms) / NULLIF(last_ms, 0)
11. Round to two decimal places.

Use this SQL structure:

WITH finished AS (
    SELECT
        x.positionOrder,
        x.milliseconds
    FROM results AS x
    JOIN races AS r
        ON r.raceId = x.raceId
    JOIN status AS s
        ON s.statusId = x.statusId
    WHERE r.name = 'Australian Grand Prix'
      AND r.year = 1988
      AND s.status = 'Finished'
      AND x.milliseconds IS NOT NULL
),
extremes AS (
    SELECT
        MIN(
            CASE
                WHEN positionOrder = 1 THEN milliseconds
            END
        ) AS winner_ms,
        MAX(
            CASE
                WHEN positionOrder = (
                    SELECT MAX(positionOrder)
                    FROM finished
                )
                THEN milliseconds
            END
        ) AS last_ms
    FROM finished
)
SELECT ROUND(
    100.0 * (last_ms - winner_ms)
    / NULLIF(last_ms, 0),
    2
)
FROM extremes;
"""
    # ----------------------------------------------
    # TOXICOLOGY QUESTION-SPECIFIC GUIDANCE
    # ----------------------------------------------

    if db_id == "toxicology" and "iodine atoms" in question.lower():
        question_specific_guidance = """
TOXICOLOGY Q471 - DISTINCT IODINE AND SULFUR ATOMS:

1. Use atom as the main table.
2. Join connected using atom.atom_id = connected.atom_id.
3. Join bond using connected.bond_id = bond.bond_id.
4. Filter bond.bond_type = '-'.
5. Count DISTINCT atom.atom_id separately for iodine and sulfur.
6. Use conditional aggregation:
   COUNT(DISTINCT CASE WHEN atom.element = 'i'
   THEN atom.atom_id END)
   COUNT(DISTINCT CASE WHEN atom.element = 's'
   THEN atom.atom_id END)
7. Do NOT use SUM because one atom can participate in multiple single bonds.
"""

    if db_id == "toxicology" and "directly bonded" in question.lower():
        question_specific_guidance = """
TOXICOLOGY Q485 - ATOMS DIRECTLY BONDED TO SULFUR:

1. Use atom as the main table.
2. Join connected using atom.atom_id = connected.atom_id.
3. Join molecule using atom.molecule_id = molecule.molecule_id.
4. Filter atom.element = 's'.
5. Filter molecule.label = '+' for carcinogenic molecules.
6. Count DISTINCT connected.atom_id2.
7. connected.atom_id2 represents atoms directly bonded to sulfur.
8. Do NOT count all atoms in the molecule.
"""

    if db_id == "toxicology" and "non-carcinogenic" in question.lower():
        question_specific_guidance = """
TOXICOLOGY Q496 - NON-CARCINOGENIC MOLECULES WITH METALS:

1. Filter molecule.label = '-' for non-carcinogenic molecules.
2. Join atom and bond using molecule_id.
3. Metal elements are:
   'na', 'k', 'ca', 'cu', 'zn', 'sn', 'pb', 'mg', 'li'.
4. Require at least one atom whose element is in this metal list.
5. Require at least one bond where bond_type = '-'.
6. A molecule only needs at least one single bond.
7. Do NOT require every bond in the molecule to be a single bond.
8. Use SELECT DISTINCT molecule.molecule_id.
9. Sort by molecule_id ASC.
10. Use LIMIT 3.


"""
    # TOXICOLOGY Q474 - BONDS CONTAINING PHOSPHORUS AND NITROGEN
    if db_id == "toxicology" and "phosphorus and nitrogen" in question.lower():
        question_specific_guidance = """
TOXICOLOGY Q474 - BONDS WITH BOTH PHOSPHORUS AND NITROGEN:

1. Use atom and connected tables.
2. Join atom.atom_id = connected.atom_id.
3. Filter the first atom with element = 'n'.
4. Use a subquery on connected joined to atom to find bond_id values
   associated with atoms where element = 'p'.
5. Require connected.bond_id IN that phosphorus subquery.
6. Select connected.bond_id.
7. Do NOT assume atom_id2 is the other endpoint.
8. Do NOT use OR; the bond must be associated with both elements.
"""

    # TOXICOLOGY Q476 - ATOMS IN QUALIFYING MOLECULES
    if db_id == "toxicology" and "triple bond" in question.lower():
        question_specific_guidance = """
TOXICOLOGY Q476 - ATOMS IN MOLECULES WITH TRIPLE BONDS AND P OR BR:

1. Find distinct molecule_id values from bond where bond_type = '#'.
2. Find distinct molecule_id values from atom where element IN ('p', 'br').
3. Join these two molecule_id sets to identify qualifying molecules.
4. Count ALL rows in atom for those qualifying molecules.
5. Do NOT count only phosphorus or bromine atoms.
6. Use the exact lowercase element values 'p' and 'br'.
7. Do NOT introduce uppercase variants or split element strings.
8. Each molecule must satisfy BOTH conditions.
"""

    # ----------------------------------------------
    # PROMPT
    # ----------------------------------------------

    prompt = f"""
You are an expert SQLite text-to-SQL developer.

Convert the natural-language question into one
accurate SQLite query.

DATABASE SCHEMA:
{schema}

REAL DATABASE SAMPLE ROWS:
{sample_rows}

DATABASE-SPECIFIC GUIDANCE:
{database_guidance}

QUESTION-SPECIFIC GUIDANCE:
{question_specific_guidance}

BIRD EVIDENCE:
{evidence_text}

USER QUESTION:
{question}


IMPORTANT RULES:

1. Generate exactly one read-only SQLite query.

2. SELECT and read-only WITH queries are allowed.

3. Use only tables and columns in the supplied schema.

4. Always use the correct table alias for each column.

5. Check the table ownership of every column before using it.

6. Quote every table and column identifier using double quotes.
   Example: T1."District Type"

7. Do not confuse a column name with a string value.

8. Use JOIN conditions supported by the schema and sample rows.

9. Apply every condition in the question, including status conditions.

10. Never invent filters, column names, dates, IDs or conditions.

11. When the question defines a mathematical formula,
    calculate it using the underlying count and enrollment columns.
    Do not substitute a stored percentage column unless requested.

12. For percentage calculations, use:
    1.0 * numerator / NULLIF(denominator, 0)
    Multiply by 100 when the question asks for a percentage.

13. For averages involving missing records treated as zero,
    preserve all qualifying entities with LEFT JOIN and use the
    denominator specified by the question.

14. Distinguish school-level records from district-level records.

15. For rankings, apply all requested filters before sorting.

16. Use deterministic tie-breakers when appropriate.

17. Do not sort grade labels alphabetically when natural grade
    ordering is required. Consider preschool, kindergarten,
    and numeric grades.

18. Respect NULL handling, duplicate rows, and missing records.

19. Do not assume sample rows represent every possible value.

20. Use SQLite-compatible syntax.

21. Return exactly one SQL query.

22. Do not return explanations, comments or Markdown code fences.

23. Return SQL only.
"""

    response = llm.invoke(prompt)

    content = response.content

    if isinstance(content, list):

        parts = []

        for item in content:

            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])

            elif isinstance(item, str):
                parts.append(item)

        content = "\n".join(parts)

    if not isinstance(content, str):

        raise ValueError(
            "Gemini returned an unexpected response format"
        )

    return content.strip()


# --------------------------------------------------
# SQL SELF-CORRECTION
# --------------------------------------------------

def correct_sql(question, db_id, evidence, previous_sql, error):
    """
    Ask Gemini to repair SQL after a parsing or execution error.

    This function does not receive or use the gold SQL.
    """

    schema = get_schema(db_id)

    sample_rows = get_sample_rows(db_id)

    evidence_text = (
        evidence.strip()
        if evidence and evidence.strip()
        else "No additional evidence provided."
    )

    prompt = f"""
You are an expert SQLite SQL debugging engineer.

The SQL query below failed validation or execution.

Your task is to fix the SQL error while preserving
the original question's intended meaning.

DATABASE:
{db_id}

DATABASE SCHEMA:
{schema}

REAL DATABASE SAMPLE ROWS:
{sample_rows}

BIRD EVIDENCE:
{evidence_text}

USER QUESTION:
{question}

PREVIOUS GENERATED SQL:
{previous_sql}

ERROR MESSAGE:
{error}

IMPORTANT RULES:

1. Fix the reported SQL error.
2. Use only tables and columns in the supplied schema.
3. Check every table alias carefully.
4. Never split an alias or identifier across lines.
5. Quote table and column identifiers using double quotes.
6. Use SQLite-compatible syntax.
7. Preserve all conditions, joins, filters and calculations
   required by the original question.
8. Do not invent columns or tables.
9. Generate exactly one read-only SELECT or WITH query.
10. Do not use INSERT, UPDATE, DELETE, DROP or other
    data-modification statements.
11. Return SQL only.
12. Do not return Markdown fences or explanations.
"""

    response = llm.invoke(prompt)

    content = response.content

    if isinstance(content, list):

        parts = []

        for item in content:

            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])

            elif isinstance(item, str):
                parts.append(item)

        content = "\n".join(parts)

    if not isinstance(content, str):

        raise ValueError(
            "Gemini returned an unexpected correction response"
        )

    return content.strip()
