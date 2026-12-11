# Content Generator

A Django application for AI-assisted content generation and campaign scheduling. Users organize assets (video, photo, text, prompts) with tags, build campaigns around them, and generate platform-ready content — including LinkedIn posts via OpenAI — on a schedule.

## Features

- Asset library with tags and AI-usage tracking (used/unused, most-used, usage stats)
- Campaign management with posting frequency and schedule calculation
- AI content generation per asset/campaign (OpenAI), e.g. LinkedIn content
- Modular controller layer (`hello/controllers.py`) separating business logic from views, reusable in Celery tasks
- API endpoints for asset usage, random unused assets, and campaign schedule checks

## Architecture

- `hello/controllers.py` — Base, User, Tag, Asset, Campaign, and GeneratedContent controllers
- `hello/README_CONTROLLERS.md` — full controller and endpoint documentation
- Django project layout with `config/` settings and a `hello` app

## Getting started

```bash
git clone https://github.com/thesooge/content_generator.git
cd content_generator
python -m venv venv
source venv/bin/activate
pip install django djangorestframework openai
python manage.py migrate
python manage.py runserver
```

Set your OpenAI API key in the environment before using the generation features.

## Author

Mohammadreza Baheriosgouei — AI & Data Science student at JMU Würzburg, backend developer.
