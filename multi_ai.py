# Copyright (c) 2026 All rights reserved.

import ast
import json
import math
import operator
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import webbrowser
from datetime import datetime
from difflib import SequenceMatcher

BRAIN_FILE = "ai_brain.txt"
MEMORY_FILE = "ai_memory.txt"
NOTES_FILE = "ai_notes.txt"
MODEL = os.environ.get("SCRATCH LLM2")  # optional local Ollama model
OLLAMA_URL = "http://localhost:11434/api/chat"

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow}
STOPWORDS = set("a an the is are am was my your i you me do does what who where when "
                "how of to in on about tell".split())


def read_lines(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def append_line(path, line):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def words(text):
    return re.findall(r"\w+", text.lower())


def load_brain():
    brain = {"hello": "Hi! Ask me math, save notes, open apps, or teach me!",
             "joke": "Why do programmers prefer dark mode? Because light attracts bugs!"}
    for line in read_lines(BRAIN_FILE):
        key, sep, value = line.partition("|")
        if sep and key and value:
            brain[key] = value
    return brain


def find_best_match(text, brain, threshold=0.8):
    clean = " ".join(words(text))
    if not clean:
        return None
    best_score, best_reply = 0.0, None
    # Longest triggers first, matched on whole words only
    for trigger, reply in sorted(brain.items(), key=lambda kv: -len(kv[0])):
        key = " ".join(words(trigger))
        if not key:
            continue
        if key == clean:
            return reply
        if len(key.split()) * 2 >= len(clean.split()) and f" {key} " in f" {clean} ":
            return reply
        score = SequenceMatcher(None, clean, key).ratio()
        if score > best_score:
            best_score, best_reply = score, reply
    return best_reply if best_score >= threshold else None


def search_memory(question, memories):
    query = set(words(question)) - STOPWORDS
    scored = [(len(query & set(words(m))), m) for m in memories]
    best = max((s for s, _ in scored), default=0)
    return [m for s, m in scored if s == best and s > 0]


def evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = evaluate(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
    raise ValueError("unsupported")


def try_math(text):
    expr = text.lower().removeprefix("what is ").strip(" ?=").replace("^", "**")
    if len(expr) > 200 or not re.fullmatch(r"[\d\s.+\-*/%()]+", expr) \
            or not re.search(r"\d\s*\)*\s*[+\-*/%]", expr):
        return None
    try:
        result = evaluate(ast.parse(expr, mode="eval").body)
        if isinstance(result, complex) or not math.isfinite(result):
            return "Error: no real, finite answer."
        return f"{result:.12g}"
    except ZeroDivisionError:
        return "Error: Division by zero."
    except OverflowError:
        return "Error: Number too large."
    except (SyntaxError, ValueError):
        return None


def open_target(target):
    if target.startswith(("http://", "https://")) or \
            re.fullmatch(r"[\w-]+(\.[\w-]+)*\.(com|org|net|io|ph|dev|edu|gov)(/\S*)?", target):
        url = target if target.startswith("http") else f"https://{target}"
        webbrowser.open(url)
        return f"Opening {url} in your browser."
    program = shutil.which(target)
    if not program:
        return f"I couldn't find a program called '{target}'."
    try:
        subprocess.Popen([program])  # no shell, so no command injection
        return f"Launched: {target}"
    except OSError as e:
        return f"Could not launch '{target}': {e}"


def ask_model(history, memories):
    if not MODEL:
        return None
    system = "You are a helpful assistant. Facts the user asked you to remember:\n" + \
             "\n".join(memories)
    body = json.dumps({"model": MODEL, "stream": False,
                       "messages": [{"role": "system", "content": system}] + history[-20:]})
    request = urllib.request.Request(OLLAMA_URL, body.encode(),
                                     {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)["message"]["content"]
    except (OSError, ValueError, KeyError) as e:
        print(f"(Local model unavailable: {e})", file=sys.stderr)
        return None


def respond(text, brain, memories, history):
    """Return a reply, or None if the AI doesn't know."""
    lower = text.lower()
    if lower.startswith("remember "):
        fact = text[9:].strip()
        memories.append(fact)
        append_line(MEMORY_FILE, fact)
        return "Saved."
    if lower.rstrip("?") in {"memory", "what do you know"}:
        return "\n- ".join(["I remember:"] + memories) if memories else "Memory is empty."
    if lower.rstrip("?") in {"time", "date", "what time is it"}:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if lower.startswith("note "):
        append_line(NOTES_FILE, f"[{datetime.now():%Y-%m-%d %H:%M}] {text[5:].strip()}")
        return f"Saved to {NOTES_FILE}."
    if lower.startswith("open "):
        return open_target(text[5:].strip())
    result = try_math(text)
    if result:
        return result
    reply = find_best_match(text, brain)
    if reply:
        return reply
    history.append({"role": "user", "content": text})
    reply = ask_model(history, memories)
    if reply:
        history.append({"role": "assistant", "content": reply})
        return reply
    history.pop()
    found = search_memory(text, memories)
    return "\n".join(found) if found else None


def run_ai():
    brain, memories, history = load_brain(), read_lines(MEMORY_FILE), []
    print("AI ready! (remember ..., note ..., open ..., time, memory, exit)\n")
    while True:
        try:
            text = input("You: ").strip()
            if text.lower() in {"exit", "quit"}:
                break
            if not text:
                continue
            reply = respond(text, brain, memories, history)
            if reply:
                print(f"AI: {reply}\n")
                continue
            taught = input("AI: I don't know. What should I say? (Enter to skip) ").strip()
            key = " ".join(words(text))
            if taught and key:
                brain[key] = taught
                append_line(BRAIN_FILE, f"{key}|{taught}")
                print("AI: Learned.\n")
        except (EOFError, KeyboardInterrupt):
            print()
            break


if __name__ == "__main__":
    run_ai()
