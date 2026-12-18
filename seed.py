from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from extensions import db
from models import User, Problem, TestCase, Contest, Progress, Submission, Achievement
from services.problem_bank import build_problem_bank

# 26 original Python problems covering all required topics and difficulty tiers.
PROBLEMS = [
    ("Hello Variable Greeting", "hello-variable-greeting", "Easy", "Python Basics",
     "Read a student's name from input and store it in a variable. Print: Welcome, <name>!",
     "Aarav\n", "Welcome, Aarav!", "1 <= len(name) <= 50",
     "name = input().strip()\n# Print the greeting\n"),
    ("Swap Two Numbers", "swap-two-numbers", "Easy", "Variables",
     "Read two integers a and b on one line. Swap their values and print them separated by a space.",
     "10 25\n", "25 10", "-10^6 <= a, b <= 10^6",
     "a, b = map(int, input().split())\n# Swap a and b and print\n"),
    ("Simple Interest Calculator", "simple-interest", "Easy", "Operators",
     "Read principal P, rate R, and time T (space-separated). Print simple interest (P * R * T) / 100 formatted to 2 decimal places.",
     "1000 5 2\n", "100.00", "P, R, T > 0",
     "p, r, t = map(float, input().split())\n# Calculate and print with :.2f\n"),
    ("Even or Odd", "even-odd", "Easy", "Conditions",
     "Read one integer. Print Even if divisible by 2, otherwise Odd.",
     "8\n", "Even", "-10^9 <= n <= 10^9",
     "n = int(input())\n# Check parity\n"),
    ("Sum of List Elements", "sum-list", "Easy", "Lists",
     "Read n followed by n integers on the next line. Print their sum.",
     "5\n2 4 6 8 10\n", "30", "1 <= n <= 10^4",
     "n = int(input())\nnums = list(map(int, input().split()))\n# Print sum\n"),
    ("Largest Number", "largest-number", "Easy", "Lists",
     "Read n followed by n integers. Print the largest value.",
     "5\n4 9 2 7 1\n", "9", "1 <= n <= 10^4",
     "n = int(input())\nnums = list(map(int, input().split()))\n# Print largest\n"),
    ("Factorial", "factorial", "Easy", "Loops",
     "Read a non-negative integer n. Print n factorial.",
     "5\n", "120", "0 <= n <= 12",
     "n = int(input())\n# Compute n!\n"),
    ("Reverse String", "reverse-string", "Easy", "Strings",
     "Read one line and print the string reversed.",
     "mentor\n", "rotnem", "1 <= len(s) <= 1000",
     "s = input().rstrip('\\n')\n# Print reversed string\n"),
    ("Count Vowels", "count-vowels", "Easy", "Strings",
     "Read one line and print the number of vowels (a, e, i, o, u), case-insensitive.",
     "Education\n", "5", "1 <= len(s) <= 1000",
     "s = input()\n# Count vowels\n"),
    ("Palindrome Check", "palindrome", "Easy", "Strings",
     "Read one line. Print YES if it is a palindrome ignoring letter case, otherwise NO.",
     "Level\n", "YES", "1 <= len(s) <= 1000",
     "s = input().strip()\n# Check palindrome\n"),
    ("Fizz Buzz", "fizz-buzz", "Easy", "Loops",
     "Read n. Print values 1..n, replacing multiples of 3 with Fizz, 5 with Buzz, and both with FizzBuzz, one per line.",
     "5\n", "1\n2\nFizz\n4\nBuzz", "1 <= n <= 1000",
     "n = int(input())\n# Loop 1 to n\n"),
    ("Word Count", "word-count", "Easy", "Strings",
     "Read a sentence and print the number of whitespace-separated words.",
     "learn python every day\n", "4", "0 <= len(s) <= 2000",
     "s = input()\n# Count words\n"),
    ("Tuple Pair Sum", "tuple-pair-sum", "Easy", "Tuples",
     "Read n pairs of integers (one pair per line). Store each as a tuple and print the sum of all pair products (a * b).",
     "3\n2 3\n4 5\n1 10\n", "36", "1 <= n <= 1000",
     "n = int(input())\npairs = [tuple(map(int, input().split())) for _ in range(n)]\n# Compute sum of products\n"),
    ("Power Function", "power-function", "Easy", "Functions",
     "Write a function power(base, exp) and read base and exp from input. Print base raised to exp.",
     "2 5\n", "32", "0 <= exp <= 20",
     "def power(base, exp):\n    pass\n\nb, e = map(int, input().split())\nprint(power(b, e))\n"),
    ("Second Largest", "second-largest", "Medium", "Lists",
     "Read n and n integers. Print the second-largest distinct number.",
     "5\n4 1 9 9 6\n", "6", "At least two distinct values.",
     "n = int(input())\nnums = list(map(int, input().split()))\n# Find second largest distinct\n"),
    ("Anagram Check", "anagram-check", "Medium", "Strings",
     "Read two lines. Print YES if they are anagrams (ignoring spaces and case), otherwise NO.",
     "listen\nsilent\n", "YES", "1 <= len(s) <= 1000",
     "a = input()\nb = input()\n# Check anagram\n"),
    ("Remove Duplicates", "remove-duplicates", "Medium", "Lists",
     "Read n and n integers. Print unique values in original order, space-separated.",
     "5\n1 2 1 3 2\n", "1 2 3", "1 <= n <= 10^4",
     "n = int(input())\nnums = list(map(int, input().split()))\n# Preserve order\n"),
    ("Binary Search", "binary-search", "Medium", "Searching",
     "Read n, n sorted integers, then target. Print target index (0-based) or -1 if not found.",
     "5\n1 3 5 7 9\n7\n", "3", "1 <= n <= 10^5",
     "n = int(input())\narr = list(map(int, input().split()))\ntarget = int(input())\n# Implement binary search\n"),
    ("Character Frequency", "char-frequency", "Medium", "Dictionaries",
     "Read one line and print each character and count in sorted character order (e.g. a:2 b:1).",
     "aba\n", "a:2 b:1", "1 <= len(s) <= 1000",
     "s = input().strip()\n# Use a dictionary to count\n"),
    ("Merge Sorted Lists", "merge-sorted", "Medium", "Sorting",
     "Read n, first sorted list, m, second sorted list. Print merged sorted values space-separated.",
     "3\n1 4 7\n2\n2 5\n", "1 2 4 5 7", "1 <= n, m <= 10^4",
     "n = int(input())\na = list(map(int, input().split()))\nm = int(input())\nb = list(map(int, input().split()))\n# Merge a and b\n"),
    ("Valid Parentheses", "valid-parentheses", "Medium", "Data Structures",
     "Read a bracket string containing (), [], {}. Print YES if valid and correctly nested, else NO.",
     "([]{})\n", "YES", "1 <= len(s) <= 10^4",
     "s = input().strip()\n# Use a stack\n"),
    ("Recursive Sum", "recursive-sum", "Medium", "Recursion",
     "Read n. Print sum from 1 to n using recursion.",
     "5\n", "15", "0 <= n <= 500",
     "def rec_sum(n):\n    pass\n\nn = int(input())\nprint(rec_sum(n))\n"),
    ("Rotate List", "rotate-list", "Medium", "Lists",
     "Read n, n integers, and k. Rotate the list right by k positions and print space-separated.",
     "4\n1 2 3 4\n1\n", "4 1 2 3", "1 <= n <= 10^4, 0 <= k <= 10^6",
     "n = int(input())\nnums = list(map(int, input().split()))\nk = int(input())\n# Rotate right by k\n"),
    ("Two Sum Indices", "two-sum-indices", "Medium", "Algorithms",
     "Read n, n integers, and target. Print the two 0-based indices (i j with i < j) that add up to target.",
     "4\n2 7 11 15\n9\n", "0 1", "Exactly one valid pair exists.",
     "n = int(input())\nnums = list(map(int, input().split()))\ntarget = int(input())\n# Find pair indices\n"),
    ("Longest Increasing Subsequence Length", "lis-length", "Hard", "Algorithms",
     "Read n followed by n integers. Print the length of the longest strictly increasing subsequence.",
     "6\n10 9 2 5 3 7\n", "3", "1 <= n <= 2000",
     "n = int(input())\nnums = list(map(int, input().split()))\n# Compute LIS length\n"),
    ("Min Coin Change", "min-coin-change", "Hard", "Algorithms",
     "Read n coin denominations, then target amount A. Print minimum coins needed to form A, or -1 if impossible.",
     "3\n1 2 5\n11\n", "3", "1 <= n <= 20, 0 <= A <= 5000",
     "n = int(input())\ncoins = list(map(int, input().split()))\namount = int(input())\n# Dynamic programming\n"),
]

HIDDEN_CASES = {
    "hello-variable-greeting": ("Meera\n", "Welcome, Meera!"),
    "swap-two-numbers": ("-5 12\n", "12 -5"),
    "simple-interest": ("2500 4 3\n", "300.00"),
    "even-odd": ("11\n", "Odd"),
    "sum-list": ("3\n-2 5 7\n", "10"),
    "largest-number": ("4\n-8 -3 -10 -1\n", "-1"),
    "factorial": ("0\n", "1"),
    "reverse-string": ("abc\n", "cba"),
    "count-vowels": ("PYTHON\n", "1"),
    "palindrome": ("Python\n", "NO"),
    "fizz-buzz": ("3\n", "1\n2\nFizz"),
    "word-count": ("  hello   world  \n", "2"),
    "tuple-pair-sum": ("2\n5 4\n0 9\n", "20"),
    "power-function": ("3 0\n", "1"),
    "second-largest": ("4\n10 10 2 8\n", "8"),
    "anagram-check": ("Dormitory\nDirty room\n", "YES"),
    "remove-duplicates": ("4\n3 3 2 1\n", "3 2 1"),
    "binary-search": ("3\n1 4 8\n6\n", "-1"),
    "char-frequency": ("banana\n", "a:3 b:1 n:2"),
    "merge-sorted": ("2\n1 3\n3\n2 4 6\n", "1 2 3 4 6"),
    "valid-parentheses": ("(]\n", "NO"),
    "recursive-sum": ("0\n", "0"),
    "rotate-list": ("3\n1 2 3\n4\n", "3 1 2"),
    "two-sum-indices": ("3\n3 2 4\n6\n", "1 2"),
    "lis-length": ("5\n5 4 3 2 1\n", "1"),
    "min-coin-change": ("1\n2\n3\n", "-1"),
}


def seed_data():
    if not User.query.first():
        admin = User(
            name="Platform Admin",
            email="admin@smartmentor.local",
            password_hash=generate_password_hash("Admin@12345"),
            role="admin",
            points=0,
        )
        demo_student = User(
            name="Demo Student",
            email="student@smartmentor.local",
            password_hash=generate_password_hash("Student@12345"),
            role="student",
            points=35,
            streak_days=3,
            last_active_date=datetime.utcnow().date(),
        )
        demo_aarav = User(
            name="Aarav Sharma",
            email="aarav@smartmentor.local",
            password_hash=generate_password_hash("Student@12345"),
            role="student",
            points=85,
            streak_days=5,
            last_active_date=datetime.utcnow().date(),
        )
        demo_priya = User(
            name="Priya Nair",
            email="priya@smartmentor.local",
            password_hash=generate_password_hash("Student@12345"),
            role="student",
            points=60,
            streak_days=4,
            last_active_date=datetime.utcnow().date(),
        )
        db.session.add_all([admin, demo_student, demo_aarav, demo_priya])
        db.session.commit()

    existing_slugs = {row[0] for row in db.session.query(Problem.slug).all()}

    for title, slug, diff, topic, statement, inp, out, constraints, starter in PROBLEMS:
        if slug in existing_slugs:
            continue
        p = Problem(
            title=title,
            slug=slug,
            difficulty=diff,
            topic=topic,
            statement=statement,
            constraints=constraints,
            starter_code=starter,
            is_published=True,
        )
        db.session.add(p)
        db.session.flush()
        db.session.add(TestCase(problem_id=p.id, input_data=inp, expected_output=out, is_hidden=False))
        h_in, h_out = HIDDEN_CASES[slug]
        db.session.add(TestCase(problem_id=p.id, input_data=h_in, expected_output=h_out, is_hidden=True))
        existing_slugs.add(slug)

    for entry in build_problem_bank():
        if entry["slug"] in existing_slugs:
            continue
        p = Problem(
            title=entry["title"],
            slug=entry["slug"],
            difficulty=entry["difficulty"],
            topic=entry["topic"],
            statement=entry["statement"],
            constraints=entry["constraints"],
            starter_code=entry["starter"],
            is_published=True,
        )
        db.session.add(p)
        db.session.flush()
        db.session.add(TestCase(problem_id=p.id, input_data=entry["sample_in"], expected_output=entry["sample_out"], is_hidden=False))
        db.session.add(TestCase(problem_id=p.id, input_data=entry["hidden_in"], expected_output=entry["hidden_out"], is_hidden=True))
        existing_slugs.add(entry["slug"])

    db.session.commit()

    if not Contest.query.first():
        now = datetime.utcnow()
        c1 = Contest(
            title="Python Fundamentals Sprint #1",
            description="A beginner-friendly challenge set covering basics, lists, and strings.",
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(days=7),
            status="Active",
            problem_ids="4,5,6,8",
        )
        c2 = Contest(
            title="Weekly Algorithm Challenge #2",
            description="Intermediate problem solving with searching, sorting, and data structures.",
            start_time=now + timedelta(days=2),
            end_time=now + timedelta(days=9),
            status="Scheduled",
            problem_ids="18,20,21,24",
        )
        db.session.add_all([c1, c2])
        db.session.commit()
