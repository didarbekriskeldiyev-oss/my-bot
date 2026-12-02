"""Blur every face in a clip (user 2026-12-02: a patient's face must be hidden). YuNet face detector (OpenCV zoo, Apache-2.0),
boxes smoothed over time and held for a few frames when the detector misses, soft elliptical blur. Audio is not touched.
    python tools/blur_face.py IN.mp4 OUT.mp4"""
import sys, subprocess, pathlib, numpy as np, cv2
MODEL = str(pathlib.Path(__file__).resolve().parent / 'models/face_detection_yunet_2023mar.onnx')

def main(src, out):
    cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    det = cv2.FaceDetectorYN.create(MODEL, '', (w // 2, h // 2), 0.6)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    box, miss, found = None, 99, 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        _, faces = det.detect(cv2.resize(fr, (w // 2, h // 2)))
        if faces is not None and len(faces):
            f = max(faces, key=lambda r: r[2] * r[3])[:4] * 2
            box = f if box is None or miss > 15 else 0.6 * box + 0.4 * f; miss = 0; found += 1
        else: miss += 1
        if box is not None and miss <= 45:   # hold the last place ~1.5 s (a turned head is often missed)
            x, y, bw, bh = box; cx, cy = x + bw / 2, y + bh / 2; rx, ry = bw * 0.85, bh * 0.95
            x0, x1 = int(max(0, cx - rx)), int(min(w, cx + rx)); y0, y1 = int(max(0, cy - ry)), int(min(h, cy + ry))
            roi = fr[y0:y1, x0:x1]
            if roi.size:
                k = max(31, (int(bw * 0.6) // 2) * 2 + 1)
                bl = cv2.GaussianBlur(cv2.resize(roi, (max(1, roi.shape[1] // 8), max(1, roi.shape[0] // 8))), (0, 0), 3)
                bl = cv2.GaussianBlur(cv2.resize(bl, (roi.shape[1], roi.shape[0])), (k, k), 0)
                m = np.zeros(roi.shape[:2], np.float32)
                cv2.ellipse(m, (roi.shape[1] // 2, roi.shape[0] // 2), (roi.shape[1] // 2, roi.shape[0] // 2), 0, 0, 360, 1, -1)
                m = cv2.GaussianBlur(m, (0, 0), max(3, roi.shape[1] / 20))[..., None]
                fr[y0:y1, x0:x1] = (roi * (1 - m) + bl * m).astype(np.uint8)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    print(out, 'face frames:', found)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
