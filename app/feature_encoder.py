from __future__ import annotations
import numpy as np, cv2, torch

# We use open_clip as the lightweight CLIP implementation.
# Fallback to histogram if CLIP cannot load (no GPU, no weights, etc.).
class FeatureEncoder:
    def __init__(self, model_name: str = "ViT-B-32", pretrained: str = "laion2b_s34b_b79k", device: str | None = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        try:
            import open_clip
            self.model, _, self.preprocess = open_clip.create_model_and_transforms(
                model_name, pretrained=pretrained, device=self.device
            )
            self.model.eval()
            self.clip_ok = True
        except Exception:
            self.model, self.preprocess = None, None
            self.clip_ok = False

    def _histogram_fallback(self, img_bgr: np.ndarray) -> np.ndarray:
        hist = []
        for i in range(3):
            h = cv2.calcHist([img_bgr], [i], None, [32], [0, 256]).flatten()
            hist.append(h)
        v = np.concatenate(hist).astype("float32")
        n = np.linalg.norm(v) + 1e-8
        return (v / n).astype("float32")

    @torch.no_grad()
    def encode(self, img_bgr: np.ndarray) -> np.ndarray:
        if not self.clip_ok or self.model is None:
            return self._histogram_fallback(img_bgr)
        from PIL import Image
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb)
        tensor = self.preprocess(pil_img).unsqueeze(0).to(self.device)
        feat = self.model.encode_image(tensor)  # [1, D]
        feat = feat / feat.norm(dim=-1, keepdim=True)
        return feat[0].detach().cpu().float().numpy()
