FROM python:3.10-slim

WORKDIR /app

COPY pyproject.toml .
# Copying entire src directory structure cleanly
COPY src/ ./src/

# Install the dependencies and package cleanly without system link issues inside Docker
RUN pip install --no-cache-dir .

ENTRYPOINT ["python", "-m", "src.server"]