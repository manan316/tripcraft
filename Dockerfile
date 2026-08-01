# ==========================================
# Stage 1: Build the React Frontend
# ==========================================
FROM node:18 AS frontend-builder
WORKDIR /app

# Copy Node dependencies and install
COPY package.json package-lock.json ./
RUN npm ci

# Copy the rest of the frontend code and build
COPY . .
RUN npm run build


# ==========================================
# Stage 2: Serve with Python Backend
# ==========================================
FROM python:3.11-slim
WORKDIR /app

# Hugging Face runs containers as a non-root user (UID 1000) for security.
# We must create this user and set their home directory.
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1

# Change the working directory to the user's home app folder
WORKDIR $HOME/app

# Copy all project files into the container and set ownership to 'user'
COPY --chown=user:user . .

# Copy the built React app (dist/) from the frontend-builder stage
COPY --chown=user:user --from=frontend-builder /app/dist ./dist

# Install Python dependencies (including the app itself in editable mode)
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir --user -e .

# Hugging Face Spaces always listens on port 7860
EXPOSE 7860

# Command to run on startup:
# 1. Run the database migrations (creates SQLite db if it doesn't exist)
# 2. Start Uvicorn on port 7860
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 7860"]
