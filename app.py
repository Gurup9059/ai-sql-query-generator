import streamlit as st

from sql_generator import generate_sql
from sql_validator import validate_sql
from database_executor import execute_sql


# --------------------------------
# Page Configuration
# --------------------------------

st.set_page_config(
    page_title="AI SQL Query Generator",
    page_icon="🤖",
    layout="wide"
)


# --------------------------------
# Initialize Query History
# --------------------------------

if "query_history" not in st.session_state:
    st.session_state.query_history = []


# --------------------------------
# Header
# --------------------------------

st.title("🤖 AI SQL Query Generator")

st.write(
    "Ask questions about your company database using natural language."
)


# --------------------------------
# Sidebar
# --------------------------------

with st.sidebar:

    st.header("📊 Database")

    st.write("**Database:** company.db")

    st.write("**Tables:**")

    st.write("""
    - customers
    - products
    - orders
    """)

    st.divider()

    st.header("💡 Example Questions")

    st.write("""
    - Show all customers from Chennai
    - Who are the top 5 customers by sales?
    - What products are available?
    - What is the total sales amount?
    - Which product has been sold the most?
    """)

    st.divider()

    st.header("🕘 Query History")

    if st.session_state.query_history:

        for index, item in enumerate(
            reversed(st.session_state.query_history),
            start=1
        ):

            st.write(
                f"**{index}. {item['question']}**"
            )

    else:

        st.write("No queries yet.")


# --------------------------------
# Question Input
# --------------------------------

question = st.text_input(
    "Enter your question",
    placeholder="Example: Who are the top 5 customers by sales?"
)


# --------------------------------
# Generate & Execute Button
# --------------------------------

if st.button(
    "🚀 Generate & Execute",
    use_container_width=True
):

    if not question.strip():

        st.warning("⚠️ Please enter a question.")

    else:

        try:

            # --------------------------------
            # Generate SQL
            # --------------------------------

            with st.spinner("🤖 Generating SQL..."):

                sql = generate_sql(question)


            st.subheader("📝 Generated SQL")

            st.code(
                sql,
                language="sql"
            )


            # --------------------------------
            # Validate SQL
            # --------------------------------

            is_valid, validation_result = validate_sql(sql)


            if not is_valid:

                st.error(
                    f"❌ SQL query rejected: {validation_result}"
                )

            else:

                st.success(
                    "✅ SQL query validated successfully."
                )


                # --------------------------------
                # Execute SQL
                # --------------------------------

                with st.spinner(
                    "🔍 Executing SQL query..."
                ):

                    columns, results = execute_sql(
                        validation_result
                    )


                # --------------------------------
                # Display Results
                # --------------------------------

                st.subheader("📊 Query Results")


                if results:

                    data = [
                        dict(zip(columns, row))
                        for row in results
                    ]

                    st.dataframe(
                        data,
                        use_container_width=True,
                        hide_index=True
                    )

                    st.success(
                        f"✅ {len(results)} row(s) returned."
                    )

                else:

                    st.info(
                        "ℹ️ Query executed successfully, "
                        "but no results were found."
                    )


                # --------------------------------
                # Save Query History
                # --------------------------------

                st.session_state.query_history.append(
                    {
                        "question": question,
                        "sql": validation_result
                    }
                )


        # --------------------------------
        # Error Handling
        # --------------------------------

        except RuntimeError as e:

            st.error(
                f"❌ Database error: {str(e)}"
            )

        except Exception as e:

            st.error(
                "❌ Something went wrong while processing "
                "your question."
            )

            st.caption(
                "Please try rephrasing your question."
            )


# --------------------------------
# Full Query History
# --------------------------------

if st.session_state.query_history:

    st.divider()

    st.subheader("🕘 Query History")

    for index, item in enumerate(
        reversed(st.session_state.query_history),
        start=1
    ):

        with st.expander(
            f"{index}. {item['question']}"
        ):

            st.write("**Generated SQL:**")

            st.code(
                item["sql"],
                language="sql"
            )


# --------------------------------
# Footer
# --------------------------------

st.divider()

st.caption(
    "AI SQL Query Generator • "
    "Gemini + LangChain + SQLite + Streamlit"
)