import sys
sys.path.insert(0, r'E:\G12\G12\code')
from live_pipeline import PoseEstimator
import cv2

estimator = PoseEstimator(str(r'E:\G12\G12\code\yolo26n-pose.pt'), device='cpu', imgsz=640)

# Read a video frame
video_path = r'E:\G12\G12\data\study\good\lat_pulldown\1b55919d-3b18-4cf3-8571-c3e47c42788f.mp4'
cap = cv2.VideoCapture(video_path)
ok, frame = cap.read()
cap.release()

if ok:
    row = estimator(frame)
    print(f'Row type: {type(row)}')
    print(f'Row length: {len(row)}')
    print(f'Row (first 30): {row[:30]}')
    print(f'Row (last 30): {row[-30:]} if len(row)>30 else {row}')
    print(f'Row[0]: {row[0]}')
    for k in range(min(17, (len(row) - 1) // 3 + 1)):
        idx = 2 + 3 * k + 2
        if idx < len(row):
            print(f'  k={k}: x={row[1+3*k]:.1f}, y={row[2+3*k]:.1f}, c={row[idx]:.3f}')
        else:
            print(f'  k={k}: out of range (idx={idx}, len={len(row)})')
    
    # Also check what format the row should be
    print(f'\nExpected format: [det, x1, y1, c1, ..., x17, y17, c17]')
    print(f'Expected length: {1 + 17*3} = {1 + 51}')