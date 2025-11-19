# ✨ CRETO — A Vibe Coding Platform

CRETO is an **AI‑powered vibe‑coding environment** built to make development fast, intuitive, and fun.  
Describe your idea in plain English — CRETO turns it into **clean, production‑ready code**, complete with UI previews and an interactive workspace.

---

## 🚀 Features

### 🔹 Natural Language Coding  
Simply type your idea. CRETO handles the engineering.

### 🔹 Front‑End Oriented  
Specialized for generating **modern React UI components**.

### 🔹 Automatic File Generation  
Every generated component is stored on the backend for reuse.

### 🔹 Easy Saving & Downloading  
Users can **save or download** generated code as `.txt` files.

### 🔹 React + TypeScript Frontend  
A clean, responsive workspace for interacting with CRETO.

### 🔹 Split‑Screen Vibe Workspace  
Chat on one side, generated code preview on the other.

---

## 🧰 Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | React + TypeScript + Tailwind CSS |
| **Backend** | Python + FastAPI |
| **AI Engine** | LocalAI |
| **Storage** | Local filesystem for generated components & text files |

---

## 📡 API Endpoints

### `POST /generate/`  
Generates a new UI component based on a prompt.

---

## 🎯 How It Works

1. User enters a description or request.  
2. CRETO processes the input.  
3. A complete React component is generated.  
4. The backend saves the generated file.  
5. User can preview or download the generated code.

---

## 🌈 Purpose

CRETO helps developers:

- move faster  
- avoid repetitive boilerplate  
- explore ideas creatively  
- build UI components effortlessly  

**Coding — but with vibes.**

---

## 📁 Project Structure

```bash
project-root/
│
├── backend/
│   ├── gemini_service.py
│   ├── main.py
│   ├── .env                # Environment variables
│   ├── requirements.txt    # Dependencies
│   └── generated/          # Saved .txt files
│
├── frontend/               # React + TypeScript
│   ├── components/
│   │    ├── CodePreview.tsx
│   │    ├── CodeViewer.tsx
│   │    ├── Header.tsx
│   │    ├── HistoryPanel.tsx
│   │    ├── Icons.tsx
│   │    └── PromptControls.tsx     
│   │           
│   ├── App.tsx
│   ├── index.html
│   ├── index.tsx
│   ├── metadata.json
│   ├── package-lock.json
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
│   
├── .gitignore
└── README.md
```

---

## ❤️ Made for Creativity

CRETO exists to make the development process smoother, more human, and more enjoyable.  
Build faster — build beautifully — build with vibes.
