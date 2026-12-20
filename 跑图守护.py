# -*- coding: utf-8 -*-
"""出图守护：ComfyUI 掉线自动重启，失败自动续跑，直到 847 张全部就位。

用法：python 跑图守护.py [--engine sdxl24] [--rounds 40]
"""
import argparse, glob, os, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, '画风成图')
PY = r'D:\AI WORK\ComfyUI-moss\python_embeded\python.exe'
COMFY_DIR = r'D:\AI WORK\ComfyUI-moss\ComfyUI'
TOTAL = 847
HOST = 'http://127.0.0.1:8189'


def alive():
    try:
        urllib.request.urlopen(HOST + '/system_stats', timeout=5).read()
        return True
    except Exception:
        return False


def submit_ok():
    """真的能排队才算活着（Event loop closed 时 /system_stats 仍可能返回）"""
    try:
        req = urllib.request.Request(HOST + '/prompt',
                                     data=b'{"prompt":{}}',
                                     headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=10).read()
    except urllib.error.HTTPError as e:
        return e.code in (400, 500) and b'prompt' in e.read().lower()
    except Exception:
        return False
    return True


HEALTH_GRAPH = {
    "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
    "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": "ok"}},
    "3": {"class_type": "EmptyLatentImage", "inputs": {"width": 64, "height": 64, "batch_size": 1}},
    "4": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": 1, "steps": 1, "cfg": 5.0,
                                              "sampler_name": "euler", "scheduler": "normal",
                                              "positive": ["2", 0], "negative": ["2", 0],
                                              "latent_image": ["3", 0], "denoise": 1.0}},
}


def health():
    """真的能排队才算活着（Event loop closed 时 /system_stats 仍会返回 200）"""
    import json
    try:
        req = urllib.request.Request(HOST + '/prompt',
                                     data=json.dumps({'prompt': HEALTH_GRAPH}).encode(),
                                     headers={'Content-Type': 'application/json'})
        r = json.loads(urllib.request.urlopen(req, timeout=20).read())
        pid = r.get('prompt_id')
        if not pid:
            return False
        try:
            urllib.request.urlopen(urllib.request.Request(HOST + '/interrupt', data=b''),
                                   timeout=10).read()
            urllib.request.urlopen(urllib.request.Request(
                HOST + '/queue', data=b'{"clear":true}',
                headers={'Content-Type': 'application/json'}), timeout=10).read()
        except Exception:
            pass
        return True
    except Exception:
        return False


def start_comfy():
    subprocess.run(['taskkill', '/F', '/IM', 'python.exe', '/FI', 'WINDOWTITLE eq *'],
                   capture_output=True)
    # 只杀占用 8189 的进程，避免误杀
    out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if ':8189' in line and 'LISTENING' in line:
            pid = line.split()[-1]
            subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
    time.sleep(3)
    with open(os.path.join(r'D:\AI WORK\ComfyUI-moss', 'moss_out.log'), 'ab') as o, \
            open(os.path.join(r'D:\AI WORK\ComfyUI-moss', 'moss_err.log'), 'ab') as e:
        subprocess.Popen([PY, 'main.py', '--port', '8189', '--reserve-vram', '0.5',
                          '--disable-auto-launch'], cwd=COMFY_DIR, stdout=o, stderr=e,
                         creationflags=subprocess.CREATE_NO_WINDOW)
    for i in range(60):
        time.sleep(5)
        if health():
            print('[守护] ComfyUI 已启动', flush=True)
            return True
    return False


def count():
    return len(glob.glob(os.path.join(IMG, '*.png')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', default='sdxl24')
    ap.add_argument('--rounds', type=int, default=40)
    a = ap.parse_args()
    zero = 0
    for r in range(1, a.rounds + 1):
        n = count()
        print('[守护] 第 %d 轮，已有 %d / %d' % (r, n, TOTAL), flush=True)
        if n >= TOTAL:
            print('[守护] 全部就位', flush=True)
            return
        if not health():
            print('[守护] ComfyUI 不可用，重启', flush=True)
            if not start_comfy():
                print('[守护] 启动失败，退出', flush=True)
                return
        log = open(os.path.join(HERE, '全量画风.log'), 'a', encoding='utf-8')
        subprocess.run([PY, '批量出图_画风.py', '--engine', a.engine],
                       cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
        log.close()
        n2 = count()
        print('[守护] 本轮新增 %d 张，累计 %d' % (n2 - n, n2), flush=True)
        zero = zero + 1 if n2 == n else 0
        if zero >= 3:
            print('[守护] 连续三轮零产出，停止', flush=True)
            return
        time.sleep(5)


if __name__ == '__main__':
    main()
