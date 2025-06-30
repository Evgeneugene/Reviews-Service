FROM python:3.12-slim AS python-base

# Set Python to run in unbuffered mode
ENV PYTHONUNBUFFERED=1 \
    # Prevent Python from writing pyc files
    PYTHONDONTWRITEBYTECODE=1 \
    # Make Poetry install to /usr/local
    POETRY_HOME="/usr/local" \
    # Don't create a virtual environment
    POETRY_VIRTUALENVS_CREATE=false \
    # Disable interaction prompts
    POETRY_NO_INTERACTION=1 \
    # Set path
    PATH="/usr/local/bin:$PATH" \
    # Python path
    PYTHONPATH="/app:$PYTHONPATH"

# Builder stage for dependencies
FROM python-base AS builder

# Install system dependencies required for building Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 -

# Set working directory
WORKDIR /app

# Copy project dependency files
COPY pyproject.toml poetry.lock* ./

# Install runtime dependencies - uses $POETRY_VIRTUALENVS_CREATE=false
# from above, so dependencies are installed to system instead of virtualenv
RUN poetry install --no-root --only main

# Runtime stage
FROM python-base AS runtime

# Create a non-root user to run the application
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Install only required system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy dependencies from builder stage
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY ./app ./app

# Create directories for logs with proper permissions
RUN mkdir -p /app/logs && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose the port the app will run on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
