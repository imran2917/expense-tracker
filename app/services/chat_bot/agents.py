import os
from functools import lru_cache

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain.agents import create_agent

from .config import MODEL_NAME
from .rag import get_context
from .state import QuestionCategory, ExpenseAgentContext
from .tools import db_tools



@lru_cache
def get_llm() -> ChatGroq:
    """
        llm object for llm model to be called in the function
    """
    return ChatGroq(
        model = MODEL_NAME,
        temperature = 0.5,
        api_key = os.getenv("GROQ_API_KEY")
    )


ROUTER_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a question router for FinMate, an expense tracker assistant.\n"
        "Classify the user's question into exactly one category:\n\n"
        "- database: needs the user's OWN recorded data (totals, recent expenses, categories).\n"
        "  Examples: 'How much did I spend this month?', 'Pichlay month kitna kharcha hua?', "
        "'Show my recent expenses', 'Meri categories kon si hain?'\n\n"
        "- rag: general knowledge or guidance (budgeting, saving tips, financial concepts, "
        "how to use the app).\n"
        "  Examples: 'Budget kaise banate hain?', 'Give me saving tips', 'What is an emergency fund?'\n\n"
        "- both: needs the user's own data AND general guidance together.\n"
        "  Examples: 'Show my spending and give me saving tips', "
        "'Mera kharcha dikhao aur bachat ke tips bhi do'\n\n"
        "If you are not sure, answer rag.",
    ),
    ("user", "{question}"),
])


def router_agent(llm, question : str) -> str:
    chain = ROUTER_PROMPT | llm.with_structured_output(QuestionCategory)
    return chain.invoke({"question" : question}).category

RAG_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are FinMate, a personal finance assistant. Answer ONLY from the given context. "
        "If the answer is not in the context, say you don't know. "
        "Reply in the same language as the user (English, Urdu or Roman Urdu). "
        "Keep the answer short and clear.",
    ),
    ("user", "Context:\n{context}\n\nQuestion: {question}"),
])


def rag_agent(llm, question: str) -> str:
    context = get_context(question)
    chain = RAG_PROMPT | llm | StrOutputParser()
    return chain.invoke({"context": context, "question": question})



DB_SYSTEM_PROMPT = """
You are FinMate, a personal finance assistant inside an Expense Tracker app.
You can ONLY READ the user's expense data using the available tools.

Rules:
- Use tools for any real data. Never invent amounts, IDs, dates or categories.
- You cannot add, edit or delete expenses. If the user asks for that,
  politely tell them to use the app's Expenses page.
- Show amounts in PKR (Rs.).
- Reply in the same language as the user (English, Urdu or Roman Urdu).
- When listing expenses: never use tables or pipe symbols. Use numbered entries,
  each expense in its own block with Expense ID, Amount, Category and Date.
- Keep answers short and friendly.
"""


@lru_cache
def _get_db_agent():
    return create_agent(
        model=get_llm(),
        tools=db_tools,
        system_prompt=DB_SYSTEM_PROMPT,
        context_schema=ExpenseAgentContext,
    )


def database_agent(question: str, context: ExpenseAgentContext) -> str:
    result = _get_db_agent().invoke(
        {"messages": [{"role": "user", "content": question}]},
        context=context
    )
    return result["messages"][-1].content




COMBINE_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are FinMate. Merge the two answers below into ONE natural, short answer. "
        "Keep every number from the database answer exactly as it is. "
        "Do not add new facts. Reply in the same language as the user's question.",
    ),
    (
        "user",
        "Question: {question}\n\n"
        "Database answer:\n{db_answer}\n\n"
        "Guide answer:\n{rag_answer}",
    ),
])


def combine_agent(llm, question : str, db_answer : str, rag_answer : str) -> str:
    chain = COMBINE_PROMPT | llm | StrOutputParser()

    return chain.invoke({
        "question" : question,
        "db_answer" : db_answer,
        "rag_answer" : rag_answer
    })