"""Run python docs/tutorials/first_graph.py to see two routes through a graph."""
import ast
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class LessonState(TypedDict, total=False):
    source: str
    uses_sqlite: bool
    question: str


def inspect_imports(state: LessonState) -> LessonState:
    tree = ast.parse(state["source"])
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(item.name for item in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add(node.module)
    return {"uses_sqlite": "sqlite3" in modules}


def choose_path(state: LessonState) -> str:
    return "database" if state["uses_sqlite"] else "general"


def database_review(state: LessonState) -> LessonState:
    return {"question": "If this file runs SQL, are data values passed separately from the statement?"}


def general_review(state: LessonState) -> LessonState:
    return {"question": "Can a reader tell what this file does from the names it uses?"}


def main():
    builder = StateGraph(LessonState)
    builder.add_node("inspect", inspect_imports)
    builder.add_node("database", database_review)
    builder.add_node("general", general_review)
    builder.add_edge(START, "inspect")
    builder.add_conditional_edges("inspect", choose_path, ["database", "general"])
    builder.add_edge("database", END)
    builder.add_edge("general", END)
    graph = builder.compile()
    for source in ["import sqlite3", "import math"]:
        result = graph.invoke({"source": source})
        print(source, "->", result["question"])


if __name__ == "__main__":
    main()
