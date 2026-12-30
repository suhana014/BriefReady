# BriefReady
### From Vague Requests to Execution-Ready Projects

BriefReady is an AI-powered requirement intelligence and project readiness platform designed to help freelancers and independent developers turn informal client requests into structured, actionable project briefs.

## The Problem

Client requirements often arrive through informal messages, emails and conversations. These requests can contain vague descriptions, missing information and unclear expectations.

Starting development without clarifying these details can lead to misunderstandings, scope changes and unnecessary rework.

## Our Solution

BriefReady aims to transform unstructured client messages into structured project briefs by identifying:

- Confirmed requirements
- Unclear details
- Missing decisions
- Original client statements and supporting evidence
- Deliverables and client clarification questions

The goal is to help developers understand what is known, what needs clarification and what should be decided before development begins.

## Core Design Principle

**AI Understands. Rule Engine Validates. Freelancer Decides.**

AI assists with interpreting client requests, Python validates structured information and readiness, and the freelancer retains control over final decisions.

## Technology Stack

- Python
- Streamlit
- Pydantic (backend integration planned)
- Gemini API (backend integration planned)

## Current Development Status

The Streamlit frontend prototype is implemented and publicly deployed.

Currently available:
- Client request input
- Sample structured brief display
- Editable brief section
- Final brief preview
- Copy functionality

The current frontend uses sample data. Live AI analysis, backend integration, readiness evaluation and human review workflows are under development.

## Run Locally

1. Clone the repository:

   `git clone https://github.com/suhana014/BriefReady.git`

2. Navigate to the project folder:

   `cd BriefReady`

3. Install dependencies:

   `python -m pip install -r requirements.txt`

4. Start the application:

   `python -m streamlit run app.py`

## Live Prototype

https://briefready-3dey72zry5luaavvrfmcwl.streamlit.app/

## Repository

https://github.com/suhana014/BriefReady

## Team

**Duo.exe**

- Suhana Mishra — Frontend and Product Development
- Vansh Sharma — AI and Backend Development

*BriefReady is currently under active development.*