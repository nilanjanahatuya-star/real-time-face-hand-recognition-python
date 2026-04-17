# Real-Time Face and Hand Recognition System using Python

This project displays face detection and MediaPipe hand tracking at the same time from a single webcam feed. It also includes a generated university project report PDF for academic submission.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the App

```powershell
python app.py
```

Useful options:

```powershell
python app.py --camera 1
python app.py --max-hands 4
python app.py --hand-model-complexity 0
python app.py --face-confidence 0.65 --hand-detection-confidence 0.65
```

Press `q` or `Esc` to close the camera window.

## Generate the Project Report

```powershell
python generate_project_report.py
```

This creates:

```text
Real-Time_Face_and_Hand_Recognition_System_Report.pdf
```

## Project Files

- `app.py` - real-time webcam app with face detection and MediaPipe hand tracking
- `generate_project_report.py` - ReportLab PDF generator
- `Real-Time_Face_and_Hand_Recognition_System_Report.pdf` - generated 60-page academic report
- `requirements.txt` - Python dependencies

## License

This project is licensed under the MIT License. See `LICENSE` for details.

Copyright (c) 2026 Tamanash Chakraborty.
