#!/bin/bash
echo "Starting Laraspider Services..."
nuclei -dashboard -headless -port 9093 &
sqlmapapi -s &
sleep 5
python laraspider.py