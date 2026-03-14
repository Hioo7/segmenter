from __future__ import annotations
import os
import cv2
import numpy as np
from PIL import Image
import torch
import urllib.request

from app.config import settings

SAM_CHECKPOINT_URL = "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth"
CLIP_MODEL = "ViT-L/14"

DEFAULT_CLASSES = [
    "person", "face", "hand", "eye", "hair",
    "animal", "dog", "cat", "bird", "fish",
    "car", "truck", "bus", "bicycle", "motorcycle",
    "building", "window", "door", "wall", "floor", "ceiling",
    "sky", "cloud", "tree", "plant", "grass", "flower", "water", "ground",
    "food", "drink", "fruit", "vegetable",
    "furniture", "chair", "table", "bed", "sofa",
    "clothing", "shoe", "bag",
    "electronic device", "phone", "laptop", "screen",
    "text", "logo", "sign", "label",
    "road", "path", "background",
]

_segmenter_instance: Segmenter | None = None


def init_segmenter() -> None:
    """Initialize the singleton at startup. Called once from main.py lifespan."""
    global _segmenter_instance
    _segmenter_instance = Segmenter(sam_checkpoint=settings.resolved_sam_checkpoint)


def get_segmenter() -> Segmenter:
    if _segmenter_instance is None:
        raise RuntimeError(
            "Segmenter not initialized. init_segmenter() must be called during app startup."
        )
    return _segmenter_instance


class Segmenter:
    def __init__(self, sam_checkpoint: str | None = None):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        checkpoint = sam_checkpoint or settings.resolved_sam_checkpoint
        self._ensure_checkpoint(checkpoint)
        self._load_sam(checkpoint)
        self._load_clip()

    def _ensure_checkpoint(self, path: str) -> None:
        if os.path.exists(path):
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print(f"[segmenter] Downloading SAM ViT-H checkpoint (~2.4 GB) to {path} ...")
        urllib.request.urlretrieve(SAM_CHECKPOINT_URL, path)
        print("[segmenter] Download complete.")

    def _load_sam(self, checkpoint: str) -> None:
        from segment_anything import sam_model_registry, SamAutomaticMaskGenerator
        sam = sam_model_registry["vit_h"](checkpoint=checkpoint).to(self.device)
        sam.eval()
        self.mask_generator = SamAutomaticMaskGenerator(
            sam,
            pred_iou_thresh=0.88,
            stability_score_thresh=0.95,
            min_mask_region_area=100,
        )

    def _load_clip(self) -> None:
        import clip
        self.clip_model, self.clip_preprocess = clip.load(CLIP_MODEL, device=self.device)
        self.clip_model.eval()

    def _encode_classes(self, classes: list[str]) -> torch.Tensor:
        """Ensemble two prompt templates, average embeddings for better accuracy."""
        import clip
        prompts_a = clip.tokenize([f"a photo of {c}" for c in classes]).to(self.device)
        prompts_b = clip.tokenize([f"a {c}" for c in classes]).to(self.device)
        with torch.no_grad():
            fa = self.clip_model.encode_text(prompts_a)
            fb = self.clip_model.encode_text(prompts_b)
            fa = fa / fa.norm(dim=-1, keepdim=True)
            fb = fb / fb.norm(dim=-1, keepdim=True)
            features = (fa + fb) / 2
            features = features / features.norm(dim=-1, keepdim=True)
        return features

    def _classify(
        self,
        img_crop: np.ndarray,
        mask_crop: np.ndarray,
        classes: list[str],
        text_features: torch.Tensor,
    ) -> tuple[str, float]:
        alpha = (mask_crop / 255.0).astype(np.float32)
        bg = np.ones_like(img_crop, dtype=np.uint8) * 255
        comp = (img_crop * alpha[:, :, None] + bg * (1 - alpha[:, :, None])).astype(np.uint8)
        inp = self.clip_preprocess(Image.fromarray(comp)).unsqueeze(0).to(self.device)
        with torch.no_grad():
            feat = self.clip_model.encode_image(inp)
            feat = feat / feat.norm(dim=-1, keepdim=True)
            sims = (feat @ text_features.T).cpu().numpy()[0]
        best = int(np.argmax(sims))
        return classes[best], float(sims[best])

    def segment_image(
        self,
        image_path: str,
        output_dir: str,
        min_area: int = 100,
        classes_allowed: list[str] | None = None,
        clip_threshold: float = 0.2,
    ) -> list[str]:
        image = Image.open(image_path).convert("RGB")
        image_np = np.array(image)
        H, W = image_np.shape[:2]

        os.makedirs(output_dir, exist_ok=True)

        masks = self.mask_generator.generate(image_np)

        classes = classes_allowed if classes_allowed else DEFAULT_CLASSES
        text_features = self._encode_classes(classes)

        saved: list[str] = []
        class_masks: dict[str, np.ndarray] = {}
        rng = np.random.RandomState(1)

        for idx, m in enumerate(masks):
            seg = m["segmentation"].astype(np.uint8) * 255
            if int((seg > 0).sum()) < min_area:
                continue

            bx, by, bw, bh = m["bbox"]
            x1, y1 = max(0, int(bx)), max(0, int(by))
            x2, y2 = min(W, int(bx + bw)), min(H, int(by + bh))

            mask_crop = seg[y1:y2, x1:x2]
            img_crop = image_np[y1:y2, x1:x2]
            if mask_crop.size == 0 or img_crop.size == 0:
                continue

            label, score = self._classify(img_crop, mask_crop, classes, text_features)
            if score < clip_threshold:
                continue

            rgba = np.dstack([img_crop, mask_crop])
            out_path = os.path.join(output_dir, f"{idx:03d}_{label}_score_{score:.2f}.png")
            Image.fromarray(rgba).save(out_path)
            saved.append(out_path)

            if label not in class_masks:
                class_masks[label] = np.zeros((H, W), dtype=np.uint8)
            class_masks[label][seg == 255] = 255

        for cname, cmask in class_masks.items():
            merged_path = os.path.join(output_dir, f"class_{cname}_merged.png")
            Image.fromarray(cmask).save(merged_path)
            saved.append(merged_path)

            coords = cv2.findNonZero(cmask)
            if coords is not None:
                x, y, w, h = cv2.boundingRect(coords)
                rgba = np.dstack([image_np[y:y+h, x:x+w], cmask[y:y+h, x:x+w]])
                crop_path = os.path.join(output_dir, f"class_{cname}_merged_crop.png")
                Image.fromarray(rgba).save(crop_path)
                saved.append(crop_path)

        color_map = np.zeros_like(image_np, dtype=np.uint8)
        for cname, cmask in class_masks.items():
            color_map[cmask == 255] = rng.randint(0, 256, size=3, dtype=np.uint8)
        if np.any(color_map):
            overlay = (0.6 * image_np + 0.4 * color_map).astype(np.uint8)
            overlay_path = os.path.join(output_dir, "overlay.png")
            Image.fromarray(overlay).save(overlay_path)
            saved.append(overlay_path)

        if not saved:
            fallback = os.path.join(output_dir, "original.png")
            Image.fromarray(image_np).save(fallback)
            saved.append(fallback)

        return saved
