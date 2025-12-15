# Use Python 3.14.1 slim image as the base
FROM python:3.14.1-slim

# Set maintainer metadata for the image
LABEL maintainer="abagdi@pdx.edu"

# Set the working directory inside the container
WORKDIR /app

# Copy only requirements.txt first
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the main server application file
COPY server.py .

# Copy the secret manager utility module
COPY secret_manager.py .

# Expose port 8080 for the application
# This is the port the MCP server will listen on
EXPOSE 8080

# Starts the Python server application
CMD ["python", "server.py"]