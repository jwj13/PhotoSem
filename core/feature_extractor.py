from PIL import Image
from transformers import ChineseCLIPProcessor, ChineseCLIPModel, DINOv3ViTModel,DINOv3ViTImageProcessor, AutoModel, AutoImageProcessor
import torch
import numpy as np
from tqdm import tqdm
import time
import math
from concurrent.futures import ThreadPoolExecutor
# DINO_NAME  = "facebook/dinov3-vits16-pretrain-lvd1689m"
# DINO_NAME = "timm/vit_small_patch16_dinov3.lvd1689m"
DINO_NAME = "facebook/dinov2-with-registers-small"
CLIP_NAME  = "OFA-Sys/chinese-clip-vit-base-patch16"


# def extract_text_clip_feature(text, device=None):
#     if device==None:
#             device= "cuda" if torch.cuda.is_available() else "cpu"
#     model = get_model().to(device).eval()
#     processor=get_processor()
#     inputs=processor(
#         text=text, 
#         truncation=True,
#         return_tensors="pt"
#     ).to(device)
#     with torch.inference_mode():
#         text_feat = model.get_text_features(**inputs)
#     import transformers
#     print("[CLIP] transformers version:", transformers.__version__)
#     print("[CLIP] model type:", type(model))
#     print("[CLIP] text_feat type:", type(text_feat))
#     return text_feat.cpu().numpy()

def _norm(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)
    #np.maximum(norm, 1e-12)
class ImageEncoder:
    """image → normalized vector. Subclasses only need to implement _embed."""

    def __init__(self, device, batch_size):
        self.device = device
        self.batch_size = batch_size
        self.model = None
        self.processor = None
        self.dim = None

    def _embed(self, pixel_values) -> torch.Tensor:
        raise NotImplementedError

    def __call__(self, images) -> np.ndarray:
        if not images:
            return np.empty((0, self.dim or 0), np.float32)
        chunks = []
        for i in range(0, len(images), self.batch_size):
            batch = images[i:i + self.batch_size]
            pv = self.processor(images=batch, return_tensors="pt")["pixel_values"]
            chunks.append(self._embed(pv.to(self.device)).float().cpu().numpy())
        return _norm(np.concatenate(chunks, axis=0))


class DinoEncoder(ImageEncoder):
    def __init__(self, device, batch_size=64, name=DINO_NAME):
        super().__init__(device, batch_size)
        # self.model = DINOv3ViTModel.from_pretrained(name).to(device).eval()
        # self.processor = DINOv3ViTImageProcessor.from_pretrained(name)
        self.model = AutoModel.from_pretrained(name).to(device).eval()
        self.processor = AutoImageProcessor.from_pretrained(name)
                
        with torch.inference_mode():
            probe = torch.zeros(1, 3, 224, 224, device=device)
            self.dim = int(self._embed(probe).shape[1])

    def _embed(self, pv):
        with torch.inference_mode():
            return self.model(pixel_values=pv).pooler_output


class ClipEncoder(ImageEncoder):
    """image and text → normalized vector. Use ChineseCLIPModel and ChineseCLIPProcessor."""

    def __init__(self, device, batch_size=64, name=CLIP_NAME):
        super().__init__(device, batch_size)
        self.model = ChineseCLIPModel.from_pretrained(name).to(device).eval()
        # 一个 processor 同时管图像和文本，不要再单独拿 ImageProcessor
        self.processor = ChineseCLIPProcessor.from_pretrained(name)
        with torch.inference_mode():
            probe = torch.zeros(1, 3, 224, 224, device=device)
            self.dim = int(self._embed(probe).shape[1])

    def _embed(self, pv):
        with torch.inference_mode():
            vision = self.model.vision_model(pixel_values=pv)
            return self.model.visual_projection(vision.pooler_output)

    def text(self, s: str) -> np.ndarray:
        inputs = self.processor(
            text=[s], return_tensors="pt", padding=True, truncation=True
        ).to(self.device)
        with torch.inference_mode():
            out = self.model.get_text_features(**inputs)
        return _norm(out.pooler_output.float().cpu().numpy())[0]


class FeatureEngine:
    """lazy load DINO and CLIP, and provide a unified interface for image and text feature extraction."""

    def __init__(self, device=None, batch_size=64):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.batch_size = batch_size
        self._dino = None
        self._clip = None

    @property
    def dino(self):
        if self._dino is None:
            self._dino = DinoEncoder(self.device, self.batch_size)
        return self._dino

    @property
    def clip(self):
        if self._clip is None:
            self._clip = ClipEncoder(self.device, self.batch_size)
        return self._clip

    def image_features(self, images, which=("cluster", "search")):
        out = {}
        if "cluster" in which:
            out["cluster"] = self.dino(images)
        if "search" in which:
            out["search"] = self.clip(images)
        return out

    def text_feature(self, s):
        return self.clip.text(s)
    def text_features(self, s):
            return [self.clip.text(p) for p in s]

