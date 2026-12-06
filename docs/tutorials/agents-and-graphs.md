# Your first review graph

Start with a Python function. You give it an input, it does a job, and it returns a result. In a review workflow, one function might find the imports in a file. Another might check the names of its variables.

## What does a language model do?

A **language model** takes a prompt and generates a response. In a review, a prompt might ask the model to explain an unused import to someone learning Python. Its explanation is a proposal. Code can check whether the lint tool actually reported an unused import at that line.

A **tool** is a callable operation, such as a linter or a database lookup. A **chain** connects operations in a preset order. In CodeMentor, the quality chain fills in a prompt, calls a model, and asks for a finding with named fields such as the file and line number.

An **agent** can use the current information to decide its next action. For instance, it might choose to inspect a function before answering. CodeMentor also uses the word *agent* for narrower specialists with a fixed job. Its QualityAgent runs the quality chain once. Looking at who chooses the next action helps you tell these designs apart.

## Run a workflow without a model

From the project root, use the project Python environment:

```powershell
.\.venv\Scripts\python.exe docs/tutorials/first_graph.py
```

Before you run it, predict which example will reach the database review. The first input imports sqlite3. The second imports math.

| LangGraph word | Meaning in the example |
| --- | --- |
| State | The input source, whether it imports sqlite3, and the review question |
| Node | A function that reads state and returns the fields it wants to update |
| Edge | A connection that specifies the next node |
| Conditional edge | A function that reads state and chooses a connection |
| Compile | Turn the graph definition into a runnable workflow |
| Invoke | Run the workflow once with an input |

Follow the first input by hand. It begins with only the source. The inspect node reads the imports and adds `uses_sqlite=True`. The routing function sees that value and chooses the database node. That node adds a review question. At END, the result contains all three fields.

The import gives the reviewer a reason to ask about database use. By itself it proves neither that the file issues a query nor that a query is unsafe.

## Try an experiment

1. Add a third source string, `from sqlite3 import connect`. Predict the route before running it.
2. Change the general review question. Which outputs change?
3. Add a second import to the math example. What happens if either import is sqlite3?

Now open `ai/graph/workflow.py`. Find the node named `analyze`, then the conditional edge that calls `dispatch`. The production graph can schedule several specialists for one file. Each adds results to the shared state. Later nodes group duplicate findings, verify available evidence, and compute scores.

**Check your understanding.** If one specialist proposes a serious issue but the analyzer cannot confirm it, should its suggestion reduce the score? In this project only confirmed findings affect the score. A review suggestion can still be useful while its evidence is uncertain.
