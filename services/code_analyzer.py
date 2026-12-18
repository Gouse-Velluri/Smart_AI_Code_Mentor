import ast

SIMPLE_ERRORS = {
    "SyntaxError": "Python could not understand this statement. Check brackets, colons, parentheses, and quotes.",
    "IndentationError": "The spaces or tabs at the start of this line do not line up properly.",
    "TabError": "Avoid mixing tabs and spaces for indentation. Use 4 spaces per indent level.",
}

RESTRICTED_MODULES = {"subprocess", "socket", "requests", "os", "sys", "shutil", "ctypes", "importlib"}


def analyze_python(source: str) -> dict:
    """Analyze Python source code using AST for syntax errors and basic static checks."""
    if not source or not source.strip():
        return {
            "has_error": True,
            "type": "EmptyCode",
            "line": 1,
            "message": "No code was provided.",
            "simple": "Write your Python solution in the editor before running.",
            "warnings": [],
        }

    try:
        tree = ast.parse(source)
    except (SyntaxError, IndentationError) as exc:
        kind = type(exc).__name__
        simple = SIMPLE_ERRORS.get(kind, "Check the Python syntax near this line.")
        return {
            "has_error": True,
            "type": kind,
            "line": exc.lineno or 1,
            "offset": exc.offset or 0,
            "message": exc.msg or str(exc),
            "simple": f"Line {exc.lineno or 1}: {simple}",
            "warnings": [],
        }

    warnings = []
    loop_count = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.While)):
            loop_count += 1
        elif isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name.split(".")[0]
                if mod in RESTRICTED_MODULES:
                    warnings.append(f"Module '{mod}' is restricted in the sandbox environment.")
        elif isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module.split(".")[0]
            if mod in RESTRICTED_MODULES:
                warnings.append(f"Module '{mod}' is restricted in the sandbox environment.")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in {"eval", "exec", "__import__"}:
                warnings.append(f"Built-in '{node.func.id}()' is discouraged and restricted in the judge.")

    return {
        "has_error": False,
        "warnings": list(dict.fromkeys(warnings)),
        "loop_count": loop_count,
    }
