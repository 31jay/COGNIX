# LOGICLENS  
**An AI-Powered Logical Fallacy Detector & Reasoning Coach**

---

## 🧠 Problem Statement

Political debates, courtroom arguments, news narratives, and online discussions often feel convincing even when they are logically flawed.  
This happens because **human reasoning naturally contains cognitive loopholes**, commonly known as **logical fallacies**.

These flaws are:
- Exploited in misinformation and propaganda
- Hard to recognize without formal training
- Rarely taught in a practical, interactive way

There is no accessible system that:
- Detects logical fallacies in real arguments
- Trains users to defend against them
- Improves reasoning structure using academic models

---

## 💡 Our Solution

**LogicLens** is an AI-powered platform that helps users:
- Detect logical fallacies in arguments
- Strengthen their reasoning using **Toulmin’s Argument Model**
- Train critical thinking through interactive debate simulations

The system works as both:
- A **reasoning assistant** (Support Mode)
- A **reasoning trainer** (Oppose Mode)

---

## 🔁 Core Modes

### ✅ Support Mode
Users provide an argument and context.

The system:
- Analyzes the argument using Toulmin’s Model  
  *(Claim, Data, Warrant, Backing, Qualifier, Rebuttal)*
- Detects logical fallacies
- Improves the argument by removing fallacies
- Strengthens weak Toulmin components

**Output:**
- Fallacy explanation
- Improved argument
- Toulmin strength score
- Structural + logical insight

---

### ⚔️ Oppose Mode
The system challenges the user’s argument.

The system:
- Generates counter-arguments using intentional logical fallacies
- Records how the user responds
- Evaluates whether the user correctly handled the fallacy

**Output:**
- Fallacy resistance score
- Toulmin strength of user response
- Reasoning feedback

This mode functions like a **critical thinking exam**.

---

## 📊 Insights & Analytics

Each user receives:
- **Radar Chart** showing Toulmin element strengths  
  (Claim, Data, Warrant, Backing, Qualifier, Rebuttal)
- Logical consistency score
- Fallacy resistance score
- History-based improvement tracking

These insights are built from real interaction data.

---

## 🧪 Research Foundation

### Logical Fallacies
- Based on a dataset of **2,449 labeled fallacy samples**
- Covers 13 fallacy types including:
  - Ad Hominem
  - Appeal to Emotion
  - False Causality
  - Ad Populum
  - Slippery Slope
  - Circular Claim, etc.

### Argument Quality Standard
- **Toulmin’s Model of Argumentation** is used as the benchmark for strong reasoning
- Structural quality and logical validity are evaluated separately

---

## 🏗️ System Architecture (Hackathon-Friendly)

### Tech Stack
- **Backend:** Flask (Python)
- **Frontend:** HTML, CSS, JavaScript
- **Database:** JSON-based (temporary, schema-ready)
- **AI Layer:**
  - Local or pretrained LLM
  - Custom NLP-based fallacy classifier

### Why JSON Database?
- Fast to build
- Transparent for judges
- Easy to migrate to MongoDB / PostgreSQL later

---

## 📁 Data Structure Overview

- User → Chats → Arguments
- Each argument stores:
  - Raw user input
  - Toulmin analysis
  - Fallacy classification
  - AI prompts & responses
- Oppose Mode responses are recorded separately
- Aggregated insights computed across chats

---

## 🎯 Target Users

- Students & educators
- Debaters & Model UN participants
- Journalists & fact-checkers
- Policy analysts & lawyers
- General users engaging in political or social discussions

---

## 🌍 Impact

LogicLens aims to:
- Reduce susceptibility to misinformation
- Improve public reasoning quality
- Promote healthier online discourse
- Teach critical thinking through interaction, not theory

This is not just an app — it’s a **reasoning literacy tool**.

---

## 🚀 Future Scope

- Mobile application
- Real-time social media argument analysis
- Classroom & institutional dashboards
- API access for education platforms
- Multilingual fallacy detection

---

## 🧑‍💻 Hackathon Note

This project prioritizes:
- Conceptual strength
- Research-backed logic
- Explainability
- Practical feasibility within 12–15 hours

UI and infrastructure can scale once the core reasoning engine is validated.

---

**LogicLens — See through arguments. Think better.**
