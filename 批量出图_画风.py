# -*- coding: utf-8 -*-
"""画风册 847 条批量出图：Krea2 Turbo 24 步（可选 MOSS 精修 16 步 / denoise 0.26）。
- 提示词由 提示词.py 实时生成，不手抄
- 断点续跑：目标文件已存在即跳过
- 台账：每行 CSV（序号/组/中文/英文/seed/耗时/成品/状态）

用法：
  python 批量出图_画风.py --limit 6 --refine
  python 批量出图_画风.py                 # 全量 847，只跑 Krea
  python 批量出图_画风.py --groups 中国,日本 --refine
"""
import argparse, csv, importlib.util, json, os, shutil, sys, time, urllib.error, urllib.request, zlib

HOST = "http://127.0.0.1:8189"
COMFY = r"D:\AI WORK\ComfyUI-moss\ComfyUI"
OUTDIR_COMFY = os.path.join(COMFY, "output")
INDIR_COMFY = os.path.join(COMFY, "input")

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '_v2', '画风与动作全集_交付包', '03_脚本与数据源')
OUT = os.path.join(HERE, '画风成图')
LOG = os.path.join(HERE, '画风成图_台账.csv')

sys.path.insert(0, DATA); sys.path.insert(0, HERE)
import 全量画风a as A, 全量画风b as B, 全量画风c as C

spec = importlib.util.spec_from_file_location('ciku', os.path.join(DATA, '提示词.py'))
ciku = importlib.util.module_from_spec(spec); spec.loader.exec_module(ciku)

W, H = 1216, 832


def all_items():
    sg = [A.G1, A.G2, A.G3, A.G4, A.G5, B.G6, B.G7, B.G8, B.G9, B.G10, B.G11,
          C.G12, C.G13, C.G14, C.G15, C.G16, C.G17]
    seen, out = set(), []
    for g, items in sg:
        for cn, en in items:
            if cn in seen:
                continue
            seen.add(cn)
            out.append((g, cn, en))
    return out


def api(path, data=None, timeout=600):
    req = urllib.request.Request(HOST + path,
                                 data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except urllib.error.HTTPError as e:
        return {"ERR": e.read().decode("utf-8", "ignore")[:900]}
    except Exception as e:
        return {"ERR": str(e)}


def submit(graph):
    r = api("/prompt", {"prompt": graph})
    if "ERR" in r:
        raise RuntimeError(r["ERR"][:500])
    return r["prompt_id"]


def wait(pid, limit=1800):
    t0 = time.time()
    while time.time() - t0 < limit:
        time.sleep(2)
        h = api("/history/%s" % pid)
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                msg = ""
                for m in st.get("messages", []):
                    if m and m[0] == "execution_error":
                        msg = "%s | %s" % (m[1].get("node_type"), str(m[1].get("exception_message"))[:300])
                raise RuntimeError(msg or "execution_error")
            imgs = [i["filename"] for n in h[pid]["outputs"].values() for i in n.get("images", [])]
            if imgs:
                return imgs[0]
    raise TimeoutError("timeout")


def krea_graph(prompt, seed, prefix):
    return {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Krea-2-Turbo-Q4_K_M.gguf"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_fp8_scaled.safetensors", "type": "krea2"}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": "blurry, low quality, watermark, text"}},
        "5": {"class_type": "EmptySD3LatentImage", "inputs": {"width": W, "height": H, "batch_size": 1}},
        "6": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": seed, "steps": 24, "cfg": 1.0,
                                                  "sampler_name": "euler", "scheduler": "simple",
                                                  "positive": ["3", 0], "negative": ["4", 0],
                                                  "latent_image": ["5", 0], "denoise": 1.0}},
        "7": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["7", 0]}},
        "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": prefix}},
    }


def moss_graph(prompt, seed, input_name, prefix):
    return {
        "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3.5_9b_w4a8_gptq.safetensors", "type": "moss_image"}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 0], "text": prompt}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 0], "text": "cartoon, cgi, blurry, text"}},
        "4": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_bf16.safetensors", "weight_dtype": "default"}},
        "5": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["4", 0], "shift": 5.0}},
        "6": {"class_type": "LoadImage", "inputs": {"image": input_name}},
        "7": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae_small.safetensors"}},
        "8": {"class_type": "VAEEncode", "inputs": {"pixels": ["6", 0], "vae": ["7", 0]}},
        "9": {"class_type": "KSampler", "inputs": {"model": ["5", 0], "seed": seed + 1, "steps": 16, "cfg": 3.0,
                                                  "sampler_name": "euler", "scheduler": "simple",
                                                  "positive": ["2", 0], "negative": ["3", 0],
                                                  "latent_image": ["8", 0], "denoise": 0.26}},
        "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["7", 0]}},
        "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": prefix}},
    }


def sdxl_graph(prompt, seed, prefix):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "RealVisXL_V5.0_fp16.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {"model": ["1", 0], "clip": ["1", 1],
                                                     "lora_name": "sdxl_lightning_4step_lora.safetensors",
                                                     "strength_model": 1.0, "strength_clip": 1.0}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 1], "text": prompt}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 1],
                                                         "text": "photo, blurry, watermark, text, low quality"}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": W, "height": H, "batch_size": 1}},
        "6": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "seed": seed, "steps": 4, "cfg": 1.5,
                                                  "sampler_name": "euler_ancestral", "scheduler": "sgm_uniform",
                                                  "positive": ["3", 0], "negative": ["4", 0],
                                                  "latent_image": ["5", 0], "denoise": 1.0}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage", "inputs": {"images": ["7", 0], "filename_prefix": prefix}},
    }


def sdxl24_graph(prompt, neg, seed, ckpt, prefix):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpt}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": prompt}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": neg}},
        "4": {"class_type": "EmptyLatentImage", "inputs": {"width": W, "height": H, "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": seed, "steps": 24, "cfg": 7.0,
                                                 "sampler_name": "dpmpp_2m", "scheduler": "karras",
                                                 "positive": ["2", 0], "negative": ["3", 0],
                                                 "latent_image": ["4", 0], "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": prefix}},
    }


def is_blank(path):
    """全黑/近全黑判定，用于抓 VAE 偶发黑帧"""
    try:
        from PIL import Image, ImageStat
        im = Image.open(path).convert('L').resize((64, 44))
        return ImageStat.Stat(im).mean[0] < 12
    except Exception:
        return False


def style_prompt_en(en):
    return ('%s style: a lone traveler standing in a damp stone courtyard at dusk, layered rooftops beyond; '
            'brushwork, palette and surface texture of %s; wide angle, cinematic' % (en, en))


def main():
    global W, H
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--groups', default='')
    ap.add_argument('--refine', action='store_true')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--w', type=int, default=W)
    ap.add_argument('--h', type=int, default=H)
    ap.add_argument('--engine', choices=['krea', 'sdxl', 'sdxl24'], default='sdxl24')
    ap.add_argument('--per-group', type=int, default=0)
    a = ap.parse_args()
    W, H = a.w, a.h

    ALL = all_items()
    idx_of = {'%s|%s' % (g, cn): i for i, (g, cn, en) in enumerate(ALL, 1)}
    items = list(ALL)
    if a.groups:
        want = set(x.strip() for x in a.groups.split(',') if x.strip())
        items = [x for x in items if x[0] in want]
    if a.per_group:
        cnt, keep = {}, []
        for it in items:
            k = it[0]
            cnt[k] = cnt.get(k, 0) + 1
            if cnt[k] <= a.per_group:
                keep.append(it)
        items = keep
    if a.limit:
        items = items[:a.limit]
    os.makedirs(OUT, exist_ok=True)

    new_log = not os.path.exists(LOG)
    f = open(LOG, 'a', newline='', encoding='utf-8-sig')
    w = csv.writer(f)
    if new_log:
        w.writerow(['序号', '组', '中文', '英文', 'seed', '耗时s', '成品', '状态', '引擎'])

    t_start = time.time()
    for i, (g, cn, en) in enumerate(items, 1):
        gi = idx_of['%s|%s' % (g, cn)]
        safe = cn.replace('/', '_').replace('\\', '_').replace(':', '_')
        name = '%03d_%s.png' % (gi, safe)
        dst = os.path.join(OUT, name)
        if os.path.exists(dst) and not a.force:
            print('[%d/%d] skip %s' % (i, len(items), cn), flush=True)
            continue
        if a.engine == 'sdxl24':
            import 风格词典 as SD
            prompt, neg, ckpt = SD.build(cn, en, g, gi)
        elif a.engine == 'sdxl':
            prompt = style_prompt_en(en)
        else:
            prompt = ciku.style_prompt(cn, en)
        seed = zlib.crc32(('%s|%s' % (g, cn)).encode('utf-8')) % 2_000_000_000
        t0 = time.time()
        try:
            if a.engine == 'sdxl24':
                fname = wait(submit(sdxl24_graph(prompt, neg, seed, ckpt, 'book/s24')))
                src = os.path.join(OUTDIR_COMFY, 'book', fname)
            elif a.engine == 'sdxl':
                fname = wait(submit(sdxl_graph(prompt, seed, 'book/sdxl')))
                src = os.path.join(OUTDIR_COMFY, 'book', fname)
            else:
                kf = wait(submit(krea_graph(prompt, seed, 'book/krea')))
                src = os.path.join(OUTDIR_COMFY, 'book', kf)
                if a.refine:
                    tmp_in = 'book_refine_in.png'
                    shutil.copyfile(src, os.path.join(INDIR_COMFY, tmp_in))
                    mf = wait(submit(moss_graph(prompt, seed, tmp_in, 'book/moss')))
                    src = os.path.join(OUTDIR_COMFY, 'book', mf)
            shutil.copyfile(src, dst)
            # 黑帧/空帧自检：VAE 偶发解码出全黑图，换 seed 重画一次
            tries = 0
            while tries < 2 and is_blank(dst):
                tries += 1
                seed2 = seed + tries * 101
                fname = wait(submit(sdxl24_graph(prompt, neg, seed2, ckpt, 'book/s24')))
                shutil.copyfile(os.path.join(OUTDIR_COMFY, 'book', fname), dst)
            if is_blank(dst):
                raise RuntimeError('blank frame after retry')
            dt = time.time() - t0
            w.writerow([gi, g, cn, en, seed, '%.0f' % dt, name, 'ok', a.engine + (':' + ckpt.split('_')[0] if a.engine == 'sdxl24' else '')])
            f.flush()
            print('[%d/%d] %.0fs %s' % (i, len(items), dt, name), flush=True)
        except Exception as e:
            dt = time.time() - t0
            w.writerow([gi, g, cn, en, seed, '%.0f' % dt, '', 'FAIL %s' % str(e)[:200], a.engine])
            f.flush()
            print('[%d/%d] FAIL %s %s' % (i, len(items), cn, e), flush=True)
    print('done %d items in %.1f min' % (len(items), (time.time() - t_start) / 60), flush=True)
    f.close()


if __name__ == '__main__':
    main()
