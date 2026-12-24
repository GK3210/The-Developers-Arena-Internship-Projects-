# Build from the repository root:  docker build -f deployment/Dockerfile -t churn-scorer .
FROM python:3.12-slim
WORKDIR /app
COPY deployment/requirements.txt deployment/requirements.txt
RUN pip install --no-cache-dir -r deployment/requirements.txt
COPY src/ src/
COPY deployment/ deployment/
ENV PORT=5000
EXPOSE 5000
HEALTHCHECK CMD python -c "import urllib.request,os;urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','5000'))"
CMD gunicorn --bind 0.0.0.0:${PORT} --workers 2 "deployment.app:create_app()"
