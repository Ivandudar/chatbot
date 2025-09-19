import os
import json
import traceback

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_community.utilities.sql_database import SQLDatabase
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI

from tools import setup_tools as setup_db_tools
from dotenv import load_dotenv
from prefix import SQL_PREFIX
from db.db_schema import conversation_table
from boilerplate import get_drugs_for_client

from sqlalchemy import create_engine, insert, select
from datetime import datetime

# -------------------------
# 1. Завантажуємо ENV
# -------------------------
load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
llm = ChatOpenAI(model=OPENAI_MODEL)

POSTGRES_USER = os.getenv("PG_USER")
POSTGRES_PASSWORD = os.getenv("PG_PASSWORD")
POSTGRES_PORT = os.getenv("PG_PORT")
POSTGRES_DB = os.getenv("PG_DB")
limit = os.getenv("QUERY_LIMIT", 50)

connection_string = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@localhost:{POSTGRES_PORT}/{POSTGRES_DB}"
db = SQLDatabase.from_uri(connection_string)
engine = create_engine(connection_string)

phone_number = "+1-555-222-3333"
prefix = SQL_PREFIX.format(
    table_names=db.get_usable_table_names(),
    phone_number=phone_number,
    get_drugs_for_client=get_drugs_for_client,
    limit=limit
)

tools = setup_db_tools(db, llm)
system_message = SystemMessage(content=prefix)
agent_executor = create_react_agent(llm, tools, prompt=system_message)


def load_conversation_history():
    with engine.begin() as conn:
        rows = conn.execute(select(conversation_table)).fetchall()
        return [{"question": r.question, "answer": r.answer} for r in rows]

conversation_history = load_conversation_history()


MAX_HISTORY = os.getenv("MAX_HISTORY", 6)

def handle_agent_stream(prompt: str, conversation_history):
    # беремо лише останні MAX_HISTORY записів
    context_entries = conversation_history[-MAX_HISTORY:]
    context = "\n".join([f"Q: {e['question']}\nA: {e['answer']}" for e in context_entries])

    consolidated_prompt = f"""
    Previous conversation:
    {context}

    New question: {prompt}

    Please answer the new question, taking into account the context from the previous conversation if relevant.
    """

    final_prompt = consolidated_prompt if context_entries else prompt

    try:
        full_answer = ""
        stream = agent_executor.stream({"messages": [HumanMessage(content=final_prompt)]})

        for s in stream:
            agent_messages = s.get("agent", {}).get("messages", [])
            for msg in agent_messages:
                if getattr(msg, "content", None):
                    try:
                        parsed = json.loads(msg.content)
                        pretty = json.dumps(parsed, ensure_ascii=False, indent=2)
                        print(pretty)
                        full_answer += pretty + "\n"
                    except Exception:
                        print(msg.content)
                        full_answer += msg.content + "\n"

                tool_calls = getattr(msg, "tool_calls", None)
                if tool_calls:
                    print("[tool_calls]")
                    for call in tool_calls:
                        print(f"Tool call requested: {call.get('name')} with args: {call.get('args')}")

        # зберігаємо в пам’ять
        conversation_history.append({"question": prompt, "answer": full_answer.strip()})

        # зберігаємо в базу
        with engine.begin() as conn:
            conn.execute(
                insert(conversation_table).values(
                    question=prompt,
                    answer=full_answer.strip(),
                    created_at=datetime.now(),
                )
            )

        print("---- done ----")

    except Exception:
        print("Помилка під час взаємодії з агентом:")
        traceback.print_exc()



def console_loop():
    while True:
        try:
            line = input("\n> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye")
            break

        if not line:
            continue

        handle_agent_stream(line, conversation_history)


if __name__ == "__main__":
    console_loop()
