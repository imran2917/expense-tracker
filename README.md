# Personal Expense Tracker

A web-based Personal Expense Tracker built with **FastAPI, Python, SQLAlchemy, HTML, CSS, and JavaScript**. The application helps users manage their personal expenses, monitor spending activities, and understand their financial habits.

The long-term goal is to evolve this project into a scalable **Personal Finance Management System** with category management, financial analytics, interactive visualizations, and Machine Learning capabilities.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Project Objectives](#project-objectives)
3. [Features](#features)
4. [Technology Stack](#technology-stack)
5. [Project Architecture](#project-architecture)
6. [Project Structure](#project-structure)
7. [Database Design](#database-design)
8. [Installation and Setup](#installation-and-setup)
9. [Running the Application](#running-the-application)
10. [Authentication and Security](#authentication-and-security)
11. [Machine Learning Roadmap](#machine-learning-roadmap)
12. [Data Analytics and Visualization](#data-analytics-and-visualization)
13. [Development Roadmap](#development-roadmap)
14. [Future Improvements](#future-improvements)
15. [Contributing](#contributing)
16. [License](#license)

---

## 1. Project Overview

Managing personal finances requires understanding where money is being spent, identifying spending patterns, and making informed financial decisions.

This project aims to provide a centralized platform where users can:

- Record and manage daily expenses.
- View their expense history.
- Search, filter, and sort transactions.
- Monitor recent financial activities.
- Analyze spending patterns through visualizations.
- Receive intelligent financial insights using Machine Learning in future versions.

The application follows a modular architecture so that new functionality can be introduced without unnecessarily modifying existing components.

## 2. Project Objectives

The primary objectives are:

- Develop a user-friendly personal expense management system.
- Implement secure user authentication and authorization.
- Maintain user-specific financial records.
- Design a relational database structure.
- Separate frontend, backend, business logic, and data access responsibilities.
- Introduce financial analytics and data visualization.
- Integrate Machine Learning algorithms for intelligent expense analysis.
- Follow maintainable and scalable software design principles.

## 3. Features

### Implemented Features

| Feature | Description | Status |
|---|---|---|
| User Registration | Create a new user account | Implemented |
| User Login | Authenticate registered users | Implemented |
| JWT Authentication | Token-based authentication | Implemented |
| Expense Creation | Add new expense records | Implemented |
| Expense Listing | Retrieve user-specific expenses | Implemented |
| Expense Details | Retrieve individual expenses | Implemented |
| Expense Updating | Modify existing expenses | Implemented |
| Expense Deletion | Delete expense records | Implemented |
| Expense Search | Search by title and description | Implemented |
| Expense Sorting | Sort expenses by date and amount | Implemented |
| Dashboard | Display recent expenses and summaries | Implemented |
| Profile Settings | Manage account information | Partially implemented |
| Appearance Settings | Light, Dark, and System themes | In progress |

### Planned Features

| Feature | Description |
|---|---|
| PostgreSQL Migration | Migrate the current SQLite database to PostgreSQL |
| Category Management | Create, update, and delete expense categories |
| Category Assignment | Associate expenses with categories |
| Category Filtering | Filter expenses by category |
| Financial Reports | Generate detailed spending reports |
| Monthly Analytics | Analyze monthly spending patterns |
| Interactive Charts | Display financial insights through charts |
| Automatic Categorization | Predict expense categories using ML |
| Expense Forecasting | Estimate future spending |
| Anomaly Detection | Identify unusual spending activities |
| Model Evaluation | Measure and compare ML model performance |

---

## 4. Technology Stack

### Backend

- **Python:** Main programming language.
- **FastAPI:** Backend framework for REST API development.
- **SQLAlchemy:** Object Relational Mapper (ORM).
- **SQLite:** Current development database.
- **PostgreSQL:** Planned relational database.
- **JWT:** Token-based authentication.
- **Argon2:** Password hashing.

### Frontend

- HTML5
- CSS3
- JavaScript

### Machine Learning and Data Analytics (Planned)

- Pandas
- NumPy
- Scikit-learn
- Matplotlib
- Seaborn
- Joblib

### Development Tools

- Git and GitHub
- Visual Studio Code
- Linux / Pop!_OS
- Python Virtual Environment

---

## 5. Project Architecture

The project follows a **Modular Monolith Architecture**.

Instead of initially splitting the application into multiple independent services, the backend will be organized into separate modules with clearly defined responsibilities.

### High-Level Architecture

```text
                 FRONTEND
           HTML / CSS / JavaScript
                      |
                      |
                 REST API
                      |
                      v
              FASTAPI BACKEND
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
       Routers     Services   Schemas
          |           |
          |           v
          |      Repositories
          |           |
          +-----------+
                      |
                      v
                 DATABASE
             PostgreSQL (Planned)
                      |
                      |
              ANALYTICS MODULE
                      |
                      v
              MACHINE LEARNING
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
      Training   Evaluation   Inference
          |                       |
          +-----------+-----------+
                      |
                      v
              FINANCIAL INSIGHTS
```

### Architectural Responsibilities

| Layer | Responsibility |
|---|---|
| Routers | Handle incoming HTTP requests and responses |
| Schemas | Validate request and response data |
| Models | Define database entities and relationships |
| Services | Implement business logic |
| Repositories | Handle database operations |
| Core | Manage shared application configuration and infrastructure |
| ML Module | Handle data preparation, model training, evaluation, and prediction |

This separation helps maintain the application as its functionality grows.

---

## 6. Project Structure

The following is the target structure as the project evolves. Not all directories have been implemented yet.

```text
expense-tracker/
│
├── app/
│   │
│   ├── main.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── security.py
│   │
│   ├── models/
│   │   ├── user.py
│   │   ├── expense.py
│   │   └── category.py
│   │
│   ├── schemas/
│   │   ├── user.py
│   │   ├── expense.py
│   │   └── category.py
│   │
│   ├── routers/
│   │   ├── auth.py
│   │   ├── expenses.py
│   │   ├── categories.py
│   │   └── analytics.py
│   │
│   ├── services/
│   │   ├── expense_service.py
│   │   ├── category_service.py
│   │   └── analytics_service.py
│   │
│   ├── repositories/
│   │   ├── expense_repository.py
│   │   └── category_repository.py
│   │
│   └── ml/
│
├── ml/
│   │
│   ├── data/
│   │   ├── raw/
│   │   └── processed/
│   │
│   ├── notebooks/
│   │   └── exploratory_analysis.ipynb
│   │
│   ├── preprocessing/
│   ├── features/
│   ├── training/
│   ├── evaluation/
│   ├── models/
│   │   └── artifacts/
│   ├── inference/
│   └── experiments/
│
├── frontend/
│   │
│   ├── css/
│   │   └── style.css
│   │
│   ├── js/
│   │   ├── dashboard.js
│   │   ├── expenses.js
│   │   ├── settings.js
│   │   └── theme.js
│   │
│   ├── index.html
│   ├── dashboard.html
│   ├── expenses.html
│   ├── reports.html
│   └── settings.html
│
├── alembic/
├── tests/
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

**Note:** The ML module is intended to be maintained independently from the core application logic. It will initially run within the same Python project rather than as a separate microservice.

---

## 7. Database Design

### Current Database

The application currently uses SQLite through SQLAlchemy.

```text
DATABASE_URL = sqlite:///./expense.db
```

### Planned Database

The application will migrate to PostgreSQL.

The planned relational database will contain the following entities:

#### Users

| Column | Description |
|---|---|
| id | Primary key |
| username | User's name |
| email | Unique email address |
| password_hash | Hashed password |
| created_at | Account creation timestamp |

#### Categories

| Column | Description |
|---|---|
| id | Primary key |
| user_id | Foreign key referencing Users |
| name | Category name |
| color | Category display color |
| created_at | Creation timestamp |

#### Expenses

| Column | Description |
|---|---|
| id | Primary key |
| user_id | Foreign key referencing Users |
| category_id | Foreign key referencing Categories |
| title | Expense title |
| description | Expense description |
| amount | Expense amount |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

### Database Relationships

- One user can have multiple expenses.
- One user can create multiple categories.
- One category can contain multiple expenses.
- Each expense belongs to a user.
- An expense can be associated with a category.

Database migrations will be managed using Alembic to maintain controlled schema changes.

---

## 8. Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3.12 or compatible version.
- Git.
- pip.
- A modern web browser.

PostgreSQL will be required when the planned database migration is implemented.

### Step 1: Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
```

Navigate to the project:

```bash
cd expense-tracker
```

### Step 2: Create a Virtual Environment

```bash
python3 -m venv venv
```

Activate the environment on Linux:

```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

The current backend dependencies include:

```text
fastapi[standard]
sqlalchemy
python-jose[cryptography]
argon2-cffi
```

Additional dependencies will be introduced as PostgreSQL, analytics, and Machine Learning features are implemented.

### Step 4: Configure Environment Variables

Sensitive configuration should be stored in a `.env` file rather than hardcoded into application source files.

Example of the planned configuration:

```env
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

DATABASE_URL=your_database_connection_string
```

Do not commit `.env` to Git.

The application must be updated to load these settings before using this configuration.

---

## 9. Running the Application

The backend and frontend run separately during development.

### Start the Backend

Navigate to the backend directory:

```bash
cd app
```

Activate the virtual environment from the project root if it is not already active:

```bash
source ../venv/bin/activate
```

Start FastAPI:

```bash
python -m uvicorn main:app --reload
```

Backend address:

```text
http://127.0.0.1:8000
```

FastAPI interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Start the Frontend

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Start the development server:

```bash
python3 -m http.server 5500
```

Open the application:

```text
http://127.0.0.1:5500
```

---

## 10. Authentication and Security

The application uses JSON Web Tokens (JWT) for authentication.

### Authentication Workflow

```text
User Login
    |
    v
Frontend sends credentials
    |
    v
FastAPI validates credentials
    |
    v
Password verification
    |
    v
JWT token generated
    |
    v
Frontend stores access token
    |
    v
Authenticated API requests
    |
    v
Backend validates JWT
    |
    v
Access granted to authorized resources
```

### Security Considerations

- Passwords must be stored as secure hashes.
- Protected endpoints must validate authentication.
- Users must only access their own financial records.
- Input data must be validated.
- Database credentials must be kept outside source code.
- Production deployments must use HTTPS.
- Authentication tokens should be handled securely.

The current frontend uses browser localStorage for its access token. A production deployment should review token storage and consider stronger protections against cross-site scripting and token theft.

---

## 11. Machine Learning Roadmap

Machine Learning will be implemented in a separate `ml/` module.

The objective is to use historical expense data to provide intelligent financial insights.

### 11.1 Automatic Expense Categorization

**Problem Type:** Supervised Machine Learning — Multi-class Classification.

The model will predict an expense category using its title and description.

Example:

```text
Input:
Bought vegetables and milk

Predicted Category:
Groceries
```

Potential algorithms:

- Naive Bayes
- Logistic Regression
- Random Forest

Potential preprocessing technique:

- TF-IDF (Term Frequency–Inverse Document Frequency)

### 11.2 Expense Forecasting

**Problem Type:** Regression / Time-Series Forecasting.

The model will analyze historical spending patterns to estimate future expenses.

Potential approaches:

- Linear Regression
- Random Forest Regression
- Time-series forecasting methods

### 11.3 Anomaly Detection

**Problem Type:** Unsupervised Machine Learning / Anomaly Detection.

The model will identify unusual transactions compared with historical spending patterns.

Potential approaches:

- Isolation Forest
- Statistical anomaly detection

### ML Development Lifecycle

Each ML feature will follow this workflow:

1. Define the business problem.
2. Collect historical data from PostgreSQL.
3. Perform Exploratory Data Analysis (EDA).
4. Clean and preprocess the dataset.
5. Perform feature engineering.
6. Split the dataset into training and testing sets.
7. Train baseline algorithms.
8. Evaluate and compare model performance.
9. Save the trained model.
10. Integrate inference with FastAPI.
11. Monitor performance and retrain when appropriate.

### ML Integration Workflow

```text
PostgreSQL
    |
    v
Data Extraction
    |
    v
Data Preprocessing
    |
    v
Feature Engineering
    |
    v
Model Training
    |
    v
Model Evaluation
    |
    v
Saved Model
    |
    v
FastAPI Inference
    |
    v
Frontend Insights
```

Models will initially be trained through separate scripts. Predictions will be generated through a controlled inference layer.

The system will not retrain models every time a user creates an expense.

**Important:** Model performance depends on the availability and quality of historical data. Synthetic datasets can support initial experimentation, but final evaluation must use appropriately representative data.

---

## 12. Data Analytics and Visualization

The application will introduce a dedicated analytics module.

The analytics layer will retrieve aggregated financial data from the database and prepare it for visualization.

### Planned Visualizations

| Visualization | Purpose |
|---|---|
| Monthly Spending Bar Chart | Compare monthly expenses |
| Category Pie / Doughnut Chart | Understand category distribution |
| Daily Spending Line Chart | Observe daily spending patterns |
| Monthly Trend Chart | Identify spending changes |
| Category Comparison | Compare spending across categories |

### Visualization Technologies

**Matplotlib**

Used for statistical plots and static report generation.

**Seaborn**

Used for exploratory data analysis and statistical visualization.

**Chart.js**

Used for interactive charts in the frontend.

The backend will provide aggregated data through API endpoints rather than exposing raw database records to the frontend unnecessarily.

---

## 13. Development Roadmap

The project will be developed incrementally.

| Phase | Development Area | Status |
|---|---|---|
| 1 | Authentication and Authorization | Implemented |
| 2 | Expense Management | Implemented |
| 3 | Dashboard | Implemented |
| 4 | Settings and Appearance | In Progress |
| 5 | PostgreSQL Migration | Planned |
| 6 | Category Management | Planned |
| 7 | Modular Backend Architecture | Planned |
| 8 | Financial Analytics | Planned |
| 9 | Data Visualization | Planned |
| 10 | Automatic Expense Categorization | Planned |
| 11 | Expense Forecasting | Planned |
| 12 | Anomaly Detection | Planned |
| 13 | Testing and Optimization | Planned |
| 14 | Production Deployment | Planned |

---

## 14. Future Improvements

Potential future improvements include:

- Budget management.
- Monthly spending limits.
- Income tracking.
- Savings goals.
- Recurring expense management.
- Export financial reports to PDF and Excel.
- Advanced financial dashboards.
- User-specific spending recommendations.
- Model versioning and experiment tracking.
- Automated ML model retraining.
- Background tasks for computationally expensive operations.
- Independent ML deployment when operationally justified.
- Cloud deployment and monitoring.

---

## 15. Contributing

Contributions, suggestions, and improvements are welcome.

For development:

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Test your changes.
5. Submit a pull request.

Example:

```bash
git checkout -b feature/category-management
```

Commit changes:

```bash
git add .
git commit -m "Add category management"
```

Push your branch:

```bash
git push origin feature/category-management
```

---

## 16. License

This project is currently under development.

A formal open-source license can be added when the project is ready for public distribution.

---

## Author

**Personal Expense Tracker**

Built as a learning and software development project focused on backend development, database management, data analytics, and Machine Learning.

**Core Goal:** Build a maintainable and scalable personal finance management system that combines traditional expense tracking with data-driven financial intelligence.
