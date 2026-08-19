# SalesAgent MVP — Deployment Guide

### 1. Deployment Overview

SalesAgent is deployed as a web application using Render, a cloud application hosting platform.

The deployed application consists of:

Flask backend
Web-based SalesAgent interface
REST API endpoints
SQLite database
Product search and retrieval services
Groq API integration for LLM functionality
Booking and quotation services
Follow-up generation

### Deployment Platform

| Component        | Technology     |
| ---------------- | -------------- |
| Hosting Platform | Render         |
| Backend          | Flask          |
| Database         | SQLite         |
| LLM Provider     | Groq API       |
| PDF Generation   | ReportLab      |
| Source Code      | Git repository |
| Runtime          | Python         |


### 2. Deployed Application
Production / Deployed URL

Deployed Application:
https://sales-agent-mvp-86d7.onrender.com


### 3. Deployment Architecture

The deployed system follows this architecture:

                    User
                      │
                      ▼
               ┌─────────────┐
               │ Web Browser │
               └──────┬──────┘
                      │
                      │ HTTPS
                      ▼
               ┌─────────────┐
               │   Render    │
               │ Web Service │
               └──────┬──────┘
                      │
                      ▼
               ┌─────────────┐
               │ Flask App   │
               └──────┬──────┘
                      │
          ┌───────────┼────────────┐
          │           │            │
          ▼           ▼            ▼
      SQLite      Application    Groq API
      Database      Services       (LLM)
          │
          ▼
   Customer / Product /
   Conversation / Lead /
   Booking / Quotation
   Data


### 4. Prerequisites

The following are required before deploying the application:

SalesAgent source code
GitHub/Git repository containing the project
Render account
Groq API key
Valid requirements.txt
Correct Flask application entry point
Correct environment-variable configuration

The application should be tested locally before deployment to ensure that the Flask application starts successfully.


### 5. Create requirements.txt

Render needs to know which Python packages must be installed.

The project should contain:

requirements.txt

with all Python dependencies required by the application.

For example:

Flask
python-dotenv
groq
reportlab

along with the other packages actually used by the project.


### 6. Configure the Flask Application

The Flask application must be configured so that Render can expose it publicly.

The application should listen on the host and port supplied by Render.

Conceptually:

app.run(
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 5000))
)

The important points are:

Host should be 0.0.0.0
Port should be obtained from the PORT environment variable when running on Render

Render assigns the appropriate port to the web service.

### 7. Push the Project to GitHub

The project source code should be committed to a Git repository.

Example:

git init
git add .
git commit -m "Initial SalesAgent MVP"
git branch -M main
git remote add origin <repository-url>
git push -u origin main

The repository should contain the application source code and deployment configuration.

Files that should not be committed

Sensitive information should not be pushed to GitHub.

For example:

.env
*.db
__pycache__/
venv/

The exact .gitignore should be adapted to the project.

### 8. Create a Render Web Service
Step 1 — Sign in to Render

Log in to the Render dashboard.

Step 2 — Create a New Web Service

Select:

New → Web Service
Step 3 — Connect the Repository

Select the GitHub repository containing the SalesAgent project.

Render will retrieve the project source code from the repository.

### 9. Configure the Render Service

The Render service should be configured as follows.


| Setting       | Value                                    |
| ------------- | ---------------------------------------- |
| Service Type  | Web Service                              |
| Runtime       | Python                                   |
| Repository    | SalesAgent Git repository                |
| Branch        | `main`                                   |
| Build Command | `pip install -r requirements.txt`        |
| Start Command | `gunicorn app:app` |
| Environment   | Python                                   |


### 10. Configure Environment Variables

Environment variables should be configured through Render rather than committing secrets to the repository.

In the Render service:

Environment → Environment Variables

Add the variables required by the application.

For example:

| Variable                      | Value                                             |
| ----------------------------- | ------------------------------------------------- |
| `GROQ_API_KEY`                | Your Groq API key                                 |
| `SQLITE_DB_PATH`              | Application's configured SQLite path, if required |
| Other configuration variables | According to `config.py`                          |


The actual variable names must match those used by the project's configuration module.


### 11. Deploy the Application

After configuring the Render service:

Review the service configuration.
Confirm the repository and branch.
Confirm the build command.
Confirm the start command.
Add the required environment variables.
Click Create Web Service / deploy.
Render begins building the application.
Render installs the dependencies.
Render starts the Flask application.
Render assigns the deployed service URL.

The deployment logs can be used to identify build or startup errors.

### 12. Verify the Deployed Application

After deployment, open the Render URL in a browser.

Application
https://<your-render-service>.onrender.com

Verify that the SalesAgent UI loads.


Verify that:

The request reaches the Flask backend.
Product information is retrieved.
The Groq LLM generates a response.
The conversation is persisted.
Customer information is updated where applicable.

Create a test booking and verify that it appears in the dashboard.
Generate a test quotation and verify:

Products are correctly retrieved.
Price calculations are correct.
The quotation is stored.
The PDF is generated.
The PDF endpoint works.


### 13. Updating the Deployment

One advantage of connecting Render to GitHub is that the application can be redeployed when the source code changes.

Typical workflow:

Modify Code
    ↓
Test Locally
    ↓
git add .
    ↓
git commit
    ↓
git push
    ↓
GitHub
    ↓
Render detects changes
    ↓
Build
    ↓
Deploy

If automatic deployment is enabled, Render automatically starts a new deployment after changes are pushed to the configured branch.

### 14. Troubleshooting

Build Failure

Check:

requirements.txt

and verify that all required dependencies are present.

Also check the Render build logs.

Application Fails to Start

Check:

Start command
Flask application object
Python imports
Environment variables
Port configuration
Groq API Failure

Verify:

GROQ_API_KEY

in Render's environment variables.

Also verify that the configured model is available through the Groq API.

Database Issues

Check the configured SQLite path and ensure that the application can create/write the database file.

Because SQLite is file-based, database persistence should be considered carefully for production use.

### 15. Deployment Security

The following security practices should be followed:

Do not commit .env files.
Do not expose the Groq API key.
Store secrets using Render environment variables.
Do not expose database files publicly.
Disable Flask debug mode in the deployed environment.
Use HTTPS for public access.
Validate API inputs.
Add authentication and authorization before production-scale use.


### 16. Deployment Summary

The SalesAgent MVP is deployed as a Flask Web Service on Render. The source code is maintained in a Git repository, dependencies are installed through requirements.txt, and sensitive configuration such as the Groq API key is supplied through Render environment variables.

The deployment process is:

GitHub Repository
       │
       ▼
Create Render Web Service
       │
       ▼
Configure Python Environment
       │
       ▼
Install requirements.txt
       │
       ▼
Configure Environment Variables
       │
       ▼
Start Flask Application
       │
       ▼
Render Deployment
       │
       ▼
Public HTTPS URL
       │
       ▼
SalesAgent Web Application

Deployed URL: https://sales-agent-mvp-86d7.onrender.com