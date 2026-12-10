# Copyright (c) 2026 All rights reserved.

import os
import subprocess
import webbrowser
from datetime import datetime
from difflib import SequenceMatcher

BRAIN_FILE = "ai_brain.txt"
MEMORY_FILE = "ai_memory.txt"
NOTES_FILE = "ai_notes.txt"

def load_brain():
    brain = {
        "hello": "Hi! I am your multi-purpose AI. Ask math, save notes, open apps, or teach me!",
        "joke": "Why do programmers prefer dark mode? Because light attracts bugs!"
    }
    if os.path.exists(BRAIN_FILE):
        with open(BRAIN_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if "|" in line:
                    k, v = line.strip().split("|", 1)
                    brain[k] = v
    return brain

def save_to_brain(trigger, response):
    with open(BRAIN_FILE, "a", encoding="utf-8") as f:
        f.write(f"{trigger}|{response}\n")

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    return []

def save_memory(fact):
    with open(MEMORY_FILE, "a", encoding="utf-8") as f:
        f.write(fact + "\n")

def find_best_match(user_text, brain, threshold=0.65):
    best_score = 0.0
    best_reply = None
    for trigger, reply in brain.items():
        if trigger in user_text:
            return reply
        score = SequenceMatcher(None, user_text, trigger).ratio()
        if score > best_score:
            best_score = score
            best_reply = reply
    return best_reply if best_score >= threshold else None

def try_math(text):
    for op in ["+", "-", "*", "/"]:
        if op in text:
            parts = text.split(op)
            if len(parts) == 2:
                try:
                    a, b = float(parts[0].strip()), float(parts[1].strip())
                    if op == "+": return str(a + b)
                    if op == "-": return str(a - b)
                    if op == "*": return str(a * b)
                    if op == "/": return str(a / b) if b != 0 else "Error: Division by zero."
                except ValueError:
                    pass
    return None

def handle_system_tools(raw_input, lower_input):
    if lower_input in {"time", "what time is it", "date"}:
        return f"Current date & time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    if lower_input.startswith("note "):
        note_text = raw_input[5:].strip()
        with open(NOTES_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] {note_text}\n")
        return "Saved to ai_notes.txt."
    if lower_input.startswith("open "):
        target = raw_input[5:].strip()
        if "." in target and " " not in target:
            url = target if target.startswith("http") else f"https://{target}"
            webbrowser.open(url)
            return f"Opening {url} in your browser."
        try:
            subprocess.Popen(target, shell=True)
            return f"Launched: {target}"
        except Exception as e:
            return f"Could not launch '{target}': {e}"
    return None

def run_ai():
    brain = load_brain()
    memories = load_memory()
    print("Python Multi-Purpose AI Ready! (Commands: 'remember ...', 'note ...', 'open ...', 'time', 'exit')\n")

    while True:
        user_input = input("You: ").strip()
        lower_input = user_input.lower()

        if lower_input in {"exit", "quit"}:
            break
        if not user_input:
            continue

        # 1. Memory Save & Recall
        if lower_input.startswith("remember "):
            fact = user_input[9:].strip()
            memories.append(fact)
            save_memory(fact)
            print("AI [MEMORY]: Saved.\n")
            continue

        if "what do you know" in lower_input or "memory" in lower_input:
            print("AI [MEMORY]:\n- " + "\n- ".join(memories) + "\n" if memories else "AI [MEMORY]: Empty.\n")
            continue

        # 2. System Automation Tools
        tool_out = handle_system_tools(user_input, lower_input)
        if tool_out:
            print(f"AI [TOOL]: {tool_out}\n")
            continue

        # 3. Deterministic Math
        math_out = try_math(lower_input)
        if math_out:
            print(f"AI [MATH]: {math_out}\n")
            continue

        # 4. Fuzzy Pattern Matching
        reply = find_best_match(lower_input, brain)
        if reply:
            print(f"AI: {reply}\n")
        else:
            new_reply = input("AI: Unknown input. What should I reply next time? ").strip()
            brain[lower_input] = new_reply
            save_to_brain(lower_input, new_reply)
            print("AI: Learned and saved.\n")

if __name__ == "__main__":
    run_ai()
