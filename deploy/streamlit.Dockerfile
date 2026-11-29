FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/cdss

WORKDIR /app/research_dashboard

RUN python -m pip install --upgrade pip \
    && python -m pip install \
        streamlit \
        requests \
        pandas \
        numpy \
        plotly \
    && python -m pip check

RUN groupadd --gid 10001 cdss \
    && useradd --uid 10001 --gid 10001 --create-home cdss

COPY research_dashboard /app/research_dashboard

USER 10001:10001

EXPOSE 8501

CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
