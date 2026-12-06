# Python readability and maintainability

Use descriptive names and give each function a clear responsibility. Extract separate decisions into small functions when their names can explain the intent. Complexity is a signal to inspect a function and its tests.

Python evaluates default arguments when it defines the function. If callers should receive an independent list or dictionary, use a sentinel such as None and create the collection inside the function.

Handle specific exceptions where the program can recover. A bare exception handler can hide failures from callers. Remove unused imports so dependencies remain clear and linters can identify genuine issues.
