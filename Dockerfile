# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies needed for psycopg2 and other libraries
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy the requirements file into the container
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Create a non-root user for Hugging Face security (optional but recommended)
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
	PATH=/home/user/.local/bin:$PATH

# Expose the port FastAPI will run on (Hugging Face expects 7860)
EXPOSE 7860

# Command to run the application
# We use --port 7860 because Hugging Face Spaces listen on this port
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
