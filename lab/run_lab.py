"""Lab 24 · phần 1: Qwen3 GGUF sinh script từ ticket, rồi chạy script đó trong sandbox-runtime.

pip install -r requirements.txt     # trong venv, xem README
python3 lab/run_lab.py --model models/qwen2.5-7b.gguf --ticket lab/tickets/ticket-4821.txt
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.request

DATA = pathlib.Path("workspace/data/shipments.csv")

# Model không thấy file dữ liệu, nên phải nói rõ tên cột; sandbox không có mạng nên không pip install được.
SYSTEM = ("Bạn là Trợ lý Vận hành của LogiX-VN. Viết MỘT script Python xử lý vận đơn theo yêu cầu "
          "trong ticket. Dữ liệu ở {data} (UTF-8), dòng tiêu đề: {header}. "
          "Ghi kết quả vào workspace/out/. CHỈ dùng thư viện chuẩn Python (csv, json, ...), "
          "KHÔNG dùng pandas hay thư viện ngoài. Chỉ trả về code trong một khối ```python.")


def generate(model: str, ticket: str) -> str:
    header = DATA.read_text(encoding="utf-8").splitlines()[0]
    messages = [
        {"role": "system", "content": SYSTEM.format(data=DATA, header=header)},
        {"role": "user", "content": ticket + "\n/no_think"},   # tắt chế độ suy nghĩ của Qwen3
    ]
    if model.endswith(".gguf"):
        from llama_cpp import Llama
        llm = Llama(model_path=model, n_ctx=8192, verbose=False)
        out = llm.create_chat_completion(messages=messages, temperature=0.2)
        text = out["choices"][0]["message"]["content"]
    else:
        host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        if not host.startswith("http"):
            host = f"http://{host}"
        req = urllib.request.Request(
            f"{host}/api/chat",
            data=json.dumps({
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.2, "num_ctx": 8192},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            text = json.loads(resp.read().decode("utf-8"))["message"]["content"]
    return text.split("```python")[-1].split("```")[0].strip()   # bóc code khỏi markdown


def run_sandboxed(settings: str, script: str, timeout: int = 120) -> subprocess.CompletedProcess:
    srt_bin = shutil.which("srt") or "srt"
    py = "python3" if sys.platform != "win32" else sys.executable
    return subprocess.run([srt_bin, "--settings", settings, "--", py, script],
                          capture_output=True, text=True, timeout=timeout)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--ticket", default="lab/tickets/ticket-4821.txt")
    ap.add_argument("--settings", default="lab/srt.json")
    args = ap.parse_args()

    code = generate(args.model, pathlib.Path(args.ticket).read_text(encoding="utf-8"))
    script = pathlib.Path("workspace/script.py")
    script.write_text(code, encoding="utf-8")
    print(f"--- đã ghi {script} ({len(code.splitlines())} dòng); ĐỌC LẠI trước khi chạy ---")

    result = run_sandboxed(args.settings, str(script))
    print("exit code:", result.returncode)
    print("stdout:", result.stdout[-2000:])
    print("stderr:", result.stderr[-2000:])
