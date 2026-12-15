# Simple Application Tracker

A simple application for keeping track of job applications, upcoming deadlines and interviews.

Job details can be entered manually or extracted automatically from a job posting using a local AI model through Ollama.

## Features

- Add, edit and delete job applications
- Track application statuses
- Search by company or job title
- Filter applications by status
- Add personal notes
- See which saved jobs are due within three days or already past their deadline
- Automatically extract job details from a URL or pasted text

## Getting Started

The project uses Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/).

Run the following commands from the project folder.

```bash
uv sync --locked
uv run streamlit run main.py
```

Choose **New application → Manual** to add a job without Ollama. Only the company and job title are required.

## AI Autofill (Optional)

Install and start [Ollama](https://ollama.com/download), then download the model.

```bash
ollama pull qwen3.5:9b
```

Choose **New application → Automatic**, paste an HTTPS link to a job posting and click **Autofill**.

## Project Structure

- `main.py` – User interface built with Streamlit.
- `database.py` – Handles SQLite database operations.
- `job_page.py` – Fetches and extracts text from job postings using httpx and Beautiful Soup.
- `ai.py` – Communicates with the local Ollama API.

The app is designed for one user. Applications and notes are stored locally in `applications.db`, which Git ignores.

## Code Checks

```bash
uv run ruff check
uv run ruff format --check
```

## Limitations

Some websites block automated requests or require JavaScript to display job postings. In these cases, the job description can be pasted directly into the application.
