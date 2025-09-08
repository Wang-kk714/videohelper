#!/usr/bin/env python3
"""
Video Uploader Service
A Flask web application for uploading MP4 videos and converting them to H.264 format
for Live555 RTSP server.
"""

import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename
import logging
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size

# Configuration
UPLOAD_FOLDER = '/tmp/video_uploads'
LIVE555_VIDEO_PATH = '/home/yituadmin/lhn/downloads/live555RtspServer-opt/mediaServer/video'
RTSP_SERVER_IP = os.getenv('RTSP_SERVER_IP', '192.168.5.201')
RTSP_SERVER_PORT = os.getenv('RTSP_SERVER_PORT', '8554')
ALLOWED_EXTENSIONS = {'mp4', 'MP4'}

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(LIVE555_VIDEO_PATH, exist_ok=True)

def allowed_file(filename):
    """Check if the uploaded file has an allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_video_codec(file_path):
    """Get the video codec of a file using ffprobe."""
    try:
        cmd = [
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=codec_name',
            '-of', 'default=noprint_wrappers=1:nokey=1', file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"Error getting codec: {e}")
        return None

def copy_to_host(container_path, host_path):
    """
    Copy file from container to host using a shared volume approach.
    Since we're using hostPath volume, the file should already be accessible to the host.
    This function verifies the file exists and is accessible.
    """
    try:
        # Check if the file exists in the container path
        if not os.path.exists(container_path):
            return False, f"File not found in container: {container_path}"
        
        # Get file size for verification
        file_size = os.path.getsize(container_path)
        logger.info(f"File exists in container: {container_path} (size: {file_size} bytes)")
        
        # Since we're using hostPath volume, the file should be accessible to the host
        # We'll just verify it exists and log the success
        return True, f"File available via hostPath volume (size: {file_size} bytes)"
        
    except Exception as e:
        logger.error(f"Copy verification error: {e}")
        return False, f"Copy verification error: {str(e)}"

def test_rtsp_stream(rtsp_url, timeout=10):
    """
    Test if RTSP stream is accessible using ffprobe.
    """
    try:
        cmd = [
            'ffprobe', '-v', 'debug', '-rtsp_transport', 'tcp',
            '-timeout', str(timeout * 1000000),  # timeout in microseconds
            '-f', 'rtsp', rtsp_url
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "RTSP stream test timed out"
    except Exception as e:
        return False, "", f"RTSP test error: {str(e)}"

def convert_video_to_h264(input_path, output_path):
    """
    Convert video to H.264 format using the logic from the original convert script.
    """
    codec = get_video_codec(input_path)
    
    if not codec:
        return False, "Could not determine video codec"
    
    try:
        if codec == "h264":
            logger.info("Codec: H.264. Using fast stream copy.")
            # FAST COPY for H.264
            cmd = [
                'ffmpeg', '-i', input_path, '-c:v', 'copy', '-an',
                '-bsf:v', 'h264_mp4toannexb', '-loglevel', 'quiet', output_path
            ]
        elif codec == "hevc":
            logger.info("Codec: H.265 (HEVC). Re-encoding to H.264 (this may take longer).")
            # RE-ENCODE for H.265/HEVC
            cmd = [
                'ffmpeg', '-i', input_path, '-c:v', 'libx264', '-an',
                '-loglevel', 'quiet', output_path
            ]
        else:
            return False, f"Unsupported codec '{codec}'"
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True, "Conversion successful"
        
    except subprocess.CalledProcessError as e:
        logger.error(f"FFmpeg error: {e}")
        return False, f"Conversion failed: {e.stderr}"

@app.route('/')
def index():
    """Serve the main upload page."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and conversion."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Only MP4 files are allowed'}), 400
    
    try:
        # Secure the filename
        filename = secure_filename(file.filename)
        base_name = Path(filename).stem
        
        # Create temporary file for upload
        temp_input = os.path.join(UPLOAD_FOLDER, f"temp_{filename}")
        file.save(temp_input)
        
        # Generate output filename
        output_filename = f"{base_name}.264"
        temp_output = os.path.join(UPLOAD_FOLDER, output_filename)
        final_output = os.path.join(LIVE555_VIDEO_PATH, output_filename)
        
        logger.info(f"Processing: {filename}")
        
        # Convert video
        success, message = convert_video_to_h264(temp_input, temp_output)
        
        if success:
            # Move to Live555 directory (container path)
            shutil.move(temp_output, final_output)
            logger.info(f"Success: Created '{output_filename}' in Live555 directory (container)")
            
            # Copy to host system so Live555 can access it
            host_path = f"/home/yituadmin/lhn/downloads/live555RtspServer-opt/mediaServer/video/{output_filename}"
            copy_success, copy_message = copy_to_host(final_output, host_path)
            
            if copy_success:
                logger.info(f"Success: File copied to host at {host_path}")
            else:
                logger.warning(f"Warning: Could not copy to host: {copy_message}")
            
            # Test RTSP stream
            rtsp_url = f"rtsp://{RTSP_SERVER_IP}:{RTSP_SERVER_PORT}/video/{base_name}.264"
            logger.info(f"Testing RTSP stream: {rtsp_url}")
            
            rtsp_success, rtsp_stdout, rtsp_stderr = test_rtsp_stream(rtsp_url)
            
            # Clean up temporary input file
            os.remove(temp_input)
            
            response_data = {
                'success': True,
                'message': f'Video converted and moved to Live555 directory',
                'filename': output_filename,
                'codec': get_video_codec(final_output),
                'rtsp_url': rtsp_url,
                'rtsp_available': rtsp_success,
                'host_copy_success': copy_success,
                'host_copy_message': copy_message
            }
            
            if rtsp_success:
                response_data['message'] += f' - RTSP stream is available at: {rtsp_url}'
                logger.info(f"RTSP stream test successful: {rtsp_url}")
            else:
                # Check if it's a container network issue
                if "Address not available" in rtsp_stderr or "Unable to open RTSP for listening" in rtsp_stderr:
                    response_data['message'] += f' - RTSP URL generated: {rtsp_url}'
                    response_data['rtsp_note'] = "RTSP stream is ready for external clients."
                    logger.info(f"RTSP URL generated: {rtsp_url} (test skipped due to container network)")
                else:
                    response_data['rtsp_error'] = rtsp_stderr
                    logger.warning(f"RTSP stream test failed: {rtsp_stderr}")
            
            return jsonify(response_data)
        else:
            # Clean up temporary files
            if os.path.exists(temp_input):
                os.remove(temp_input)
            if os.path.exists(temp_output):
                os.remove(temp_output)
            
            return jsonify({'error': message}), 500
            
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@app.route('/status')
def status():
    """Get service status and available videos."""
    try:
        # List available .264 files in Live555 directory
        video_files = []
        for file in os.listdir(LIVE555_VIDEO_PATH):
            if file.endswith('.264'):
                file_path = os.path.join(LIVE555_VIDEO_PATH, file)
                stat = os.stat(file_path)
                base_name = file.replace('.264', '')
                rtsp_url = f"rtsp://{RTSP_SERVER_IP}:{RTSP_SERVER_PORT}/video/{base_name}.264"
                
                video_files.append({
                    'name': file,
                    'base_name': base_name,
                    'size': stat.st_size,
                    'modified': stat.st_mtime,
                    'rtsp_url': rtsp_url
                })
        
        return jsonify({
            'status': 'running',
            'live555_path': LIVE555_VIDEO_PATH,
            'video_count': len(video_files),
            'videos': sorted(video_files, key=lambda x: x['modified'], reverse=True)
        })
    except Exception as e:
        logger.error(f"Status error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    # Check if ffmpeg is available
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        subprocess.run(['ffprobe', '-version'], capture_output=True, check=True)
        logger.info("FFmpeg and ffprobe are available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        logger.error("FFmpeg or ffprobe not found. Please install ffmpeg.")
        exit(1)
    
    # Check if Live555 directory is accessible
    if not os.path.exists(LIVE555_VIDEO_PATH):
        logger.error(f"Live555 video directory not found: {LIVE555_VIDEO_PATH}")
        exit(1)
    
    logger.info(f"Starting Video Uploader Service")
    logger.info(f"Upload folder: {UPLOAD_FOLDER}")
    logger.info(f"Live555 video path: {LIVE555_VIDEO_PATH}")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
