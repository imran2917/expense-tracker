from typing import Literal

from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime

from .agents import (
    get_llm, router_agent, rag_agent, database_agent, combine_agent
)
from .state import ChatState, ExpenseAgentContext


def router_node(state: ChatState) -> dict:
    category = router_agent(get_llm(), state.question)
    return {"category": category}

def database_node(state: ChatState, runtime: Runtime[ExpenseAgentContext]) -> dict:
    answer = database_agent(state.question, runtime.context)
    return {"db_answer": answer}


def rag_node(state: ChatState) -> dict:
    answer = rag_agent(get_llm(), state.question)
    return {"rag_answer": answer}


def combine_node(state: ChatState) -> dict:
    # Sirf ek jawab ho to seedha wahi (extra LLM call nahi)
    if state.db_answer and state.rag_answer:
        answer = combine_agent(
            get_llm(), state.question, state.db_answer, state.rag_answer
        )
    else:
        answer = state.db_answer or state.rag_answer
    return {"answer": answer}



def route_question(state: ChatState) -> list[Literal["database_node", "rag_node"]]:
    if state.category == "database":
        return ["database_node"]
    if state.category == "rag":
        return ["rag_node"]
    return ["database_node", "rag_node"]   # both: dono parallel



def build_chat_graph():
    builder = StateGraph(ChatState, context_schema=ExpenseAgentContext)

    builder.add_node("router_node", router_node)
    builder.add_node("database_node", database_node)
    builder.add_node("rag_node", rag_node)
    builder.add_node("combine_node", combine_node)

    builder.add_edge(START, "router_node")
    builder.add_conditional_edges(
        "router_node",
        route_question,
        ["database_node", "rag_node"],
    )
    builder.add_edge("database_node", "combine_node")
    builder.add_edge("rag_node", "combine_node")
    builder.add_edge("combine_node", END)

    return builder.compile()