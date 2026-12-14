"""Live end-to-end evaluation script for ZestRCM AI using local Ollama + SQLite."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.chatbot_service import ask_chatbot

SAMPLE_QUESTIONS = [
    "How many total claims are in the database?",
    "What is the total billed amount and total paid amount?",
    "What is the overall denial rate?",
    "Compare billed amount versus paid amount by insurance type.",
    "Which reason codes occur most frequently for denied claims?",
    "Show monthly claim volume and total paid amount trends.",
    "Show the top 10 providers by total billed amount.",
    "How many claims require follow-up by AR status?",
]


def main() -> None:
    passed = 0
    for idx, question in enumerate(SAMPLE_QUESTIONS, start=1):
        print(f"\n[{idx}/{len(SAMPLE_QUESTIONS)}] Q: {question}")
        res = ask_chatbot(question)
        if res.success:
            passed += 1
            print(f"  SQL: {res.validated_sql}")
            print(f"  Rows: {res.row_count} ({res.execution_time_ms:.1f} ms)")
            print(f"  Answer: {res.answer}")
        else:
            print(f"  FAILED: {res.error}")

    print(f"\nCompleted: {passed}/{len(SAMPLE_QUESTIONS)} succeeded.")


if __name__ == "__main__":
    main()
