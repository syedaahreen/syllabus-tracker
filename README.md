# 📚 Syllabus Tracker

Syllabus Tracker is a web application designed to help students organize their study topics, track progress, and stay consistent with their learning goals.

It allows users to add subjects/topics, mark them as completed, and view their study history — all in one place.

---

## 🎯 Purpose of the Project

Many students struggle to manage their syllabus efficiently. This project helps by:

* Keeping track of what is completed
* Organizing study topics clearly
* Improving productivity and consistency

---

## 🚀 Features

### 📝 Task Management

* Add new syllabus topics
* Assign subject and date
* View all tasks in one place

### ✅ Progress Tracking

* Mark topics as completed
* Track pending vs completed work

### 📜 History

* View previously completed tasks
* Maintain study record

### 🗑 Task Control

* Delete tasks when not needed

### 🎨 User Interface

* Simple and clean design
* Easy to use for beginners

---

## 🛠 Tech Stack

| Technology | Use                       |
| ---------- | ------------------------- |
| Django     | Backend framework         |
| Python     | Core programming language |
| HTML       | Structure of web pages    |
| CSS        | Styling                   |
| JavaScript | Interactivity             |
| SQLite     | Database                  |
| Node.js    | Optional frontend tools   |

---

## 📁 Project Structure

```id="k0xz5p"
Syllabus_tracker/
│── manage.py              # Django entry point
│── db.sqlite3            # Database
│── requirements.txt      # Python dependencies
│── package.json          # Node dependencies
│── Procfile              # Deployment config
│
│── app/                  # Main Django app
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│
│── templates/            # HTML templates
│── static/               # CSS, JS, images
```

---

## ⚙️ Installation Guide

Follow these steps to run the project locally:

### 1️⃣ Clone the Repository

```id="5a5sl8"
git clone https://github.com/your-username/syllabus-tracker.git
cd syllabus-tracker
```

---

### 2️⃣ Create Virtual Environment

```id="1sn2fk"
python -m venv .venv
```

Activate it:

**Windows (PowerShell):**

```id="4y81sr"
.venv\Scripts\Activate
```

---

### 3️⃣ Install Dependencies

```id="kjr7fh"
pip install -r requirements.txt
```

---

### 4️⃣ Setup Database

```id="j6pphv"
python manage.py makemigrations
python manage.py migrate
```

---

### 5️⃣ Run the Project

```id="r8gxxf"
python manage.py runserver
```

Open in browser:

```id="xhh5mq"
http://127.0.0.1:8000/
```

---

## 📦 Requirements

Make sure you have installed:

* Python (3.8 or above)
* pip (Python package manager)
* Django
* Node.js (optional)

---

## 🗄 Database Information

* Default database: SQLite
* File: `db.sqlite3`

To reset database:

```id="d0x1gd"
delete db.sqlite3
python manage.py migrate
```

---

## ⚠️ Common Errors & Solutions

### ❌ 404 Page Not Found

* Check URLs in `urls.py`
* Ensure correct route is defined

---

### ❌ TemplateDoesNotExist

* Ensure `templates/` folder exists
* Check settings.py configuration

---

### ❌ favicon.ico Error

* This is normal and can be ignored
* Happens when browser requests a favicon

---

## 🔮 Future Improvements

* 🔐 User Authentication (Login/Signup)
* 📊 Progress Charts & Analytics
* 🤖 AI Study Recommendations
* 📅 Calendar Integration
* 🔔 Notifications & Reminders

---

## 🤝 Contribution

If you want to contribute:

1. Fork the repository
2. Create a new branch
3. Make your changes
4. Submit a Pull Request

---

## 📄 License

This project is licensed under the MIT License.

---

## 👩‍💻 Author

* Syeda Laiba Ahreen
---

## ⭐ Support

If you like this project, consider giving it a ⭐ on GitHub!
