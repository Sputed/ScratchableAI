// Copyright (c) 2026 All rights reserved.

#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <sstream>
#include <algorithm>
#include <ctime>
#include <cstdlib>

using namespace std;

const string BRAIN_FILE = "ai_brain.txt";
const string MEMORY_FILE = "ai_memory.txt";
const string NOTES_FILE = "ai_notes.txt";

string toLower(string s) {
    transform(s.begin(), s.end(), s.begin(), ::tolower);
    return s;
}

set<string> tokenize(const string& text) {
    set<string> tokens;
    stringstream ss(toLower(text));
    string word;
    while (ss >> word) {
        tokens.insert(word);
    }
    return tokens;
}

double wordOverlapScore(const string& a, const string& b) {
    auto setA = tokenize(a);
    auto setB = tokenize(b);
    if (setA.empty() || setB.empty()) return 0.0;
    int shared = 0;
    for (const auto& w : setA) {
        if (setB.count(w)) shared++;
    }
    return (2.0 * shared) / (setA.size() + setB.size());
}

map<string, string> loadBrain() {
    map<string, string> brain = {
        {"hello", "Hi! I am your multi-purpose C++ AI. Ask math, save notes, open apps, or teach me!"},
        {"joke", "Why do C++ programmers wear glasses? Because they don't C#!"}
    };
    ifstream file(BRAIN_FILE);
    string line;
    while (getline(file, line)) {
        size_t pos = line.find('|');
        if (pos != string::npos) brain[line.substr(0, pos)] = line.substr(pos + 1);
    }
    return brain;
}

void saveToBrain(const string& trigger, const string& response) {
    ofstream file(BRAIN_FILE, ios::app);
    file << trigger << "|" << response << "\n";
}

vector<string> loadMemory() {
    vector<string> memories;
    ifstream file(MEMORY_FILE);
    string line;
    while (getline(file, line)) {
        if (!line.empty()) memories.push_back(line);
    }
    return memories;
}

void saveMemory(const string& fact) {
    ofstream file(MEMORY_FILE, ios::app);
    file << fact << "\n";
}

bool tryMath(const string& input, string& resultOut) {
    stringstream ss(input);
    double a, b;
    char op;
    if (ss >> a >> op >> b) {
        if (op == '+') { resultOut = to_string(a + b); return true; }
        if (op == '-') { resultOut = to_string(a - b); return true; }
        if (op == '*') { resultOut = to_string(a * b); return true; }
        if (op == '/') {
            resultOut = (b != 0) ? to_string(a / b) : "Error: Division by zero.";
            return true;
        }
    }
    return false;
}

bool handleSystemTools(const string& rawInput, const string& lowerInput, string& out) {
    if (lowerInput == "time" || lowerInput == "date" || lowerInput == "what time is it") {
        time_t now = time(nullptr);
        string dt = ctime(&now);
        dt.pop_back();
        out = "Current date & time: " + dt;
        return true;
    }
    if (lowerInput.rfind("note ", 0) == 0) {
        ofstream file(NOTES_FILE, ios::app);
        file << rawInput.substr(5) << "\n";
        out = "Saved to ai_notes.txt.";
        return true;
    }
    if (lowerInput.rfind("open ", 0) == 0) {
        string target = rawInput.substr(5);
#ifdef _WIN32
        string cmd = "start \"\" \"" + target + "\"";
#elif __APPLE__
        string cmd = "open \"" + target + "\"";
#else
        string cmd = "xdg-open \"" + target + "\" &";
#endif
        system(cmd.c_str());
        out = "Attempted to open: " + target;
        return true;
    }
    return false;
}

int main() {
    auto brain = loadBrain();
    auto memories = loadMemory();
    string userInput;

    cout << "C++ Multi-Purpose AI Ready! (Commands: 'remember ...', 'note ...', 'open ...', 'time', 'exit')\n\n";

    while (true) {
        cout << "You: ";
        getline(cin, userInput);
        string lowerInput = toLower(userInput);

        if (lowerInput == "exit" || lowerInput == "quit") break;
        if (userInput.empty()) continue;

        // 1. Memory Save & Recall
        if (lowerInput.rfind("remember ", 0) == 0) {
            string fact = userInput.substr(9);
            memories.push_back(fact);
            saveMemory(fact);
            cout << "AI [MEMORY]: Saved.\n\n";
            continue;
        }
        if (lowerInput.find("what do you know") != string::npos || lowerInput.find("memory") != string::npos) {
            if (memories.empty()) cout << "AI [MEMORY]: Empty.\n\n";
            else {
                cout << "AI [MEMORY]:\n";
                for (const auto& m : memories) cout << "- " << m << "\n";
                cout << "\n";
            }
            continue;
        }

        // 2. System Tools
        string toolOut;
        if (handleSystemTools(userInput, lowerInput, toolOut)) {
            cout << "AI [TOOL]: " << toolOut << "\n\n";
            continue;
        }

        // 3. Deterministic Math
        string mathOut;
        if (tryMath(lowerInput, mathOut)) {
            cout << "AI [MATH]: " << mathOut << "\n\n";
            continue;
        }

        // 4. Fuzzy Word-Overlap & Substring Matching
        string bestReply;
        double bestScore = 0.0;
        for (const auto& pair : brain) {
            if (lowerInput.find(pair.first) != string::npos) {
                bestReply = pair.second;
                bestScore = 1.0;
                break;
            }
            double score = wordOverlapScore(lowerInput, pair.first);
            if (score > bestScore) {
                bestScore = score;
                bestReply = pair.second;
            }
        }

        if (bestScore >= 0.5 && !bestReply.empty()) {
            cout << "AI: " << bestReply << "\n\n";
        } else {
            cout << "AI: Unknown input. What should I reply next time? ";
            string newReply;
            getline(cin, newReply);
            brain[lowerInput] = newReply;
            saveToBrain(lowerInput, newReply);
            cout << "AI: Learned and saved.\n\n";
        }
    }
    return 0;
}
