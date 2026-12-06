FROM python:3.12-slim
RUN python -m pip install --no-cache-dir "pytest>=8.3,<10"
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
USER 65534:65534
WORKDIR /work
ENTRYPOINT ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "/work/test_submission.py"]
