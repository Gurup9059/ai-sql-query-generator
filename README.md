## 🏗️ System Architecture

The AI SQL Query Generator follows an end-to-end AI-powered REST API architecture.

```text
                    User
                      │
                      ▼
              FastAPI REST API
                      │
                HTTP + JSON
                      │
                      ▼
                  Gemini LLM
                      │
                      ▼
               SQL Generation
                      │
                      ▼
                SQL Validator
                /            \
               /              \
             ❌                ✅
          Reject                │
                                ▼
                         SQLite Database
                                │
                                ▼
                         Query Execution
                                │
                                ▼
                         Query Results
                                │
                                ▼
                          JSON Response