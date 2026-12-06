# Tests and boundary conditions

Write tests around observable behavior. Prepare a small input, call the public function, and assert the result or failure that callers rely on. Give a test a name that explains the situation and outcome.

Exercise the ordinary case, the limits of accepted input, and expected failures. For decision-heavy code, identify each meaningful branch and choose inputs that reach it.

Use small, deterministic fixtures. Replace network or service dependencies where practical so unit tests run quickly and give repeatable results. Add integration tests for behavior that depends on how components work together.
