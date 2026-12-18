import os, sys, time, tempfile, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from extensions import db
from models import JudgeJob, Submission, TestCase
from services.progress_service import refresh_progress

IMAGE = os.getenv("JUDGE_IMAGE", "smart-mentor-python-runner:latest")
TIME_LIMIT = int(os.getenv("JUDGE_TIME_LIMIT", "3"))
OUTPUT_LIMIT = 12000

def evaluate(code, cases):
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="mentor-job-") as temp:
        source = os.path.join(temp, "main.py")
        with open(source, "w", encoding="utf-8") as f: f.write(code)
        for case in cases:
            cmd = ["docker","run","--rm","--network","none","--memory","128m","--cpus","0.5",
                   "--pids-limit","32","--read-only","--tmpfs","/tmp:rw,noexec,nosuid,size=16m",
                   "--user","10001:10001","--cap-drop","ALL","--security-opt","no-new-privileges",
                   "--mount",f"type=bind,src={source},dst=/workspace/main.py,readonly",IMAGE]
            try:
                proc = subprocess.run(cmd, input=case.input_data, capture_output=True, text=True,
                                      timeout=TIME_LIMIT, cwd=temp)
            except subprocess.TimeoutExpired:
                return "Time Limit Exceeded", "Your program exceeded the time limit.", int((time.time()-started)*1000)
            output = (proc.stdout or "")[:OUTPUT_LIMIT]
            if proc.returncode != 0:
                return "Runtime Error", (proc.stderr or "Program stopped unexpectedly.")[:OUTPUT_LIMIT], int((time.time()-started)*1000)
            actual = output.strip()
            expected = case.expected_output.strip()
            if actual != expected:
                return "Wrong Answer", "One or more test cases did not match. Hidden test details are not displayed.", int((time.time()-started)*1000)
        return "Accepted", f"All {len(cases)} test cases passed.", int((time.time()-started)*1000)

def main():
    app = create_app()
    with app.app_context():
        while True:
            job = JudgeJob.query.filter_by(status="Queued").order_by(JudgeJob.created_at).first()
            if not job:
                time.sleep(1); continue
            job.status = "Running"; db.session.commit()
            sub = db.session.get(Submission, job.submission_id)
            try:
                cases = TestCase.query.filter_by(problem_id=sub.problem_id).all()
                verdict, output, runtime = evaluate(sub.source_code, cases)
                sub.verdict, sub.output_text, sub.runtime_ms = verdict, output, runtime
                refresh_progress(sub.user_id, sub.problem_id, verdict)
                job.status = "Finished"
            except Exception:
                sub.verdict = "Internal Error"
                sub.output_text = "The judge service encountered an infrastructure error."
                job.status = "Failed"
            db.session.commit()

if __name__ == "__main__":
    main()
