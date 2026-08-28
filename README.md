/canvas

# 🚀 Blog Management System

> A full-featured Blog Management System built with **FastAPI**, supporting **JWT authentication, Google OAuth, Facebook OAuth, blog scheduling, subscriptions, billing, invoices, notifications, and an AI-powered RAG FAQ system**.

---

## 🎯 Project Overview

This project is a backend-driven Blog Management System where users can authenticate, create and manage blog posts, interact with content, manage subscriptions, and use an AI-powered FAQ system.

```text
🔐 Authenticate
     ↓
📝 Create & Manage Posts
     ↓
🖼️ Upload Images
     ↓
📅 Draft / Publish / Schedule
     ↓
💬 Interact with Posts
     ↓
💳 Manage Subscription & Billing
     ↓
🤖 Ask AI Questions

✨ Features
ModuleFeatures🔐 AuthenticationLocal authentication, Google OAuth, Facebook OAuth📝 PostsCreate, update, delete and manage posts📅 PublishingDraft, publish immediately and schedule posts🖼️ MediaUpload and manage post images💬 SocialComments and likes🔔 NotificationsUser notification system💳 SubscriptionsSubscription plans and usage limits🧾 BillingBilling history and invoice generation📧 EmailEmail-related functionality🤖 AIRAG-based AI FAQ system
🏗️ System Architecture
                         ┌───────────────┐
                         │     USER      │
                         └───────┬───────┘
                                 │
                                 ▼
                      ┌────────────────────┐
                      │     DASHBOARD      │
                      └─────────┬──────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │    FASTAPI SERVER    │
                     └──────────┬───────────┘
                                │
        ┌───────────────┬───────┼────────┬───────────────┐
        ▼               ▼       ▼        ▼               ▼
   Authentication    Posts    Social    Billing         AI/RAG
        │               │       │        │               │
        └───────────────┴───────┴────────┴───────────────┘
                                │
                                ▼
                        ┌───────────────┐
                        │   DATABASE    │
                        │    SQLite     │
                        └───────────────┘

🔐 Authentication System
The application supports three authentication methods.

                        AUTHENTICATION
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
           LOCAL            GOOGLE         FACEBOOK
              │               │               │
              ▼               ▼               ▼
       Email + Password      OAuth           OAuth
              │               │               │
              └───────────────┼───────────────┘
                              ▼
                       FIND / CREATE USER
                              ▼
                         GENERATE JWT
                              ▼
                          DASHBOARD

Authentication Endpoints
MethodEndpointRegisterPOST /auth/registerLoginPOST /auth/loginGoogle LoginGET /auth/google/loginGoogle CallbackGET /auth/google/callbackFacebook LoginGET /auth/facebook/loginFacebook CallbackGET /auth/facebook/callback
📝 Blog Publishing System
The application supports three publishing options.

                    ┌────────────────┐
                    │  CREATE POST   │
                    └───────┬────────┘
                            │
          ┌─────────────────┼─────────────────┐
          ▼                 ▼                 ▼
    PUBLISH NOW        SAVE DRAFT        SCHEDULE
          │                 │                 │
          ▼                 ▼                 ▼
      PUBLISHED           DRAFT          SCHEDULED
                                                │
                                                ▼
                                       SCHEDULED TIME
                                                │
                                                ▼
                                           PUBLISHED

Publish Now
Create Post → Status: Published → published_at: Current Time


Save as Draft
Create Post → Status: Draft


Schedule Post
Create Post
    ↓
Select Future Date & Time
    ↓
Status: Scheduled
    ↓
Wait Until scheduled_at
    ↓
Automatically Publish
    ↓
Status: Published

💬 Social Features
Comments
User
  ↓
Select Published Post
  ↓
Write Comment
  ↓
Store Comment
  ↓
Display Comment

Likes
User
  ↓
Like Post
  ↓
Check Existing Like
  ├── Already Liked → Prevent Duplicate
  │
  └── Not Liked
          ↓
       Save Like

Notifications
Application Event
       ↓
Create Notification
       ↓
Store in Database
       ↓
User Retrieves Notification
       ↓
Mark as Read

💳 Subscription & Billing System
         USER
           │
           ▼
    CHOOSE A PLAN
           │
           ▼
   CREATE BILLING RECORD
           │
           ▼
    GENERATE TRANSACTION
           │
           ▼
     GENERATE INVOICE
           │
           ▼
     BILLING HISTORY

Subscription plans can define limits such as:


Plan name

Price

Post limits

Image limits

Like limits

Comment limits
🤖 AI-Powered RAG FAQ System
The project includes a Retrieval-Augmented Generation (RAG) system.

      KNOWLEDGE / DOCUMENTS
                │
                ▼
       DOCUMENT PROCESSING
                │
                ▼
         CREATE EMBEDDINGS
                │
                ▼
           VECTOR STORE
                │
                ▼
          USER QUESTION
                │
                ▼
        SIMILARITY SEARCH
                │
                ▼
       RELEVANT CONTEXT
                │
                ▼
            AI MODEL
                │
                ▼
        GENERATED ANSWER

The RAG system retrieves relevant information from the knowledge base before generating an answer.
📂 Project Structure
BLOG_Management_APP/
│
├── main.py                 # Main FastAPI application
├── auth.py                 # Authentication logic
├── models.py               # Database models
├── schemas.py              # Request and response schemas
├── database.py             # Database configuration
├── settings.py             # Application settings
│
├── ai_faq.py               # AI FAQ functionality
├── email_utils.py          # Email utilities
├── invoice.py              # Invoice generation
│
├── assign_basic.py         # Basic plan assignment
├── seed_plans.py           # Subscription plan setup
│
├── migrate_posts.py        # Post database migration
├── migrate_users.py        # User database migration
├── update_db.py            # Database updates
│
├── RAG/
│   ├── __init__.py
│   ├── documents.py
│   ├── embeddings.py
│   ├── index_knowledge.py
│   ├── service.py
│   └── vector_store.py
│
├── dashboard/
│   ├── index.html
│   ├── FAQs.html
│   └── ai.html
│
├── media/
│   ├── posts/
│   └── invoices/
│
├── rag_data/
│
├── requirements.txt
├── .env.example
└── .gitignore

🛠️ Technology Stack
Backend

Python

FastAPI

SQLAlchemy

Pydantic
Database

SQLite
Authentication

JWT

Google OAuth

Facebook OAuth

Session Middleware
AI

Retrieval-Augmented Generation (RAG)

Embeddings

Vector Store
Other

Email functionality

Invoice generation

File uploads

Scheduled publishing
🚀 Installation
1. Clone the Repository

git clone https://github.com/PrudhviKris/BLOG_Management_APP.git


2. Enter the Project

cd BLOG_Management_APP


3. Create a Virtual Environment

python -m venv venv


4. Activate the Virtual Environment
Windows PowerShell

venv\Scripts\Activate.ps1


Windows CMD

venv\Scripts\activate


5. Install Dependencies

pip install -r requirements.txt


6. Configure Environment Variables
Create a .env file based on .env.example.
Example:


GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_CALLBACK_URL=https://your-ngrok-domain/auth/google/callback

FACEBOOK_APP_ID=your_facebook_app_id
FACEBOOK_APP_SECRET=your_facebook_app_secret
FACEBOOK_CALLBACK_URL=https://your-ngrok-domain/auth/facebook/callback

SESSION_SECRET_KEY=your_secure_secret_key

⚠️ Never upload your real .env file or API secrets to GitHub.
▶️ Running the Application
Start the FastAPI server:


uvicorn main:app --reload


Application:

http://127.0.0.1:8000


Swagger API Documentation:

http://127.0.0.1:8000/docs


🌐 OAuth Development with ngrok
For local OAuth development, ngrok exposes the local FastAPI server to the internet.

Internet
   │
   ▼
ngrok HTTPS URL
   │
   ▼
localhost:8000
   │
   ▼
FastAPI Application

Run:


ngrok http 8000


Example callback URLs:

https://your-ngrok-domain.ngrok-free.dev/auth/google/callback

https://your-ngrok-domain.ngrok-free.dev/auth/facebook/callback

The callback URLs must match exactly in:


Application .env

Google OAuth configuration

Facebook OAuth configuration
🔒 Security
The project implements important security concepts including:


Password hashing

JWT authentication

Google OAuth

Facebook OAuth

OAuth state validation

CSRF protection

Environment variables for secrets

Unique user and provider IDs

Duplicate-like prevention
Sensitive values should never be committed to GitHub:

Google Client Secret
Facebook App Secret
Session Secret Key
SMTP Password
JWT Secret

🔮 Future Improvements

PostgreSQL or MySQL for production

Alembic migrations

Redis caching

Dedicated background task queue

Refresh tokens

Email verification

Password reset

Role-based authorization

Admin dashboard

Automated testing

Docker deployment

CI/CD pipeline

Production deployment
👨‍💻 What I Implemented
Authentication
      │
      ├── Local Login
      ├── Google OAuth
      ├── Facebook OAuth
      └── JWT Authentication

Blog Management
      │
      ├── Create Posts
      ├── Upload Images
      ├── Draft Posts
      ├── Publish Immediately
      └── Schedule Publishing

Social Features
      │
      ├── Comments
      ├── Likes
      └── Notifications

Business Features
      │
      ├── Subscription Plans
      ├── Billing History
      └── Invoice Generation

AI Features
      │
      ├── RAG Knowledge Base
      ├── Embeddings
      ├── Vector Search
      └── AI FAQ

👤 Author
Prudhvi Krishna
GitHub: https://github.com/PrudhviKris
