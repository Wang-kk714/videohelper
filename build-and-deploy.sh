#!/bin/bash

# Video Uploader Build and Deploy Script
# This script builds the Docker image and deploys it to minikube using Helm

set -e

# Configuration
IMAGE_NAME="videouploader"
IMAGE_TAG="latest"
NAMESPACE="yituoverseas-videouploader"
CHART_PATH="./helm/videouploader"

echo "🚀 Starting Video Uploader deployment..."

# Check if minikube is running
if ! minikube status >/dev/null 2>&1; then
    echo "❌ Minikube is not running. Please start minikube first:"
    echo "   minikube start"
    exit 1
fi

# Check if minikube mount is running
LIVE555_PATH="/home/yituadmin/lhn/downloads/live555RtspServer-opt/mediaServer/video"
if ! pgrep -f "minikube mount.*${LIVE555_PATH}" >/dev/null; then
    echo "📁 Starting minikube mount for Live555 directory..."
    echo "   This will run in the background to share files between host and container"
    nohup minikube mount "${LIVE555_PATH}:/host-video" > /dev/null 2>&1 &
    sleep 3
    echo "✅ Minikube mount started"
else
    echo "✅ Minikube mount already running"
fi

# Set minikube docker environment
echo "📦 Setting up minikube docker environment..."
eval $(minikube docker-env)

# Build Docker image directly in minikube
echo "🔨 Building Docker image in minikube..."
docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .

# Create namespace if it doesn't exist
echo "🏗️  Creating namespace: ${NAMESPACE}"
kubectl create namespace ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -

# Deploy using Helm
echo "🚀 Deploying with Helm..."
helm upgrade --install videouploader ${CHART_PATH} \
    --namespace ${NAMESPACE} \
    --set image.repository=${IMAGE_NAME} \
    --set image.tag=${IMAGE_TAG} \
    --set image.pullPolicy=Never \
    --wait

# Get service URL
echo "🌐 Getting service URL..."
SERVICE_URL=$(minikube service videouploader --url -n ${NAMESPACE})
echo "✅ Service is available at: ${SERVICE_URL}"

# Show ingress information
echo "🔗 Ingress configuration:"
kubectl get ingress -n ${NAMESPACE}

echo ""
echo "🎉 Deployment completed successfully!"
echo ""
echo "📋 Next steps:"
echo "   1. Access the web UI at: ${SERVICE_URL}"
echo "   2. Or via ingress: http://videouploader.local/videohelper/"
echo "   3. Or via nginx proxy: http://192.168.5.201/videohelper/"
echo "   4. Upload MP4 files to convert them to H.264 for Live555"
echo ""
echo "🔧 Useful commands:"
echo "   - View logs: kubectl logs -f deployment/videouploader -n ${NAMESPACE}"
echo "   - Check status: kubectl get pods -n ${NAMESPACE}"
echo "   - Delete deployment: helm uninstall videouploader -n ${NAMESPACE}"
echo "   - Stop mount: pkill -f 'minikube mount.*${LIVE555_PATH}'"
echo "   - Check mount: ps aux | grep 'minikube mount'"
