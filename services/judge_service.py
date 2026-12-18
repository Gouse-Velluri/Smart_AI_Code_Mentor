"""
Judge service: supports Docker-isolated execution (production/worker) and a clearly marked
local-only prototype runner for development across 10 programming languages.
"""
import os
import sys
import time
import shutil
import tempfile
import subprocess
from flask import current_app
from services.language_config import LANGUAGES


def _docker_available() -> bool:
    try:
        res = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=3)
        return res.returncode == 0
    except Exception:
        return False


def _prepare_local_commands(language: str, temp_dir: str, source_path: str):
    """Return (compile_cmd_or_None, run_cmd, required_binary) for local prototype execution."""
    if language == "python":
        return None, [sys.executable, "-I", source_path], sys.executable
    if language == "javascript":
        return None, ["node", source_path], "node"
    if language == "c":
        exe = os.path.join(temp_dir, "main.exe" if os.name == "nt" else "main")
        return ["gcc", source_path, "-O2", "-o", exe], [exe], "gcc"
    if language == "cpp":
        exe = os.path.join(temp_dir, "main.exe" if os.name == "nt" else "main")
        return ["g++", source_path, "-O2", "-std=c++17", "-o", exe], [exe], "g++"
    if language == "java":
        return ["javac", source_path], ["java", "-cp", temp_dir, "Main"], "javac"
    if language == "csharp":
        exe = os.path.join(temp_dir, "Program.exe")
        return ["csc", f"/out:{exe}", source_path], [exe], "csc"
    if language == "go":
        return None, ["go", "run", source_path], "go"
    if language == "rust":
        exe = os.path.join(temp_dir, "main.exe" if os.name == "nt" else "main")
        return ["rustc", source_path, "-o", exe], [exe], "rustc"
    if language == "php":
        return None, ["php", source_path], "php"
    if language == "ruby":
        return None, ["ruby", source_path], "ruby"
    return None, None, language


def _run_case_docker(source_path: str, input_data: str, time_limit: int, image: str):
    cmd = [
        "docker", "run", "--rm",
        "--network", "none",
        "--memory", "128m",
        "--cpus", "0.5",
        "--pids-limit", "32",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
        "--user", "10001:10001",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--mount", f"type=bind,src={source_path},dst=/workspace/main.py,readonly",
        image,
    ]
    return subprocess.run(cmd, input=input_data, capture_output=True, text=True, timeout=time_limit)


def execute_against_cases(code: str, cases: list, expose_details: bool = False, language: str = "python") -> dict:
    """
    Execute submitted code against a list of TestCase objects.
    If expose_details is False, never expose hidden inputs/expected outputs.
    """
    time_limit = current_app.config.get("JUDGE_TIME_LIMIT", 3) if current_app else 3
    mode = current_app.config.get("JUDGE_MODE", "auto") if current_app else "local_prototype"
    image = current_app.config.get("JUDGE_IMAGE", "smart-mentor-python-runner:latest") if current_app else "smart-mentor-python-runner:latest"

    use_docker = (language == "python") and (mode == "docker" or (mode == "auto" and _docker_available()))
    output_limit = 12000
    started = time.time()
    passed = 0
    total = len(cases)
    case_results = []

    if total == 0:
        return {
            "verdict": "Internal Error",
            "output": "No test cases configured for this problem.",
            "runtime_ms": 0,
            "tests_passed": 0,
            "tests_total": 0,
            "cases": [],
            "mode": "docker" if use_docker else "local_prototype",
        }

    lang_meta = LANGUAGES.get(language, LANGUAGES["python"])

    with tempfile.TemporaryDirectory(prefix="mentor-job-") as temp_dir:
        source_path = os.path.join(temp_dir, lang_meta["filename"])
        with open(source_path, "w", encoding="utf-8") as f:
            f.write(code)

        if not use_docker:
            compile_cmd, run_cmd, req_bin = _prepare_local_commands(language, temp_dir, source_path)
            if language != "python" and not shutil.which(req_bin):
                return {
                    "verdict": "Internal Error",
                    "output": f"Runtime/compiler '{req_bin}' for {lang_meta['name']} is not installed on this host. Install '{req_bin}' or use Docker judge.",
                    "runtime_ms": 0,
                    "tests_passed": 0,
                    "tests_total": total,
                    "cases": [],
                    "mode": "local_prototype",
                }
            if compile_cmd:
                try:
                    comp = subprocess.run(compile_cmd, capture_output=True, text=True, timeout=10, cwd=temp_dir)
                    if comp.returncode != 0:
                        return {
                            "verdict": "Syntax Error",
                            "output": (comp.stderr or comp.stdout or "Compilation failed.")[:output_limit],
                            "runtime_ms": int((time.time() - started) * 1000),
                            "tests_passed": 0,
                            "tests_total": total,
                            "cases": [],
                            "mode": "local_prototype",
                        }
                except subprocess.TimeoutExpired:
                    return {
                        "verdict": "Time Limit Exceeded",
                        "output": "Compilation timed out.",
                        "runtime_ms": int((time.time() - started) * 1000),
                        "tests_passed": 0,
                        "tests_total": total,
                        "cases": [],
                        "mode": "local_prototype",
                    }

        safe_env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8"}

        for idx, case in enumerate(cases, start=1):
            try:
                if use_docker:
                    proc = _run_case_docker(source_path, case.input_data, time_limit, image)
                else:
                    proc = subprocess.run(
                        run_cmd,
                        input=case.input_data,
                        capture_output=True,
                        text=True,
                        timeout=time_limit,
                        cwd=temp_dir,
                        env=safe_env,
                    )
            except subprocess.TimeoutExpired:
                runtime_ms = int((time.time() - started) * 1000)
                return {
                    "verdict": "Time Limit Exceeded",
                    "output": f"Execution exceeded the {time_limit}s time limit on test case #{idx}.",
                    "runtime_ms": runtime_ms,
                    "tests_passed": passed,
                    "tests_total": total,
                    "cases": case_results,
                    "mode": "docker" if use_docker else "local_prototype",
                }
            except Exception as exc:
                runtime_ms = int((time.time() - started) * 1000)
                return {
                    "verdict": "Internal Error",
                    "output": f"Judge execution failed: {exc}",
                    "runtime_ms": runtime_ms,
                    "tests_passed": passed,
                    "tests_total": total,
                    "cases": case_results,
                    "mode": "docker" if use_docker else "local_prototype",
                }

            stdout = (proc.stdout or "")[:output_limit]
            stderr = (proc.stderr or "")[:output_limit]

            if proc.returncode != 0:
                runtime_ms = int((time.time() - started) * 1000)
                return {
                    "verdict": "Runtime Error",
                    "output": stderr.strip() or f"Program exited with non-zero code {proc.returncode}.",
                    "runtime_ms": runtime_ms,
                    "tests_passed": passed,
                    "tests_total": total,
                    "cases": case_results,
                    "mode": "docker" if use_docker else "local_prototype",
                }

            actual = stdout.strip()
            expected = case.expected_output.strip()
            is_match = actual == expected
            if is_match:
                passed += 1

            if expose_details and not case.is_hidden:
                case_results.append({
                    "case": idx,
                    "passed": is_match,
                    "input": case.input_data.strip(),
                    "expected": expected,
                    "actual": actual,
                })
            else:
                case_results.append({"case": idx, "passed": is_match, "hidden": case.is_hidden})

            if not is_match and not expose_details:
                runtime_ms = int((time.time() - started) * 1000)
                msg = f"Failed on test case #{idx} ({passed}/{total} passed)."
                if not case.is_hidden:
                    msg += f"\nExpected: {expected}\nActual: {actual}"
                else:
                    msg += " Hidden test details are not displayed."
                return {
                    "verdict": "Wrong Answer",
                    "output": msg,
                    "runtime_ms": runtime_ms,
                    "tests_passed": passed,
                    "tests_total": total,
                    "cases": case_results,
                    "mode": "docker" if use_docker else "local_prototype",
                }

    runtime_ms = int((time.time() - started) * 1000)
    verdict = "Accepted" if passed == total else "Wrong Answer"
    output = (
        f"All {total} test cases passed!"
        if verdict == "Accepted"
        else f"{passed}/{total} sample test cases passed."
    )
    return {
        "verdict": verdict,
        "output": output,
        "runtime_ms": runtime_ms,
        "tests_passed": passed,
        "tests_total": total,
        "cases": case_results,
        "mode": "docker" if use_docker else "local_prototype",
    }


def enqueue_submission(job):
    job.status = "Queued"
