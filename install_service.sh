#!/bin/bash

# Audio Transcription Service Installation Script

set -e

echo "Installing Audio Transcription Service..."

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   echo "This script should not be run as root. Please run as the user 'ross'."
   exit 1
fi

# Check if we're in the correct directory
if [[ ! -f "transcribe_service.py" ]] || [[ ! -f "transcribe-service.service" ]]; then
    echo "Error: Please run this script from the /home/ross/transcribe directory"
    exit 1
fi

# Make the service script executable
echo "Making service script executable..."
chmod +x transcribe_service.py

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Create log directory (requires sudo)
echo "Creating log directory..."
sudo mkdir -p /var/log
sudo touch /var/log/transcribe-service.log
sudo chown ross:ross /var/log/transcribe-service.log

# Copy service file to systemd directory
echo "Installing systemd service..."
sudo cp transcribe-service.service /etc/systemd/system/

# Reload systemd daemon
echo "Reloading systemd daemon..."
sudo systemctl daemon-reload

# Enable the service
echo "Enabling transcribe service..."
sudo systemctl enable transcribe-service

echo ""
echo "Installation complete!"
echo ""
echo "To start the service:"
echo "  sudo systemctl start transcribe-service"
echo ""
echo "To check service status:"
echo "  sudo systemctl status transcribe-service"
echo ""
echo "To view service logs:"
echo "  sudo journalctl -u transcribe-service -f"
echo ""
echo "To stop the service:"
echo "  sudo systemctl stop transcribe-service"
echo ""
echo "The service will automatically start on system boot."
echo "Files added to /home/ross/transcribe/audio/ will be automatically transcribed."