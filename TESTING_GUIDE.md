# Manual testing guide (based on report page 12)

| Test | Action | Expected result |
|---|---|---|
| Registration | Register valid email/password | Account created; logged in |
| Duplicate email | Register same email again | Clear validation error |
| Authentication | Wrong password | Login rejected |
| Catalogue | Filter Easy + Strings | Only matching published problems |
| Syntax | Submit `if True print("x")` | Syntax Error with line number |
| Judge accepted | Solve Sum of List Elements | Accepted after all tests |
| Judge wrong answer | Print a constant wrong value | Wrong Answer |
| Timeout | Submit an infinite loop | Time Limit Exceeded |
| AI levels | Request 1, 2 and 3 | Concept, approach and pseudocode respectively |
| AI unavailable | Leave XAI_API_KEY unset | Helpful fallback; judge still works |
| Authorization | Student opens `/admin` | HTTP 403 |
| Persistence | Refresh dashboard after solve | Solved count remains |
| Hidden tests | Inspect browser problem payload | Hidden inputs/outputs are not sent |

For a reliable judge test, start Docker and the worker in separate terminals. Never expose the development Flask server to the public internet.
