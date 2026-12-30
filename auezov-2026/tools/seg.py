"""People masks for the few shots where a number stands behind a person -> build/seg/<k>.npz"""
import subprocess, sys, numpy as np, cv2, onnxruntime as ort
import plan
BEHIND = [('6067', 2.2), ('6104', .2), ('6185', 25.2)]
if __name__ == '__main__':
    T = plan.timeline(); k = int(sys.argv[1]); s, t0 = BEHIND[k]; a, b = next((x[0], x[1]) for x in T if x[3] == s and x[4] == t0)
    o = ort.SessionOptions(); o.intra_op_num_threads = 1; m = ort.InferenceSession(str(plan.R / 'build/seg/isnet.onnx'), o); n = b - a; M = []
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', plan.src(s), '-vf', 'fps=15,scale=320:320', '-frames:v', str(n // 2 + 2), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    for f in np.frombuffer(raw, np.uint8).reshape(-1, 320, 320, 3):
        x = f / max(1, f.max()); x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32); y = m.run(None, {m.get_inputs()[0].name: x})[0][0, 0]
        M.append((np.clip((y - .25) / .5, 0, 1) * 255).astype(np.uint8))
    np.savez_compressed(plan.R / f'build/seg/{s}.npz', m=np.array(M)); print(s, n, len(M), [int(np.argmax((q[:, 60:260] > 128).any(1))) * 6 for q in M[::10]]); cv2.imwrite(str(plan.R / f'build/seg/{s}.png'), M[len(M) // 2])
