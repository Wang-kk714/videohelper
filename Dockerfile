# Use a pre-built image with ffmpeg to speed up build
FROM jrottenberg/ffmpeg:4.4-alpine

# Install Python and pip
RUN apk add --no-cache python3 py3-pip curl

# Create symlink for python
RUN ln -sf python3 /usr/bin/python

# Override the default ffmpeg entrypoint
ENTRYPOINT []

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app.py .
COPY templates/ templates/

# Create necessary directories
RUN mkdir -p /tmp/video_uploads

# Create non-root user for security (Alpine uses adduser)
RUN adduser -D -u 1000 videouploader && \
    chown -R videouploader:videouploader /app /tmp/video_uploads

USER videouploader

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run the application
CMD ["python3", "app.py"]
