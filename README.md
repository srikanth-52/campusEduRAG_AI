# 🎓 Student Portal using RAG (Retrieval-Augmented Generation)
#RAG-Based Intelligent College Information and Student Support Chatbot

> An intelligent, role-based College Information & Student Support Portal integrated with a grounded RAG AI Assistant built with Django.

---

## 🚀 Key Features

### 1. Multi-Role Academic Management
- **College Administration (Admin)**:
  - System telemetry, department setups, faculty & student enrollment.
  - Ingestion of college policy documents, syllabi, exam guidelines, and dynamic RAG vector index rebuilding.
  - Campus announcements broadcast & AI query audit logs.
- **Faculty (HOD / Assistant Professors)**:
  - View assigned courses and daily class timetable.
  - Mark & update student attendance roster (Present / Absent / Late / On Duty).
  - Enter and compute internal, external, total exam marks, and automatic letter grades.
  - Upload lecture notes, unit-wise question banks, and syllabus documents directly into the RAG knowledge base.
- **Students (Roll Number Login)**:
  - Dual login using **College Roll Number** (e.g. `23CS001`) or Username.
  - Overall & subject-wise attendance analytics with low-attendance warnings (< 75%).
  - Semester exam marks, SGPA estimation, and academic standing.
  - Weekly class schedule matrix.
  - 24/7 AI academic assistant for immediate question resolution.

### 2. Multi-Channel Communication & Message Hub 📬
- **Cross-Role Internal Messaging & Contact Center**:
  - **Students $\rightarrow$ Admin**: Grievances, fee concession queries, administrative support, certificate requests.
  - **Faculty $\rightarrow$ Admin**: Lab requisition, equipment procurement, duty leave applications.
  - **Faculty $\rightarrow$ HOD**: Syllabus progress updates, lab scheduling, proxy arrangement.
  - **HOD $\rightarrow$ Students / Faculty**: Urgent department advisories, warnings, project review deadlines.
  - **Admin $\rightarrow$ All**: Direct replies, feedback, broadcast updates.
- **Mailbox & Threading**:
  - Unified Inbox, Sent items, and Compose interfaces with live unread badge counters.
  - Category tags (Administrative, Academic, Grievance, Leave Request, Requisition, Advisory, Urgent).
  - Role-filtered recipient selection (students only see admins/department faculty/HOD; faculty see HOD, admin, peers, and department students).
  - Conversation threading with full message detail view, reply engine, and attachment download support.

### 3. Official Results & Grade Card Transcripts 🎓
- **Admin Result Declaration**: Publish / unpublish official examination results, manage student marks, and track departmental pass percentages.
- **Student Grade Cards**: View official transcripts, subject-wise credits, internal & external marks, letter grades (`O`, `A+`, `A`, `B+`, `B`, `C`, `F`), grade points, SGPA, cumulative CGPA, and one-click printable official grade sheets.

### 4. Comprehensive Fee Management & Student Payment Hub 💳
- **Category-wise Fee Demands**:
  - **College Tuition Fee**
  - **Semester Examination Fee (SEE)**
  - **Laboratory & Practical Infrastructure Fee**
  - **Digital Library & Tech Access Fee**
  - **Hostel / Bus Transport / Other Amenities**
- **Student Portal**:
  - Breakdown of demanded, paid, and pending dues with challan numbers and due dates.
  - **Online Payment Simulation**: Instant checkout via UPI, NetBanking, and Cards.
  - **Official Fee Receipts**: Computerized printable receipt with college seal, challan reference, and verification watermark.
  - **Student $\rightarrow$ Admin Fee Support / Concession**: Submit merit concession, installment, or payment verification requests directly to Admin.
- **Admin Portal**:
  - Campus revenue telemetry, student fee ledgers, recording offline/counter collections, and issuing batch fee demands.

### 5. Grounded RAG AI Assistant
- **Document Processing**: Automatic text extraction from uploaded PDFs, plain text, and circulars with recursive chunking (500 characters, 60 characters overlap).
- **Persistent Vector Store**: Vector database index in `vector_db/` with dense TF-IDF and pluggable Gemini / OpenAI / Groq embedding support.
- **Context Retrieval & Grounding**: Top-k similarity retrieval with source citations and department-level filtering.
- **Multi-Provider LLM Integration**: Direct support for Google Gemini (`gemini-1.5-flash`), Groq (`llama-3.3-70b-versatile`), OpenAI (`gpt-4o-mini`), and a built-in Local Grounded Synthesizer ensuring 100% functionality offline and out-of-the-box.

---

## 🏛️ Project Structure

```
student_portal_rag/
├── manage.py
├── requirements.txt
├── .env
│
├── student_portal/                 # Core Project Configuration
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── accounts/                       # Authentication & Custom User Model
│   ├── models.py                   # User with Role Choices (ADMIN, HOD, FACULTY, STUDENT)
│   ├── views.py                    # Login, Logout, Profile & Dispatcher
│   ├── forms.py                    # Dual Roll Number / Username Login Form
│   ├── decorators.py               # Role-based access control decorators
│   └── management/commands/seed_data.py # Demo database & RAG seeder
│
├── academics/                      # Academic Structure
│   ├── models.py                   # Department, Course, Subject, Timetable
│   └── views.py
│
├── faculty/                        # Faculty Portal
│   ├── models.py                   # Faculty Profile & Assigned Subjects
│   └── views.py                    # Dashboard, Attendance, Marks, Materials
│
├── students/                       # Student Portal
│   ├── models.py                   # Student Profile (Roll No, Sem, CGPA)
│   └── views.py                    # Dashboard, Attendance, Marks, Timetable
│
├── attendance/                     # Attendance Tracking
│   └── models.py                   # Attendance Records (Status, Date, Subject)
│
├── examinations/                   # Exams & Results
│   └── models.py                   # Exam & Marks with Grade Calculation
│
├── notices/                        # Notice Board & Circulars
│   └── models.py                   # Notices with Target Audience & Attachments
│
├── documents/                      # Campus Document Repository
│   ├── models.py                   # CollegeDocument
│   └── document_processor.py       # PDF Text Extractor & RAG Indexer
│
├── rag/                            # RAG Engine Core
│   ├── text_splitter.py            # Recursive text chunking with overlap
│   ├── embeddings.py               # TF-IDF & Vector Similarity Engine
│   ├── vector_store.py             # Persistent Vector Index in vector_db/
│   ├── retriever.py                # Top-K Context & Citation Builder
│   ├── llm.py                      # Multi-Provider LLM & Local Synthesizer
│   └── rag_pipeline.py             # Unified Question-Answering Orchestrator
│
├── chatbot/                        # AI Chatbot Interface & History
│   ├── models.py                   # ChatHistory log
│   └── views.py                    # Full-screen UI & AJAX JSON API
│
├── communication/                  # Communication & Contact Message Box
│   ├── models.py                   # Message (role routing, categories, threads)
│   ├── forms.py                    # ComposeMessageForm with role-filtering & QuickReplyForm
│   ├── views.py                    # Inbox, Sent, Compose, Message Detail, Delete
│   └── context_processors.py       # Global unread_messages_count badge
│
├── templates/                      # Bootstrap 5 HTML Templates
├── static/                         # CSS & JavaScript
├── media/                          # Uploaded PDFs and photos
└── vector_db/                      # Persistent Vector Embeddings & Index
```

---

## ⚡ Getting Started

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Apply Database Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 3. Seed Demo Data & Build RAG Vector Index
```bash
python manage.py seed_data
```

### 4. Run Development Server
```bash
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`** in your web browser.

---

## 🔑 Demo Login Credentials

| Role | Username / Roll Number | Password | Dashboard URL |
| :--- | :--- | :--- | :--- |
| **College Admin** | `admin` | `admin123` | `/administration/dashboard/` |
| **Faculty (HOD)** | `faculty_hod` | `faculty123` | `/faculty/dashboard/` |
| **Faculty (Assistant Prof)** | `prof_john` | `faculty123` | `/faculty/dashboard/` |
| **Student** | `23CS001` (or `23cs001`) | `student123` | `/students/dashboard/` |
| **Student** | `23CS002` (or `23cs002`) | `student123` | `/students/dashboard/` |
| **Student (ECE)** | `23EC001` (or `23ec001`) | `student123` | `/students/dashboard/` |

## 👥 Adding Students & Faculty

You can add students and faculty using any of the following 3 methods:

### Method 1: Web Administration Portal (Recommended)
1. Log in as College Admin (`admin` / `admin123`) and navigate to:
   - **Student Directory**: `http://127.0.0.1:8000/administration/students/`
   - **Faculty Directory**: `http://127.0.0.1:8000/administration/faculty/`
2. **Single Enrollment**: Fill in the form on the right sidebar and click **Enroll Student** or **Register Faculty**.
3. **Bulk CSV Import**: Click **Bulk Import (CSV)**, download the sample template, populate your student/faculty roster in CSV format, and upload.

### Method 2: Django Admin Dashboard
1. Open `http://127.0.0.1:8000/admin/` and log in with admin credentials.
2. Under **Accounts**, create a new `User` (set role to `STUDENT` or `FACULTY`).
3. Under **Students** or **Faculty**, create the respective profile and link it to the user.

### Method 3: Seed Script or Management Command
Run the built-in seeder to auto-populate default departments, faculty, students, attendance, marks, and timetables:
```bash
python manage.py seed_data
```

---

## 🧪 Sample RAG AI Questions to Try

1. *"What is the minimum attendance requirement to appear in semester exams?"*
2. *"What are the core subjects and syllabus in CSE 3rd Semester?"*
3. *"What is the fee payment deadline and late fine rule?"*
4. *"How is SGPA and CGPA calculated?"*
5. *"What are the campus hostel gate closure timings and rules?"*
