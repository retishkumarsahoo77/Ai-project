# Funno Learning Studio

Funno is a teacher-guided learning platform for assignments, quizzes, learning resources, classroom updates, playful practice, attendance, learner progress and private teacher–student help. Teachers manage a private studio and share its access code with signed-in students.

## Prerequisites

- A modern browser.
- Python 3 for the simple local web server, or VS Code with Live Server.
- A Supabase project for authentication, database, storage and Edge Functions.
- Supabase CLI and Deno only when applying migrations or serving/deploying Edge Functions.
- Google AI Studio Gemini API access for AI drafts; teachers can still create activities manually without it.

The browser app has no npm build step or npm package dependencies. Supabase Edge Functions use Deno and native fetch; their deno.json files are included.

## Run the frontend locally

1. Open this directory in a terminal.
2. Start a local web server: python -m http.server 5500
3. Open http://127.0.0.1:5500 in a browser.
4. The browser-safe Supabase URL and publishable key are configured at the top of api.js. To use another Supabase project, update window.CLASSROOM_SUPABASE_URL and window.CLASSROOM_SUPABASE_KEY with that project's URL and publishable key. Never put a service-role or secret key in browser code.

## Supabase setup

- The supabase/migrations directory contains the database schema and policy history. Apply migrations in timestamp order to a development project first, review the resulting policies, and then deploy to the intended project.
- The latest local migration, 20261110120000_funno_student_switch_teacher.sql, was not present in the connected project's migration history when this package was prepared. Do not assume the teacher-switch change is live until the migration is reviewed, applied and verified.
- Deploy generate-learning-activity and submit-quiz-result as Supabase Edge Functions with JWT verification enabled.
- Set GEMINI_API_KEY in Supabase Edge Function secrets for AI drafts. Keep provider and Supabase secret keys out of this package, browser files and public GitHub.
- supabase/.env.example is a placeholder for local Edge Function development only. Never submit a populated .env file.

## Core features

- Teacher and student sign-in with role-aware workspaces.
- Teacher-specific access codes for connecting a student to a teacher studio.
- Lesson/resource library, assignments, file submissions, grading and feedback.
- Quick quizzes with server-side scoring, classroom updates, attendance and private help messages.
- Funno Playroom practice activities and teacher progress/insights.
- Gemini-generated editable drafts for quizzes, games and assignments.
- Browser-side K-means grouping of current engagement signals for teacher review.

## Machine learning and data

The active website model is the K-means implementation in ml-model.js. It groups current attendance, assessment, participation, quiz-average and activity-completion signals for descriptive teacher review. It is not a predictive or grading model. No external training dataset is bundled; the model uses current teacher-scoped classroom data at runtime. Missing signals are represented by 50%, so outputs should be interpreted cautiously. No accuracy, precision, recall or F1 score is claimed because the website model is unsupervised and has not been evaluated against labelled test data.

A separate Python Random Forest prototype exists outside this active frontend/backend package and is not connected to the website request flow.

## Results and testing status

The connected Supabase project was inspected for its table schema, migration history and active Edge Functions. This is not a substitute for automated end-to-end or security testing. No measured performance benchmark or labelled ML evaluation is included. Add repeatable tests for role boundaries, teacher-code joining, quiz scoring, file access and AI response validation before broad deployment.

## Repository and deployment

See PROJECT_LINKS.txt for the known GitHub repository and deployment/link fields. This ZIP is a local submission bundle; it does not make or push any GitHub changes.
