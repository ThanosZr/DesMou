"""Independent single-line check for the formula editor. No image leaves this PC."""
import base64
import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path

from desmou import model_runtime

# RapidOCR 3.10.1 default_models.yaml, multi_PP-OCRv6_rec_small.
NAME = 'PP-OCRv6_rec_small.onnx'
URL = 'https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/rec/' + NAME
SHA = '6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884'
SIZE = 21234383
MAX_WIDTH = 1280


def pcl_file():
    home = os.environ.get('LOCALAPPDATA')
    if home:
        return Path(home) / 'pcl-tools/split-sources/Lib/site-packages/rapidocr/models' / NAME


def valid(data):
    return len(data) == SIZE and hashlib.sha256(data).hexdigest() == SHA


def local_bytes(path):
    if path:
        try:
            if path.stat().st_size == SIZE:
                with path.open('rb') as f:
                    data = f.read(SIZE + 1)
                if valid(data):
                    return data
        except OSError:
            pass
    return None


def load_bytes(target, existing, install, fetch=urllib.request.urlopen):
    for path in (target, existing):
        data = local_bytes(path)
        if data:
            return data
    if not install:
        return None
    with fetch(URL, timeout=40) as stream:
        if not stream.geturl().startswith('https://'):
            raise ValueError('transport')
        data = stream.read(SIZE + 1)
    if not valid(data):
        raise ValueError('model')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        temp = Path(tmp) / NAME
        temp.write_bytes(data)
        temp.replace(target)
    return data


def decode(model, pixels, width):
    """48px BGR line, CTC collapse. Only return literal text for comparison."""
    model_runtime.activate()
    import numpy as np
    import onnxruntime as rt
    options = rt.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = rt.InferenceSession(model, options, providers=['CPUExecutionProvider'])
    chars = [''] + session.get_modelmeta().custom_metadata_map['character'].split('\n') + [' ']
    image = np.frombuffer(pixels, dtype=np.uint8).reshape(48, width, 3)
    batch = np.zeros((1, 3, 48, max(320, width)), dtype=np.float32)
    batch[0, :, :, :width] = image[:, :, ::-1].transpose(2, 0, 1).astype(np.float32) / 127.5 - 1
    scores = session.run(None, {'x': batch})[0][0]
    if scores.shape[1] != len(chars):
        raise ValueError('alphabet')
    tokens = scores.argmax(axis=1)
    value = ''.join(chars[t] for i, t in enumerate(tokens) if t and (not i or t != tokens[i-1]))
    if len(value) > 300:
        raise ValueError('line too long')
    return ' '.join(value.split())


def read_line(request, root, existing, fetch=urllib.request.urlopen):
    if (type(request) is not dict or set(request) != {'width','rgb','install'} or
            type(request['width']) is not int or not 4 <= request['width'] <= MAX_WIDTH or
            type(request['install']) is not bool or type(request['rgb']) is not str):
        raise ValueError('shape')
    width = request['width']
    pixels = base64.b64decode(request['rgb'], validate=True)
    if len(pixels) != 48 * width * 3:
        raise ValueError('image')
    data = load_bytes(Path(root) / 'cache/ocr-line' / NAME, existing, request['install'], fetch)
    if not data:
        return {'missing': True}
    return {'text': decode(data, pixels, width)}
