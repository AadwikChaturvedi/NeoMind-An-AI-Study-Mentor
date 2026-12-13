# NeoMind AI

> **Your Intelligent Study Companion for Focused Online Learning**

NeoMind AI is an AI-powered learning and productivity platform designed to help students stay focused during online learning. It combines study-session tracking, productivity analytics, webcam-based focus monitoring, and an AI mentor into a single application.

## 🎯 Problem Statement

Online learning gives students flexibility, but it also creates an environment where distractions can easily reduce concentration and productivity.

NeoMind AI aims to address this problem by monitoring study sessions, analyzing focus-related activity, and providing personalized guidance to help students build better study habits.

## ✨ Planned Features

### 📊 Dashboard

A centralized overview of the student's productivity, including:

* Total study time
* Focus score
* Number of study sessions
* Productivity statistics
* Recent activity

### ⏱️ Study Timer

Track focused study sessions with:

* Start / pause / resume / stop controls
* Session duration tracking
* Persistent study-session records
* Study history

### 🤖 AI Mentor

An AI-powered study companion using the Gemini API to:

* Motivate students
* Suggest study strategies
* Help students improve focus
* Provide personalized productivity advice

### 📹 Webcam Focus Monitoring

NeoMind uses computer vision to monitor study-session activity.

The planned monitoring system can track indicators such as:

* Whether a face is present
* Periods when the student is away
* Potential distraction periods
* Focus-related session statistics

The system is intended as a productivity aid rather than a medical or psychological assessment.

### 📈 Analytics

Visualize productivity trends through:

* Daily and weekly study hours
* Focus trends
* Distraction statistics
* Productivity scores

### 📄 Reports

Generate summaries of study performance, including:

* Total study time
* Average focus score
* Distraction statistics
* Productivity insights

## 🏗️ Technology Stack

| Component       | Technology                                  |
| --------------- | ------------------------------------------- |
| Frontend        | HTML, Tailwind CSS, JavaScript              |
| Backend         | Python, FastAPI                             |
| Database        | SQLite                                      |
| AI              | Gemini API                                  |
| Computer Vision | OpenCV                                      |
| ML Model        | PyTorch                                     |
| Charts          | Chart.js / equivalent visualization library |

## 📁 Project Architecture

```
NeoMind-AI/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI entry point
│   │   ├── config.py          # Env config loader
│   │   ├── database.py        # DB engine/session setup
│   │   ├── models/            # SQLAlchemy tables
│   │   │   ├── user.py
│   │   │   ├── study_session.py
│   │   │   └── report.py
│   │   ├── schemas/           # Pydantic request/response models
│   │   │   ├── user.py
│   │   │   ├── study_session.py
│   │   │   └── report.py
│   │   ├── routes/            # One router per feature
│   │   │   ├── dashboard.py
│   │   │   ├── timer.py
│   │   │   ├── mentor.py
│   │   │   ├── analytics.py
│   │   │   └── reports.py
│   │   ├── services/          # Business logic / external calls
│   │   │   ├── gemini_service.py
│   │   │   └── analytics_service.py
│   │   └── utils/
│   │       └── helpers.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── templates/              # Jinja2 pages
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── timer.html
│   │   ├── mentor.html
│   │   ├── analytics.html
│   │   └── reports.html
│   └── static/
│       ├── css/style.css
│       ├── js/
│       │   ├── dashboard.js
│       │   ├── timer.js
│       │   ├── mentor.js
│       │   ├── analytics.js
│       │   └── reports.js
│       └── images/
├── .gitignore
└── README.md
```

## 🔐 Authentication

NeoMind is designed to support user accounts so that each student can maintain their own:

* Profile
* Study sessions
* Analytics
* Reports
* AI mentor interactions

Passwords should never be stored directly; authentication should use secure password hashing and token-based authorization.

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone <repository-url>
cd neomind
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file:

```env
GEMINI_API_KEY=your_gemini_api_key
JWT_SECRET_KEY=your_secret_key
```

### 5. Start the FastAPI backend

```bash
uvicorn backend.main:app --reload
```

### 6. Open the frontend

Serve the frontend using the project's configured frontend server or development setup.

## 🔒 Privacy

Webcam monitoring should be designed with privacy in mind. Camera processing should be limited to what is necessary for the focus-monitoring feature, and sensitive webcam data should not be unnecessarily stored.

## 🧪 Project Status

**Current status:** MVP in development.

The project is being developed incrementally, with the major components being integrated and tested individually before final deployment.

## 🎓 Academic Purpose

NeoMind AI is being developed as a **CBSE Class 12 Artificial Intelligence Capstone Project**. The project demonstrates the application of:

* Artificial Intelligence
* Machine Learning
* Computer Vision
* Generative AI
* Web Development
* Database Management

## 👥 Team

**Project:** NeoMind AI
**Type:** CBSE AI Capstone Project
**Institution:** Delhi Public School, Kalyanpur

---

### Future Improvements

Potential future enhancements include:

* Advanced attention estimation
* Personalized study recommendations
* More detailed productivity analytics
* Teacher/parent dashboards
* Improved AI-powered study planning
* Cross-device synchronization

---

**NeoMind AI — Study smarter. Stay focused. Learn better.**

## Phase 6 — FastAPI Monitoring Integration

**Status: Implemented; local webcam preview and monitoring endpoints manually verified.**

The reusable computer-vision monitor is exposed through the FastAPI backend. The camera is opened only after an explicit start request. The API and preview use the same camera capture session.

### Run the backend

From the repository root, activate the project's virtual environment, install dependencies, and run:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --app-dir backend
```

Open the interactive API documentation at `http://127.0.0.1:8000/docs`.

### Monitoring API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/monitor/start` | Start the background monitoring worker. |
| GET | `/monitor/status` | Read the latest face, emotion, and focus metrics. |
| GET | `/monitor/preview` | View the live webcam feed as an MJPEG stream in a browser. |
| POST | `/monitor/stop` | Stop monitoring and release the camera. |

### Manual test sequence

1. Call `POST /monitor/start` in Swagger.
2. Wait briefly for the camera and first frame to initialize.
3. Open `http://127.0.0.1:8000/monitor/preview` in a separate browser tab.
4. Poll `GET /monitor/status` and confirm that the values update while monitoring runs.
5. Call `POST /monitor/stop` and confirm that the camera is released and the preview stream ends.

A successful `POST /monitor/start` response means the start request was accepted; use `GET /monitor/status` to check the worker's actual runtime state and any reported error. The preview endpoint returns HTTP 409 if monitoring has not started or the first frame is not ready.

### Monitoring notes and limitations

- The backend does not open an OpenCV desktop preview window. The live preview is served through `/monitor/preview`.
- Face presence and absence are used as heuristic focus indicators. They do not measure attention scientifically.
- Emotion inference is optional. If the model or checkpoint is unavailable, face/focus monitoring can continue with emotion reported as `unknown`.
- Webcam frames are streamed for the live preview and are not intentionally saved by this monitoring service.
- Run one backend process for the single shared webcam monitor. Do not start multiple server workers that would compete for the same camera.

