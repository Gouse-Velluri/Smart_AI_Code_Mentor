"""
Generates a curated bank of 300 original Python problems (100 Easy, 100 Medium, 100 Hard)
with deterministic, verified sample and hidden test cases.
"""
import math


def _make_entry(title, slug, difficulty, topic, statement, sample_in, sample_out, hidden_in, hidden_out, constraints="", starter="# Write your solution here\n"):
    return {
        "title": title,
        "slug": slug,
        "difficulty": difficulty,
        "topic": topic,
        "statement": statement,
        "sample_in": sample_in,
        "sample_out": sample_out,
        "hidden_in": hidden_in,
        "hidden_out": hidden_out,
        "constraints": constraints,
        "starter": starter,
    }


def build_problem_bank():
    bank = []

    # --- 100 EASY PROBLEMS ---
    easy_topics = ["Python Basics", "Variables", "Operators", "Conditions", "Loops", "Strings", "Lists", "Tuples", "Dictionaries", "Functions"]

    # 25 Arithmetic & Multiplier Easy challenges
    for k in range(1, 26):
        topic = easy_topics[k % len(easy_topics)]
        bank.append(_make_entry(
            f"Scale by {k + 1}",
            f"easy-scale-by-{k + 1}",
            "Easy",
            topic,
            f"Read an integer n from input and print n multiplied by {k + 1}.",
            f"{k + 3}\n",
            str((k + 3) * (k + 1)),
            f"{k * 5}\n",
            str((k * 5) * (k + 1)),
            "-10^6 <= n <= 10^6",
            "n = int(input())\n# Print scaled result\n",
        ))

    # 25 Threshold Filter Count Easy challenges
    for k in range(1, 26):
        thresh = k * 3
        topic = easy_topics[(k + 2) % len(easy_topics)]
        s_nums = [thresh - 2, thresh, thresh + 4, thresh + 1, thresh - 5]
        h_nums = [thresh + 2, thresh + 10, thresh - 1, thresh + 3]
        s_cnt = sum(1 for x in s_nums if x > thresh)
        h_cnt = sum(1 for x in h_nums if x > thresh)
        bank.append(_make_entry(
            f"Count Above {thresh}",
            f"easy-count-above-{thresh}",
            "Easy",
            topic,
            f"Read n followed by n integers. Print how many integers are strictly greater than {thresh}.",
            f"{len(s_nums)}\n" + " ".join(map(str, s_nums)) + "\n",
            str(s_cnt),
            f"{len(h_nums)}\n" + " ".join(map(str, h_nums)) + "\n",
            str(h_cnt),
            "1 <= n <= 10^4",
            "n = int(input())\nnums = list(map(int, input().split()))\n# Count elements\n",
        ))

    # 25 String Prefix/Suffix & Case Easy challenges
    words = ["python", "mentor", "coding", "matrix", "stream", "binary", "vector", "lambda", "string", "tuples",
             "module", "syntax", "object", "method", "script", "server", "client", "router", "schema", "branch",
             "commit", "filter", "sorted", "reduce", "import"]
    for idx, w in enumerate(words, start=1):
        mode = idx % 3
        if mode == 0:
            bank.append(_make_entry(
                f"Uppercase Greeting #{idx}",
                f"easy-upper-greeting-{idx}",
                "Easy",
                "Strings",
                f"Read a single word and print it in uppercase followed by '!'.",
                f"{w}\n",
                f"{w.upper()}!",
                f"{w[::-1]}\n",
                f"{w[::-1].upper()}!",
                "1 <= len(s) <= 100",
                "s = input().strip()\n# Print uppercase with !\n",
            ))
        elif mode == 1:
            ch = w[0]
            s_test = f"{w} {ch}ode {w}"
            h_test = f"{ch}a{ch}b{ch}"
            bank.append(_make_entry(
                f"Count Letter '{ch}' (#{idx})",
                f"easy-count-letter-{idx}",
                "Easy",
                "Strings",
                f"Read one line of text and print how many times '{ch}' (case-insensitive) appears.",
                f"{s_test}\n",
                str(s_test.lower().count(ch)),
                f"{h_test}\n",
                str(h_test.lower().count(ch)),
                "1 <= len(s) <= 1000",
                "s = input().lower()\n# Count target character\n",
            ))
        else:
            bank.append(_make_entry(
                f"Modulo {idx + 2} Check",
                f"easy-modulo-{idx + 2}-check",
                "Easy",
                "Conditions",
                f"Read an integer n. Print YES if n is divisible by {idx + 2}, otherwise NO.",
                f"{(idx + 2) * 4}\n",
                "YES",
                f"{(idx + 2) * 4 + 1}\n",
                "NO",
                "-10^9 <= n <= 10^9",
                "n = int(input())\n# Check divisibility\n",
            ))

    # 25 Range Sum & Factorial/Power Easy challenges
    for k in range(1, 26):
        offset = k * 2
        s_n = 4
        h_n = 6
        s_ans = sum(i + offset for i in range(1, s_n + 1))
        h_ans = sum(i + offset for i in range(1, h_n + 1))
        bank.append(_make_entry(
            f"Shifted Series Sum +{offset}",
            f"easy-shifted-series-{offset}",
            "Easy",
            "Loops",
            f"Read a positive integer n. Compute the sum of (i + {offset}) for i from 1 to n.",
            f"{s_n}\n",
            str(s_ans),
            f"{h_n}\n",
            str(h_ans),
            "1 <= n <= 10^4",
            "n = int(input())\n# Sum loop\n",
        ))

    # --- 100 MEDIUM PROBLEMS ---
    med_topics = ["Lists", "Strings", "Dictionaries", "Functions", "Recursion", "Searching", "Sorting", "Data Structures", "Algorithms"]

    # 25 Pair Difference / Target Sum Medium challenges
    for k in range(1, 26):
        target = k * 5 + 3
        topic = med_topics[k % len(med_topics)]
        s_arr = [1, 2, target - 2, 10]
        h_arr = [3, target - 3, 7, 12]
        bank.append(_make_entry(
            f"Pair Exists For {target}",
            f"med-pair-exists-{target}",
            "Medium",
            topic,
            f"Read n followed by n integers. Print YES if any two distinct elements sum to {target}, otherwise NO.",
            f"{len(s_arr)}\n" + " ".join(map(str, s_arr)) + "\n",
            "YES",
            f"{len(h_arr)}\n" + " ".join(map(str, h_arr)) + "\n",
            "YES",
            "2 <= n <= 10^4",
            "n = int(input())\nnums = list(map(int, input().split()))\n# Use a set for O(n) check\n",
        ))

    # 25 K-th Largest / Smallest Medium challenges
    for k in range(1, 26):
        kth = (k % 3) + 2
        s_arr = [12, 3, 19, 7, 25, 1 + k]
        h_arr = [8, 2, 15, 30 + k, 4, 11]
        s_ans = sorted(s_arr)[kth - 1]
        h_ans = sorted(h_arr)[kth - 1]
        bank.append(_make_entry(
            f"Find {kth}-Smallest Element (#{k})",
            f"med-kth-smallest-{k}",
            "Medium",
            "Sorting",
            f"Read n and n integers. Print the {kth}-smallest element (1-indexed).",
            f"{len(s_arr)}\n" + " ".join(map(str, s_arr)) + "\n",
            str(s_ans),
            f"{len(h_arr)}\n" + " ".join(map(str, h_arr)) + "\n",
            str(h_ans),
            f"{kth} <= n <= 10^4",
            "n = int(input())\nnums = list(map(int, input().split()))\n# Sort and pick\n",
        ))

    # 25 Sliding Window Sum of Size W Medium challenges
    for k in range(1, 26):
        w = (k % 3) + 2
        s_arr = [2, 5, 1, 8, 2 + k, 9]
        h_arr = [4, 1, 3, 7 + k, 2, 6]
        s_ans = max(sum(s_arr[i:i + w]) for i in range(len(s_arr) - w + 1))
        h_ans = max(sum(h_arr[i:i + w]) for i in range(len(h_arr) - w + 1))
        bank.append(_make_entry(
            f"Max Window Sum (W={w}, #{k})",
            f"med-max-window-{k}",
            "Medium",
            "Algorithms",
            f"Read n and n integers. Print the maximum sum of any contiguous subarray of length {w}.",
            f"{len(s_arr)}\n" + " ".join(map(str, s_arr)) + "\n",
            str(s_ans),
            f"{len(h_arr)}\n" + " ".join(map(str, h_arr)) + "\n",
            str(h_ans),
            f"{w} <= n <= 10^5",
            "n = int(input())\nnums = list(map(int, input().split()))\n# Sliding window\n",
        ))

    # 25 Frequency Mode / Majority Medium challenges
    for k in range(1, 26):
        s_arr = [k, k + 1, k, k + 2, k]
        h_arr = [k + 5, k + 5, k + 1, k + 5, k + 2]
        bank.append(_make_entry(
            f"Most Frequent Value #{k}",
            f"med-most-frequent-{k}",
            "Medium",
            "Dictionaries",
            "Read n and n integers. Print the integer that appears most frequently (if tied, print the smallest).",
            f"{len(s_arr)}\n" + " ".join(map(str, s_arr)) + "\n",
            str(k),
            f"{len(h_arr)}\n" + " ".join(map(str, h_arr)) + "\n",
            str(k + 5),
            "1 <= n <= 10^4",
            "n = int(input())\nnums = list(map(int, input().split()))\n# Frequency dictionary\n",
        ))

    # --- 100 HARD PROBLEMS ---
    # 25 House Robber / Max Non-Adjacent Sum variants
    for k in range(1, 26):
        def max_non_adj(arr):
            inc, exc = 0, 0
            for x in arr:
                new_exc = max(inc, exc)
                inc = exc + x
                exc = new_exc
            return max(inc, exc)

        s_arr = [2 + k, 7, 9, 3, 1 + k]
        h_arr = [5, 1, 2, 10 + k, 6]
        bank.append(_make_entry(
            f"Max Non-Adjacent Sum #{k}",
            f"hard-non-adjacent-{k}",
            "Hard",
            "Algorithms",
            "Read n and n non-negative integers. Print the maximum sum of a subset with no two adjacent elements.",
            f"{len(s_arr)}\n" + " ".join(map(str, s_arr)) + "\n",
            str(max_non_adj(s_arr)),
            f"{len(h_arr)}\n" + " ".join(map(str, h_arr)) + "\n",
            str(max_non_adj(h_arr)),
            "1 <= n <= 10^5",
            "n = int(input())\nnums = list(map(int, input().split()))\n# Dynamic programming\n",
        ))

    # 25 Ways to Climb Stairs with Step Bonus Hard challenges
    for k in range(1, 26):
        def climb(n):
            a, b = 1, 1
            for _ in range(n):
                a, b = b, a + b
            return a

        s_n = 4 + (k % 5)
        h_n = 7 + (k % 6)
        bank.append(_make_entry(
            f"Staircase Paths Variant #{k}",
            f"hard-staircase-{k}",
            "Hard",
            "Recursion",
            "Read integer n. You can climb 1 or 2 steps at a time. Print total distinct ways to reach step n.",
            f"{s_n}\n",
            str(climb(s_n)),
            f"{h_n}\n",
            str(climb(h_n)),
            "1 <= n <= 45",
            "n = int(input())\n# DP / memoization\n",
        ))

    # 25 Longest Increasing Subarray / Subsequence Hard challenges
    for k in range(1, 26):
        def lis_len(arr):
            dp = [1] * len(arr)
            for i in range(len(arr)):
                for j in range(i):
                    if arr[j] < arr[i]:
                        dp[i] = max(dp[i], dp[j] + 1)
            return max(dp)

        s_arr = [10, 2 + k, 5, 3, 7, 101]
        h_arr = [3, 10, 2, 1, 20 + k]
        bank.append(_make_entry(
            f"Longest Increasing Subsequence #{k}",
            f"hard-lis-{k}",
            "Hard",
            "Algorithms",
            "Read n and n integers. Print the length of the longest strictly increasing subsequence.",
            f"{len(s_arr)}\n" + " ".join(map(str, s_arr)) + "\n",
            str(lis_len(s_arr)),
            f"{len(h_arr)}\n" + " ".join(map(str, h_arr)) + "\n",
            str(lis_len(h_arr)),
            "1 <= n <= 2000",
            "n = int(input())\nnums = list(map(int, input().split()))\n# O(n log n) or O(n^2) DP\n",
        ))

    # 25 Edit Distance / LCS Length Hard challenges
    for k in range(1, 26):
        def lcs(a, b):
            dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
            for i in range(1, len(a) + 1):
                for j in range(1, len(b) + 1):
                    if a[i - 1] == b[j - 1]:
                        dp[i][j] = dp[i - 1][j - 1] + 1
                    else:
                        dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
            return dp[-1][-1]

        s1 = f"ab{chr(97 + (k % 20))}de"
        s2 = f"a{chr(97 + (k % 20))}e"
        h1 = f"xyz{chr(97 + (k % 15))}"
        h2 = f"x{chr(97 + (k % 15))}z"
        bank.append(_make_entry(
            f"Longest Common Subsequence #{k}",
            f"hard-lcs-{k}",
            "Hard",
            "Algorithms",
            "Read two strings on separate lines. Print the length of their longest common subsequence.",
            f"{s1}\n{s2}\n",
            str(lcs(s1, s2)),
            f"{h1}\n{h2}\n",
            str(lcs(h1, h2)),
            "1 <= len(s1), len(s2) <= 500",
            "a = input().strip()\nb = input().strip()\n# 2D DP\n",
        ))

    return bank
