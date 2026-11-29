# The demo app, for any host that runs containers (a VPS, Fly.io, Cloud Run...).
# Streamlit Community Cloud does not need this file: it reads app/requirements.txt.
#   docker build -t prss-demo .
#   docker run -p 8501:8501 prss-demo        -> http://localhost:8501
FROM python:3.11-slim
WORKDIR /srv
COPY app/requirements.txt app/requirements.txt
RUN pip install --no-cache-dir -r app/requirements.txt
COPY src src
COPY app app
COPY results results
EXPOSE 8501
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0", "--browser.gatherUsageStats=false"]
