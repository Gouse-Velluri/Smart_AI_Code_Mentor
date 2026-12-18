"""Generates 3 progressive hints (theoretical + visual flow) for every problem."""


TOPIC_CONCEPTS = {
    "Python Basics": ("Standard I/O & Variables", "Read input with input(), store values in variables, and format output cleanly with print()."),
    "Variables": ("Variable Assignment & Swapping", "Track variable state step by step; Python supports tuple unpacking (a, b = b, a)."),
    "Operators": ("Arithmetic & Modulo Operators", "Use +, -, *, /, //, %, and format floats with :.2f when decimals are required."),
    "Conditions": ("Branching Logic (if / elif / else)", "Evaluate boolean conditions carefully and handle boundary cases first."),
    "Loops": ("Iteration & Accumulators", "Initialize an accumulator before the loop, update it on every iteration, and print after the loop finishes."),
    "Strings": ("String Indexing, Slicing & Case", "Strings are immutable sequences; normalize case with .lower()/.upper() and use slicing or loops."),
    "Lists": ("Dynamic Arrays & Traversal", "Use len(nums) to avoid index-out-of-range errors, or iterate directly over elements."),
    "Tuples": ("Immutable Sequences & Unpacking", "Store fixed-size pairs as tuples and unpack them cleanly during iteration."),
    "Dictionaries": ("Hash Maps & Frequency Counting", "Use dict.get(key, 0) + 1 for O(1) average lookup and counting."),
    "Functions": ("Modular Decomposition", "Separate input/output from core logic by writing a reusable function with clear parameters."),
    "Recursion": ("Base Case & Recursive Step", "Always define a terminating base case first, then reduce the problem size on each recursive call."),
    "Searching": ("Binary Search & Target Bounds", "Maintain low and high pointers; shrink the search space by half on each comparison."),
    "Sorting": ("Ordering & Two-Pointer Merge", "Sort elements or merge sorted sequences using two index pointers in linear time."),
    "Data Structures": ("Stacks & LIFO Ordering", "Use a list as a stack (.append() / .pop()) to match nested brackets or recent state."),
    "Algorithms": ("Greedy, Sliding Window & Dynamic Programming", "Break the problem into overlapping subproblems or maintain a sliding window state."),
}


def build_problem_hints(problem, sample_tests):
    concept_title, concept_desc = TOPIC_CONCEPTS.get(
        problem.topic,
        ("Problem Decomposition", "Break the task into Input -> Processing -> Output."),
    )
    sample_in = sample_tests[0].input_data.strip().replace("\n", " | ") if sample_tests else "stdin"
    sample_out = sample_tests[0].expected_output.strip().replace("\n", " | ") if sample_tests else "stdout"
    sample_in_short = (sample_in[:26] + "...") if len(sample_in) > 29 else sample_in
    sample_out_short = (sample_out[:26] + "...") if len(sample_out) > 29 else sample_out

    complexity = {
        "Easy": "Time: O(n) or O(1) · Space: O(1) or O(n)",
        "Medium": "Time: O(n) or O(n log n) · Space: O(n)",
        "Hard": "Time: O(n^2) or O(n log n) DP · Space: O(n)",
    }.get(problem.difficulty, "Time: O(n)")

    return [
        {
            "level": 1,
            "title": f"Hint 1 (Theoretical Concept): {concept_title}",
            "concept_title": concept_title,
            "theory": f"{concept_desc} Focus on what '{problem.title}' asks: {problem.statement}",
            "visual": f"[Read Input] ---> [{concept_title}] ---> [Print Exact Result]",
            "sample_in_short": sample_in_short,
            "sample_out_short": sample_out_short,
            "complexity": complexity,
        },
        {
            "level": 2,
            "title": "Hint 2 (Visual Trace & Approach)",
            "concept_title": concept_title,
            "theory": f"Trace the sample step-by-step before coding. Check constraints ({problem.constraints or 'standard limits'}) and edge cases (0, negative values, or single elements).",
            "visual": f"Sample Input:  {sample_in}\n      |\n      v  (Apply {problem.topic} rules)\nSample Output: {sample_out}",
            "sample_in_short": sample_in_short,
            "sample_out_short": sample_out_short,
            "complexity": complexity,
        },
        {
            "level": 3,
            "title": "Hint 3 (Algorithm Pseudocode & Complexity)",
            "concept_title": concept_title,
            "theory": f"Expected Efficiency: {complexity}. Follow the structured pseudocode below without skipping boundary checks.",
            "visual": (
                "1. Parse input values from stdin\n"
                f"2. Initialize state for {problem.topic}\n"
                "3. Process each element / subproblem\n"
                "4. Print only the final formatted answer"
            ),
            "sample_in_short": sample_in_short,
            "sample_out_short": sample_out_short,
            "complexity": complexity,
        },
    ]
