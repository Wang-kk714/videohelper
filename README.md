# Video Uploader - Live555 Converter

A web-based video uploader that converts MP4 files to H.264 format and integrates with Live555 RTSP server for video streaming.

## Features

- 🎥 **Video Upload**: Drag-and-drop web interface for MP4 file uploads
- 🔄 **H.264 Conversion**: Automatic conversion to H.264 format using FFmpeg
- 📡 **RTSP Integration**: Seamless integration with Live555 RTSP server
- 🌐 **Web UI**: Modern, responsive web interface
- 🐳 **Containerized**: Docker-based deployment with Kubernetes/Helm
- 📱 **Multiple Access**: Access via Ingress, NodePort, or Nginx proxy

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Web Browser   │───▶│  Nginx Proxy     │───▶│  Kubernetes     │
│                 │    │  (192.168.5.201) │    │  Ingress        │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                                         │
                                                         ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Live555       │◀───│  Minikube Mount  │◀───│  Video Uploader │
│   RTSP Server   │    │  (File Sharing)  │    │  Container      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## Prerequisites

- **Minikube**: Local Kubernetes cluster
- **Helm**: Kubernetes package manager
- **Docker**: Container runtime
- **Live555**: RTSP media server (running on host)
- **FFmpeg**: Video processing (included in container)

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/Wang-kk714/videohelper.git
cd videohelper
```

### 2. Deploy with One Command

```bash
./build-and-deploy.sh
```

This script will:
- ✅ Check if minikube is running
- ✅ Start minikube mount for file sharing
- ✅ Build Docker image in minikube
- ✅ Deploy with Helm
- ✅ Show access URLs

### 3. Access the Web UI

Choose one of these access methods:

- **Nginx Proxy**: `http://192.168.5.201/videohelper/`
- **Ingress**: `http://videouploader.local/videohelper/`
- **Direct Service**: Check output of `./build-and-deploy.sh`

## Configuration

### Environment Variables

The application uses these environment variables:

- `RTSP_SERVER_IP`: IP address of Live555 server (default: 192.168.5.201)
- `RTSP_SERVER_PORT`: Port of Live555 server (default: 8554)

### Minikube Mount

The application requires a minikube mount to share files between the host and container:

```bash
minikube mount /path/to/live555/video:/host-video
```

**Default path**: `/home/yituadmin/lhn/downloads/live555RtspServer-opt/mediaServer/video`

## File Structure

```
videohelper/
├── app.py                 # Flask backend application
├── Dockerfile            # Container definition
├── requirements.txt      # Python dependencies
├── build-and-deploy.sh   # Deployment script
├── templates/
│   └── index.html       # Web UI
└── helm/
    └── videouploader/
        ├── Chart.yaml
        ├── values.yaml
        └── templates/
            ├── deployment.yaml
            ├── service.yaml
            ├── ingress.yaml
            └── serviceaccount.yaml
```

## Usage

### Uploading Videos

1. Open the web UI in your browser
2. Drag and drop an MP4 file onto the upload area
3. Wait for conversion to complete
4. The converted H.264 file will be available via RTSP

### RTSP Streaming

After conversion, videos are available at:
```
rtsp://192.168.5.201:8554/video/{filename}.264
```

### Testing RTSP Streams

```bash
ffprobe -v debug rtsp://192.168.5.201:8554/video/{filename}.264
```

## Troubleshooting

### Common Issues

1. **Mount Not Working**
   ```bash
   # Check if mount is running
   ps aux | grep 'minikube mount'
   
   # Restart mount if needed
   pkill -f 'minikube mount'
   minikube mount /path/to/video:/host-video
   ```

2. **RTSP Test Fails in Container**
   - This is normal due to container network isolation
   - The RTSP URL is still valid for external clients
   - Test from the host machine instead

3. **Access Issues**
   - Check if minikube is running: `minikube status`
   - Verify ingress: `kubectl get ingress -n yituoverseas-videouploader`
   - Check pod status: `kubectl get pods -n yituoverseas-videouploader`

### Useful Commands

```bash
# View application logs
kubectl logs -f deployment/videouploader -n yituoverseas-videouploader

# Check pod status
kubectl get pods -n yituoverseas-videouploader

# Delete deployment
helm uninstall videouploader -n yituoverseas-videouploader

# Stop minikube mount
pkill -f 'minikube mount.*video'
```

## Development

### Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run locally:
   ```bash
   python app.py
   ```

3. Access at: `http://localhost:5000`

### Building Docker Image

```bash
# Set minikube docker environment
eval $(minikube docker-env)

# Build image
docker build -t videouploader:latest .
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source and available under the [MIT License](LICENSE).

## Support

For issues and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the logs: `kubectl logs -f deployment/videouploader -n yituoverseas-videouploader`