#!/bin/bash

# Test script for video uploader
# This script helps test the upload functionality

echo "🎥 Video Uploader Test Script"
echo "=============================="

# Check if we have any MP4 files in the current directory
echo "📁 Looking for MP4 files in current directory..."
mp4_files=$(find . -name "*.mp4" -o -name "*.MP4" 2>/dev/null | head -5)

if [ -z "$mp4_files" ]; then
    echo "❌ No MP4 files found in current directory"
    echo "💡 Please place an MP4 file in this directory to test upload"
    echo ""
    echo "📋 Available test files in Live555 directory:"
    find /home/yituadmin/lhn/downloads/live555RtspServer-opt/mediaServer/video -name "*.mp4" 2>/dev/null | head -3
    exit 1
fi

echo "✅ Found MP4 files:"
echo "$mp4_files"
echo ""

# Test the application endpoints
echo "🔍 Testing application endpoints..."

echo "1. Testing health endpoint..."
health_response=$(curl -s -o /dev/null -w "%{http_code}" http://videouploader.local/health)
if [ "$health_response" = "200" ]; then
    echo "   ✅ Health check: OK"
else
    echo "   ❌ Health check: Failed (HTTP $health_response)"
fi

echo "2. Testing status endpoint..."
status_response=$(curl -s http://videouploader.local/status | jq -r '.status' 2>/dev/null)
if [ "$status_response" = "running" ]; then
    echo "   ✅ Status endpoint: OK"
    video_count=$(curl -s http://videouploader.local/status | jq -r '.video_count' 2>/dev/null)
    echo "   📊 Current videos: $video_count"
else
    echo "   ❌ Status endpoint: Failed"
fi

echo ""
echo "🚀 Ready to test upload!"
echo "📝 You can now:"
echo "   1. Open http://videouploader.local in your browser"
echo "   2. Upload an MP4 file using the web interface"
echo "   3. Or use curl to test upload:"
echo ""
echo "   curl -X POST -F \"file=@your-video.mp4\" http://videouploader.local/upload"
echo ""
echo "🔧 If upload fails with 413 error, the nginx configuration has been updated to allow 500MB uploads"
echo "   The error handling has also been improved to show better error messages"
